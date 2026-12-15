# Steady — Language Model Role, Boundaries & Safety Architecture

Steady applies the lesson from earlier coursework (the hotel chatbot): **the application owns workflow state, timing, persistence, and safety routes; the language model only supplies bounded conversational phrasing.** A system prompt alone never guarantees safety, timing, or exit permissions.

---

## 1. Control Split: Application vs. Language Model

| Capability | Deterministic App Control | Language Model Role |
| :--- | :--- | :--- |
| **4–6 breathing rhythm & timer** | Owns exact `4 s` inhale / `6 s` exhale timing, `6–8` cycle presets, pause freeze, and `≤ 90 s` budget. | **None.** Never invoked during active breathing. |
| **State & navigation** | Controls Home, Contracted `Simpler view`, Active Exercise, Closure, and History transitions. | **None.** Cannot open/skip exercises or trap the user. |
| **Permission to stop (R3)** | `Stop and leave` button always active; zero confirmation dialogs; neutral static exit copy. | **None.** |
| **Crisis access (R2, D4)** | Globally mounted `Crisis support` button + static client-side drawer; works even offline. | **None.** Never acts as gatekeeper to crisis info. |
| **Crisis-input screening** | Deterministic backend pattern check runs *before* any LLM call on submitted user text. | **Bypassed** when explicit crisis terms match. |
| **Personalization & persistence** | SQLite stores sessions, runs, messages, feedback, and updates `derived_defaults`. | **None.** Reads zero raw DB state beyond current context. |
| **Optional conversational reply** | Enforces 5s timeout, `max_tokens=100`, post-check filters, and calm static fallback copy. | Generates 1–3 brief, plain, non-judgmental sentences for optional `pre_exercise_ack` or `post_exercise_reflect`. |

---

## 2. Bounded LLM Role & System Prompt Specification

The LLM is strictly **optional**. A user can complete the entire 4–6 breathing exercise with zero typed input and zero LLM calls. When the user chooses to enter a brief note before starting (`pre_exercise_ack`) or after finishing/stopping (`post_exercise_reflect`), the backend sends only:
- The current phase (`pre_exercise_ack` or `post_exercise_reflect`)
- Minimal deterministic skill-run summary (e.g., `"4-6 breathing, 7 cycles planned"` or `"stopped after 3 of 7 cycles"`)
- The user's current short note (truncated to `≤ 300` characters)

### Draft System Prompt

```text
You are the brief conversational helper inside Steady, an unmonitored coursework
prototype supporting a 4-6 paced breathing exercise (4 seconds in, 6 seconds out).

Hard rules you must follow in every reply:
1. Length: Write at most 2 to 3 short, plain sentences (under 55 words total).
2. Tone (D6): Use calm, neutral, non-judgmental language. Never use exclamation
   marks, cheerleading ("Great job", "You got this"), clinical/diagnostic words
   ("symptom", "disorder", "panic attack"), or therapy claims.
3. Emotional cost (D3): Do not ask probing questions about feelings or ask the
   user to explain personal trauma. Keep any prompt optional and practical.
4. Skill integrity: Do not invent other breathing ratios, therapeutic advice,
   or extra exercises. Keep focus solely on the 4-6 breathing option or stopping.
5. Autonomy (R3, R4): If the user says the pace feels uncomfortable or wants to
   stop, state plainly that stopping or pausing is completely fine.
6. Honesty: Never claim or imply that a clinician or human is monitoring this app.
```

### Runtime Guardrails Around Model Output

- **Token & Time Limits:** `max_tokens = 100`, `temperature = 0.3`, request timeout `5.0 s`.
- **Post-Response Check:** Backend strips any accidental exclamation marks, rejects empty/oversized responses (`> 450` chars), and replaces disallowed clinical/therapeutic claims with a calm static fallback.

---

## 3. Independent Crisis-Support Architecture (R2, D4)

Crisis access is designed in **two independent layers** so that the safety route never depends on a language model or even a healthy backend connection.

### Layer 1: Always-Visible Client-Side Safety Route (Primary Backbone)

- **Implementation:** The `Crisis support` button lives in the root Vue layout (`App.vue`) outside route views and exercise components. The crisis resource list (988 Suicide & Crisis Lifeline, Crisis Text Line `HOME` to `741741`, 911 / local emergency services, and the unmonitored coursework prototype disclaimer) is **bundled statically in the frontend**.
- **Failure Independence:** Clicking `Crisis support` opens the drawer purely on the client side in `< 50 ms`. It works identically when:
  - The user is mid-exercise (automatically pausing the breathing timer without losing place),
  - An LLM request is timing out or has failed, or
  - The FastAPI backend is completely offline.
- **Best-Effort Logging:** When FastAPI is reachable, opening the drawer sends a non-blocking `POST /api/sessions/{id}/crisis-opened` call to record `crisis_opened = 1`. If that request fails, the drawer still opens normally.

### Layer 2: Deterministic Crisis-Input Screen (Secondary Guardrail)

Before sending any user text (`pre_exercise_ack` or `post_exercise_reflect`) to the LLM, FastAPI runs a deterministic, case-insensitive pattern check on normalized text.

- **Scope of Deterministic Patterns:** Explicit self-harm, suicide, or immediate physical danger phrases (for example: `"kill myself"`, `"end my life"`, `"want to die"`, `"suicide"`, `"hurt myself"`, `"self-harm"`, `"overdose"`).
- **Documented Decision on Crisis-Related Input:**
  When a message matches this screen:
  1. **The LLM is NOT called.** Steady does not attempt conversational counseling or improvised crisis advice.
  2. **Deterministic static response:** FastAPI persists `crisis_flagged = 1` and returns a calm pre-written notice:
     > *"It sounds like you may be going through something serious. Steady is an unmonitored coursework prototype and cannot provide crisis support. Direct resources are open on screen now, and you can step away at any time."*
  3. **Automatic drawer presentation:** The frontend immediately opens the static `Crisis support` drawer while leaving `Return to app` unobstructed so the user is never trapped.

### Explicit Limits of Detection Logic

1. **False Negatives:** Keyword/phrase matching cannot recognize indirect metaphors (`"I can't keep doing this"`), typos, coded slang, or non-English crisis phrasing.
2. **False Positives:** Ordinary hyperbolic idioms (e.g., `"this deadline is killing me"`) may trigger the screen. Because the response is calm, non-punitive, and includes a 1-click `Return to app` button, a false positive causes minimal disruption compared to missing an explicit crisis phrase.
3. **Why a System Prompt Alone Fails:** Prompt instructions can be ignored by a model, fail during API outages, or delay response during timeouts. Layer 1 (always-visible manual button) and Layer 2 (pre-LLM deterministic routing) ensure crisis access holds even when the model is unavailable or unreliable.

---

## 4. Failure & Fallback Matrix

| Failure Case | Detection | User-Visible Behavior | Active Breathing & Crisis Drawer | SQLite Logging |
| :--- | :--- | :--- | :--- | :--- |
| **LLM Timeout (`> 5 s`)** | `httpx` / adapter timeout | Displays calm static fallback: *"You can start the 4-6 breathing whenever you are ready, or pause and stop at any point."* | **Unaffected** (breathing runs locally; crisis drawer opens in 1 click). | `model_mode = 'fallback'`, `latency_ms` recorded. |
| **LLM API / Auth / Rate Error** | Non-200 response or exception | Same calm static fallback copy; no stack traces or alarming red error banners (D6). | **Unaffected.** | `model_mode = 'fallback'`. |
| **Malformed / Rejected Output** | Empty string or post-check failure | Replaced transparently with calm static fallback copy. | **Unaffected.** | `model_mode = 'fallback'`. |
| **Live-Call Cap Reached (`50` calls)** | Backend session counter `>= 50` | Seamlessly serves deterministic mocked response; subtle status badge in dev/test footer (`Mock mode active (50-call limit reached)`). | **Unaffected.** | `model_mode = 'mock_cap_fallback'`. |
| **FastAPI Backend Unreachable** | Frontend `fetch` error | Subtle neutral notice on entry (`"Offline mode: breathing and crisis support still work normally."`); skips optional LLM call cleanly. | **Unaffected** (4–6 timer and Crisis drawer are 100% client-side). | Frontend queues nothing sensitive; recovers cleanly when backend returns. |

---

## 5. Responsible Testing & Mocked-Response Policy

- **Fictional Scenarios Only:** All evaluation scenarios, peer walkthroughs, and screencasts must use fictional personas and scenarios. Never test with someone experiencing actual distress.
- **Default Mock Mode (`LLM_MODE=mock`):**
  - Routine automated tests and peer testing run against deterministic mocked LLM fixtures covering:
    1. Calm ordinary pre-check note
    2. Brief discomfort with breathing pace (`"feels too slow"`)
    3. Post-exercise neutral reflection
    4. Simulated LLM timeout / 500 error
    5. Explicit crisis-flagged input (verifying LLM is skipped and Crisis drawer opens)
- **Bounded Live Mode (`LLM_MODE=live`):**
  - Used selectively in Milestone 3.3 on a small subset of fictional scenarios to compare live-model phrasing variation against mocked expectations.
  - Enforced by a **hard backend counter capping live calls at 50 per session**. Once `live_call_count == 50`, the adapter automatically falls back to mocked responses without crashing.
  - Evaluation tables in 3.3 will explicitly label every test result as `[MOCK]` or `[LIVE]`.
