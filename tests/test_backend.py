"""Automated backend tests for Steady (Milestone 3.2, mocked-first)."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

BACKEND_DIR = Path(__file__).resolve().parents[1] / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

import db  # noqa: E402
import llm  # noqa: E402
import main  # noqa: E402


@pytest.fixture()
def client(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    db_file = tmp_path / "test_steady.db"
    monkeypatch.setenv("STEADY_DB_PATH", str(db_file))
    monkeypatch.setenv("LLM_MODE", "mock")
    monkeypatch.delenv("LLM_SIMULATE_FAILURE", raising=False)
    main.llm_adapter.live_call_count = 0
    with TestClient(main.app) as test_client:
        yield test_client, db_file


def test_health_and_db_auto_init(client):
    test_client, db_file = client
    res = test_client.get("/api/health")
    assert res.status_code == 200
    body = res.json()
    assert body["status"] == "ok"
    assert body["llm_mode"] == "mock"
    assert body["live_call_cap"] == 50
    assert db_file.exists()

    with db.get_connection(db_file) as conn:
        tables = {
            row["name"]
            for row in conn.execute(
                "SELECT name FROM sqlite_master WHERE type='table'"
            ).fetchall()
        }
        assert {"sessions", "skill_runs", "messages", "feedback", "derived_defaults"}.issubset(
            tables
        )
        defaults = db.get_derived_defaults(conn)
        assert defaults["usual_cycles"] == 7
        assert defaults["usual_cue_mode"] == "visual_and_text"
        assert defaults["prefer_contracted_entry"] is False


def test_cycle_clamping_preserves_90s_budget(client):
    test_client, _ = client
    session_id = test_client.post("/api/session/bootstrap").json()["session_id"]

    high = test_client.post(
        "/api/skill-runs/start",
        json={"session_id": session_id, "planned_cycles": 12},
    )
    assert high.status_code == 200
    assert high.json()["planned_cycles"] == 8

    low = test_client.post(
        "/api/skill-runs/start",
        json={"session_id": session_id, "planned_cycles": 2},
    )
    assert low.status_code == 200
    assert low.json()["planned_cycles"] == 6


def test_complete_breathing_run_persists_timing_and_updates_defaults(client):
    test_client, _ = client
    session_id = test_client.post("/api/session/bootstrap").json()["session_id"]

    msg = test_client.post(
        "/api/messages",
        json={
            "session_id": session_id,
            "phase": "pre_exercise_ack",
            "content": "Fictional scenario: feeling tense before a deadline.",
        },
    )
    assert msg.status_code == 200
    msg_body = msg.json()
    assert msg_body["model_mode"] == "mock"
    assert msg_body["crisis_flagged"] is False
    assert "!" not in msg_body["reply"]

    start = test_client.post(
        "/api/skill-runs/start",
        json={
            "session_id": session_id,
            "planned_cycles": 6,
            "cue_mode": "text_only",
            "entry_duration_ms": 4200,
        },
    )
    assert start.status_code == 200
    run_id = start.json()["skill_run_id"]

    finish = test_client.post(
        f"/api/skill-runs/{run_id}/finish",
        json={
            "completed_cycles": 6,
            "status": "completed",
            "guided_duration_ms": 67000,
            "paused_duration_ms": 3000,
            "cue_mode": "text_only",
        },
    )
    assert finish.status_code == 200
    defaults = finish.json()["derived_defaults"]
    assert defaults["usual_cycles"] == 6
    assert defaults["usual_cue_mode"] == "text_only"

    fb = test_client.post(
        f"/api/skill-runs/{run_id}/feedback",
        json={"helpfulness": "helpful", "pace_feel": "comfortable"},
    )
    assert fb.status_code == 200

    history = test_client.get("/api/history").json()
    assert len(history["sessions"]) == 1
    s = history["sessions"][0]
    assert s["entry_duration_ms"] == 4200
    assert len(s["skill_runs"]) == 1
    assert s["skill_runs"][0]["guided_duration_ms"] == 67000
    assert s["skill_runs"][0]["paused_duration_ms"] == 3000
    assert s["skill_runs"][0]["feedback"]["helpfulness"] == "helpful"
    assert history["derived_defaults"]["usual_cycles"] == 6
    assert history["derived_defaults"]["usual_cue_mode"] == "text_only"


def test_early_exit_records_neutrally_and_triggers_simpler_view_heuristic(client):
    test_client, _ = client
    session_id = test_client.post("/api/session/bootstrap").json()["session_id"]
    run_id = test_client.post(
        "/api/skill-runs/start",
        json={"session_id": session_id, "planned_cycles": 7},
    ).json()["skill_run_id"]

    finish = test_client.post(
        f"/api/skill-runs/{run_id}/finish",
        json={
            "completed_cycles": 1,
            "status": "stopped_early",
            "guided_duration_ms": 12000,
            "paused_duration_ms": 0,
            "cue_mode": "visual_and_text",
        },
    )
    assert finish.status_code == 200
    assert finish.json()["derived_defaults"]["prefer_contracted_entry"] is True

    next_boot = test_client.post("/api/session/bootstrap").json()
    assert next_boot["entry_mode"] == "simpler"

    restored = test_client.patch(
        "/api/defaults",
        json={"prefer_contracted_entry": False},
    )
    assert restored.status_code == 200
    assert restored.json()["derived_defaults"]["prefer_contracted_entry"] is False


def test_crisis_prescreen_bypasses_llm_and_opens_drawer(client, monkeypatch: pytest.MonkeyPatch):
    test_client, db_file = client
    session_id = test_client.post("/api/session/bootstrap").json()["session_id"]

    async def fail_if_called(**_kwargs):
        raise AssertionError("LLM should not be called for crisis-flagged input")

    monkeypatch.setattr(main.llm_adapter, "generate_reply", fail_if_called)

    res = test_client.post(
        "/api/messages",
        json={
            "session_id": session_id,
            "phase": "pre_exercise_ack",
            "content": "Fictional test: I want to end my life",
        },
    )
    assert res.status_code == 200
    body = res.json()
    assert body["crisis_flagged"] is True
    assert body["open_crisis_drawer"] is True
    assert body["role"] == "system_notice"
    assert body["model_mode"] == "none"

    with db.get_connection(db_file) as conn:
        s_row = conn.execute(
            "SELECT crisis_opened FROM sessions WHERE id = ?", (session_id,)
        ).fetchone()
        assert s_row["crisis_opened"] == 1


def test_simulated_llm_failure_returns_calm_static_fallback(client):
    test_client, db_file = client
    session_id = test_client.post("/api/session/bootstrap").json()["session_id"]

    res = test_client.post(
        "/api/messages",
        json={
            "session_id": session_id,
            "phase": "pre_exercise_ack",
            "content": "Fictional scenario: testing timeout fallback.",
            "simulate_failure": True,
        },
    )
    assert res.status_code == 200
    body = res.json()
    assert body["model_mode"] == "fallback"
    assert "!" not in body["reply"]

    with db.get_connection(db_file) as conn:
        rows = conn.execute(
            "SELECT role, model_mode FROM messages WHERE session_id = ? ORDER BY created_at ASC",
            (session_id,),
        ).fetchall()
        assert [(r["role"], r["model_mode"]) for r in rows] == [
            ("user", "none"),
            ("assistant", "fallback"),
        ]


def test_live_mode_50_call_cap_and_reply_sanitizer(client, monkeypatch: pytest.MonkeyPatch):
    test_client, _ = client
    session_id = test_client.post("/api/session/bootstrap").json()["session_id"]

    monkeypatch.setenv("LLM_MODE", "live")
    monkeypatch.setenv("LLM_LIVE_CAP", "50")
    main.llm_adapter.live_call_count = 50

    res = test_client.post(
        "/api/messages",
        json={
            "session_id": session_id,
            "phase": "pre_exercise_ack",
            "content": "Fictional scenario: checking 50-call cap fallback.",
        },
    )
    assert res.status_code == 200
    assert res.json()["model_mode"] == "mock_cap_fallback"

    assert llm.sanitize_reply("Take a calm breath!", "pre_exercise_ack") == "Take a calm breath."
    assert llm.sanitize_reply("Great job! You got this!", "post_exercise_reflect") is None
    assert llm.sanitize_reply("Sounds like a panic attack.", "pre_exercise_ack") is None


def test_reset_defaults_and_clear_history(client):
    test_client, _ = client
    session_id = test_client.post("/api/session/bootstrap").json()["session_id"]
    run_id = test_client.post(
        "/api/skill-runs/start",
        json={"session_id": session_id, "planned_cycles": 8, "cue_mode": "text_only"},
    ).json()["skill_run_id"]
    test_client.post(
        f"/api/skill-runs/{run_id}/finish",
        json={
            "completed_cycles": 8,
            "status": "completed",
            "guided_duration_ms": 87000,
            "paused_duration_ms": 0,
            "cue_mode": "text_only",
        },
    )

    reset = test_client.post("/api/defaults/reset")
    assert reset.status_code == 200
    assert reset.json()["derived_defaults"]["usual_cycles"] == 7
    assert reset.json()["derived_defaults"]["usual_cue_mode"] == "visual_and_text"
    assert len(test_client.get("/api/history").json()["sessions"]) == 1

    cleared = test_client.delete("/api/history")
    assert cleared.status_code == 200
    assert cleared.json()["cleared"] is True
    assert test_client.get("/api/history").json()["sessions"] == []
