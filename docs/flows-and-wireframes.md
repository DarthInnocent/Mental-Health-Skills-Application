# Steady — User Flows & Low-Fidelity Wireframes

This document defines the end-to-end user journey, timing boundaries, and low-fidelity screen layouts for **Steady**. Every UI state maintains persistent crisis access (R2, D4), immediate permission to stop (R3), one atomic focus per screen (D2), and low-stimulus language (D6).

---

## 1. End-to-End User Journey Flow

```mermaid
flowchart TD
    A["App Launch (Coursework Prototype Notice)"] --> B{"Entry View Mode"}
    B -- "Standard Calm (default)" --> C["Home: Standard Entry (Usual Preset + Options + Optional Note)"]
    B -- "Simpler View (toggled or <20s prior stop)" --> D["Home: Contracted Entry (Single Start Button + Show Options)"]
    D -- "Tap Show options" --> C

    C -- "Optional note submitted" --> E["Backend Crisis Pre-Screen"]
    E -- "Explicit crisis pattern matched" --> K["Persistent Crisis Support Drawer (Static Resources)"]
    E -- "Safe input (Mock/Live LLM or Fallback)" --> F["Calm 2-Sentence Acknowledgement (Non-Blocking)"]
    F --> G["Active 4-6 Breathing (Settle 4s -> 4s Inhale / 6s Exhale x N -> Close 3s)"]

    C -- "Tap Start (0 typing)" --> G
    D -- "Tap Start (0 typing)" --> G

    G -- "Tap Pause" --> H["Paused State (Timer Stopped, Excluded from 90s)"]
    H -- "Tap Resume" --> G
    H -- "Tap Stop and leave" --> I["Closure Screen (Neutral Early-Exit Copy)"]

    G -- "Tap Stop and leave (No Modal)" --> I
    G -- "Final Closing Step Complete" --> J["Closure Screen (Neutral Completion Copy)"]

    I --> L["Optional 1-Tap Feedback / Optional Reflection / Done"]
    J --> L
    L -- "Do another round" --> G
    L -- "View history" --> M["Saved History & Transparent Defaults"]
    M -- "Back to home" --> B

    A -. "1-Click Anytime" .-> K
    C -. "1-Click Anytime" .-> K
    D -. "1-Click Anytime" .-> K
    F -. "1-Click Anytime" .-> K
    G -. "1-Click Anytime" .-> K
    H -. "1-Click Anytime" .-> K
    I -. "1-Click Anytime" .-> K
    J -. "1-Click Anytime" .-> K
    M -. "1-Click Anytime" .-> K
    K -- "Return to app" --> B
```

---

## 2. Timing & System Sequence Diagram

This sequence diagram separates **entry/setup time** (`entry_duration_ms`) from **guided exercise time** (`guided_duration_ms ≤ 90,000 ms`), and shows that the LLM is never called during the active 4–6 breathing loop.

```mermaid
sequenceDiagram
    actor User
    participant UI as Vue Frontend (Deterministic)
    participant API as FastAPI + SQLite
    participant LLM as LLM Adapter (Mock or Live <=50)

    Note over User,UI: Phase A - Entry and Setup (Measured separately as entry_duration_ms)
    User->>UI: Open Steady
    UI->>API: GET /api/session/bootstrap
    API-->>UI: derived_defaults (usual_cycles, cue_mode, prefer_contracted)

    opt User types optional brief note before starting
        User->>UI: Submit optional pre-check note
        UI->>API: POST /api/messages (phase="pre_exercise_ack")
        API->>API: Run deterministic crisis keyword screen
        alt Crisis pattern matched
            API-->>UI: Static coursework notice + open_crisis_drawer=true
            UI->>User: Open Crisis Support Drawer immediately
        else Safe input
            API->>LLM: Generate brief calm acknowledgement (5s timeout)
            alt LLM succeeds
                LLM-->>API: 1-2 neutral sentences
            else Timeout, error, or 50-call cap reached
                API->>API: Select deterministic static fallback
            end
            API-->>UI: Persist message & return calm acknowledgement
        end
    end

    Note over User,UI: Phase B - Active 4-6 Guided Exercise (guided_duration_ms <= 90s, ZERO LLM calls)
    User->>UI: Tap Start 4-6 breathing
    UI->>API: POST /api/skill-runs/start
    UI->>User: Settle cue (4s) -> N x (Inhale 4s / Exhale 6s) -> Closing cue (3s)

    opt User pauses or opens Crisis Support
        User->>UI: Tap Pause or Crisis support
        UI->>UI: Freeze breathing timer & accumulate paused_duration_ms
        Note right of UI: Pause and crisis time excluded from guided_duration_ms
    end

    alt User taps Stop and leave anytime
        UI->>API: POST /api/skill-runs/{id}/finish (status="stopped_early")
        UI->>User: Show neutral early-exit closure (zero confirmation dialog)
    else User completes final closing cue
        UI->>API: POST /api/skill-runs/{id}/finish (status="completed")
        UI->>User: Show neutral completion closure (no forced redirect)
    end

    Note over User,UI: Phase C - Optional Closure Reflection & Feedback (D3: 1-tap skippable)
    opt User taps feedback or sends post-exercise reflection
        User->>UI: Tap Helpful/Neutral/Pace or submit optional note
        UI->>API: Save feedback & update derived_defaults (or post_exercise_reflect)
    end
```

---

## 3. Low-Fidelity Screen Wireframes

All screen copy is intentionally plain, calm, non-clinical, and free of exclamation marks or gamified praise (D6).

### Screen 1: Home / Entry — Standard Calm Mode

```text
+------------------------------------------------------------------------+
| Steady                                               [ Crisis support ]|
| Coursework prototype · Not therapy or monitored support                |
+------------------------------------------------------------------------+
|                                                                        |
|  Paced breathing (4-6)                                                 |
|  Inhale for 4 seconds, exhale for 6 seconds. About 70 seconds total.   |
|                                                                        |
|  +------------------------------------------------------------------+  |
|  |  Start 4-6 breathing (usual · 70s)                               |  |
|  +------------------------------------------------------------------+  |
|                                                                        |
|  Other options:  [ Shorter · 60s ]   [ Longer · 80s ]                  |
|                  [ Text only cue ]   [ Simpler view ]   [ History ]    |
|                                                                        |
|  --------------------------------------------------------------------  |
|  Optional: a few words on how things feel right now (you can skip)     |
|  +--------------------------------------------------+ +--------------+ |
|  | Type a short note, or leave blank...             | | Send         | |
|  +--------------------------------------------------+ +--------------+ |
|  [LLM or static calm reply appears here, max 2-3 sentences]            |
|                                                                        |
+------------------------------------------------------------------------+
```

### Screen 2: Home / Entry — Contracted "Simpler View" (D1)

Shown when the user taps `Simpler view` or when the prior run stopped in `< 20 seconds` (always reversible via `Show options`).

```text
+------------------------------------------------------------------------+
| Steady                         [ Show options ]      [ Crisis support ]|
+------------------------------------------------------------------------+
|                                                                        |
|                                                                        |
|                    Paced breathing (4-6)                               |
|                    Inhale 4 · Exhale 6 · about 70s                     |
|                                                                        |
|             +------------------------------------------+               |
|             |       Start 4-6 breathing                |               |
|             +------------------------------------------+               |
|                                                                        |
|                                                                        |
+------------------------------------------------------------------------+
```

### Screen 3: Active 4–6 Breathing Screen (D2 Atomic Focus)

No navigation menus, no chat box, and no distraction. `Crisis support` and `Stop and leave` remain visible throughout.

```text
+------------------------------------------------------------------------+
| Steady               [ Switch to text only ]         [ Crisis support ]|
+------------------------------------------------------------------------+
|                                                                        |
|                          Breath 3 of 7                                 |
|                                                                        |
|                            . - - - .                                   |
|                         /             \                                |
|                        |   Exhale · 4  |   (soft sage circle gently    |
|                         \             /     contracts over 6 seconds;  |
|                            ' - - - '        static text if reduced     |
|                                             motion or Text only)       |
|                                                                        |
|                     4s in · 6s out · ~40s left                         |
|                                                                        |
|            [ Pause ]                       [ Stop and leave ]          |
|                                                                        |
+------------------------------------------------------------------------+
```

- **Pause state:** Replaces `Pause` with `Resume`, dims the ring gently, freezes the guided timer, and prints `"Paused. Take your time, or stop whenever you want."`
- **Stop and leave:** Immediately ends the exercise (zero confirmation modal) and transitions to Screen 4 with neutral early-exit phrasing.

### Screen 4: Post-Exercise / Early-Exit Closure Screen

```text
+------------------------------------------------------------------------+
| Steady                                               [ Crisis support ]|
+------------------------------------------------------------------------+
|                                                                        |
|  You finished 7 breaths.                                               |
|  (or if stopped early: "Stopped after 3 breaths. That is completely    |
|   fine.")                                                              |
|                                                                        |
|  Optional: how did the pace feel?                                      |
|  [ Helpful ]   [ Neutral ]   [ Too fast ]   [ Too slow ]   [ Skip ]    |
|                                                                        |
|  Optional: anything you want to note about the exercise?               |
|  +--------------------------------------------------+ +--------------+ |
|  | Optional short note...                           | | Send         | |
|  +--------------------------------------------------+ +--------------+ |
|                                                                        |
|  [ Do another round ]          [ Back to home ]      [ View history ]  |
|                                                                        |
+------------------------------------------------------------------------+
```

### Screen 5: Persistent Crisis Support Drawer (R2, D4)

Bundled statically in the frontend so it opens cleanly from any screen—even if FastAPI is unreachable or an LLM request fails.

```text
+------------------------------------------------------------------------+
| Steady                                          [ Close / Return ]     |
+------------------------------------------------------------------------+
|  CRISIS SUPPORT                                                        |
|                                                                        |
|  Steady is a coursework prototype and is not monitored. If you are in  |
|  distress or need immediate support, please reach out directly:        |
|                                                                        |
|  * 988 Suicide & Crisis Lifeline (US & Canada)                         |
|    Call or text 988 · Available 24/7, free and confidential            |
|                                                                        |
|  * Crisis Text Line                                                    |
|    Text HOME to 741741 · Free 24/7 support by text                     |
|                                                                        |
|  * Emergency Services                                                  |
|    Call 911 (or your local emergency number) or go to the nearest      |
|    emergency room.                                                     |
|                                                                        |
|  [ Return to app ]                                                     |
+------------------------------------------------------------------------+
```

### Screen 6: Saved History & Transparent Defaults View

Calm chronological log with zero streaks, scores, or red/green performance judgments (D6).

```text
+------------------------------------------------------------------------+
| Steady               [ Back to home ]                [ Crisis support ]|
+------------------------------------------------------------------------+
|  Saved History                                                         |
|                                                                        |
|  Dec 14, 2026 · 9:14 PM                                                |
|  4-6 breathing · 78s guided · completed · feedback: helpful            |
|  > Note: "Felt tight after a long meeting."                            |
|  > Steady (mock): "Taking a minute to slow your breath is a reasonable |
|    place to start. You can stop at any point."                         |
|                                                                        |
|  Dec 14, 2026 · 8:42 PM                                                |
|  4-6 breathing · 24s guided · stopped early (2 of 7 breaths)           |
|                                                                        |
|  --------------------------------------------------------------------  |
|  What Steady remembers                                                 |
|  * Usual length: 7 breaths (~70s)                                      |
|  * Cue style: Visual circle + text                                     |
|  * Entry view: Standard                                                |
|                                                                        |
|  [ Reset defaults ]                      [ Clear all saved history ]   |
+------------------------------------------------------------------------+
```
