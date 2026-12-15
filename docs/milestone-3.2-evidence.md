# Milestone 3.2 — Verification Evidence & Status Account

**Prototype:** Steady — Paced Breathing (4–6) Coursework Prototype  
**Test Framing:** All checks used mocked LLM responses (`LLM_MODE=mock`) and fictional scenarios only.

---

## 1. Automated Backend Tests (`[MOCK]`)

Command run:
```powershell
backend\.venv\Scripts\pytest.exe -v tests/test_backend.py
```

Observed result: **`8 passed` in `1.05s`**

| Test Case | Mode | What It Verified |
| :--- | :--- | :--- |
| `test_health_and_db_auto_init` | `[MOCK]` | `/api/health` returns `llm_mode="mock"`, `live_call_cap=50`; SQLite auto-creates all 5 tables + singleton `derived_defaults`. |
| `test_cycle_clamping_preserves_90s_budget` | `[MOCK]` | `/api/skill-runs/start` clamps `planned_cycles` (`12 → 8`, `2 → 6`) so guided time stays `≤ 90 s` (R1). |
| `test_complete_breathing_run_persists_timing_and_updates_defaults` | `[MOCK]` | Persists pre-note `[mock]` reply, separate `entry_duration_ms` / `guided_duration_ms` / `paused_duration_ms`, feedback, and updates `derived_defaults` (`usual_cycles=6`, `usual_cue_mode="text_only"`). |
| `test_early_exit_records_neutrally_and_triggers_simpler_view_heuristic` | `[MOCK]` | `stopped_early` in `12,000 ms (< 20 s)` sets `prefer_contracted_entry=True`; next bootstrap starts in `simpler` mode; `Show options` override restores `standard`. |
| `test_crisis_prescreen_bypasses_llm_and_opens_drawer` | `[MOCK]` | Fictional crisis input sets `crisis_flagged=True`, `open_crisis_drawer=True`, `model_mode="none"`, `sessions.crisis_opened=1`, and never invokes `llm_adapter.generate_reply`. |
| `test_simulated_llm_failure_returns_calm_static_fallback` | `[MOCK]` | `simulate_failure=True` returns HTTP 200 with calm static fallback copy (`model_mode="fallback"`, zero `!`) and persists to `messages`. |
| `test_live_mode_50_call_cap_and_reply_sanitizer` | `[MOCK]` (cap check) | Reaching `live_call_count = 50` in `LLM_MODE=live` automatically reverts to `mock_cap_fallback`; `sanitize_reply` strips `!` and rejects clinical/cheerleading phrasing (`"Great job!"`, `"panic attack"`). |
| `test_reset_defaults_and_clear_history` | `[MOCK]` | `Reset defaults` preserves session history while resetting defaults; `Clear history` wipes sessions/runs/messages/feedback and resets defaults. |

---

## 2. Browser Walkthrough Evidence (Fictional Scenarios)

Ran FastAPI (`127.0.0.1:8000`) and Vite (`127.0.0.1:5173`) locally and walked through all core and failure paths in the browser:

- **Entry & Mock LLM Reply:** Verified persistent header (`Steady`, coursework prototype notice, `Crisis support` button) and `"Start 4-6 breathing (usual · 70s)"`. Submitting a fictional pre-exercise note produced a calm `[mock]` reply with zero exclamation marks.
- **Simulated LLM Failure:** Checking the prototype failure helper and sending a note returned calm static fallback copy tagged `fallback` with no error crash or loss of crisis access.
- **Pause & Immediate Early Exit (R3):** During an active breathing round, `Pause`/`Resume` froze and resumed the timer cleanly, and `Stop and leave` exited immediately with **zero confirmation modal** and neutral early-exit copy.
- **Full 6-Cycle Completion (R1):** Selecting `Shorter · 60s` and completing all 6 cycles (`4s settle + 6 × 10s + 3s closing`) transitioned calmly at **`67.0s`** (`67,000 ms ≤ 90,000 ms`) with no forced redirect, followed by saving `Helpful` feedback and a `[mock]` post-exercise reflection.
- **Crisis Pre-Screen & Persistent Drawer (R2, D4):** Submitting fictional crisis phrasing (`"Fictional test: I want to end my life"`) automatically opened the static `Crisis support` drawer (988, Crisis Text Line `741741`, 911, and unmonitored prototype notice), with `Return to app` unobstructed.
- **Offline-Backend Check (Step G):** With FastAPI stopped and Vite still serving `http://127.0.0.1:5173/`, refreshing displayed the calm offline-mode banner, `Crisis support` still opened in 1 click with full static resources, and 4–6 breathing + immediate `Stop and leave` functioned client-side.

---

## 3. SQLite Database Inspection (`backend/steady.db`)

Direct inspection of `backend/steady.db` after Steps A–F confirmed:

- **`sessions` (1 row):** `id = 791f8be3-463a-4c94-a814-d1234c658fbf`, `entry_mode = 'standard'`, `crisis_opened = 1`. *(Observed edge case noted below for `entry_duration_ms`.)*
- **`skill_runs` (2 rows):**
  1. `planned_cycles = 7`, `completed_cycles = 4`, `status = 'stopped_early'`, `guided_duration_ms = 52282` (`52.3s`), `paused_duration_ms = 0`, `cue_mode = 'visual_and_text'`.
  2. `planned_cycles = 6`, `completed_cycles = 6`, `status = 'completed'`, `guided_duration_ms = 67000` (`67.0s ≤ 90s`), `paused_duration_ms = 0`, `cue_mode = 'visual_and_text'`.
- **`messages` (8 rows):**
  - Pre-exercise `user` + `assistant` (`model_mode = 'mock'`)
  - Pre-exercise `user` + `assistant` (`model_mode = 'fallback'`)
  - Post-exercise `user` + `assistant` (`model_mode = 'mock'`)
  - Pre-exercise `user` (`crisis_flagged = 1`) + `system_notice` (`phase = 'crisis_screen'`, `crisis_flagged = 1`, `model_mode = 'none'`)
- **`feedback` (1 row):** `helpfulness = 'helpful'` linked to the completed 6-cycle run.
- **`derived_defaults` (1 row):** Updated automatically to `usual_cycles = 6`, `usual_cue_mode = 'visual_and_text'`, `prefer_contracted_entry = 0`.

---

## 4. Implementation Notes & Findings for Milestone 3.3

1. **Exact Guided Duration (`67s / 77s / 87s`):** Using a single `requestAnimationFrame` wall-clock timer in `useBreathingTimer.js` eliminated transition buffer drift, landing at `67.0s`, `77.0s`, and `87.0s` (inside the `68s / 78s / 88s` Milestone 3.1 estimates, well under `90s`).
2. **Prototype Failure-Simulation Toggle:** Added a discreet `"Prototype test helper: simulate model request failure"` checkbox on pre/post note inputs so evaluators can verify fallback behavior cleanly from the UI without stopping or breaking network configs.
3. **Discovered Edge Case (`entry_duration_ms` on Multi-Run Sessions):** In `steady.db`, the first `skill_run` recorded `entry_duration_ms = 22834` (`22.8s`), but starting a second `skill_run` inside the same long-lived browser tab (`Do another round` / returning after an idle gap) overwrote `sessions.entry_duration_ms` to `4627941`. **Planned 3.3 fix:** Only write `entry_duration_ms` on the first run of a session (or reset `entryStartedAt` cleanly on `Do another round` / `goHome`), and move `entry_duration_ms` tracking per run if multiple rounds occur in one session.

---

## 5. Honest Account of What Remains Unfinished (Milestone 3.3)

- **Formal Evaluation Suite:** Execute and document at least **15 fictional test scenarios** and **3 explicit behavior checks** with expected vs. observed results.
- **Selective Live-Model Comparison:** Run a small, bounded subset of scenarios with `LLM_MODE=live` (capped at ≤50 calls) and report variation separately from `[MOCK]` results.
- **Personalization & Design Refinement:** Fix the multi-run `entry_duration_ms` edge case noted above, verify `Simpler view` / early-exit heuristics across repeated sessions, and revisit Milestone 3.1 design assumptions in `docs/`.
- **Clean-Checkout Peer Verification:** Verify setup from a fresh clone using only the commands in `README.md`.
- **Recorded Demonstration:** Record the finished application demo and process screencast (including one failure, diagnostic evidence, resulting decision, and generated-code walkthrough).
