"""SQLite persistence and zero-config personalization helpers for Steady."""

from __future__ import annotations

import os
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

BASE_DIR = Path(__file__).resolve().parent


def utc_now() -> str:
    """Return an ISO-8601 UTC timestamp string."""
    return datetime.now(timezone.utc).isoformat()


def resolve_db_path(db_path: str | Path | None = None) -> str:
    """Resolve the SQLite database path from argument or STEADY_DB_PATH env."""
    if db_path is not None:
        return str(db_path)
    env_path = os.getenv("STEADY_DB_PATH", "").strip()
    if env_path:
        if env_path == ":memory:":
            return env_path
        p = Path(env_path)
        return str(p if p.is_absolute() else BASE_DIR / p)
    return str(BASE_DIR / "steady.db")


def get_connection(db_path: str | Path | None = None) -> sqlite3.Connection:
    """Open a SQLite connection with row factory and foreign keys enabled."""
    resolved = resolve_db_path(db_path)
    conn = sqlite3.connect(resolved, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


SCHEMA_SQL = """
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS sessions (
    id TEXT PRIMARY KEY,
    created_at TEXT NOT NULL,
    ended_at TEXT,
    entry_mode TEXT NOT NULL DEFAULT 'standard'
        CHECK (entry_mode IN ('standard', 'simpler')),
    entry_duration_ms INTEGER NOT NULL DEFAULT 0,
    crisis_opened INTEGER NOT NULL DEFAULT 0
        CHECK (crisis_opened IN (0, 1))
);

CREATE TABLE IF NOT EXISTS skill_runs (
    id TEXT PRIMARY KEY,
    session_id TEXT NOT NULL,
    skill_type TEXT NOT NULL DEFAULT 'paced_breathing_4_6',
    planned_cycles INTEGER NOT NULL DEFAULT 7
        CHECK (planned_cycles BETWEEN 6 AND 8),
    completed_cycles INTEGER NOT NULL DEFAULT 0,
    status TEXT NOT NULL DEFAULT 'in_progress'
        CHECK (status IN ('in_progress', 'completed', 'stopped_early')),
    started_at TEXT NOT NULL,
    ended_at TEXT,
    guided_duration_ms INTEGER NOT NULL DEFAULT 0,
    paused_duration_ms INTEGER NOT NULL DEFAULT 0,
    cue_mode TEXT NOT NULL DEFAULT 'visual_and_text'
        CHECK (cue_mode IN ('visual_and_text', 'text_only')),
    FOREIGN KEY (session_id) REFERENCES sessions(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS messages (
    id TEXT PRIMARY KEY,
    session_id TEXT NOT NULL,
    role TEXT NOT NULL CHECK (role IN ('user', 'assistant', 'system_notice')),
    phase TEXT NOT NULL CHECK (phase IN ('pre_exercise_ack', 'post_exercise_reflect', 'crisis_screen')),
    content TEXT NOT NULL,
    model_mode TEXT NOT NULL CHECK (model_mode IN ('none', 'mock', 'live', 'fallback', 'mock_cap_fallback')),
    crisis_flagged INTEGER NOT NULL DEFAULT 0 CHECK (crisis_flagged IN (0, 1)),
    latency_ms INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL,
    FOREIGN KEY (session_id) REFERENCES sessions(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS feedback (
    id TEXT PRIMARY KEY,
    skill_run_id TEXT NOT NULL UNIQUE,
    helpfulness TEXT CHECK (helpfulness IN ('helpful', 'neutral', 'not_right_now')),
    pace_feel TEXT CHECK (pace_feel IN ('comfortable', 'too_fast', 'too_slow')),
    created_at TEXT NOT NULL,
    FOREIGN KEY (skill_run_id) REFERENCES skill_runs(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS derived_defaults (
    id INTEGER PRIMARY KEY CHECK (id = 1),
    usual_cycles INTEGER NOT NULL DEFAULT 7 CHECK (usual_cycles BETWEEN 6 AND 8),
    usual_cue_mode TEXT NOT NULL DEFAULT 'visual_and_text'
        CHECK (usual_cue_mode IN ('visual_and_text', 'text_only')),
    prefer_contracted_entry INTEGER NOT NULL DEFAULT 0 CHECK (prefer_contracted_entry IN (0, 1)),
    updated_at TEXT NOT NULL
);
"""


def init_db(db_path: str | Path | None = None) -> None:
    """Create tables if missing and seed the singleton derived_defaults row."""
    resolved = resolve_db_path(db_path)
    if resolved == ":memory:":
        # For in-memory smoke checks, verify DDL + seed on a single connection.
        conn = sqlite3.connect(":memory:")
        conn.row_factory = sqlite3.Row
        conn.executescript(SCHEMA_SQL)
        conn.execute(
            """
            INSERT OR IGNORE INTO derived_defaults (id, usual_cycles, usual_cue_mode, prefer_contracted_entry, updated_at)
            VALUES (1, 7, 'visual_and_text', 0, ?)
            """,
            (utc_now(),),
        )
        conn.commit()
        conn.close()
        return

    with get_connection(resolved) as conn:
        conn.executescript(SCHEMA_SQL)
        conn.execute(
            """
            INSERT OR IGNORE INTO derived_defaults (id, usual_cycles, usual_cue_mode, prefer_contracted_entry, updated_at)
            VALUES (1, 7, 'visual_and_text', 0, ?)
            """,
            (utc_now(),),
        )
        conn.commit()


def clamp_cycles(cycles: int) -> int:
    """Clamp cycle count to 6..8 so guided exercise stays <= 90 seconds (R1)."""
    return max(6, min(8, int(cycles)))


def get_derived_defaults(conn: sqlite3.Connection) -> dict[str, Any]:
    """Return the singleton derived_defaults row as a dictionary."""
    row = conn.execute(
        "SELECT usual_cycles, usual_cue_mode, prefer_contracted_entry, updated_at FROM derived_defaults WHERE id = 1"
    ).fetchone()
    if row is None:
        now = utc_now()
        conn.execute(
            """
            INSERT OR IGNORE INTO derived_defaults (id, usual_cycles, usual_cue_mode, prefer_contracted_entry, updated_at)
            VALUES (1, 7, 'visual_and_text', 0, ?)
            """,
            (now,),
        )
        conn.commit()
        return {
            "usual_cycles": 7,
            "usual_cue_mode": "visual_and_text",
            "prefer_contracted_entry": False,
            "updated_at": now,
        }
    return {
        "usual_cycles": row["usual_cycles"],
        "usual_cue_mode": row["usual_cue_mode"],
        "prefer_contracted_entry": bool(row["prefer_contracted_entry"]),
        "updated_at": row["updated_at"],
    }


def update_derived_defaults(
    conn: sqlite3.Connection,
    *,
    usual_cycles: int | None = None,
    usual_cue_mode: str | None = None,
    prefer_contracted_entry: bool | None = None,
) -> dict[str, Any]:
    """Update one or more fields on the singleton derived_defaults row."""
    current = get_derived_defaults(conn)
    next_cycles = clamp_cycles(usual_cycles) if usual_cycles is not None else current["usual_cycles"]
    next_cue = usual_cue_mode if usual_cue_mode in ("visual_and_text", "text_only") else current["usual_cue_mode"]
    next_contracted = (
        int(prefer_contracted_entry)
        if prefer_contracted_entry is not None
        else int(current["prefer_contracted_entry"])
    )
    now = utc_now()
    conn.execute(
        """
        UPDATE derived_defaults
        SET usual_cycles = ?, usual_cue_mode = ?, prefer_contracted_entry = ?, updated_at = ?
        WHERE id = 1
        """,
        (next_cycles, next_cue, next_contracted, now),
    )
    conn.commit()
    return get_derived_defaults(conn)


def reset_derived_defaults(conn: sqlite3.Connection) -> dict[str, Any]:
    """Reset derived_defaults back to initial values while preserving history."""
    return update_derived_defaults(
        conn,
        usual_cycles=7,
        usual_cue_mode="visual_and_text",
        prefer_contracted_entry=False,
    )


def clear_all_history(conn: sqlite3.Connection) -> dict[str, Any]:
    """Delete all sessions, skill runs, messages, feedback, and reset defaults."""
    conn.execute("DELETE FROM feedback")
    conn.execute("DELETE FROM messages")
    conn.execute("DELETE FROM skill_runs")
    conn.execute("DELETE FROM sessions")
    conn.commit()
    return reset_derived_defaults(conn)
