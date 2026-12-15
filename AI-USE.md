# AI-USE.md — AI Tool Disclosure & Curated Evidence Log

This document discloses all AI tools and models used to design, implement, evaluate, and document **Steady** across Milestones 3.1, 3.2, and 3.3, along with a curated, redacted log connecting selected prompts, code/documentation changes, observed tests or browser checks, and engineering decisions.

---

## 1. Tools, Models, and Roles

### Development Tools & Models Used
- **Agentic IDE / Coding Platform:** Google Antigravity (two-phase Plan–Execute workflow with local file editing, terminal execution, and subagent delegation).
- **Planning & Review Models:**
  - **Gemini 4 Neon (Medium):** Used during initial Milestone 3.1 planning to organize research deliverables and project layout.
  - **Gemini 4 Neon (High):** Used across Milestones 3.1, 3.2, and 3.3 for architecture design, safety-boundary reasoning, plan formulation, and failure/plan reviews.
- **Execution Model:** Antigravity's paired execution model used to write and refactor repository files, run `pytest`, `vite build`, and SQLite inspection commands, execute clean-checkout checks, and manage Git commits/pushes under approved plans.
- **Application Runtime Model (`Steady` Backend):** Steady's FastAPI backend defaults to `LLM_MODE=mock` (`backend/llm.py`) for deterministic automated tests, browser walkthroughs, and clean-checkout verification (`0` external live LLM API calls executed during automated runs; optional `LLM_MODE=live` helper `tests/run_live_variation_check.py` is capped at `<= 50` calls).

### Division of Responsibility
- **Student Decisions & Manual Verification:** Selected single-skill scope (4–6 paced breathing only), excluded unrequested experimental code in 3.1, questioned and reviewed the SQLite schema and LLM adapter boundary before approving implementation, executed the live manual browser walkthroughs (online and offline-backend states), reviewed milestone reports, and directed repository commits and disclosures.
- **AI Assistance:** Drafted structured design/safety documentation, scaffolded FastAPI/SQLite/Vue source files and automated `pytest` suites from approved plans, ran automated verification and clean-checkout checks, diagnosed the `entry_duration_ms` SQLite overwrite bug upon inspecting database rows, and implemented the agreed fixes.

---

## 2. Redaction & Privacy Statement

- **Credentials Removed:** A temporary GitHub personal access token used during initial Milestone 3.1 repository setup was redacted from logs/configs and never written into `.git/config`; subsequent pushes used the system Git Credential Manager.
- **Personal & Local Environment Details Removed:** Personal email addresses, account handles outside public repository URLs, and local OS user-profile directory paths have been omitted or normalized to repository-relative paths.
- **No Research-Participant or Third-Party Private Data:** All domain grounding came from the instructor-provided study summary (`R1`–`R4`, `D1`–`D6`). Every test case, browser walkthrough, and evaluation scenario used purely fictional scenarios.

---

## 3. Curated, Redacted Evidence Log

### Entry 1 — Milestone 3.1 Scope & Conceptual Reuse Decision
- **Prompt Summary:** Instructed the agent to drop the proposed small experiment, focus strictly on paced breathing (4–6), note that no prior coursework repository existed on disk, and execute the Milestone 3.1 design plan.
- **Changes Made:** Created `README.md`, `AGENTS.md`, `docs/design.md`, `docs/flows-and-wireframes.md`, `docs/model-and-safety.md`, `docs/data-model.md`, and `docs/ui-research.md`.
- **Verification / Observations:** Verified all 7 markdown files existed with zero code/experiment scaffolding, confirmed Mermaid diagrams (`flowchart TD`, `sequenceDiagram`, `erDiagram`) used valid syntax, and checked copy against `D6` (no exclamation marks, clinical diagnoses, or streaks).
- **Decision:** Kept the 4s inhale / 6s exhale skill intact with a deterministic `<= 90s` timing budget (`78s` estimated default) and documented earlier hotel-chatbot lessons honestly as conceptual architectural reuse rather than copied code.

### Entry 2 — Milestone 3.2 Architecture Review & Core Build
- **Prompt Summary:** Asked the agent to explain what the SQLite database is for and how the proposed LLM adapter works (including whether the app works without it), then approved Phases 1 and 2 of Milestone 3.2.
- **Changes Made:** Built `backend/` (`db.py`, `crisis_screen.py`, `llm.py`, `main.py`, `requirements.txt`, `.env.example`) and `frontend/` (`App.vue`, `api.js`, `style.css`, `composables/useBreathingTimer.js`, and 5 view/drawer components).
- **Verification / Observations:** Backend import and in-memory schema init printed `Backend OK`; `npm.cmd run build` succeeded in `834ms` (17 modules); subsequent `pytest -v tests/test_backend.py` passed `8/8` tests (`1.05s`).
- **Decision:** Kept breathing timers, pause tracking, exit controls, and the static `CrisisDrawer.vue` 100% deterministic on the client/backend so the app works even when the LLM or FastAPI backend is offline.

### Entry 3 — Failed & Revised Approach #1: Windows CLI Tooling (`python` / `npm.ps1`)
- **Failure / Blocker Observed:** Initial environment checks failed because bare `python` resolved to the Windows Store stub (`Python was not found`) and PowerShell `npm` failed with `PSSecurityException` (`npm.ps1 cannot be loaded because running scripts is disabled on this system`).
- **Revision:** Updated execution plans and `README.md` clean-checkout instructions to invoke Python 3.13 via `py` / `backend\.venv\Scripts\...` and Node via `npm.cmd`.
- **Verification / Decision:** Confirmed both `backend\.venv\Scripts\pytest.exe` and `cmd /c "cd frontend && npm.cmd run build"` ran cleanly in both the main workspace and the fresh Milestone 3.3 clean-checkout test.

### Entry 4 — Failed & Revised Approach #2: Automated Browser MCP Unavailable → Manual Walkthrough
- **Failure / Blocker Observed:** During Milestone 3.2 Phase 3, delegating browser verification to the `browser` subagent failed because `chrome_devtools` could not find `DevToolsActivePort` (`ENOENT` — Chrome remote debugging was not enabled).
- **Revision:** Stopped the temporary `uvicorn` and `vite` background servers, reported the exact blocker, and pivoted to a structured manual browser walkthrough (`Steps A–G`) led step-by-step on `http://127.0.0.1:5173/`.
- **Decision:** Paired manual browser verification directly with backend SQLite inspection (`backend/steady.db`) and server logs rather than relying on automated headless checks alone.

### Entry 5 — Failed & Revised Approach #3: Incomplete First SQLite Snapshot Caught Before Wrapping Up
- **Failure / Observation:** Before stopping `uvicorn` for the offline-backend test, direct inspection of `backend/steady.db` and `uvicorn` logs showed only 4 requests had hit FastAPI (`1` early-exit run of `4` of `7` cycles at `52.3s`, `0` rows in `messages`, `0` rows in `feedback`, and `crisis_opened = 0`).
- **Revision:** Execution paused via `enter_plan_mode` rather than assuming all walkthrough steps were in SQLite; the student executed the remaining 4 browser steps (`mock` pre-note, simulated `fallback` failure, full 6-cycle completion at `67.0s` + `Helpful` feedback + post-note, and fictional crisis phrase `I want to end my life`), followed by stopping `uvicorn` for the offline-backend check.
- **Verification:** Re-inspecting `backend/steady.db` confirmed `sessions` (`crisis_opened = 1`), `skill_runs` (`stopped_early` at `52,282 ms` and `completed` at `67,000 ms <= 90,000 ms`), `messages` (`8` rows across `mock`, `fallback`, and `crisis_screen`), `feedback` (`helpful`), and `derived_defaults` (`usual_cycles = 6`).

### Entry 6 — Failed & Revised Approach #4: Multi-Run `entry_duration_ms` Overwrite Bug
- **Failure / Surprising Finding:** In the Milestone 3.2 SQLite dump above, starting a second breathing round inside the same long-lived browser session overwrote `sessions.entry_duration_ms` from `22,834 ms` (`22.8s`) to `4,627,941 ms` (`77.1 min`), corrupting R1's separate entry-time measurement.
- **Changes Made (Milestone 3.3):** Added a dual-layer guard—`WHERE id = ? AND entry_duration_ms = 0` in `backend/main.py` (`start_skill_run`) and `hasRecordedEntryDuration` in `frontend/src/App.vue` (`startBreathing`)—alongside `last_run_summary` home continuity, 1-tap `Set usual length to 60s` pace adjustment on Closure, and 16 fictional scenarios + 3 behavior checks (`tests/test_evaluation_3_3.py`).
- **Verification / Decision:** Scenario `S16` explicitly tests two runs in one session (`4200 ms` followed by `950000 ms`) and confirms `4200` is preserved; full suite passed `27/27` (`2.25s` main repo; `27 passed in 2.65s` and `vite build` in `835ms` from a fresh clean-checkout export).
