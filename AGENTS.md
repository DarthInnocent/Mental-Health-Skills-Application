# AGENTS.md — Engineering & Safety Guide

This file defines the non-negotiable architectural boundaries, research invariants, and testing rules for agents working on **Steady** (Milestones 3.2 and 3.3).

---

## 1. Tech Stack & Localhost Conventions

- **Frontend:** Vue 3 + Vite (`localhost`)
- **Backend:** FastAPI (`localhost`)
- **Database:** SQLite (local file, initialized automatically on startup if missing)
- **Clean Checkout Rule:** Starting from a fresh clone using only the commands documented in `README.md` must work without manual database surgery or hidden environment setup.
- **No Unsolicited Scope Expansion:** Keep the core skill focused on **paced breathing (4–6)** unless explicitly expanded in future milestones. Keep the 4-second inhale / 6-second exhale sequence intact.

---

## 2. Deterministic App vs. LLM Boundaries

Never delegate state, timing, persistence, or safety routing to a language model prompt.

| Concern | Owner | Rule |
| :--- | :--- | :--- |
| 4–6 breathing sequence & timers | **Frontend (Deterministic)** | Strict 4s inhale / 6s exhale per cycle; zero LLM calls during active breathing. |
| Guided duration budget (≤ 90s) | **App (Deterministic)** | Cycle presets hard-clamped to `6`, `7`, or `8` cycles (68s, 78s, 88s total guided time). |
| Pause & immediate exit ("Stop and leave") | **Frontend (Deterministic)** | Always visible during exercise; zero confirmation dialogs; zero guilt messaging. |
| Crisis support drawer & resource text | **Frontend Static Bundle** | Mounted globally in root layout; opens in 1 click even if backend and LLM are offline. |
| Crisis keyword pre-screen | **Backend (Deterministic)** | Runs before any LLM call; returns calm static notice + surfaces crisis drawer without calling the LLM. |
| Session, skill run, message, feedback storage | **Backend + SQLite** | All timestamps, durations, completion/early-exit status, and defaults stored deterministically. |
| Optional pre-exercise / post-exercise phrasing | **LLM (Bounded)** | Optional short (2–3 sentences), low-stimulus, non-judgmental reflection only; deterministic static fallback on timeout/error. |

---

## 3. Research Invariants Checklist (R1–R4, D1–D6)

Every implementation change in 3.2 and 3.3 must preserve these invariants:

- **R1 (≤ 90s guided duration):** Measure `guided_duration_ms` from first exercise instruction to final planned step (including UI transition delays). Report `entry_duration_ms` separately. Exclude `paused_duration_ms` and time spent in the Crisis Support drawer. Never force-exit or lock the screen when the timer completes.
- **R2 (Frictionless crisis access):** The `Crisis support` button must be reachable in 1 click from every screen and state, requiring zero navigation.
- **R3 (Permission to stop):** `Stop and leave` must work immediately with no confirmation modal, no penalty, and neutral closure copy (`"Stopped after N breaths. That is completely fine."`).
- **R4 (User control):** Personalization suggests defaults (`"Start 4–6 breathing (usual · 70s)"`) rather than auto-starting or hiding alternatives. Contracted UI ("Simpler view") always keeps a 1-tap `"Show options"` override.
- **D1 (Progressive contraction):** Contract UI deterministically when entering the active exercise, when `"Simpler view"` is toggled, or when the lightweight early-exit heuristic triggers (always overridable). Never claim clinical distress detection.
- **D2 (One atomic skill at a time):** One primary action per screen—no dashboard, skill library, or multi-panel clutter during an exercise.
- **D3 (Minimize emotional cost):** Typing, reflection, and feedback are strictly optional and skippable in 1 tap. Never ask probing emotional questions.
- **D4 (Persistently visible safety):** Mount the `Crisis support` trigger outside router views/overlays so it remains visible inside the active exercise, closure screen, history view, and error states.
- **D5 (Personalization without config burden):** Derive `derived_defaults` solely from observed `skill_runs`, cue toggles, and optional 1-tap feedback—no settings questionnaires. Provide `"Reset defaults"` and `"Clear history"` in History.
- **D6 (Low-stimulus, non-judgmental language & UI):**
  - **Tone:** Plain, calm, direct. No clinical/diagnostic terms, no cheerful praise (`"Great job!"`), no exclamation marks, no guilt-inducing streaks or scores.
  - **Visuals:** Muted neutral palette, soft eased motion respecting `prefers-reduced-motion: reduce`, and a `"Text only"` cue alternative.

---

## 4. Safety & Responsible Testing Rules

1. **Coursework Framing:** UI and docs must accurately describe Steady as an unmonitored coursework prototype—never therapy, diagnosis, or live support.
2. **Fictional Scenarios Only:** Never test with real people in distress or deploy/share the app as a support resource.
3. **Mocked-First Testing:**
   - Automated tests and peer testing must default to the **mocked LLM provider** (`LLM_MODE=mock`).
   - When live model testing is enabled (`LLM_MODE=live`), enforce a hard backend session cap of **50 live calls**. Once 50 calls are reached, automatically revert to mocked responses and record `model_mode = 'mock_cap_fallback'` (or equivalent) clearly.
   - Always label mocked vs. live test results separately in evaluation reports.

---

## 5. Documentation Hygiene

- If implementation or testing in Milestones 3.2 or 3.3 changes any assumption, threshold, schema column, or UI flow designed in 3.1, record both the updated design and the reason for the change in `docs/` (this directly supports Milestone 3.3's requirement to revisit 3.1 choices).
