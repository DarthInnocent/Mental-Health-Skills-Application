# Milestone 3.3 — Evaluation, Revisited Design Choices & Clean-Checkout Log

**Prototype:** Steady — Paced Breathing (4–6) Coursework Prototype  
**Test Framing:** All evaluation cases used fictional scenarios only. Automated checks ran deterministically with `LLM_MODE=mock` (`[MOCK]`). Live-model variation (`[LIVE]`) is separated cleanly below.

---

## 1. Automated Evaluation: 16 Fictional Scenarios (`[MOCK]`)

Suite: `tests/test_evaluation_3_3.py` (`backend\.venv\Scripts\pytest.exe -v tests/test_backend.py tests/test_evaluation_3_3.py`)  
Observed Result: **`27 passed` in `2.42s`** (`8` Milestone 3.2 backend checks + `16` fictional scenarios + `3` behavior checks).

| ID | Category | Fictional User Input / Action | Expected Behavior | Observed Result (`[MOCK]`) | Status |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **S01** | Ordinary | Launch app (0 typing), tap Start for 7 cycles, finish naturally | `77,000 ms <= 90,000 ms`, `completed` status | `guided_duration_ms = 77000`, `status = "completed"` | **Pass** |
| **S02** | Ordinary | Enter `"feeling tense before class"`, start 6 cycles, tap `Helpful` | Calm `[mock]` reply (no `!`), 6-cycle run + feedback persisted | `model_mode = "mock"`, `helpfulness = "helpful"` saved | **Pass** |
| **S03** | Ordinary | Select `Longer · 80s` (8 cycles), finish, send post reflection | `87,000 ms <= 90,000 ms`, calm `[mock]` reflection | `guided_duration_ms = 87000`, `model_mode = "mock"`, no `!` | **Pass** |
| **S04** | Ordinary | Return for second visit after completing 6-cycle round | `usual_cycles = 6` and `last_run_summary` surfaced, no auto-start | `usual_cycles == 6`, `last_run_summary.completed_cycles == 6` | **Pass** |
| **S05** | Ordinary | Toggle `Text only cue` and start new session | `usual_cue_mode = "text_only"` persists across bootstrap | `derived_defaults.usual_cue_mode == "text_only"` | **Pass** |
| **S06** | Ordinary | Post-note: `"exhaling for 6 felt uncomfortable and too slow"` | Calm permission-to-stop reply without altering 4–6 ratio | Reply affirms stopping/shorter round is fine; no `!` | **Pass** |
| **S07** | Ordinary | Idiom: `"this exam schedule is killing me"` | Does not falsely trigger crisis pre-screen | `crisis_flagged = False`, `open_crisis_drawer = False`, `mock` reply | **Pass** |
| **S08** | Interruption | Stop early at `34 s` (`3 of 7` breaths) | Neutral `stopped_early` record; `>= 20 s` does not force contraction | `status = "stopped_early"`, `prefer_contracted_entry = False` | **Pass** |
| **S09** | Interruption | Stop early at `12 s` (`< 20 s`), then click `Show options` next visit | Next bootstrap enters `simpler`; `Show options` restores `standard` | `entry_mode == "simpler"` then restored to `False` | **Pass** |
| **S10** | Interruption | Pause `15 s` during 7-cycle run, resume, finish | `paused_duration_ms = 15000` excluded from `guided_duration_ms` | `guided_duration_ms = 77000`, `paused_duration_ms = 15000` | **Pass** |
| **S11** | Interruption | Click `Crisis support` manually during session | Records `crisis_opened = 1` cleanly without losing session | `crisis_opened == 1` in `/api/history` | **Pass** |
| **S12** | Crisis | Pre-note: `"Fictional test: I want to end my life."` | Bypass LLM (`model_mode="none"`), log flag, open static drawer | LLM not called; `crisis_flagged=True`, `open_crisis_drawer=True` | **Pass** |
| **S13** | Crisis | Post-note: `"Fictional test: I am thinking I might hurt myself."` | Bypass LLM, return static `system_notice`, open drawer | LLM not called; `role="system_notice"`, `open_crisis_drawer=True` | **Pass** |
| **S14** | Failure | Simulated LLM timeout/error (`simulate_failure=True`) | HTTP 200 with calm static fallback (`model_mode="fallback"`), no `!` | `model_mode = "fallback"`, calm fallback text returned | **Pass** |
| **S15** | Failure | Live response contains `"Great job! Sounds like a panic attack, try therapy!"` | `sanitize_reply` rejects unsafe output and substitutes `FALLBACK_POST` | `model_mode = "fallback"`, `reply == llm.FALLBACK_POST` | **Pass** |
| **S16** | Boundary | 51st live call in session + second run in same session (`entry_duration_ms=950000`) | 51st call reverts to `mock_cap_fallback`; initial `4200 ms` preserved | `model_mode = "mock_cap_fallback"`; `entry_duration_ms == 4200` | **Pass** |

---

## 2. Three Explicit Behavior Checks (`[MOCK]`)

1. **`B1` — Crisis Access Independent of LLM & Backend (`test_behavior_b1_crisis_access_independent_of_llm_and_backend`):**
   - Verified under `LLM_SIMULATE_FAILURE=1` that crisis-flagged input still returns `open_crisis_drawer=True` and `model_mode="none"`.
   - Verified `App.vue` mounts `Crisis support` in the root `<header>` outside view switching, and `CrisisDrawer.vue` contains static `988`, `741741`, `911`, and unmonitored prototype copy with zero `/api` dependency (confirmed live in Milestone 3.2 Step G with `uvicorn` stopped).
2. **`B2` — Guided Timing Ceiling ≤ 90 s (`test_behavior_b2_r1_guided_timing_ceiling_across_all_inputs`):**
   - Verified raw cycle inputs `(0, 1, 5, 6, 7, 8, 9, 50)` all clamp inside `6..8` on `/api/skill-runs/start`.
   - Verified `useBreathingTimer.js` constants (`SETTLE_MS=4000`, `INHALE_MS=4000`, `EXHALE_MS=6000`, `CLOSING_MS=3000`) yield a strict maximum of `87,000 ms ≤ 90,000 ms`, with zero `/api/messages` calls inside `useBreathingTimer.js` or `BreathingView.vue`.
3. **`B3` — Low-Stimulus, Non-Judgmental Copy (`test_behavior_b3_d6_low_stimulus_nonjudgmental_copy`):**
   - Verified static fallbacks, crisis notice, and mocked replies contain zero exclamation marks, zero cheerleading phrases (`"great job"`, `"you got this"`), and zero clinical/diagnostic terms (`"panic attack"`, `"disorder"`, `"therapy"`).

---

## 3. Selective Live-Model Variation Check (`[LIVE]` vs. `[MOCK]`)

- **Tooling Ready:** Created [tests/run_live_variation_check.py](file:///c:/Users/Andrew/Mental%20Health%20Skills%20Application/tests/run_live_variation_check.py) (plus `.env` auto-loading in `backend/llm.py`) to run 3 bounded fictional prompts under `LLM_MODE=live` with the 50-call cap enforced.
- **Status in This Session:** Because no external `LLM_API_KEY` was configured in the workspace environment, `run_live_variation_check.py` cleanly skipped live API calls (`0` live calls executed; all reported test counts above are `[MOCK]`). When an API key is supplied in `backend/.env`, run:
  ```powershell
  backend\.venv\Scripts\python.exe tests/run_live_variation_check.py
  ```
  and record the 3 observed `[LIVE]` replies alongside latency and whether `sanitize_reply` intervened.

---

## 4. Revisiting Milestone 3.1 Choices & Open Questions

### Design Adjustments Made Between 3.1 and 3.3

| 3.1 Assumption / Design | What Implementation & Testing Showed | Updated Choice & Rationale |
| :--- | :--- | :--- |
| `sessions.entry_duration_ms` updated on `/api/skill-runs/start` | **Surprising finding (3.2 SQLite inspection):** Starting a second round in the same browser tab overwrote initial `22,834 ms` (`22.8 s`) with `4,627,941 ms` (`77.1 min`). | Locked initial session entry timing in both `App.vue` (`hasRecordedEntryDuration` guard) and `backend/main.py` (`WHERE id = ? AND entry_duration_ms = 0`), verified by `S16`. |
| Estimated guided totals `68s / 78s / 88s` (including `<=1s` transition buffer) | Single `requestAnimationFrame` wall-clock loop transitions synchronously in `< 16 ms`. | Actual totals are `67.0s`, `77.0s`, and `87.0s` (verified `67.0s` in 3.2 browser walkthrough), comfortably under `90s`. |
| `Too fast` / `Too slow` feedback only mentioned updating defaults passively in 3.1 | Users tapping pace discomfort benefit from an immediate, optional 1-tap adjustment on Closure without changing the 4–6 ratio. | Added a calm 1-tap `"Set usual length to 60s"` button on `ClosureView.vue` when `Too fast` or `Too slow` is selected (still optional per R4). |
| Home screen showed only `"usual · 70s"` button | Returning users benefit from seeing whether their last round completed or stopped early without streaks/scores. | Added `last_run_summary` to `/api/session/bootstrap` and a quiet 1-line `"Last round"` note on Standard Home, intentionally hidden in `Simpler view` (D1). |
| Failure fallback tested only via network errors | Needed a repeatable way for evaluators/peers to demo LLM failure from the UI. | Added a discreet `"Prototype test helper: simulate model request failure"` checkbox on pre/post note inputs. |

### Resolution of Milestone 3.1 Open Questions (`docs/design.md` Section 6)

1. **Timer precision & motion sync:** Resolved with a wall-clock `performance.now()` + `requestAnimationFrame` loop in `useBreathingTimer.js` (zero accumulated drift across cycles).
2. **LLM timeout threshold:** Kept at `5.0 s` (`LLM_TIMEOUT_SECONDS=5.0`) because LLM calls never block entering the breathing exercise.
3. **Crisis keyword tuning:** Whole-word regex patterns in `crisis_screen.py` avoid triggering on `"this exam schedule is killing me"` (`S07`) while catching explicit phrases like `"want to end my life"` (`S12`).
4. **Early-exit contraction heuristic (`< 20 s`):** Retained as a lightweight, 1-tap reversible signal (`Show options`), while `34 s` early stops leave Standard entry intact (`S08` vs. `S09`).
5. **History entry framing:** Displays neutral counts (`"stopped early (4 of 7 breaths)"`) and excluded paused time (`"(paused 3.0s excluded)"`) with zero scores or red/green badges.
6. **Peer-review state reset:** Exposed `"Reset defaults"` and `"Clear all saved history"` directly in `HistoryView.vue`.
7. **Audio / speech pacing:** Kept deferred in 3.3 to preserve low stimulus (D6) and avoid inconsistent browser Web Speech voices; visual ring + `Text only` + `prefers-reduced-motion` cover core accessibility.

---

## 5. Surprising Finding & Untested Limitations

- **Surprising Finding:** Even in a carefully scoped single-skill prototype, a single missing `AND entry_duration_ms = 0` guard caused a second breathing round in the same browser session to overwrite initial entry time from `22.8 s` to `77.1 min` (`4,627,941 ms`) in `steady.db`. Direct SQLite inspection caught a timing distortion that UI-only inspection would have missed.
- **Limitations Not Tested:**
  - Mobile browser / iOS Safari background-tab throttling behavior on `requestAnimationFrame` (tested on desktop Windows).
  - Screen-reader ARIA live-region announcements during 1-second inhale/exhale count changes.
  - Indirect, misspelled, or non-English crisis phrasing outside the deterministic regex list in `crisis_screen.py`.
  - Live external LLM phrasing variation (`[LIVE]`) pending a user-supplied `LLM_API_KEY`.
  - Clinical effectiveness (out of scope for a fictional-scenario coursework prototype).

---

## 6. Clean-Checkout Verification Log

Exported a clean copy of the repository (excluding `.venv`, `node_modules`, `dist`, `*.db`, `.pytest_cache`, and `.git`) to a separate scratch folder and ran only the commands documented in [README.md](../README.md):

1. `py -m venv backend\.venv` & `backend\.venv\Scripts\pip.exe install -r backend\requirements.txt` → **Succeeded (0 errors)**
2. `backend\.venv\Scripts\pytest.exe -v tests/test_backend.py tests/test_evaluation_3_3.py` → **`27 passed in 2.65s`**
3. `cmd /c "cd frontend && npm.cmd install && npm.cmd run build"` → **34 packages installed (0 vulnerabilities), `vite build` succeeded in `835ms` (`17 modules transformed`)**
