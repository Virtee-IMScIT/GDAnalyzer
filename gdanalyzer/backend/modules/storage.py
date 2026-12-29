"""Module 9 - Optional SQLite history. Stores RESULTS only; no audio or video is written to the database."""
import json
import logging
import sqlite3
from pathlib import Path

import config

logger = logging.getLogger(__name__)


class StorageError(RuntimeError):
    """The history database could not be read or written."""


def _connect(db_path=None):
    path = Path(db_path or config.DB_PATH)
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(path))
    conn.row_factory = sqlite3.Row
    conn.execute("""CREATE TABLE IF NOT EXISTS sessions (
        id INTEGER PRIMARY KEY AUTOINCREMENT, created_at TEXT, topic TEXT, n_speakers INTEGER, meta TEXT)""")
    conn.execute("""CREATE TABLE IF NOT EXISTS participant_results (
        id INTEGER PRIMARY KEY AUTOINCREMENT, session_id INTEGER REFERENCES sessions(id),
        speaker TEXT, turns INTEGER, words INTEGER, speaking_seconds REAL,
        overall REAL, relevance REAL, participation REAL, structure REAL, initiative REAL)""")
    existing = {r[1] for r in conn.execute("PRAGMA table_info(participant_results)")}
    if "speech_quality" not in existing:            # history created by an older version: add the new column
        conn.execute("ALTER TABLE participant_results ADD COLUMN speech_quality REAL")
    return conn


def _num(v):
    try:
        return None if v is None or v != v else float(v)
    except (TypeError, ValueError):
        return None


def _save_session(result, db_path=None):
    """Save one analysis result; returns the new session id."""
    from modules.report import participants_frame
    conn = _connect(db_path)
    with conn:
        cur = conn.execute("INSERT INTO sessions (created_at, topic, n_speakers, meta) VALUES (?,?,?,?)",
                           (result["meta"]["generated_at"], result["topic"], len(result["participation"]),
                            json.dumps(result["meta"])))
        sid = cur.lastrowid
        for _, r in participants_frame(result).iterrows():
            conn.execute(
                "INSERT INTO participant_results (session_id, speaker, turns, words, speaking_seconds, overall,"
                " relevance, participation, structure, initiative, speech_quality) VALUES (?,?,?,?,?,?,?,?,?,?,?)",
                (sid, r["speaker"], int(r["turns"]), int(r["words"]), _num(r["speaking_seconds"]),
                 _num(r["overall_score"]), _num(r["relevance_score"]), _num(r["participation_score"]),
                 _num(r["structure_score"]), _num(r["initiative_score"]), _num(r["speech_quality_score"])))
    conn.close()
    return sid


def _list_sessions(db_path=None):
    """All sessions, newest first: id, created_at, topic, n_speakers, avg_score (mean overall of participants)."""
    conn = _connect(db_path)
    rows = [dict(r) for r in conn.execute(
        "SELECT s.id, s.created_at, s.topic, s.n_speakers, ROUND(AVG(p.overall), 1) AS avg_score "
        "FROM sessions s LEFT JOIN participant_results p ON p.session_id = s.id "
        "GROUP BY s.id ORDER BY s.id DESC")]
    conn.close()
    return rows


def _participant_names(db_path=None):
    """Distinct participant labels in history (the unlabelled bucket is not a participant)."""
    conn = _connect(db_path)
    rows = [r[0] for r in conn.execute(
        "SELECT DISTINCT speaker FROM participant_results WHERE speaker != ? ORDER BY speaker",
        (config.UNKNOWN_SPEAKER,))]
    conn.close()
    return rows


def _participant_history(speaker, db_path=None):
    """One participant's results across sessions, oldest first (names are matched exactly as typed)."""
    conn = _connect(db_path)
    rows = [dict(r) for r in conn.execute(
        "SELECT s.id AS session_id, s.created_at, s.topic, p.turns, p.words, p.speaking_seconds, p.overall, "
        "p.relevance, p.participation, p.structure, p.initiative, p.speech_quality FROM participant_results p "
        "JOIN sessions s ON s.id = p.session_id WHERE p.speaker = ? ORDER BY s.id", (speaker,))]
    conn.close()
    return rows


def _session_results(session_id, db_path=None):
    """Participant rows for one session."""
    conn = _connect(db_path)
    rows = [dict(r) for r in conn.execute("SELECT * FROM participant_results WHERE session_id=?", (session_id,))]
    conn.close()
    return rows


def _delete_all(db_path=None):
    """Erase the whole history."""
    conn = _connect(db_path)
    with conn:
        conn.execute("DELETE FROM participant_results")
        conn.execute("DELETE FROM sessions")
    conn.close()


def _guarded(func):
    def wrapper(*args, **kwargs):
        try:
            return func(*args, **kwargs)
        except (sqlite3.Error, OSError) as exc:
            logger.exception("History database error")
            raise StorageError(f"The session history could not be accessed ({type(exc).__name__}).") from exc
    wrapper.__name__ = func.__name__.lstrip("_")
    wrapper.__doc__ = func.__doc__
    return wrapper


save_session = _guarded(_save_session)
list_sessions = _guarded(_list_sessions)
participant_names = _guarded(_participant_names)
participant_history = _guarded(_participant_history)
session_results = _guarded(_session_results)
delete_all = _guarded(_delete_all)
