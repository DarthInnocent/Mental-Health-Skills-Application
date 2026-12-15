# Steady — UI Research Notes

**Assignment 3, Section 4 Reference Exploration**

To ground Steady's interface choices without creating accounts on external chat platforms, this note examines three publicly documented interface patterns: native watch breathing apps, commercial mindfulness apps, and public crisis-support headers.

---

## 1. Interfaces Examined

### A. Apple Watch Mindfulness / Breathe Pattern
- **Observed UI Pattern:** Full-screen dark/muted canvas with a single centered expanding-and-contracting geometric ring, minimal numeric/word cues, and gentle completion summary.
- **What Works for Steady:** Strong demonstration of **one atomic action per screen (D2)** and **low cognitive load (D3)**—the user follows the visual cadence without reading paragraphs or navigating controls.
- **Gaps Relative to Study Findings:** No persistent crisis-access affordance (R2/D4) and no explicit visible permission to stop early without consequence (R3).

### B. Commercial Mindfulness & Wellness App Patterns (e.g., Calm / Headspace Public Previews)
- **Observed UI Pattern:** Multi-category browse libraries, daily streak counters, session badges, bright saturated gradients, and upbeat congratulatory end screens (`"Great job! 3-day streak!"`).
- **What Works for Steady:** Clear inhale/exhale labeling alongside visual motion, plus optional reduced-motion/text modes.
- **Anti-Patterns Rejected for Steady:**
  - *Browse dashboards and carousels* violate **D2** (one atomic skill) and **D1** (progressive contraction).
  - *Streaks, badges, and missed-day trackers* create subtle guilt when stopping or skipping, violating **R3** (no-cost permission to stop).
  - *Upbeat praise and saturated visuals* were experienced in the study as condescension and sensory demand (**D6**).

### C. Public Crisis-Support Web Headers (e.g., 988 Lifeline / Crisis Text Line)
- **Observed UI Pattern:** Persistent top-level action bar across all pages with direct, un-gated options (`Call 988`, `Text 988`, `Text HOME to 741741`) written in plain, direct language without login walls or multi-step triage forms.
- **What Works for Steady:** Directly models **frictionless crisis access (R2)** and **persistently visible safety (D4)**—a single visible button in a consistent top-right slot that delivers actionable static resources immediately, even offline.

---

## 2. Summary: Adopted vs. Rejected Patterns

| Pattern | Source Inspiration | Decision | Study Link |
| :--- | :--- | :--- | :--- |
| Single centered breathing ring + minimal counter | Watch breathing UI | **Adopted** (softened palette + reduced-motion fallback) | D2, D3, D6 |
| Persistent top-right crisis button opening static drawer | Public crisis web headers | **Adopted** (client-side static bundle, zero backend dependency) | R2, D4 |
| Explicit `"Stop and leave"` button with zero confirmation modal | Study requirement gap | **Adopted** (paired with neutral early-exit copy) | R3 |
| Multi-skill dashboard, onboarding quiz, and categories | Commercial wellness apps | **Rejected** (replaced by 1-tap usual start + optional `Simpler view`) | D1, D2, D5 |
| Streaks, scores, exclamation-mark praise, bright colors | Commercial wellness apps | **Rejected** (replaced by neutral chronological log and muted stone/sage palette) | R3, D6 |
