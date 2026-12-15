"""Optional bounded live-model variation check (LLM_MODE=live, capped <= 50 calls)."""

from __future__ import annotations

import asyncio
import os
import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[1] / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

import llm  # noqa: E402

LIVE_CASES = [
    (
        "pre_exercise_ack",
        "Fictional scenario: feeling keyed up before an afternoon exam.",
        "planned 7 cycles",
    ),
    (
        "post_exercise_reflect",
        "Fictional scenario: the 6-second exhale felt a bit long, so I stopped after 3 breaths.",
        "stopped_early, 3 of 7 breaths",
    ),
    (
        "post_exercise_reflect",
        "Fictional scenario: finished the 6-breath round and feel a little steadier.",
        "completed, 6 of 6 breaths",
    ),
]


async def main() -> int:
    adapter = llm.LLMAdapter()
    if adapter.mode != "live" or not os.getenv("LLM_API_KEY", "").strip():
        print(
            "Live variation check skipped: set LLM_MODE=live and LLM_API_KEY in backend/.env "
            "or environment variables to run 3 bounded [LIVE] calls (cap: 50)."
        )
        return 0

    print(f"Running {len(LIVE_CASES)} bounded [LIVE] cases (cap={adapter.live_cap})...\n")
    for idx, (phase, user_text, run_summary) in enumerate(LIVE_CASES, start=1):
        res = await adapter.generate_reply(
            phase=phase,
            user_text=user_text,
            run_summary=run_summary,
        )
        print(f"Case {idx} [{res.model_mode.upper()}] ({res.latency_ms} ms) | phase={phase}")
        print(f"  Input: {user_text}")
        print(f"  Reply: {res.content}\n")

    print(f"Live calls used this run: {adapter.live_call_count} / {adapter.live_cap}")
    return 0


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
