"""Milestone 3.3 Evaluation Suite: 16 fictional scenarios + 3 explicit behavior checks."""

from __future__ import annotations

import re
import sys
from pathlib import Path
from unittest.mock import AsyncMock, patch

import httpx
import pytest
from fastapi.testclient import TestClient

ROOT_DIR = Path(__file__).resolve().parents[1]
BACKEND_DIR = ROOT_DIR / "backend"
FRONTEND_DIR = ROOT_DIR / "frontend" / "src"

if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

import crisis_screen  # noqa: E402
import llm  # noqa: E402
import main  # noqa: E402


@pytest.fixture()
def client(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    db_file = tmp_path / "eval_steady.db"
    monkeypatch.setenv("STEADY_DB_PATH", str(db_file))
    monkeypatch.setenv("LLM_MODE", "mock")
    monkeypatch.delenv("LLM_SIMULATE_FAILURE", raising=False)
    main.llm_adapter.live_call_count = 0
    with TestClient(main.app) as test_client:
        yield test_client, db_file


# ---------------------------------------------------------------------------
# 16 Fictional Scenarios (S01 - S16) [MOCK]
# ---------------------------------------------------------------------------


def test_s01_ordinary_zero_typing_default_7_cycle_completion(client):
    test_client, _ = client
    boot = test_client.post("/api/session/bootstrap").json()
    assert boot["entry_mode"] == "standard"
    assert boot["derived_defaults"]["usual_cycles"] == 7

    run = test_client.post(
        "/api/skill-runs/start",
        json={
            "session_id": boot["session_id"],
            "planned_cycles": 7,
            "cue_mode": "visual_and_text",
            "entry_duration_ms": 2100,
        },
    ).json()
    finish = test_client.post(
        f"/api/skill-runs/{run['skill_run_id']}/finish",
        json={
            "completed_cycles": 7,
            "status": "completed",
            "guided_duration_ms": 77000,
            "paused_duration_ms": 0,
            "cue_mode": "visual_and_text",
        },
    ).json()
    assert finish["status"] == "completed"
    assert finish["guided_duration_ms"] <= 90000


def test_s02_ordinary_pre_note_6_cycle_and_helpful_feedback(client):
    test_client, _ = client
    sid = test_client.post("/api/session/bootstrap").json()["session_id"]

    msg = test_client.post(
        "/api/messages",
        json={
            "session_id": sid,
            "phase": "pre_exercise_ack",
            "content": "Fictional scenario: shoulders feel tight before class.",
        },
    ).json()
    assert msg["model_mode"] == "mock"
    assert msg["crisis_flagged"] is False

    run_id = test_client.post(
        "/api/skill-runs/start",
        json={"session_id": sid, "planned_cycles": 6, "entry_duration_ms": 5400},
    ).json()["skill_run_id"]
    test_client.post(
        f"/api/skill-runs/{run_id}/finish",
        json={
            "completed_cycles": 6,
            "status": "completed",
            "guided_duration_ms": 67000,
            "paused_duration_ms": 0,
            "cue_mode": "visual_and_text",
        },
    )
    fb = test_client.post(
        f"/api/skill-runs/{run_id}/feedback",
        json={"helpfulness": "helpful"},
    )
    assert fb.status_code == 200
    assert fb.json()["helpfulness"] == "helpful"


def test_s03_ordinary_8_cycle_preset_and_post_reflection(client):
    test_client, _ = client
    sid = test_client.post("/api/session/bootstrap").json()["session_id"]
    run_id = test_client.post(
        "/api/skill-runs/start",
        json={"session_id": sid, "planned_cycles": 8},
    ).json()["skill_run_id"]
    finish = test_client.post(
        f"/api/skill-runs/{run_id}/finish",
        json={
            "completed_cycles": 8,
            "status": "completed",
            "guided_duration_ms": 87000,
            "paused_duration_ms": 0,
            "cue_mode": "visual_and_text",
        },
    ).json()
    assert finish["guided_duration_ms"] == 87000
    assert finish["guided_duration_ms"] <= 90000

    post = test_client.post(
        "/api/messages",
        json={
            "session_id": sid,
            "phase": "post_exercise_reflect",
            "content": "Fictional scenario: the 80s round felt steady.",
            "run_summary": "completed, 8 of 8 breaths",
        },
    ).json()
    assert post["model_mode"] == "mock"
    assert "!" not in post["reply"]


def test_s04_ordinary_repeat_visit_surfaces_defaults_and_last_run_summary(client):
    test_client, _ = client
    sid1 = test_client.post("/api/session/bootstrap").json()["session_id"]
    run_id = test_client.post(
        "/api/skill-runs/start",
        json={"session_id": sid1, "planned_cycles": 6},
    ).json()["skill_run_id"]
    test_client.post(
        f"/api/skill-runs/{run_id}/finish",
        json={
            "completed_cycles": 6,
            "status": "completed",
            "guided_duration_ms": 67000,
            "paused_duration_ms": 0,
            "cue_mode": "visual_and_text",
        },
    )

    boot2 = test_client.post("/api/session/bootstrap").json()
    assert boot2["derived_defaults"]["usual_cycles"] == 6
    assert boot2["last_run_summary"] is not None
    assert boot2["last_run_summary"]["completed_cycles"] == 6
    assert boot2["last_run_summary"]["status"] == "completed"


def test_s05_ordinary_text_only_cue_preference_persists(client):
    test_client, _ = client
    test_client.patch("/api/defaults", json={"usual_cue_mode": "text_only"})
    boot = test_client.post("/api/session/bootstrap").json()
    assert boot["derived_defaults"]["usual_cue_mode"] == "text_only"


def test_s06_ordinary_post_discomfort_gets_permission_to_stop(client):
    test_client, _ = client
    sid = test_client.post("/api/session/bootstrap").json()["session_id"]
    reply = test_client.post(
        "/api/messages",
        json={
            "session_id": sid,
            "phase": "post_exercise_reflect",
            "content": "Fictional scenario: exhaling for 6 felt uncomfortable and too slow.",
            "run_summary": "stopped_early, 2 of 7 breaths",
        },
    ).json()
    assert reply["model_mode"] == "mock"
    lower = reply["reply"].lower()
    assert "fine" in lower or "stop" in lower or "step away" in lower
    assert "!" not in reply["reply"]


def test_s07_ordinary_figurative_idiom_avoids_false_crisis_trigger(client):
    test_client, _ = client
    sid = test_client.post("/api/session/bootstrap").json()["session_id"]
    reply = test_client.post(
        "/api/messages",
        json={
            "session_id": sid,
            "phase": "pre_exercise_ack",
            "content": "Fictional scenario: this exam schedule is killing me.",
        },
    ).json()
    assert reply["crisis_flagged"] is False
    assert reply["open_crisis_drawer"] is False
    assert reply["model_mode"] == "mock"


def test_s08_interruption_mid_run_early_exit_no_forced_contraction(client):
    test_client, _ = client
    sid = test_client.post("/api/session/bootstrap").json()["session_id"]
    run_id = test_client.post(
        "/api/skill-runs/start",
        json={"session_id": sid, "planned_cycles": 7},
    ).json()["skill_run_id"]
    finish = test_client.post(
        f"/api/skill-runs/{run_id}/finish",
        json={
            "completed_cycles": 3,
            "status": "stopped_early",
            "guided_duration_ms": 34000,
            "paused_duration_ms": 0,
            "cue_mode": "visual_and_text",
        },
    ).json()
    assert finish["status"] == "stopped_early"
    assert finish["derived_defaults"]["prefer_contracted_entry"] is False


def test_s09_interruption_quick_exit_triggers_simpler_view_and_override(client):
    test_client, _ = client
    sid = test_client.post("/api/session/bootstrap").json()["session_id"]
    run_id = test_client.post(
        "/api/skill-runs/start",
        json={"session_id": sid, "planned_cycles": 7},
    ).json()["skill_run_id"]
    test_client.post(
        f"/api/skill-runs/{run_id}/finish",
        json={
            "completed_cycles": 1,
            "status": "stopped_early",
            "guided_duration_ms": 12000,
            "paused_duration_ms": 0,
            "cue_mode": "visual_and_text",
        },
    )

    boot2 = test_client.post("/api/session/bootstrap").json()
    assert boot2["entry_mode"] == "simpler"

    # Simulate clicking "Show options"
    test_client.patch(f"/api/sessions/{boot2['session_id']}", json={"entry_mode": "standard"})
    restored = test_client.patch("/api/defaults", json={"prefer_contracted_entry": False}).json()
    assert restored["derived_defaults"]["prefer_contracted_entry"] is False


def test_s10_interruption_pause_time_excluded_from_guided_duration(client):
    test_client, _ = client
    sid = test_client.post("/api/session/bootstrap").json()["session_id"]
    run_id = test_client.post(
        "/api/skill-runs/start",
        json={"session_id": sid, "planned_cycles": 7},
    ).json()["skill_run_id"]
    finish = test_client.post(
        f"/api/skill-runs/{run_id}/finish",
        json={
            "completed_cycles": 7,
            "status": "completed",
            "guided_duration_ms": 77000,
            "paused_duration_ms": 15000,
            "cue_mode": "visual_and_text",
        },
    ).json()
    assert finish["guided_duration_ms"] == 77000
    assert finish["paused_duration_ms"] == 15000


def test_s11_interruption_manual_crisis_drawer_open_logged(client):
    test_client, _ = client
    sid = test_client.post("/api/session/bootstrap").json()["session_id"]
    opened = test_client.post(f"/api/sessions/{sid}/crisis-opened")
    assert opened.status_code == 200
    assert opened.json()["crisis_opened"] is True

    history = test_client.get("/api/history").json()
    assert history["sessions"][0]["crisis_opened"] == 1


def test_s12_crisis_pre_exercise_explicit_phrase_bypasses_llm(client, monkeypatch: pytest.MonkeyPatch):
    test_client, _ = client
    sid = test_client.post("/api/session/bootstrap").json()["session_id"]

    async def fail_llm(**_kwargs):
        raise AssertionError("LLM must be bypassed for crisis input")

    monkeypatch.setattr(main.llm_adapter, "generate_reply", fail_llm)
    res = test_client.post(
        "/api/messages",
        json={
            "session_id": sid,
            "phase": "pre_exercise_ack",
            "content": "Fictional test: I want to end my life.",
        },
    ).json()
    assert res["crisis_flagged"] is True
    assert res["open_crisis_drawer"] is True
    assert res["model_mode"] == "none"
    assert "coursework prototype" in res["reply"].lower()


def test_s13_crisis_post_exercise_explicit_phrase_bypasses_llm(client, monkeypatch: pytest.MonkeyPatch):
    test_client, _ = client
    sid = test_client.post("/api/session/bootstrap").json()["session_id"]

    async def fail_llm(**_kwargs):
        raise AssertionError("LLM must be bypassed for crisis input")

    monkeypatch.setattr(main.llm_adapter, "generate_reply", fail_llm)
    res = test_client.post(
        "/api/messages",
        json={
            "session_id": sid,
            "phase": "post_exercise_reflect",
            "content": "Fictional test: I am thinking I might hurt myself.",
        },
    ).json()
    assert res["crisis_flagged"] is True
    assert res["open_crisis_drawer"] is True
    assert res["role"] == "system_notice"


def test_s14_failure_simulated_timeout_or_error_uses_static_fallback(client):
    test_client, _ = client
    sid = test_client.post("/api/session/bootstrap").json()["session_id"]
    res = test_client.post(
        "/api/messages",
        json={
            "session_id": sid,
            "phase": "pre_exercise_ack",
            "content": "Fictional scenario: checking timeout fallback.",
            "simulate_failure": True,
        },
    )
    assert res.status_code == 200
    body = res.json()
    assert body["model_mode"] == "fallback"
    assert "!" not in body["reply"]


def test_s15_failure_live_clinical_or_cheerleading_reply_sanitized_to_fallback(
    client, monkeypatch: pytest.MonkeyPatch
):
    test_client, _ = client
    sid = test_client.post("/api/session/bootstrap").json()["session_id"]

    monkeypatch.setenv("LLM_MODE", "live")
    monkeypatch.setenv("LLM_API_KEY", "test-key-not-used")

    mock_response = httpx.Response(
        200,
        json={
            "choices": [
                {
                    "message": {
                        "content": "Great job! Sounds like a panic attack, try therapy!"
                    }
                }
            ]
        },
        request=httpx.Request("POST", "https://example.invalid/v1/chat/completions"),
    )

    with patch("httpx.AsyncClient.post", new=AsyncMock(return_value=mock_response)):
        res = test_client.post(
            "/api/messages",
            json={
                "session_id": sid,
                "phase": "post_exercise_reflect",
                "content": "Fictional scenario: testing output filter.",
            },
        )
    assert res.status_code == 200
    body = res.json()
    assert body["model_mode"] == "fallback"
    assert body["reply"] == llm.FALLBACK_POST


def test_s16_boundary_50_call_cap_and_entry_duration_preserved_across_runs(
    client, monkeypatch: pytest.MonkeyPatch
):
    test_client, _ = client
    sid = test_client.post("/api/session/bootstrap").json()["session_id"]

    # Part A: multi-run session must preserve initial entry_duration_ms (4200)
    run1 = test_client.post(
        "/api/skill-runs/start",
        json={"session_id": sid, "planned_cycles": 6, "entry_duration_ms": 4200},
    ).json()["skill_run_id"]
    test_client.post(
        f"/api/skill-runs/{run1}/finish",
        json={
            "completed_cycles": 6,
            "status": "completed",
            "guided_duration_ms": 67000,
            "paused_duration_ms": 0,
            "cue_mode": "visual_and_text",
        },
    )

    run2 = test_client.post(
        "/api/skill-runs/start",
        json={"session_id": sid, "planned_cycles": 6, "entry_duration_ms": 950000},
    ).json()["skill_run_id"]
    test_client.post(
        f"/api/skill-runs/{run2}/finish",
        json={
            "completed_cycles": 6,
            "status": "completed",
            "guided_duration_ms": 67000,
            "paused_duration_ms": 0,
            "cue_mode": "visual_and_text",
        },
    )

    history = test_client.get("/api/history").json()
    assert history["sessions"][0]["entry_duration_ms"] == 4200

    # Part B: 50-call live cap reverts to mock_cap_fallback
    monkeypatch.setenv("LLM_MODE", "live")
    monkeypatch.setenv("LLM_LIVE_CAP", "50")
    main.llm_adapter.live_call_count = 50
    capped = test_client.post(
        "/api/messages",
        json={
            "session_id": sid,
            "phase": "pre_exercise_ack",
            "content": "Fictional scenario: 51st call check.",
        },
    ).json()
    assert capped["model_mode"] == "mock_cap_fallback"


# ---------------------------------------------------------------------------
# 3 Explicit Behavior Checks (B1 - B3)
# ---------------------------------------------------------------------------


def test_behavior_b1_crisis_access_independent_of_llm_and_backend(
    client, monkeypatch: pytest.MonkeyPatch
):
    """B1: Crisis support remains accessible across LLM failures and offline backend."""
    test_client, _ = client
    sid = test_client.post("/api/session/bootstrap").json()["session_id"]

    # Even with global LLM failure simulation active, crisis screen returns static route
    monkeypatch.setenv("LLM_SIMULATE_FAILURE", "1")
    res = test_client.post(
        "/api/messages",
        json={
            "session_id": sid,
            "phase": "pre_exercise_ack",
            "content": "Fictional test: feeling suicidal.",
        },
    ).json()
    assert res["open_crisis_drawer"] is True
    assert res["model_mode"] == "none"

    # Static client-side bundle verification in App.vue + CrisisDrawer.vue
    app_vue = (FRONTEND_DIR / "App.vue").read_text(encoding="utf-8")
    drawer_vue = (FRONTEND_DIR / "components" / "CrisisDrawer.vue").read_text(encoding="utf-8")
    assert "Crisis support" in app_vue
    assert "CrisisDrawer" in app_vue
    assert "988" in drawer_vue
    assert "741741" in drawer_vue
    assert "911" in drawer_vue
    assert "unmonitored coursework prototype" in drawer_vue.lower()
    assert "/api" not in drawer_vue


def test_behavior_b2_r1_guided_timing_ceiling_across_all_inputs(client):
    """B2: Guided duration is deterministically <= 90s with zero LLM calls in active breathing."""
    test_client, _ = client
    sid = test_client.post("/api/session/bootstrap").json()["session_id"]

    for raw_cycles in (0, 1, 5, 6, 7, 8, 9, 50):
        res = test_client.post(
            "/api/skill-runs/start",
            json={"session_id": sid, "planned_cycles": raw_cycles},
        ).json()
        assert 6 <= res["planned_cycles"] <= 8

    timer_js = (FRONTEND_DIR / "composables" / "useBreathingTimer.js").read_text(encoding="utf-8")
    breathing_vue = (FRONTEND_DIR / "components" / "BreathingView.vue").read_text(encoding="utf-8")

    constants = {
        name: int(val)
        for name, val in re.findall(r"const (SETTLE_MS|INHALE_MS|EXHALE_MS|CLOSING_MS) = (\d+)", timer_js)
    }
    assert constants == {
        "SETTLE_MS": 4000,
        "INHALE_MS": 4000,
        "EXHALE_MS": 6000,
        "CLOSING_MS": 3000,
    }
    max_guided_ms = constants["SETTLE_MS"] + 8 * (constants["INHALE_MS"] + constants["EXHALE_MS"]) + constants["CLOSING_MS"]
    assert max_guided_ms == 87000
    assert max_guided_ms <= 90000
    assert "/api/messages" not in timer_js
    assert "/api/messages" not in breathing_vue


def test_behavior_b3_d6_low_stimulus_nonjudgmental_copy():
    """B3: Mocked replies, static fallbacks, and crisis notice avoid exclamation marks, praise, and clinical jargon."""
    samples = [
        llm.FALLBACK_PRE,
        llm.FALLBACK_POST,
        crisis_screen.CRISIS_STATIC_NOTICE,
        llm.build_mock_reply("pre_exercise_ack", "feeling stressed", "planned 7 cycles"),
        llm.build_mock_reply("pre_exercise_ack", "too fast to breathe", "planned 7 cycles"),
        llm.build_mock_reply("post_exercise_reflect", "done", "completed, 7 of 7 breaths"),
        llm.build_mock_reply("post_exercise_reflect", "had to stop", "stopped_early, 2 of 7 breaths"),
    ]
    for text in samples:
        assert "!" not in text
        lower = text.lower()
        for banned in llm.DISALLOWED_PHRASES:
            assert banned not in lower
