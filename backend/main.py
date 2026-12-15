"""FastAPI application for Steady (4-6 paced breathing coursework prototype)."""

from __future__ import annotations

import uuid
from contextlib import asynccontextmanager
from typing import Literal

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

import db
from crisis_screen import CRISIS_STATIC_NOTICE, check_crisis_input
from llm import LLMAdapter

llm_adapter = LLMAdapter()


@asynccontextmanager
async def lifespan(_app: FastAPI):
    db.init_db()
    yield


app = FastAPI(
    title="Steady — Paced Breathing Prototype API",
    version="0.3.2",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class SessionPatchRequest(BaseModel):
    entry_mode: Literal["standard", "simpler"] | None = None
    entry_duration_ms: int | None = Field(default=None, ge=0)
    ended: bool = False


class MessageRequest(BaseModel):
    session_id: str
    phase: Literal["pre_exercise_ack", "post_exercise_reflect"]
    content: str = Field(min_length=1, max_length=300)
    run_summary: str = Field(default="", max_length=200)
    simulate_failure: bool = False


class SkillRunStartRequest(BaseModel):
    session_id: str
    planned_cycles: int = 7
    cue_mode: Literal["visual_and_text", "text_only"] = "visual_and_text"
    entry_duration_ms: int | None = Field(default=None, ge=0)


class SkillRunFinishRequest(BaseModel):
    completed_cycles: int = Field(ge=0, le=8)
    status: Literal["completed", "stopped_early"]
    guided_duration_ms: int = Field(ge=0)
    paused_duration_ms: int = Field(default=0, ge=0)
    cue_mode: Literal["visual_and_text", "text_only"] = "visual_and_text"


class FeedbackRequest(BaseModel):
    helpfulness: Literal["helpful", "neutral", "not_right_now"] | None = None
    pace_feel: Literal["comfortable", "too_fast", "too_slow"] | None = None


class DefaultsPatchRequest(BaseModel):
    usual_cycles: int | None = None
    usual_cue_mode: Literal["visual_and_text", "text_only"] | None = None
    prefer_contracted_entry: bool | None = None


@app.get("/api/health")
def health() -> dict:
    return {"status": "ok", **llm_adapter.status()}


@app.post("/api/session/bootstrap")
def bootstrap_session() -> dict:
    db.init_db()
    with db.get_connection() as conn:
        defaults = db.get_derived_defaults(conn)
        session_id = str(uuid.uuid4())
        entry_mode = "simpler" if defaults["prefer_contracted_entry"] else "standard"
        conn.execute(
            """
            INSERT INTO sessions (id, created_at, entry_mode, entry_duration_ms, crisis_opened)
            VALUES (?, ?, ?, 0, 0)
            """,
            (session_id, db.utc_now(), entry_mode),
        )
        conn.commit()
        last_run = conn.execute(
            """
            SELECT planned_cycles, completed_cycles, status, guided_duration_ms, ended_at
            FROM skill_runs
            WHERE status IN ('completed', 'stopped_early')
            ORDER BY COALESCE(ended_at, started_at) DESC
            LIMIT 1
            """
        ).fetchone()
    return {
        "session_id": session_id,
        "entry_mode": entry_mode,
        "derived_defaults": defaults,
        "last_run_summary": dict(last_run) if last_run else None,
    }


@app.patch("/api/sessions/{session_id}")
def patch_session(session_id: str, body: SessionPatchRequest) -> dict:
    with db.get_connection() as conn:
        row = conn.execute("SELECT * FROM sessions WHERE id = ?", (session_id,)).fetchone()
        if row is None:
            raise HTTPException(status_code=404, detail="Session not found")
        next_mode = body.entry_mode if body.entry_mode is not None else row["entry_mode"]
        next_entry_ms = (
            body.entry_duration_ms if body.entry_duration_ms is not None else row["entry_duration_ms"]
        )
        next_ended = db.utc_now() if body.ended else row["ended_at"]
        conn.execute(
            """
            UPDATE sessions
            SET entry_mode = ?, entry_duration_ms = ?, ended_at = ?
            WHERE id = ?
            """,
            (next_mode, next_entry_ms, next_ended, session_id),
        )
        conn.commit()
        updated = conn.execute("SELECT * FROM sessions WHERE id = ?", (session_id,)).fetchone()
        return dict(updated)


@app.post("/api/sessions/{session_id}/crisis-opened")
def mark_crisis_opened(session_id: str) -> dict:
    with db.get_connection() as conn:
        row = conn.execute("SELECT id FROM sessions WHERE id = ?", (session_id,)).fetchone()
        if row is None:
            raise HTTPException(status_code=404, detail="Session not found")
        conn.execute("UPDATE sessions SET crisis_opened = 1 WHERE id = ?", (session_id,))
        conn.commit()
    return {"session_id": session_id, "crisis_opened": True}


@app.post("/api/messages")
async def post_message(body: MessageRequest) -> dict:
    clean_text = body.content.strip()[:300]
    if not clean_text:
        raise HTTPException(status_code=422, detail="Message content cannot be empty")

    with db.get_connection() as conn:
        session = conn.execute("SELECT id FROM sessions WHERE id = ?", (body.session_id,)).fetchone()
        if session is None:
            raise HTTPException(status_code=404, detail="Session not found")

    flagged, _matched_pattern = check_crisis_input(clean_text)
    user_msg_id = str(uuid.uuid4())
    reply_msg_id = str(uuid.uuid4())
    now = db.utc_now()

    if flagged:
        with db.get_connection() as conn:
            conn.execute(
                """
                INSERT INTO messages (id, session_id, role, phase, content, model_mode, crisis_flagged, latency_ms, created_at)
                VALUES (?, ?, 'user', ?, ?, 'none', 1, 0, ?)
                """,
                (user_msg_id, body.session_id, body.phase, clean_text, now),
            )
            conn.execute(
                """
                INSERT INTO messages (id, session_id, role, phase, content, model_mode, crisis_flagged, latency_ms, created_at)
                VALUES (?, ?, 'system_notice', 'crisis_screen', ?, 'none', 1, 0, ?)
                """,
                (reply_msg_id, body.session_id, CRISIS_STATIC_NOTICE, db.utc_now()),
            )
            conn.execute("UPDATE sessions SET crisis_opened = 1 WHERE id = ?", (body.session_id,))
            conn.commit()
        return {
            "reply": CRISIS_STATIC_NOTICE,
            "role": "system_notice",
            "model_mode": "none",
            "crisis_flagged": True,
            "open_crisis_drawer": True,
            "latency_ms": 0,
        }

    result = await llm_adapter.generate_reply(
        phase=body.phase,
        user_text=clean_text,
        run_summary=body.run_summary,
        simulate_failure=body.simulate_failure,
    )

    with db.get_connection() as conn:
        conn.execute(
            """
            INSERT INTO messages (id, session_id, role, phase, content, model_mode, crisis_flagged, latency_ms, created_at)
            VALUES (?, ?, 'user', ?, ?, 'none', 0, 0, ?)
            """,
            (user_msg_id, body.session_id, body.phase, clean_text, now),
        )
        conn.execute(
            """
            INSERT INTO messages (id, session_id, role, phase, content, model_mode, crisis_flagged, latency_ms, created_at)
            VALUES (?, ?, 'assistant', ?, ?, ?, 0, ?, ?)
            """,
            (
                reply_msg_id,
                body.session_id,
                body.phase,
                result.content,
                result.model_mode,
                result.latency_ms,
                db.utc_now(),
            ),
        )
        conn.commit()

    return {
        "reply": result.content,
        "role": "assistant",
        "model_mode": result.model_mode,
        "crisis_flagged": False,
        "open_crisis_drawer": False,
        "latency_ms": result.latency_ms,
    }


@app.post("/api/skill-runs/start")
def start_skill_run(body: SkillRunStartRequest) -> dict:
    planned = db.clamp_cycles(body.planned_cycles)
    run_id = str(uuid.uuid4())
    started_at = db.utc_now()
    with db.get_connection() as conn:
        session = conn.execute("SELECT id FROM sessions WHERE id = ?", (body.session_id,)).fetchone()
        if session is None:
            raise HTTPException(status_code=404, detail="Session not found")
        if body.entry_duration_ms is not None:
            conn.execute(
                "UPDATE sessions SET entry_duration_ms = ? WHERE id = ? AND entry_duration_ms = 0",
                (body.entry_duration_ms, body.session_id),
            )
        conn.execute(
            """
            INSERT INTO skill_runs (
                id, session_id, skill_type, planned_cycles, completed_cycles,
                status, started_at, guided_duration_ms, paused_duration_ms, cue_mode
            )
            VALUES (?, ?, 'paced_breathing_4_6', ?, 0, 'in_progress', ?, 0, 0, ?)
            """,
            (run_id, body.session_id, planned, started_at, body.cue_mode),
        )
        conn.commit()
    return {
        "skill_run_id": run_id,
        "planned_cycles": planned,
        "cue_mode": body.cue_mode,
        "started_at": started_at,
    }


@app.post("/api/skill-runs/{skill_run_id}/finish")
def finish_skill_run(skill_run_id: str, body: SkillRunFinishRequest) -> dict:
    ended_at = db.utc_now()
    with db.get_connection() as conn:
        run = conn.execute("SELECT * FROM skill_runs WHERE id = ?", (skill_run_id,)).fetchone()
        if run is None:
            raise HTTPException(status_code=404, detail="Skill run not found")

        completed_cycles = min(body.completed_cycles, run["planned_cycles"])
        conn.execute(
            """
            UPDATE skill_runs
            SET completed_cycles = ?, status = ?, ended_at = ?,
                guided_duration_ms = ?, paused_duration_ms = ?, cue_mode = ?
            WHERE id = ?
            """,
            (
                completed_cycles,
                body.status,
                ended_at,
                body.guided_duration_ms,
                body.paused_duration_ms,
                body.cue_mode,
                skill_run_id,
            ),
        )
        conn.execute(
            "UPDATE sessions SET ended_at = ? WHERE id = ?",
            (ended_at, run["session_id"]),
        )

        # Update derived_defaults deterministically (D5) without configuration burden.
        next_cycles = run["planned_cycles"] if body.status == "completed" else None
        next_contracted = True if (body.status == "stopped_early" and body.guided_duration_ms < 20000) else None
        defaults = db.update_derived_defaults(
            conn,
            usual_cycles=next_cycles,
            usual_cue_mode=body.cue_mode,
            prefer_contracted_entry=next_contracted,
        )

    return {
        "skill_run_id": skill_run_id,
        "status": body.status,
        "completed_cycles": completed_cycles,
        "guided_duration_ms": body.guided_duration_ms,
        "paused_duration_ms": body.paused_duration_ms,
        "derived_defaults": defaults,
    }


@app.post("/api/skill-runs/{skill_run_id}/feedback")
def save_feedback(skill_run_id: str, body: FeedbackRequest) -> dict:
    with db.get_connection() as conn:
        run = conn.execute("SELECT id FROM skill_runs WHERE id = ?", (skill_run_id,)).fetchone()
        if run is None:
            raise HTTPException(status_code=404, detail="Skill run not found")
        feedback_id = str(uuid.uuid4())
        now = db.utc_now()
        conn.execute(
            """
            INSERT INTO feedback (id, skill_run_id, helpfulness, pace_feel, created_at)
            VALUES (?, ?, ?, ?, ?)
            ON CONFLICT(skill_run_id) DO UPDATE SET
                helpfulness = excluded.helpfulness,
                pace_feel = excluded.pace_feel,
                created_at = excluded.created_at
            """,
            (feedback_id, skill_run_id, body.helpfulness, body.pace_feel, now),
        )
        conn.commit()
    return {
        "skill_run_id": skill_run_id,
        "helpfulness": body.helpfulness,
        "pace_feel": body.pace_feel,
    }


@app.patch("/api/defaults")
def patch_defaults(body: DefaultsPatchRequest) -> dict:
    with db.get_connection() as conn:
        defaults = db.update_derived_defaults(
            conn,
            usual_cycles=body.usual_cycles,
            usual_cue_mode=body.usual_cue_mode,
            prefer_contracted_entry=body.prefer_contracted_entry,
        )
    return {"derived_defaults": defaults}


@app.get("/api/history")
def get_history() -> dict:
    with db.get_connection() as conn:
        defaults = db.get_derived_defaults(conn)
        sessions_rows = conn.execute(
            "SELECT * FROM sessions ORDER BY created_at DESC LIMIT 50"
        ).fetchall()
        history = []
        for s in sessions_rows:
            s_dict = dict(s)
            runs = conn.execute(
                "SELECT * FROM skill_runs WHERE session_id = ? ORDER BY started_at ASC",
                (s["id"],),
            ).fetchall()
            run_list = []
            for r in runs:
                r_dict = dict(r)
                fb = conn.execute(
                    "SELECT helpfulness, pace_feel, created_at FROM feedback WHERE skill_run_id = ?",
                    (r["id"],),
                ).fetchone()
                r_dict["feedback"] = dict(fb) if fb else None
                run_list.append(r_dict)
            msgs = conn.execute(
                "SELECT id, role, phase, content, model_mode, crisis_flagged, latency_ms, created_at "
                "FROM messages WHERE session_id = ? ORDER BY created_at ASC",
                (s["id"],),
            ).fetchall()
            s_dict["skill_runs"] = run_list
            s_dict["messages"] = [dict(m) for m in msgs]
            history.append(s_dict)
    return {"sessions": history, "derived_defaults": defaults}


@app.post("/api/defaults/reset")
def reset_defaults() -> dict:
    with db.get_connection() as conn:
        defaults = db.reset_derived_defaults(conn)
    return {"derived_defaults": defaults}


@app.delete("/api/history")
def delete_history() -> dict:
    with db.get_connection() as conn:
        defaults = db.clear_all_history(conn)
    return {"cleared": True, "derived_defaults": defaults}
