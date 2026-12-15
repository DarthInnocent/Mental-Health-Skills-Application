# Steady — Paced Breathing (4–6) Skills Prototype

**Coursework Prototype · Assignment 3, Milestone 3.3 (Integration, Evaluation, and Demonstration)**

> **Important Notice — Coursework Prototype Only**
>
> Steady is a university coursework prototype created to explore interface design, bounded language-model support, and software engineering practices using findings from a research study on digital skills support during emotional distress.
>
> - **Not a clinical or support tool:** Steady does not diagnose conditions, provide therapy, or offer crisis intervention.
> - **Not monitored:** No clinician, moderator, or automated service monitors inputs or sessions.
> - **Fictional testing only:** All evaluation, walkthroughs, and demonstrations must use fictional scenarios. Do not deploy, link, or offer this application to anyone as something to rely on during a difficult moment.

---

## Project Overview

Steady supports a single atomic skill: **paced breathing (4–6)** (4-second inhale, 6-second exhale). The design balances minimal cognitive and emotional effort with clear user control, keeping the active breathing exercise deterministic and capped at **≤ 90 seconds** (`67 s` for 6 cycles, `77 s` default for 7 cycles, `87 s` for 8 cycles). A language model plays a strictly optional, bounded role before and after the exercise using calm, plain, non-judgmental phrasing—never inventing therapeutic advice, altering the 4–6 pace, or standing in the way of crisis resources.

### Milestone Status

| Milestone | Target Outcome | Status |
| :--- | :--- | :--- |
| **3.1 Research and Design** | Design proposal, UX flows and wireframes, model/safety boundaries, SQLite schema, and open questions grounded in study findings (R1–R4, D1–D6) | **Complete** |
| **3.2 Working Application and Safety** | Running Vue + FastAPI + SQLite prototype supporting 4–6 breathing, session persistence, measured timing, independent crisis route, and failure handling | **Complete** |
| **3.3 Integration, Evaluation, and Demonstration** | History-driven personalization refinement, clean-checkout verification, 16 fictional test scenarios + 3 behavior checks, and revisited 3.1 choices | **Current** |

---

## Technical Stack

- **Frontend:** Vue 3 (Vite) running on `localhost:5173`
- **Backend:** FastAPI (Python) running on `localhost:8000`
- **Database:** SQLite (`backend/steady.db`, initialized automatically on startup if missing)
- **Language Model Integration:**
  - **Mocked LLM provider by default (`LLM_MODE=mock`)** for deterministic automated checks and peer testing.
  - **Optional live model mode (`LLM_MODE=live`)** opt-in via environment configuration (`backend/.env`), capped at **≤ 50 live model calls per session** (automatically reverting to mocked responses when reached).

---

## Running Locally (Clean Checkout)

### 1. Backend Setup (FastAPI + SQLite)

**Windows (PowerShell):**
```powershell
py -m venv backend\.venv
backend\.venv\Scripts\pip.exe install -r backend\requirements.txt
backend\.venv\Scripts\uvicorn.exe main:app --app-dir backend --host 127.0.0.1 --port 8000
```

**macOS / Linux:**
```bash
python3 -m venv backend/.venv
backend/.venv/bin/pip install -r backend/requirements.txt
backend/.venv/bin/uvicorn main:app --app-dir backend --host 127.0.0.1 --port 8000
```

SQLite (`backend/steady.db`) is created and initialized automatically on startup. Copy `backend/.env.example` to `backend/.env` only if you want to customize environment settings (default is `LLM_MODE=mock` with zero API key needed).

### 2. Frontend Setup (Vue 3 + Vite)

Open a second terminal:

**Windows (PowerShell — use `npm.cmd` if PowerShell script execution is restricted):**
```powershell
cd frontend
npm.cmd install
npm.cmd run dev -- --host 127.0.0.1 --port 5173
```

**macOS / Linux:**
```bash
cd frontend
npm install
npm run dev -- --host 127.0.0.1 --port 5173
```

Then open **http://127.0.0.1:5173/** (or **http://localhost:5173/**) in your browser.

### 3. Automated Tests & Optional Live Check

Run the full mocked evaluation suite (`27` tests covering core persistence, `16` fictional scenarios, and `3` explicit behavior checks):

**Windows:**
```powershell
backend\.venv\Scripts\pytest.exe -v tests/test_backend.py tests/test_evaluation_3_3.py
```

**macOS / Linux:**
```bash
backend/.venv/bin/pytest -v tests/test_backend.py tests/test_evaluation_3_3.py
```

Optional bounded live-model variation check (`LLM_MODE=live` + `LLM_API_KEY` set in `backend/.env`, capped at ≤50 calls):
```powershell
backend\.venv\Scripts\python.exe tests/run_live_variation_check.py
```

---

## Repository Layout

```text
.
├── README.md                          # Project overview, clean-checkout commands, documentation map
├── AGENTS.md                          # Engineering conventions, safety invariants, and agent rules
├── AI-USE.md                          # AI tool/model disclosure and curated redacted evidence log
├── backend/
│   ├── main.py                        # FastAPI endpoints and lifespan DB initialization
│   ├── db.py                          # SQLite schema, connection helpers, and derived defaults
│   ├── crisis_screen.py               # Deterministic pre-LLM crisis-input pattern screen
│   ├── llm.py                         # Bounded LLM adapter (mock default, 50-call live cap, fallbacks)
│   ├── requirements.txt               # Python dependencies
│   └── .env.example                   # Sample configuration (LLM_MODE=mock by default)
├── frontend/
│   ├── index.html
│   ├── package.json
│   ├── vite.config.js                 # Proxies /api to http://127.0.0.1:8000
│   └── src/
│       ├── App.vue                    # Root shell with persistent Crisis support header
│       ├── api.js                     # Offline-resilient fetch wrapper
│       ├── style.css                  # Muted low-stimulus neutral palette & reduced-motion support
│       ├── composables/
│       │   └── useBreathingTimer.js   # Wall-clock 4-6 breathing timer & separate pause tracking
│       └── components/
│           ├── HomeView.vue           # Standard & Simpler entry modes + continuity summary + note
│           ├── BreathingView.vue      # Atomic 4-6 exercise screen with Pause & Stop and leave
│           ├── ClosureView.vue        # Neutral completion/early-exit + feedback & pace adjustment
│           ├── HistoryView.vue        # Chronological session log & transparent defaults reset
│           └── CrisisDrawer.vue       # Static client-side crisis support drawer
├── tests/
│   ├── test_backend.py                # Milestone 3.2 unit & integration checks (8 tests, mocked)
│   ├── test_evaluation_3_3.py         # Milestone 3.3 evaluation (16 scenarios + 3 behavior checks)
│   └── run_live_variation_check.py    # Optional bounded live-model comparison helper (<= 50 calls)
└── docs/
    ├── design.md                      # Core design proposal, R1–D6 traceability, trade-offs, questions
    ├── flows-and-wireframes.md        # User journey flowchart, timing sequence diagram, wireframes
    ├── model-and-safety.md            # App vs. LLM control split, crisis architecture, fallbacks
    ├── data-model.md                  # SQLite DDL, personalization rules, and history display design
    ├── ui-research.md                 # UI reference pattern analysis (adopted vs. rejected patterns)
    ├── milestone-3.2-evidence.md      # Milestone 3.2 test, browser, and SQLite verification evidence
    └── evaluation-3.3.md              # Milestone 3.3 evaluation log, revisited 3.1 choices, limitations
```

---

## Conceptual Reuse from Earlier Coursework

This repository starts clean from scratch—no source files are copied from an earlier project on disk. Instead, Steady reuses core **architectural and engineering patterns** practiced in earlier coursework (including the hotel chatbot assignment):

1. **Vue + FastAPI + SQLite Local Stack:** Single-machine `localhost` architecture with a clear REST boundary and lightweight relational persistence.
2. **Separating Deterministic App Control from the LLM Prompt:** Carrying forward the hotel chatbot lesson that prompts alone cannot enforce state transitions, data integrity, or safety guarantees—the application owns the state machine, timers, persistence, and exit/crisis paths, while the LLM only handles bounded conversational phrasing.
3. **Session & Conversation Persistence:** Storing structured session metadata alongside conversational turns so history can be reviewed transparently.
4. **Mocked-First Testing Harness:** Treating mocked LLM responses as the default for deterministic unit/integration checks, keeping live-model evaluation bounded and explicitly separated from mocked runs.

---

## Documentation Map

- [AGENTS.md](AGENTS.md) — Engineering invariants, safety rules, and development workflow for Milestones 3.2–3.3.
- [AI-USE.md](AI-USE.md) — AI tool/model disclosure, division of responsibility, and curated redacted evidence log.
- [docs/design.md](docs/design.md) — Skill choice, 90-second timing budget, R1–R4 / D1–D6 traceability matrix, trade-offs, and open questions.
- [docs/flows-and-wireframes.md](docs/flows-and-wireframes.md) — End-to-end journey diagram, timing sequence diagram, and low-fidelity screen wireframes.
- [docs/model-and-safety.md](docs/model-and-safety.md) — App vs. LLM split, prompt constraints, independent crisis-support architecture, failure fallbacks, and testing cap.
- [docs/data-model.md](docs/data-model.md) — Entity-relationship diagram, SQLite schema, zero-config personalization logic, and history view rules.
- [docs/ui-research.md](docs/ui-research.md) — Observations from existing breathing and crisis-access interfaces.
- [docs/milestone-3.2-evidence.md](docs/milestone-3.2-evidence.md) — Automated tests, browser walkthrough, SQLite verification, and 3.2→3.3 handoff notes.
- [docs/evaluation-3.3.md](docs/evaluation-3.3.md) — 16 fictional scenarios, 3 behavior checks, `[MOCK]` vs. `[LIVE]` accounting, revisited 3.1 choices, and clean-checkout results.
