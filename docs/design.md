# Steady — Design Proposal & Research Grounding

**Milestone 3.1 · Paced Breathing (4–6) Coursework Prototype**

> **Coursework Prototype Disclaimer:** Steady is a coursework software prototype designed around research findings from a study of digital skills support. It is not a medical device or clinical tool, does not diagnose or provide therapy, and is not monitored. All evaluation uses fictional scenarios only.

---

## 1. Application Proposal & Scope

Steady is a low-stimulus digital skills application focused on a single atomic skill: **paced breathing (4–6)**—inhaling for 4 seconds and exhaling for 6 seconds over a guided sequence lasting under 90 seconds.

### Why Focus on Paced Breathing (4–6)

Focusing deeply on paced breathing (4–6) for Milestone 3.1/3.2 aligns directly with the strongest patterns in the study corpus (15 patients, 13 clinicians, 15 prototype evaluation sessions, 150 participant–task combinations):

1. **Lowest Emotional Cost (D3 — 148 mentions):** D3 was the most-evidenced code across every participant and concentrated heavily on breathing and grounding. Unlike cognitive reframing or open-ended disclosure, 4–6 paced breathing requires **zero typing**, **zero emotional disclosure**, and **minimal reading** during distress.
2. **One Atomic Skill at a Time (D2 — 100 mentions):** Focusing on one coherent skill eliminates skill-library menus and dashboards, allowing the interface to carry the user through one calm action per screen.
3. **Strict Pacing & Short Duration (R1 — 38 mentions):** Paced breathing has an explicit physical cadence (4s inhale, 6s exhale) where interface motion and timing directly carry the cognitive load rather than forcing the user to count in their head or read instructions continuously.

*(Note: As stated in the study summary, mention counts reflect how often themes surfaced across participant–task evaluations, not measures of clinical effectiveness.)*

### Keeping the Skill Intact

- The **4-second inhale / 6-second exhale** rhythm is owned deterministically by the frontend timer and never modified by user prompts or LLM output.
- The language model **cannot** invent therapeutic advice, add unrequested coping steps, or lengthen the exercise beyond 90 seconds.
- Future milestones could extend the same atomic skill-runner pattern to other study skills (such as STOP), but Milestone 3.1–3.2 prioritizes getting the single core experience, safety architecture, and history personalization right.

---

## 2. Timing Budget & Measurement Plan (R1)

Requirement **R1** found that ~60 seconds felt comfortable while exercises exceeding 90–100 seconds lost user attention. Steady's guided sequence is engineered to sit comfortably inside the **60–90 second** window and never exceed **90 seconds** at its intended pace.

### Guided Exercise Breakdown (Default: 7 Cycles)

| Phase | Step | Planned Duration | Owner |
| :--- | :--- | :--- | :--- |
| 1. First instruction | Settle-in prompt (`"Find a comfortable position. Breathe at your own pace if you need to pause."`) | `4.0 s` | Frontend static copy |
| 2. Guided breathing | **7 cycles × 10 s** (`4.0 s` Inhale + `6.0 s` Exhale) | `70.0 s` | Frontend deterministic timer |
| 3. Final planned step | Gentle closing cue (`"Last exhale. Take a moment before moving on."`) | `3.0 s` | Frontend static copy |
| 4. Transition overhead | State/render transition buffer | `≤ 1.0 s` | Frontend |
| **Total Guided Duration** | **Measured from first instruction to final planned step** | **`78.0 s` (≤ 90 s)** | **Zero LLM calls in loop** |

### User-Selectable Presets (All ≤ 90 s)

- **Shorter preset (6 cycles):** `4 s + (6 × 10 s) + 3 s + ≤1 s` = **`68.0 s`** total guided duration (60 s active breathing).
- **Usual default (7 cycles):** `4 s + (7 × 10 s) + 3 s + ≤1 s` = **`78.0 s`** total guided duration (70 s active breathing).
- **Longer preset (8 cycles, maximum allowed):** `4 s + (8 × 10 s) + 3 s + ≤1 s` = **`88.0 s`** total guided duration (80 s active breathing).

### Explicit Measurement Boundaries & Assumptions

1. **Zero LLM Latency Inside Guided Exercise:** Because optional LLM interactions happen strictly *before* starting or *after* finishing/stopping, variable model latency (`0.5–5 s`) never inflates the guided breathing timer.
2. **Entry & Setup Time Reported Separately:** Time from session start until tapping `Start 4–6 breathing` (including reading the disclaimer or typing an optional pre-check note) is tracked separately as `entry_duration_ms`. Assumption: typical entry takes `0–15 s` with 1-tap start (`~2–4 s`) or brief optional note (`~10–15 s`).
3. **Excluded Time:** User-chosen pauses (`paused_duration_ms`) and time spent inside the `Crisis support` drawer are recorded separately and excluded from the 90-second guided pacing measure.
4. **No Forced Exit at Timer End:** When the final planned step finishes at ~78 s, the screen transitions calmly to the closure state—or lets the user stay resting—without locking them out or forcing an abrupt redirect.

---

## 3. Research Traceability Matrix (R1–R4, D1–D6)

| Code | Study Finding | Specific Design Decision in Steady | Verification Target (3.2 / 3.3) |
| :--- | :--- | :--- | :--- |
| **R1** | Skills longer than 90–100 s lose people (38 mentions) | Guided sequence defaults to `78 s` (7 cycles); presets hard-clamped to `6–8` cycles (`68–88 s`); zero LLM calls inside the active timer. | Automated & browser timing check confirming `guided_duration_ms ≤ 90,000`. |
| **R2** | Crisis access must be frictionless (30 mentions, all 15 participants) | Global `Crisis support` button in the fixed top header opens a static client-side drawer in 1 click from every screen, zero navigation required. | Behavior check confirming 1-click access from Home, Active Breathing, Closure, History, and Backend-Down states. |
| **R3** | Permission architecture — user must be allowed to stop (39 mentions, all 15) | Always-visible `Stop and leave` button during breathing; immediate exit with zero confirmation dialogs; neutral closure copy (`"Stopped after 3 breaths. That is completely fine."`). | Scenario tests interrupting at 10 s and 40 s; verify zero modals, zero penalties, and accurate `stopped_early` persistence. |
| **R4** | User controls their own journey (68 mentions) | App offers defaults (`"Start 4–6 breathing (usual · 70s)"`) without auto-starting; alternatives (`Shorter · 60s`, `Simpler view`, `Text only`) remain visible; contraction always has a 1-tap `Show options` override. | Scenario tests verifying user can override defaults, switch cues, pause/resume, or decline reflection/feedback. |
| **D1** | Progressive interface contraction (54 mentions) | Interface contracts cleanly upon entering the active exercise, via explicit `Simpler view` toggle, or via a transparent, overridable heuristic (`< 20 s` prior early exit). Crisis and Stop controls never contract. | Verify Home contracts on `Simpler view` / prior `< 20 s` exit and restores cleanly on `Show options`. |
| **D2** | One atomic skill at a time (100 mentions, all 15) | Single-skill focus; active screen displays only the 4–6 breathing cue, cycle count (`Breath 3 of 7`), `Pause`, `Stop and leave`, and `Crisis support`. | UI inspection confirming no menus, dashboards, or multi-step distractions on active screens. |
| **D3** | Minimize emotional cost (148 mentions, all 15) | Zero mandatory typing, zero onboarding forms, zero probing emotional questions; pre-check, feedback, and post-reflection are all 1-tap skippable. | Walkthrough verifying full skill completion with zero typed characters and zero forced prompts. |
| **D4** | Persistently visible safety (31 mentions) | `Crisis support` lives in the root app shell outside route transitions and exercises, keeping identical placement and visibility across every state. | Visual/DOM check across every route and modal state confirming persistent visibility. |
| **D5** | Personalization without configuration burden (49 mentions) | SQLite `derived_defaults` learns `usual_cycles`, `usual_cue_mode`, and `prefer_contracted_entry` implicitly from completed runs, cue toggles, and 1-tap pace feedback—no settings form. | Integration check showing a completed 6-cycle `text_only` run updates `"Start 4–6 breathing (usual · 60s)"` on next visit. |
| **D6** | Low-stimulus, non-judgmental language & UI (97 mentions, all 15) | Muted warm stone/slate/sage palette; soft CSS scale/opacity pacing respecting `prefers-reduced-motion`; plain, non-clinical, non-cheerful copy (no `!`, no streaks, no scores). | Copy audit and prompt-output checks across mocked and live scenarios. |

---

## 4. Core Design Tensions, Alternatives & Trade-offs

### Tension A: Personalization (D5) vs. User Control (R4) vs. Emotional Cost (D3)

- **Design Approach:** Steady uses **implicit, transparent defaults** stored in SQLite (`derived_defaults`). If the user completed a 6-cycle run or switched to `Text only` last time, the next visit surfaces `"Start 4–6 breathing (usual · 60s)"` as a single primary tap while keeping `Standard · 70s` and `Show options` visible nearby.
- **Alternatives Considered:**
  1. *Upfront onboarding preferences form* — Rejected because asking users to configure breathing counts or distress levels upfront adds cognitive effort (violates D3 and D5).
  2. *Silent automatic adaptation / auto-starting the exercise* — Rejected because taking away choice or starting a timer unprompted violates user autonomy (R4).
- **What We Gain vs. What We Give Up:**
  - *Gain:* One-tap re-entry tailored to observed behavior, zero configuration dialogs, and full transparency (`"What Steady remembers"` in History with one-click reset).
  - *Give Up:* Users cannot configure arbitrary custom inhale/exhale ratios (e.g., 5–7 or box breathing) or receive scheduled reminders—keeping the 4–6 protocol intact and the UI minimal.

### Tension B: Progressive Interface Contraction (D1) Without Clinical Distress Detection

The study notes that D1 does not establish how a system knows distress has risen or exactly what should contract. **Steady explicitly does not attempt clinical distress detection.**

- **Information the App Actually Has (Non-Clinical Signals):**
  1. *Active-exercise state:* Entering the breathing exercise automatically contracts the UI to the single atomic cue + `Pause` / `Stop and leave` / `Crisis support`.
  2. *Explicit user signal:* Tapping `Simpler view` on the Home screen contracts the landing page to a single `"Start 4–6 breathing"` button plus `"Show options"` and `"Crisis support"`.
  3. *Lightweight behavioral proxy:* If the user's most recent skill run stopped very early (`< 20 seconds`), the next entry defaults to `Simpler view` so the screen offers less to read.
- **Assumptions & Limits:** Stopping in `< 20 seconds` does **not** prove heightened distress—the user may simply have been interrupted, testing the app, or distracted.
- **How the User Can Correct It (R4):** Every contracted entry view displays a calm, visible `"Show options"` link that immediately restores the full Standard Calm entry view and clears the contracted default.
- **What Never Contracts:** `Crisis support` (R2/D4) and `Stop and leave` (R3) never disappear or shrink during contraction.

### Tension C: Low-Stimulus Visuals & Copy (D6) vs. Persistent Safety Visibility (D4/R2)

- **Design Approach:** Steady uses a muted neutral palette (warm off-white `#F7F6F2`, soft slate text `#2E3538`, muted sage breathing circle `#7A9488`, no saturated blues/reds or celebratory confetti). The `Crisis support` button uses a calm, high-contrast bordered pill (`#4A3B3B` text on `#EFECE6` with clear label `"Crisis support"`) pinned in the top-right header—unmistakably readable without looking like a flashing emergency siren that increases arousal.
- **Copy Discipline:** All deterministic strings and LLM system prompts forbid clinical labels (`"anxiety attack"`, `"symptom"`), diagnostic framing, exclamation marks, and condescending cheerleading (`"Amazing job!"`, `"You got this!"`).

### Tension D: Where the LLM Contributes vs. Where the App Owns Control

As learned in the hotel chatbot assignment, relying on a system prompt for core workflow guarantees is brittle. In Steady:
- **Deterministic code** owns pacing, timing, state transitions, SQLite persistence, crisis resources, and crisis keyword pre-screening.
- **The LLM** contributes only optional, brief (2–3 sentences), non-judgmental conversational warmth when the user *chooses* to write an optional note before starting or after finishing (see [model-and-safety.md](model-and-safety.md)).

---

## 5. Conceptual Reuse from Earlier Coursework

Because this repository begins clean with no prior files on disk, reuse is strictly **architectural and conceptual**:
- **Local Full-Stack Pattern:** Vue 3 (Vite) + FastAPI + SQLite on `localhost` for fast inspection and clean-checkout reproducibility.
- **Prompt-vs-App Separation (Hotel Chatbot Lesson):** Keeping hard business/safety rules in Python/Vue state machines rather than hoping the LLM obeys instructions.
- **Persistence Pattern:** Saving structured session/run records alongside conversation messages for user-facing review.
- **Mocked-First Evaluation Pattern:** Using deterministic mocked LLM fixtures as the default test mode and reserving bounded live-model calls for targeted variation checks.

---

## 6. Open Questions to Resolve in Milestone 3.2

1. **Timer Precision & Motion Sync:** Should the 4s/6s visual ring rely on CSS transitions driven by a single `requestAnimationFrame` timestamp loop so browser tab throttling or slight frame drops do not accumulate drift across 7 cycles?
2. **LLM Timeout Threshold:** Is a `5-second` timeout optimal for optional pre/post LLM responses before falling back to calm static copy, or does `4 seconds` feel more responsive on entry?
3. **Crisis Keyword Tuning:** How do we balance deterministic crisis-keyword matching so explicit crisis phrases trigger immediate static resources without misfiring on harmless everyday idioms (e.g., `"this exam is killing me"`)?
4. **Early-Exit Contraction Threshold:** Does triggering `Simpler view` after a `< 20 s` stop feel supportive in fictional walkthroughs, or should it only trigger after explicit `Simpler view` selection or two consecutive quick exits?
5. **History Entry Framing:** When showing `stopped early` runs in Saved History, what phrasing is clearest for review while feeling completely non-judgmental (D6)?
6. **Resetting State for Peer Review:** Should the UI expose a single `"Clear history & reset defaults"` action in History so peers testing on `localhost` can inspect personalization without deleting the SQLite file manually?
7. **Audio / Speech Pacing (Deferred):** We intentionally exclude Web Speech API voice cues in 3.1/3.2 due to browser voice inconsistencies and stimulus concerns (D6); revisit in 3.3 only if text-only + visual ring proves insufficient.
