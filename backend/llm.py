"""Bounded LLM adapter with mock default, 50-call live cap, and calm static fallbacks."""

from __future__ import annotations

import os
import re
import time
from dataclasses import dataclass
from pathlib import Path

import httpx


def load_local_env() -> None:
    """Load backend/.env into os.environ without overriding explicit env vars."""
    env_path = Path(__file__).resolve().parent / ".env"
    if not env_path.is_file():
        return
    for raw_line in env_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        if key:
            os.environ.setdefault(key, value)


load_local_env()

SYSTEM_PROMPT = """You are the brief conversational helper inside Steady, an unmonitored coursework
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
6. Honesty: Never claim or imply that a clinician or human is monitoring this app."""

FALLBACK_PRE = (
    "You can start the 4-6 breathing whenever you are ready, "
    "or pause and stop at any point."
)

FALLBACK_POST = (
    "Thank you for trying the exercise. "
    "You can take a quiet moment, try another round, or leave whenever you like."
)

DISALLOWED_PHRASES: tuple[str, ...] = (
    "great job",
    "you got this",
    "amazing",
    "proud of you",
    "diagnos",
    "disorder",
    "therapy",
    "therapist",
    "panic attack",
    "symptom",
    "medication",
)


def sanitize_reply(text: str, phase: str) -> str | None:
    """Enforce D6 tone/length bounds on model replies; return None if rejected."""
    cleaned = " ".join(text.strip().split()).replace("!", ".")
    cleaned = re.sub(r"\.{2,}", ".", cleaned)
    if not cleaned or len(cleaned) > 450:
        return None
    lower = cleaned.lower()
    if any(phrase in lower for phrase in DISALLOWED_PHRASES):
        return None
    return cleaned


def static_fallback(phase: str) -> str:
    """Return deterministic calm copy when LLM fails, times out, or is rejected."""
    return FALLBACK_POST if phase == "post_exercise_reflect" else FALLBACK_PRE


def build_mock_reply(phase: str, user_text: str, run_summary: str) -> str:
    """Generate deterministic, D6-compliant mocked responses for testing and default mode."""
    lower = user_text.lower()
    if any(word in lower for word in ("stop", "leave", "too fast", "too slow", "hard", "uncomfortable", "dizzy")):
        if phase == "post_exercise_reflect":
            return (
                "Stopping or finding a pace uncomfortable is completely fine. "
                "You can adjust to a shorter 6-breath round next time or step away whenever you need."
            )
        return (
            "There is no pressure to push through if the pace feels off. "
            "You can pause or stop and leave at any point with no penalty."
        )

    if phase == "post_exercise_reflect":
        if "stopped_early" in run_summary:
            return (
                "Stopping partway through is completely fine. "
                "You can leave this note here, try another round later, or close the page."
            )
        return (
            "You completed the 4-6 breathing round at your own pace. "
            "There is nothing else you need to do unless you want another round."
        )

    return (
        "Taking around 70 seconds for 4-6 breathing is one quiet option right now. "
        "You can start whenever you feel ready, and pause or stop at any point."
    )


@dataclass
class LLMResult:
    content: str
    model_mode: str
    latency_ms: int


class LLMAdapter:
    """Single bounded adapter managing mock mode, optional live mode, 50-call cap, and fallbacks."""

    def __init__(self) -> None:
        self.live_call_count: int = 0

    @property
    def mode(self) -> str:
        raw = os.getenv("LLM_MODE", "mock").strip().lower()
        return raw if raw in ("mock", "live") else "mock"

    @property
    def live_cap(self) -> int:
        try:
            return max(1, int(os.getenv("LLM_LIVE_CAP", "50")))
        except ValueError:
            return 50

    @property
    def timeout_seconds(self) -> float:
        try:
            return max(0.5, float(os.getenv("LLM_TIMEOUT_SECONDS", "5.0")))
        except ValueError:
            return 5.0

    def status(self) -> dict[str, int | str]:
        return {
            "llm_mode": self.mode,
            "live_call_count": self.live_call_count,
            "live_call_cap": self.live_cap,
            "live_calls_remaining": max(0, self.live_cap - self.live_call_count),
        }

    async def generate_reply(
        self,
        *,
        phase: str,
        user_text: str,
        run_summary: str = "",
        simulate_failure: bool = False,
    ) -> LLMResult:
        """Return a bounded conversational reply or deterministic calm fallback."""
        started = time.perf_counter()

        env_fail = os.getenv("LLM_SIMULATE_FAILURE", "").strip() == "1"
        if simulate_failure or env_fail:
            elapsed = int((time.perf_counter() - started) * 1000)
            return LLMResult(
                content=static_fallback(phase),
                model_mode="fallback",
                latency_ms=elapsed,
            )

        if self.mode != "live":
            elapsed = int((time.perf_counter() - started) * 1000)
            return LLMResult(
                content=build_mock_reply(phase, user_text, run_summary),
                model_mode="mock",
                latency_ms=elapsed,
            )

        if self.live_call_count >= self.live_cap:
            elapsed = int((time.perf_counter() - started) * 1000)
            return LLMResult(
                content=build_mock_reply(phase, user_text, run_summary),
                model_mode="mock_cap_fallback",
                latency_ms=elapsed,
            )

        api_key = os.getenv("LLM_API_KEY", "").strip()
        api_url = os.getenv("LLM_API_URL", "https://api.openai.com/v1/chat/completions").strip()
        model_name = os.getenv("LLM_MODEL", "gpt-4o-mini").strip()

        if not api_key:
            elapsed = int((time.perf_counter() - started) * 1000)
            return LLMResult(
                content=static_fallback(phase),
                model_mode="fallback",
                latency_ms=elapsed,
            )

        user_prompt = (
            f"Phase: {phase}\n"
            f"Context: {run_summary or '4-6 paced breathing prototype'}\n"
            f"User note: {user_text[:300]}"
        )

        self.live_call_count += 1
        try:
            async with httpx.AsyncClient(timeout=self.timeout_seconds) as client:
                resp = await client.post(
                    api_url,
                    headers={
                        "Authorization": f"Bearer {api_key}",
                        "Content-Type": "application/json",
                    },
                    json={
                        "model": model_name,
                        "messages": [
                            {"role": "system", "content": SYSTEM_PROMPT},
                            {"role": "user", "content": user_prompt},
                        ],
                        "max_tokens": 100,
                        "temperature": 0.3,
                    },
                )
                resp.raise_for_status()
                payload = resp.json()
                raw_text = payload["choices"][0]["message"]["content"]
                safe_text = sanitize_reply(raw_text, phase)
                elapsed = int((time.perf_counter() - started) * 1000)
                if safe_text is None:
                    return LLMResult(
                        content=static_fallback(phase),
                        model_mode="fallback",
                        latency_ms=elapsed,
                    )
                return LLMResult(
                    content=safe_text,
                    model_mode="live",
                    latency_ms=elapsed,
                )
        except Exception:
            elapsed = int((time.perf_counter() - started) * 1000)
            return LLMResult(
                content=static_fallback(phase),
                model_mode="fallback",
                latency_ms=elapsed,
            )
