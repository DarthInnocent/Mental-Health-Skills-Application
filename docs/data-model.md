# Steady — Data Model, Persistence & Personalization

Steady uses **SQLite** on `localhost` to store sessions, guided breathing runs, optional conversation turns, lightweight feedback, and derived personalization defaults. Consistent with **D3 (minimize emotional cost)** and **D5 (personalization without configuration burden)**, Steady stores only operational data needed for continuity, timing verification (R1), and implicit defaults—avoiding clinical profiling or invasive tracking.

---

## 1. Entity-Relationship Diagram

```mermaid
erDiagram
    sessions ||--o{ skill_runs : "contains"
    sessions ||--o{ messages : "logs"
    skill_runs ||--o| feedback : "receives"

    sessions {
        TEXT id PK
        TEXT created_at
        TEXT ended_at
        TEXT entry_mode
        INTEGER entry_duration_ms
        INTEGER crisis_opened
    }

    skill_runs {
        TEXT id PK
        TEXT session_id FK
        TEXT skill_type
        INTEGER planned_cycles
        INTEGER completed_cycles
        TEXT status
        TEXT started_at
        TEXT ended_at
        INTEGER guided_duration_ms
        INTEGER paused_duration_ms
        TEXT cue_mode
    }

    messages {
        TEXT id PK
        TEXT session_id FK
        TEXT role
        TEXT phase
        TEXT content
        TEXT model_mode
        INTEGER crisis_flagged
        INTEGER latency_ms
        TEXT created_at
    }

    feedback {
        TEXT id PK
        TEXT skill_run_id FK
        TEXT helpfulness
        TEXT pace_feel
        TEXT created_at
    }

    derived_defaults {
        INTEGER id PK
        INTEGER usual_cycles
        TEXT usual_cue_mode
        INTEGER prefer_contracted_entry
        TEXT updated_at
    }
```

---

## 2. SQLite Schema (`CREATE TABLE` DDL)

```sql
PRAGMA foreign_keys = ON;

-- One browser visit / interaction window
CREATE TABLE IF NOT EXISTS sessions (
    id TEXT PRIMARY KEY,                          -- UUID v4
    created_at TEXT NOT NULL,                     -- ISO-8601 UTC timestamp
    ended_at TEXT,                                -- Nullable until closed/completed
    entry_mode TEXT NOT NULL DEFAULT 'standard'   -- 'standard' | 'simpler'
        CHECK (entry_mode IN ('standard', 'simpler')),
    entry_duration_ms INTEGER NOT NULL DEFAULT 0, -- Entry/setup time measured separately from R1
    crisis_opened INTEGER NOT NULL DEFAULT 0      -- 1 if user opened Crisis Support drawer
        CHECK (crisis_opened IN (0, 1))
);

-- One guided 4-6 breathing execution inside a session
CREATE TABLE IF NOT EXISTS skill_runs (
    id TEXT PRIMARY KEY,                          -- UUID v4
    session_id TEXT NOT NULL,
    skill_type TEXT NOT NULL DEFAULT 'paced_breathing_4_6',
    planned_cycles INTEGER NOT NULL DEFAULT 7     -- Clamped 6..8 so guided duration <= 90s
        CHECK (planned_cycles BETWEEN 6 AND 8),
    completed_cycles INTEGER NOT NULL DEFAULT 0,
    status TEXT NOT NULL DEFAULT 'in_progress'
        CHECK (status IN ('in_progress', 'completed', 'stopped_early')),
    started_at TEXT NOT NULL,
    ended_at TEXT,
    guided_duration_ms INTEGER NOT NULL DEFAULT 0,-- First instruction -> final step (excl. pauses/crisis)
    paused_duration_ms INTEGER NOT NULL DEFAULT 0,-- Excluded pause + crisis drawer time
    cue_mode TEXT NOT NULL DEFAULT 'visual_and_text'
        CHECK (cue_mode IN ('visual_and_text', 'text_only')),
    FOREIGN KEY (session_id) REFERENCES sessions(id) ON DELETE CASCADE
);

-- Optional pre/post conversation messages and static/fallback replies
CREATE TABLE IF NOT EXISTS messages (
    id TEXT PRIMARY KEY,                          -- UUID v4
    session_id TEXT NOT NULL,
    role TEXT NOT NULL CHECK (role IN ('user', 'assistant', 'system_notice')),
    phase TEXT NOT NULL CHECK (phase IN ('pre_exercise_ack', 'post_exercise_reflect', 'crisis_screen')),
    content TEXT NOT NULL,
    model_mode TEXT NOT NULL CHECK (model_mode IN ('none', 'mock', 'live', 'fallback', 'mock_cap_fallback')),
    crisis_flagged INTEGER NOT NULL DEFAULT 0 CHECK (crisis_flagged IN (0, 1)),
    latency_ms INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL,
    FOREIGN KEY (session_id) REFERENCES sessions(id) ON DELETE CASCADE
);

-- Optional 1-tap post-run feedback (always skippable)
CREATE TABLE IF NOT EXISTS feedback (
    id TEXT PRIMARY KEY,                          -- UUID v4
    skill_run_id TEXT NOT NULL UNIQUE,
    helpfulness TEXT CHECK (helpfulness IN ('helpful', 'neutral', 'not_right_now')),
    pace_feel TEXT CHECK (pace_feel IN ('comfortable', 'too_fast', 'too_slow')),
    created_at TEXT NOT NULL,
    FOREIGN KEY (skill_run_id) REFERENCES skill_runs(id) ON DELETE CASCADE
);

-- Singleton row driving zero-config personalization (D5)
CREATE TABLE IF NOT EXISTS derived_defaults (
    id INTEGER PRIMARY KEY CHECK (id = 1),
    usual_cycles INTEGER NOT NULL DEFAULT 7 CHECK (usual_cycles BETWEEN 6 AND 8),
    usual_cue_mode TEXT NOT NULL DEFAULT 'visual_and_text'
        CHECK (usual_cue_mode IN ('visual_and_text', 'text_only')),
    prefer_contracted_entry INTEGER NOT NULL DEFAULT 0 CHECK (prefer_contracted_entry IN (0, 1)),
    updated_at TEXT NOT NULL
);
```

---

## 3. How Saved Data Drives Personalization (D5) Without Config Burden

Steady avoids settings menus and onboarding questionnaires. Instead, the backend maintains the single `derived_defaults` row (`id = 1`) using transparent, deterministic rules from ordinary use:

| Preference Field | Initial Default | Automatic Update Rule | User Override (R4) |
| :--- | :--- | :--- | :--- |
| **`usual_cycles`** | `7` (70s active / ~78s total) | Updated to `planned_cycles` whenever the user selects another valid preset (`6`, `7`, or `8`) and completes a run. If feedback `pace_feel = 'too_fast'` or `'too_slow'` is tapped, surfaces a gentle 1-tap alternative (`6` cycles for shorter duration) on next closure without modifying the 4–6 breath ratio. Hard-clamped to `6–8` (`≤ 90 s` R1 cap). | Home always displays `Shorter · 60s` and `Longer · 80s` next to the `"usual"` primary button. |
| **`usual_cue_mode`** | `'visual_and_text'` (or `'text_only'` if browser reports `prefers-reduced-motion: reduce`) | Updated immediately whenever the user toggles `"Text only cue"` / `"Visual cue"` during entry or active breathing. | Toggle remains 1 tap away on both Home and the active screen. |
| **`prefer_contracted_entry`** | `0` (Standard Calm entry) | Set to `1` if the user explicitly taps `"Simpler view"` OR if the most recent `skill_run` ended `stopped_early` in `< 20,000 ms` (`guided_duration_ms < 20000`). | Tapping `"Show options"` on the contracted entry screen immediately resets `prefer_contracted_entry = 0`. |

### Balancing Personalization vs. Autonomy

- **Suggest, Never Force:** `"Start 4–6 breathing (usual · 70s)"` saves a tap for returning users, but the exercise **never auto-starts** on page load, and alternatives are never hidden permanently.
- **Timing Integrity:** Even if a user wanted a longer session, `usual_cycles` is capped at `8` cycles (`88 s` total guided duration) so personalization can never break the **R1 ≤ 90 s** boundary.

---

## 4. What Is Shown Back to the User (History & Transparency)

### Shown in the Saved History View

1. **Chronological Session Cards:**
   - Timestamp (`Dec 14, 2026 · 9:14 PM`)
   - Skill run summary (`4-6 breathing · 78s guided · completed` or `4-6 breathing · 24s guided · stopped early (2 of 7 breaths)`)
   - Optional 1-tap feedback tag if provided (`helpful`, `neutral`, etc.)
   - Optional pre/post conversation turns (`user` note + `assistant` / `fallback` reply, tagged clearly when mocked vs. live)
2. **Transparent Defaults Summary (`"What Steady remembers"`):**
   - Plain-English readout of `usual_cycles`, `usual_cue_mode`, and `prefer_contracted_entry`.
   - Two clear user-control buttons:
     - **`Reset defaults`** — Resets `derived_defaults` (`id = 1`) back to `7 cycles`, `visual_and_text`, `standard` entry while keeping history.
     - **`Clear all saved history`** — Deletes rows from `sessions`, `skill_runs`, `messages`, `feedback`, and resets `derived_defaults`.

### Deliberately Omitted from User-Facing History (R3, D6)

- **No streak counters or completion percentages** (prevents guilt for missing days or stopping early).
- **No red/green pass-fail badges** (early exits are valid choices, not failures).
- **No inferred mood scores or clinical labels** (Steady is not a diagnostic tracker).
