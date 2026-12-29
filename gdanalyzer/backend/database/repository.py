"""Data Access Object / Repository Layer for GDAnalyzer."""
import json
import hashlib
import os
import secrets
from datetime import datetime
from typing import Optional, List, Dict, Any
from backend.database.connection import get_db, init_db

# Simple secure password hashing using standard library pbkdf2_hmac
def hash_password(password: str) -> str:
    salt = secrets.token_hex(16)
    key = hashlib.pbkdf2_hmac('sha256', password.encode('utf-8'), salt.encode('utf-8'), 100000)
    return f"{salt}:{key.hex()}"

def verify_password(stored_password_hash: str, provided_password: str) -> bool:
    try:
        salt, key_hex = stored_password_hash.split(':')
        new_key = hashlib.pbkdf2_hmac('sha256', provided_password.encode('utf-8'), salt.encode('utf-8'), 100000)
        return secrets.compare_digest(new_key.hex(), key_hex)
    except Exception:
        return False

# ----------------- Token handling (signed JWT) -----------------
import base64
import hmac
import time
from datetime import timedelta, timezone

_RECOVERY_CODES: Dict[str, str] = {}
_TOKEN_TTL_HOURS = int(os.getenv("GDA_TOKEN_TTL_HOURS", "12"))


def _secret_key() -> str:
    """Signing key: GDA_SECRET_KEY env var, else a generated key persisted locally (git-ignored)."""
    env_key = os.getenv("GDA_SECRET_KEY")
    if env_key:
        return env_key
    from pathlib import Path
    key_file = Path(__file__).resolve().parents[1] / "data" / ".secret_key"
    try:
        if key_file.exists():
            return key_file.read_text().strip()
        key_file.parent.mkdir(parents=True, exist_ok=True)
        key = secrets.token_hex(32)
        key_file.write_text(key)
        return key
    except OSError:
        # Read-only filesystem: fall back to a per-process key (sessions reset on restart).
        global _PROCESS_KEY
        try:
            return _PROCESS_KEY
        except NameError:
            _PROCESS_KEY = secrets.token_hex(32)
            return _PROCESS_KEY


def _b64e(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode("ascii")


def _b64d(text: str) -> bytes:
    return base64.urlsafe_b64decode(text + "=" * (-len(text) % 4))


def _sign_token(payload: Dict[str, Any]) -> str:
    """Standard HS256 JWT built with the standard library (no third-party JWT package required)."""
    head = _b64e(json.dumps({"alg": "HS256", "typ": "JWT"}, separators=(",", ":")).encode())
    body = _b64e(json.dumps(payload, separators=(",", ":")).encode())
    sig = hmac.new(_secret_key().encode(), f"{head}.{body}".encode(), hashlib.sha256).digest()
    return f"{head}.{body}.{_b64e(sig)}"


def create_access_token(user_id: int) -> str:
    now = int(time.time())
    return _sign_token({"sub": str(user_id), "iat": now, "exp": now + _TOKEN_TTL_HOURS * 3600})


def get_user_id_from_token(token: str) -> Optional[int]:
    if not token:
        return None
    try:
        head, body, sig = token.replace("Bearer ", "", 1).strip().split(".")
        expected = hmac.new(_secret_key().encode(), f"{head}.{body}".encode(), hashlib.sha256).digest()
        if not hmac.compare_digest(expected, _b64d(sig)):
            return None
        payload = json.loads(_b64d(body))
        if int(payload["exp"]) < time.time():
            return None
        return int(payload["sub"])
    except (ValueError, KeyError, TypeError, json.JSONDecodeError):
        return None


# ----------------- User Repository -----------------
def create_user(name: str, email: str, password: str, organization: str = "Enterprise") -> Dict[str, Any]:
    init_db()
    now = datetime.now().isoformat()
    hashed = hash_password(password)
    with get_db() as conn:
        # Check if email exists
        row = conn.execute("SELECT id FROM users WHERE email = ?", (email.lower(),)).fetchone()
        if row:
            raise ValueError("An account with this email address already exists.")
        cur = conn.execute(
            """INSERT INTO users (email, name, password_hash, role, organization, created_at, updated_at)
               VALUES (?, ?, ?, 'evaluator', ?, ?, ?)""",
            (email.lower(), name, hashed, organization, now, now)
        )
        user_id = cur.lastrowid
        # Also initialize default settings for user
        conn.execute(
            """INSERT OR IGNORE INTO app_settings (user_id, updated_at) VALUES (?, ?)""",
            (user_id, now)
        )
    return get_user_by_id(user_id)

def authenticate_user(email: str, password: str) -> Optional[Dict[str, Any]]:
    init_db()
    with get_db() as conn:
        row = conn.execute("SELECT * FROM users WHERE email = ?", (email.lower(),)).fetchone()
        if not row:
            return None
        user = dict(row)
        if verify_password(user["password_hash"], password):
            del user["password_hash"]
            return user
        return None

def get_user_by_id(user_id: int) -> Optional[Dict[str, Any]]:
    init_db()
    with get_db() as conn:
        row = conn.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
        if not row:
            return None
        user = dict(row)
        user.pop("password_hash", None)
        return user

def update_user_profile(user_id: int, updates: Dict[str, Any]) -> Dict[str, Any]:
    init_db()
    now = datetime.now().isoformat()
    fields = []
    values = []
    for k in ["name", "email", "organization", "avatar_url"]:
        if k in updates and updates[k] is not None:
            fields.append(f"{k} = ?")
            values.append(updates[k].lower() if k == "email" else updates[k])
    
    fields.append("updated_at = ?")
    values.append(now)
    values.append(user_id)

    with get_db() as conn:
        conn.execute(f"UPDATE users SET {', '.join(fields)} WHERE id = ?", values)
    return get_user_by_id(user_id)

def create_password_recovery(email: str) -> str:
    code = f"{secrets.randbelow(900000) + 100000}"
    _RECOVERY_CODES[email.lower()] = {"code": code, "exp": datetime.now() + timedelta(minutes=15), "tries": 0}
    return code

def verify_and_reset_password(email: str, recovery_code: str, new_password: str) -> bool:
    email = email.lower()
    entry = _RECOVERY_CODES.get(email)
    if not entry:
        return False
    if datetime.now() > entry["exp"] or entry["tries"] >= 5:
        _RECOVERY_CODES.pop(email, None)   # expired or too many wrong guesses: request a new code
        return False
    if not secrets.compare_digest(entry["code"], str(recovery_code)):
        entry["tries"] += 1
        return False
    with get_db() as conn:
        now = datetime.now().isoformat()
        conn.execute(
            "UPDATE users SET password_hash = ?, updated_at = ? WHERE email = ?",
            (hash_password(new_password), now, email)
        )
    _RECOVERY_CODES.pop(email, None)
    return True

# ----------------- Participant Repository -----------------
def list_participants(user_id: Optional[int] = None) -> List[Dict[str, Any]]:
    init_db()
    with get_db() as conn:
        if user_id:
            rows = conn.execute("SELECT * FROM participants WHERE user_id = ? ORDER BY name ASC", (user_id,)).fetchall()
        else:
            rows = conn.execute("SELECT * FROM participants ORDER BY name ASC").fetchall()
        return [dict(r) for r in rows]

def get_participant(participant_id: int, user_id: Optional[int] = None) -> Optional[Dict[str, Any]]:
    init_db()
    with get_db() as conn:
        sql, params = "SELECT * FROM participants WHERE id = ?", [participant_id]
        if user_id is not None:
            sql += " AND user_id = ?"; params.append(user_id)
        row = conn.execute(sql, params).fetchone()
        return dict(row) if row else None

def create_participant(data: Dict[str, Any], user_id: Optional[int] = None) -> Dict[str, Any]:
    init_db()
    now = datetime.now().isoformat()
    with get_db() as conn:
        cur = conn.execute(
            """INSERT INTO participants (user_id, name, email, avatar_url, student_id, department, notes, created_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
            (user_id, data["name"], data.get("email"), data.get("avatar_url"), data.get("student_id"), data.get("department"), data.get("notes"), now)
        )
        pid = cur.lastrowid
    return get_participant(pid)

def update_participant(participant_id: int, data: Dict[str, Any], user_id: Optional[int] = None) -> Optional[Dict[str, Any]]:
    init_db()
    if get_participant(participant_id, user_id) is None:
        return None
    fields = []
    values = []
    for k in ["name", "email", "avatar_url", "student_id", "department", "notes"]:
        if k in data and data[k] is not None:
            fields.append(f"{k} = ?")
            values.append(data[k])
    if not fields:
        return get_participant(participant_id, user_id)
    values.append(participant_id)
    with get_db() as conn:
        conn.execute(f"UPDATE participants SET {', '.join(fields)} WHERE id = ?", values)
    return get_participant(participant_id, user_id)

def delete_participant(participant_id: int, user_id: Optional[int] = None) -> bool:
    init_db()
    if get_participant(participant_id, user_id) is None:
        return False
    with get_db() as conn:
        conn.execute("DELETE FROM participants WHERE id = ?", (participant_id,))
    return True

# ----------------- Session Repository -----------------
def list_sessions(user_id: Optional[int] = None, status: Optional[str] = None) -> List[Dict[str, Any]]:
    init_db()
    query = """
        SELECT s.*,
               COUNT(DISTINCT sp.id) AS participant_count,
               er.overall_group_score,
               er.id as evaluation_id
        FROM gd_sessions s
        LEFT JOIN session_participants sp ON sp.session_id = s.id
        LEFT JOIN evaluation_results er ON er.session_id = s.id
    """
    conditions = []
    params = []
    if user_id:
        conditions.append("s.user_id = ?")
        params.append(user_id)
    if status:
        conditions.append("s.status = ?")
        params.append(status)
    
    if conditions:
        query += " WHERE " + " AND ".join(conditions)
    query += " GROUP BY s.id ORDER BY s.id DESC"

    with get_db() as conn:
        rows = conn.execute(query, params).fetchall()
        return [dict(r) for r in rows]

def get_session(session_id: int, user_id: Optional[int] = None) -> Optional[Dict[str, Any]]:
    init_db()
    with get_db() as conn:
        sql = """
            SELECT s.*, er.id as evaluation_id, er.overall_group_score, er.results_json, er.generated_at as evaluation_date
            FROM gd_sessions s
            LEFT JOIN evaluation_results er ON er.session_id = s.id
            WHERE s.id = ?"""
        params = [session_id]
        if user_id is not None:
            sql += " AND s.user_id = ?"; params.append(user_id)
        row = conn.execute(sql, params).fetchone()
        if not row:
            return None
        sess = dict(row)
        # Fetch associated participants
        p_rows = conn.execute("""
            SELECT sp.*, p.name, p.email, p.avatar_url, p.department
            FROM session_participants sp
            LEFT JOIN participants p ON p.id = sp.participant_id
            WHERE sp.session_id = ?
            ORDER BY sp.id ASC
        """, (session_id,)).fetchall()
        sess["participants"] = [dict(p) for p in p_rows]
        return sess

def create_session(data: Dict[str, Any], user_id: Optional[int] = None) -> Dict[str, Any]:
    init_db()
    now = datetime.now().isoformat()
    with get_db() as conn:
        cur = conn.execute("""
            INSERT INTO gd_sessions (
                user_id, title, topic, description, status, scheduled_time,
                duration_seconds, slot_seconds, expected_participants,
                relevance_threshold, borderline_threshold, raw_transcript, created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            user_id,
            data["title"],
            data["topic"],
            data.get("description", ""),
            data.get("status", "scheduled"),
            data.get("scheduled_time", now),
            data.get("duration_seconds", 600),
            data.get("slot_seconds", 120),
            data.get("expected_participants", 5),
            data.get("relevance_threshold", 0.45),
            data.get("borderline_threshold", 0.30),
            data.get("raw_transcript", ""),
            now,
            now
        ))
        session_id = cur.lastrowid

        # Insert participant associations if provided
        participant_names = data.get("participant_names", [])
        for name in participant_names:
            if not name.strip():
                continue
            # Find or create participant
            p = conn.execute("SELECT id FROM participants WHERE name = ? AND user_id IS ?", (name.strip(), user_id)).fetchone()
            if p:
                pid = p[0]
            else:
                p_cur = conn.execute(
                    "INSERT INTO participants (user_id, name, created_at) VALUES (?, ?, ?)",
                    (user_id, name.strip(), now)
                )
                pid = p_cur.lastrowid
            
            conn.execute("""
                INSERT INTO session_participants (session_id, participant_id, speaker_label, allotted_slot_seconds)
                VALUES (?, ?, ?, ?)
            """, (session_id, pid, name.strip(), data.get("slot_seconds", 120)))

    return get_session(session_id)

def update_session(session_id: int, data: Dict[str, Any], user_id: Optional[int] = None) -> Optional[Dict[str, Any]]:
    init_db()
    if get_session(session_id, user_id) is None:
        return None
    now = datetime.now().isoformat()
    fields = []
    values = []
    for k in ["title", "topic", "description", "status", "scheduled_time", "duration_seconds",
              "slot_seconds", "expected_participants", "raw_transcript", "clean_transcript"]:
        if k in data and data[k] is not None:
            fields.append(f"{k} = ?")
            values.append(data[k])
    fields.append("updated_at = ?")
    values.append(now)
    values.append(session_id)
    with get_db() as conn:
        conn.execute(f"UPDATE gd_sessions SET {', '.join(fields)} WHERE id = ?", values)
    return get_session(session_id, user_id)

def delete_session(session_id: int, user_id: Optional[int] = None) -> bool:
    init_db()
    if get_session(session_id, user_id) is None:
        return False
    with get_db() as conn:
        conn.execute("DELETE FROM gd_sessions WHERE id = ?", (session_id,))
    return True

def _make_serializable(obj):
    if hasattr(obj, "to_dict"):
        return obj.to_dict(orient="records")
    if hasattr(obj, "item"):
        return obj.item()
    if hasattr(obj, "tolist"):
        return obj.tolist()
    if isinstance(obj, dict):
        return {k: _make_serializable(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple, set)):
        return [_make_serializable(x) for x in obj]
    return obj

# ----------------- Evaluation Results & Reports -----------------
def save_evaluation_result(session_id: int, analysis_result: Dict[str, Any]) -> int:
    init_db()
    now = datetime.now().isoformat()
    scores = analysis_result.get("scores", {})
    overall_scores = [v.get("overall") for v in scores.values() if v.get("overall") is not None]
    group_score = round(sum(overall_scores) / len(overall_scores), 1) if overall_scores else 0.0

    serializable_result = _make_serializable(analysis_result)
    result_json_str = json.dumps(serializable_result)

    with get_db() as conn:
        # Check if result already exists for session
        existing = conn.execute("SELECT id FROM evaluation_results WHERE session_id = ?", (session_id,)).fetchone()
        if existing:
            eval_id = existing[0]
            conn.execute("""
                UPDATE evaluation_results
                SET overall_group_score = ?, results_json = ?, generated_at = ?
                WHERE id = ?
            """, (group_score, result_json_str, now, eval_id))
            conn.execute("DELETE FROM reports WHERE session_id = ?", (session_id,))
        else:
            cur = conn.execute("""
                INSERT INTO evaluation_results (session_id, overall_group_score, results_json, generated_at)
                VALUES (?, ?, ?, ?)
            """, (session_id, group_score, result_json_str, now))
            eval_id = cur.lastrowid

        # Update session status to completed
        conn.execute("UPDATE gd_sessions SET status = 'completed', updated_at = ? WHERE id = ?", (now, session_id))

        # Also populate reports table for participant-level query ease
        part_df = analysis_result.get("participation")
        feedbacks = analysis_result.get("feedback", {})
        indicators = analysis_result.get("indicators", {})

        # Also store to backward-compatible sessions table
        n_speakers = len(scores)
        conn.execute("""
            INSERT INTO sessions (created_at, topic, n_speakers, meta)
            VALUES (?, ?, ?, ?)
        """, (now, analysis_result.get("topic", "Group Discussion"), n_speakers, json.dumps(analysis_result.get("meta", {}))))
        compat_sid = conn.execute("SELECT last_insert_rowid()").fetchone()[0]

        for spk, sc in scores.items():
            if not sc:
                continue
            # Find participant_id if exists
            p = conn.execute("SELECT id FROM participants WHERE name = ?", (spk,)).fetchone()
            pid = p[0] if p else None

            spk_ind = indicators.get(spk, {})
            spk_fb = feedbacks.get(spk, [])

            conn.execute("""
                INSERT INTO reports (
                    session_id, participant_id, speaker_label, overall_score, relevance_score,
                    participation_score, structure_score, initiative_score, speech_quality_score,
                    contribution_novelty_score, feedback_json, metrics_json, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                session_id, pid, spk,
                sc.get("overall", 0.0) or 0.0,
                sc.get("relevance", 0.0),
                sc.get("participation", 0.0),
                sc.get("structure", 0.0),
                sc.get("initiative", 0.0),
                sc.get("speech_quality", 0.0),
                sc.get("novelty", 0.0),
                json.dumps(spk_fb),
                json.dumps(spk_ind),
                now
            ))

            # Backward-compatible row in participant_results
            conn.execute("""
                INSERT INTO participant_results (
                    session_id, speaker, turns, words, speaking_seconds, overall,
                    relevance, participation, structure, initiative, speech_quality
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                compat_sid, spk, 0, 0, 0.0,
                sc.get("overall"), sc.get("relevance"), sc.get("participation"),
                sc.get("structure"), sc.get("initiative"), sc.get("speech_quality")
            ))

            # Update participant historical stats
            if pid:
                conn.execute("""
                    UPDATE participants
                    SET total_sessions = total_sessions + 1,
                        avg_score = (SELECT ROUND(AVG(overall_score), 1) FROM reports WHERE participant_id = ?)
                    WHERE id = ?
                """, (pid, pid))

    return eval_id

def get_session_evaluation(session_id: int, user_id: Optional[int] = None) -> Optional[Dict[str, Any]]:
    init_db()
    if user_id is not None and get_session(session_id, user_id) is None:
        return None
    with get_db() as conn:
        row = conn.execute("SELECT * FROM evaluation_results WHERE session_id = ?", (session_id,)).fetchone()
        if not row:
            return None
        res = dict(row)
        res["results"] = json.loads(res["results_json"])
        return res

def list_all_reports(user_id: Optional[int] = None) -> List[Dict[str, Any]]:
    init_db()
    with get_db() as conn:
        sql = """
            SELECT r.*, s.title as session_title, s.topic as session_topic, p.avatar_url, p.department
            FROM reports r
            JOIN gd_sessions s ON s.id = r.session_id
            LEFT JOIN participants p ON p.id = r.participant_id"""
        params = []
        if user_id is not None:
            sql += " WHERE s.user_id = ?"; params.append(user_id)
        rows = conn.execute(sql + " ORDER BY r.id DESC", params).fetchall()
        reports = []
        for r in rows:
            item = dict(r)
            item["feedback"] = json.loads(item["feedback_json"]) if item["feedback_json"] else []
            item["metrics"] = json.loads(item["metrics_json"]) if item["metrics_json"] else {}
            reports.append(item)
        return reports

def get_report_by_id(report_id: int, user_id: Optional[int] = None) -> Optional[Dict[str, Any]]:
    init_db()
    with get_db() as conn:
        row = conn.execute("""
            SELECT r.*, s.title as session_title, s.topic as session_topic, s.duration_seconds, s.slot_seconds,
                   p.name as participant_name, p.email as participant_email, p.avatar_url, p.department
            FROM reports r
            JOIN gd_sessions s ON s.id = r.session_id
            LEFT JOIN participants p ON p.id = r.participant_id
            WHERE r.id = ? AND (? IS NULL OR s.user_id = ?)
        """, (report_id, user_id, user_id)).fetchone()
        if not row:
            return None
        rep = dict(row)
        rep["feedback"] = json.loads(rep["feedback_json"]) if rep["feedback_json"] else []
        rep["metrics"] = json.loads(rep["metrics_json"]) if rep["metrics_json"] else {}
        return rep

# ----------------- Settings Repository -----------------
def get_user_settings(user_id: Optional[int] = None) -> Dict[str, Any]:
    init_db()
    default_settings = {
        "default_slot_seconds": 120,
        "default_expected_participants": 5,
        "relevance_threshold": 0.45,
        "borderline_threshold": 0.30,
        "score_weights": {
            "relevance": 0.40,
            "participation": 0.30,
            "structure": 0.20,
            "initiative": 0.10,
            "speech_quality": 0.00,
            "novelty": 0.00
        },
        "filler_context_mode": "set_off",
        "privacy_consent_required": True,
        "whisper_model_size": "base",
        "dark_mode": False
    }
    with get_db() as conn:
        row = conn.execute("SELECT * FROM app_settings WHERE user_id = ? ORDER BY id DESC LIMIT 1", (user_id,)).fetchone()
        if not row:
            return default_settings
        res = dict(row)
        if res.get("score_weights_json"):
            res["score_weights"] = json.loads(res["score_weights_json"])
        else:
            res["score_weights"] = default_settings["score_weights"]
        res["privacy_consent_required"] = bool(res.get("privacy_consent_required", 1))
        res["dark_mode"] = bool(res.get("dark_mode", 0))
        return res

def save_user_settings(user_id: Optional[int], settings: Dict[str, Any]) -> Dict[str, Any]:
    init_db()
    now = datetime.now().isoformat()
    weights_json = json.dumps(settings.get("score_weights", {})) if settings.get("score_weights") else None
    with get_db() as conn:
        conn.execute("""
            INSERT INTO app_settings (
                user_id, default_slot_seconds, default_expected_participants, relevance_threshold,
                borderline_threshold, score_weights_json, filler_context_mode, privacy_consent_required,
                whisper_model_size, dark_mode, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(user_id) DO UPDATE SET
                default_slot_seconds = COALESCE(excluded.default_slot_seconds, app_settings.default_slot_seconds),
                default_expected_participants = COALESCE(excluded.default_expected_participants, app_settings.default_expected_participants),
                relevance_threshold = COALESCE(excluded.relevance_threshold, app_settings.relevance_threshold),
                borderline_threshold = COALESCE(excluded.borderline_threshold, app_settings.borderline_threshold),
                score_weights_json = COALESCE(excluded.score_weights_json, app_settings.score_weights_json),
                filler_context_mode = COALESCE(excluded.filler_context_mode, app_settings.filler_context_mode),
                privacy_consent_required = COALESCE(excluded.privacy_consent_required, app_settings.privacy_consent_required),
                whisper_model_size = COALESCE(excluded.whisper_model_size, app_settings.whisper_model_size),
                dark_mode = COALESCE(excluded.dark_mode, app_settings.dark_mode),
                updated_at = excluded.updated_at
        """, (
            user_id,
            settings.get("default_slot_seconds", 120),
            settings.get("default_expected_participants", 5),
            settings.get("relevance_threshold", 0.45),
            settings.get("borderline_threshold", 0.30),
            weights_json,
            settings.get("filler_context_mode", "set_off"),
            1 if settings.get("privacy_consent_required", True) else 0,
            settings.get("whisper_model_size", "base"),
            1 if settings.get("dark_mode", False) else 0,
            now
        ))
    return get_user_settings(user_id)

# ----------------- Seeder Helper for Realistic Demo / Initial State -----------------
def seed_initial_data_if_empty(force: bool = False):
    """Insert demo data into an EMPTY database. Opt-in: set GDA_SEED_DEMO_DATA=true (or force=True)."""
    if not force and os.getenv("GDA_SEED_DEMO_DATA", "false").lower() not in ("1", "true", "yes"):
        init_db()
        return
    init_db()
    with get_db() as conn:
        count = conn.execute("SELECT COUNT(*) FROM users").fetchone()[0]
        if count > 0:
            return

        now = datetime.now().isoformat()
        # Create default evaluator user
        admin_pass = hash_password(os.getenv("GDA_DEMO_PASSWORD", "admin123"))
        conn.execute("""
            INSERT INTO users (id, email, name, password_hash, role, organization, created_at, updated_at)
            VALUES (1, 'evaluator@gdanalyzer.ai', 'Dr. Sarah Mitchell', ?, 'lead_evaluator', 'Oxford Behavioral & NLP Institute', ?, ?)
        """, (admin_pass, now, now))

        # Create demo participants
        participants = [
            ("Asha Sharma", "asha.s@university.edu", "CS-2024-041", "Computer Science", 4, 78.5),
            ("Ben Gallagher", "ben.g@university.edu", "ME-2024-112", "Mechanical Eng", 3, 62.0),
            ("Chen Wei", "chen.w@university.edu", "EE-2024-089", "Electrical Eng", 4, 84.2),
            ("Divya Nair", "divya.n@university.edu", "DS-2024-015", "Data Science", 3, 71.8),
            ("Ethan Ross", "ethan.r@university.edu", "CS-2024-067", "Computer Science", 2, 69.4),
        ]
        for name, email, sid, dept, sessions, score in participants:
            conn.execute("""
                INSERT INTO participants (user_id, name, email, student_id, department, total_sessions, avg_score, created_at)
                VALUES (1, ?, ?, ?, ?, ?, ?, ?)
            """, (name, email, sid, dept, sessions, score, now))

        # Create initial demo sessions
        s1_cur = conn.execute("""
            INSERT INTO gd_sessions (
                id, user_id, title, topic, description, status, scheduled_time, duration_seconds,
                slot_seconds, expected_participants, created_at, updated_at
            ) VALUES (
                1, 1, 'AI Workforce Disruption & Emerging Careers', 'Will AI replace human jobs?',
                'Final campus placement round evaluating strategic reasoning, initiative, and communication tone.',
                'completed', ?, 600, 120, 3, ?, ?
            )
        """, (now, now, now))

        conn.execute("""
            INSERT INTO gd_sessions (
                id, user_id, title, topic, description, status, scheduled_time, duration_seconds,
                slot_seconds, expected_participants, created_at, updated_at
            ) VALUES (
                2, 1, 'Sustainable Energy Policy & Industrial Transition', 'Renewable Energy vs Nuclear Power for Zero-Carbon Goals',
                'Corporate leadership assessment on policy structuring, stakeholder balance, and evidence citation.',
                'scheduled', ?, 900, 150, 4, ?, ?
            )
        """, (now, now, now))

        conn.execute("""
            INSERT INTO gd_sessions (
                id, user_id, title, topic, description, status, scheduled_time, duration_seconds,
                slot_seconds, expected_participants, created_at, updated_at
            ) VALUES (
                3, 1, 'Remote Work Productivity vs Collaborative Innovation', 'Should Hybrid Work Models be Standardized?',
                'HR Assessment round analyzing peer empathy, tone regulation, and speaking-time discipline.',
                'active', ?, 600, 120, 5, ?, ?
            )
        """, (now, now, now))


def claim_orphaned_rows() -> int:
    """One-time legacy migration: rows created before ownership existed (user_id NULL) are assigned
    to the earliest account, so existing single-owner databases keep their data. Returns rows claimed."""
    init_db()
    with get_db() as conn:
        first = conn.execute("SELECT MIN(id) FROM users").fetchone()[0]
        if first is None:
            return 0
        n = 0
        for table in ("gd_sessions", "participants"):
            n += conn.execute(f"UPDATE {table} SET user_id = ? WHERE user_id IS NULL", (first,)).rowcount
        return n


def change_password(user_id: int, current_password: str, new_password: str) -> None:
    """Change a password after verifying the current one. Raises ValueError with a user-safe message."""
    init_db()
    if len(new_password) < 8:
        raise ValueError("New password must be at least 8 characters long.")
    with get_db() as conn:
        row = conn.execute("SELECT password_hash FROM users WHERE id = ?", (user_id,)).fetchone()
        if not row or not verify_password(row["password_hash"], current_password):
            raise ValueError("Current password is incorrect.")
        conn.execute("UPDATE users SET password_hash = ?, updated_at = ? WHERE id = ?",
                     (hash_password(new_password), datetime.now().isoformat(), user_id))
