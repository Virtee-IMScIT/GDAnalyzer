"""Database connection layer supporting SQLite with forward-compatibility for PostgreSQL."""
import os
import sqlite3
from pathlib import Path
from contextlib import contextmanager

BASE_DIR = Path(__file__).resolve().parents[1]
DB_PATH = os.environ.get("GD_DB_PATH", str(BASE_DIR / "data" / "history.db"))

def get_db_path():
    return Path(DB_PATH)

def init_db(db_path=None):
    """Initializes tables for Users, Participants, Sessions, Session Participants,
    Evaluation Results, Reports, Application Settings, and preserves the original
    sessions & participant_results tables for backward compatibility."""
    path = Path(db_path or os.environ.get("GD_DB_PATH", DB_PATH))
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(path))
    conn.row_factory = sqlite3.Row
    with conn:
        # Original backward-compatible tables
        conn.execute("""
            CREATE TABLE IF NOT EXISTS sessions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                created_at TEXT,
                topic TEXT,
                n_speakers INTEGER,
                meta TEXT
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS participant_results (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                session_id INTEGER REFERENCES sessions(id),
                speaker TEXT,
                turns INTEGER,
                words INTEGER,
                speaking_seconds REAL,
                overall REAL,
                relevance REAL,
                participation REAL,
                structure REAL,
                initiative REAL,
                speech_quality REAL
            )
        """)
        # Ensure speech_quality column exists in participant_results
        existing = {r[1] for r in conn.execute("PRAGMA table_info(participant_results)")}
        if "speech_quality" not in existing:
            conn.execute("ALTER TABLE participant_results ADD COLUMN speech_quality REAL")

        # Enterprise GDAnalyzer Extended Schema
        conn.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                email TEXT UNIQUE NOT NULL,
                name TEXT NOT NULL,
                password_hash TEXT NOT NULL,
                role TEXT DEFAULT 'evaluator',
                avatar_url TEXT,
                organization TEXT,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            )
        """)

        conn.execute("""
            CREATE TABLE IF NOT EXISTS participants (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER REFERENCES users(id),
                name TEXT NOT NULL,
                email TEXT,
                avatar_url TEXT,
                student_id TEXT,
                department TEXT,
                total_sessions INTEGER DEFAULT 0,
                avg_score REAL DEFAULT 0.0,
                notes TEXT,
                created_at TEXT NOT NULL
            )
        """)

        conn.execute("""
            CREATE TABLE IF NOT EXISTS gd_sessions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER REFERENCES users(id),
                title TEXT NOT NULL,
                topic TEXT NOT NULL,
                description TEXT,
                status TEXT DEFAULT 'scheduled', -- 'draft', 'scheduled', 'active', 'completed', 'cancelled'
                scheduled_time TEXT,
                duration_seconds INTEGER DEFAULT 600,
                slot_seconds INTEGER DEFAULT 120, -- Standard 2-minute slot
                expected_participants INTEGER DEFAULT 5,
                relevance_threshold REAL DEFAULT 0.45,
                borderline_threshold REAL DEFAULT 0.30,
                score_weights TEXT,
                raw_transcript TEXT,
                clean_transcript TEXT,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            )
        """)

        conn.execute("""
            CREATE TABLE IF NOT EXISTS session_participants (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                session_id INTEGER NOT NULL REFERENCES gd_sessions(id) ON DELETE CASCADE,
                participant_id INTEGER REFERENCES participants(id),
                speaker_label TEXT NOT NULL,
                allotted_slot_seconds INTEGER DEFAULT 120,
                used_speaking_seconds REAL DEFAULT 0.0,
                attendance_status TEXT DEFAULT 'present',
                notes TEXT
            )
        """)

        conn.execute("""
            CREATE TABLE IF NOT EXISTS evaluation_results (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                session_id INTEGER NOT NULL REFERENCES gd_sessions(id) ON DELETE CASCADE,
                overall_group_score REAL,
                results_json TEXT NOT NULL,
                audio_file_path TEXT,
                video_file_path TEXT,
                generated_at TEXT NOT NULL
            )
        """)

        conn.execute("""
            CREATE TABLE IF NOT EXISTS reports (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                session_id INTEGER NOT NULL REFERENCES gd_sessions(id) ON DELETE CASCADE,
                participant_id INTEGER REFERENCES participants(id),
                speaker_label TEXT NOT NULL,
                overall_score REAL NOT NULL,
                relevance_score REAL,
                participation_score REAL,
                structure_score REAL,
                initiative_score REAL,
                speech_quality_score REAL,
                contribution_novelty_score REAL,
                feedback_json TEXT,
                metrics_json TEXT,
                created_at TEXT NOT NULL
            )
        """)

        conn.execute("""
            CREATE TABLE IF NOT EXISTS app_settings (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER UNIQUE REFERENCES users(id),
                default_slot_seconds INTEGER DEFAULT 120,
                default_expected_participants INTEGER DEFAULT 5,
                relevance_threshold REAL DEFAULT 0.45,
                borderline_threshold REAL DEFAULT 0.30,
                score_weights_json TEXT,
                filler_context_mode TEXT DEFAULT 'set_off',
                privacy_consent_required INTEGER DEFAULT 1,
                whisper_model_size TEXT DEFAULT 'base',
                dark_mode INTEGER DEFAULT 0,
                updated_at TEXT NOT NULL
            )
        """)

    conn.close()

@contextmanager
def get_db(db_path=None):
    """Context manager for SQLite connections that auto-commits and converts rows to dicts."""
    current_path = db_path or os.environ.get("GD_DB_PATH", DB_PATH)
    path = Path(current_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(path), timeout=20.0)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()

