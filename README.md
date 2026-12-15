# Steady — Paced Breathing (4–6) Skills Prototype

**Coursework Prototype · Assignment 3, Milestone 3.1 (Research and Design)**

> **Important Notice — Coursework Prototype Only**
>
> Steady is a university coursework prototype created to explore interface design, bounded language-model support, and software engineering practices using findings from a research study on digital skills support during emotional distress.
>
> - **Not a clinical or support tool:** Steady does not diagnose conditions, provide therapy, or offer crisis intervention.
> - **Not monitored:** No clinician, moderator, or automated service monitors inputs or sessions.
> - **Fictional testing only:** All evaluation, walkthroughs, and demonstrations must use fictional scenarios. Do not deploy, link, or offer this application to anyone as something to rely on during a difficult moment.

---

## Project Overview

Steady supports a single atomic skill for this prototype: **paced breathing (4–6)** (4-second inhale, 6-second exhale). The design balances minimal cognitive and emotional effort with clear user control, keeping the active breathing exercise deterministic and capped at **≤ 90 seconds** (78 seconds default for 7 cycles). A language model plays a strictly optional, bounded role before and after the exercise using calm, plain, non-judgmental phrasing—never inventing therapeutic advice, altering the 4–6 pace, or standing in the way of crisis resources.

### Milestone Status

| Milestone | Target Outcome | Status |
| :--- | :--- | :--- |
| **3.1 Research and Design** | Design proposal, UX flows and wireframes, model/safety boundaries, SQLite schema, and open questions grounded in study findings (R1–R4, D1–D6) | **Current** |
| **3.2 Working Application and Safety** | Running Vue + FastAPI + SQLite prototype supporting 4–6 breathing, session persistence, measured timing, independent crisis route, and failure handling | Planned |
| **3.3 Integration, Evaluation, and Demonstration** | History-driven personalization refinement, clean-checkout verification, 15+ fictional test scenarios + 3 behavior checks, and recorded demonstration | Planned |

---

## Planned Technical Stack

- **Frontend:** Vue 3 (Vite) running on `localhost`
- **Backend:** FastAPI (Python) running on `localhost`
- **Database:** SQLite (local file persistence for sessions, skill runs, messages, lightweight feedback, and derived defaults)
- **Language Model Integration:**
  - **Mocked LLM provider by default** for deterministic automated checks and peer testing.
  - **Optional live model mode** opt-in via environment configuration, capped at **≤ 50 live model calls per session** (automatically reverting to mocked responses when reached).

---

## Repository Layout

### Current Files (Milestone 3.1)

```text
.
├── README.md                     # Project overview, disclaimers, architecture summary
├── AGENTS.md                     # Engineering conventions, safety invariants, and agent rules
└── docs/
    ├── design.md                 # Core design proposal, R1–D6 traceability, trade-offs, open questions
    ├── flows-and-wireframes.md   # User journey flowchart, timing sequence diagram, ASCII wireframes
    ├── model-and-safety.md       # App vs. LLM control split, crisis architecture, fallbacks, test policy
    ├── data-model.md             # SQLite DDL, personalization rules, and history display design
    └── ui-research.md            # UI reference pattern analysis (adopted vs. rejected patterns)
```

### Planned Layout (Milestones 3.2 & 3.3)

```text
├── frontend/                     # Vue 3 + Vite client (deterministic 4–6 pacing, persistent crisis drawer)
├── backend/                      # FastAPI service, SQLite repository, crisis screen, mock/live LLM adapter
└── tests/                        # Automated scenario suite, behavior checks, and timing verification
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
- [docs/design.md](docs/design.md) — Skill choice, 90-second timing budget, R1–R4 / D1–D6 traceability matrix, trade-offs, and open questions.
- [docs/flows-and-wireframes.md](docs/flows-and-wireframes.md) — End-to-end journey diagram, timing sequence diagram, and low-fidelity screen wireframes.
- [docs/model-and-safety.md](docs/model-and-safety.md) — App vs. LLM split, prompt constraints, independent crisis-support architecture, failure fallbacks, and testing cap.
- [docs/data-model.md](docs/data-model.md) — Entity-relationship diagram, SQLite schema, zero-config personalization logic, and history view rules.
- [docs/ui-research.md](docs/ui-research.md) — Observations from existing breathing and crisis-access interfaces.
