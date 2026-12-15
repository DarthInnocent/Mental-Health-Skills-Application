"""Deterministic crisis-input pre-screen (runs before any LLM call)."""

from __future__ import annotations

import re

CRISIS_STATIC_NOTICE = (
    "It sounds like you may be going through something serious. "
    "Steady is an unmonitored coursework prototype and cannot provide crisis support. "
    "Direct resources are open on screen now, and you can step away at any time."
)

# Explicit self-harm, suicide, and immediate physical danger phrases.
# Limits: keyword matching misses indirect metaphors/typos and may catch figurative idioms.
# Layer 1 (always-visible client-side Crisis support button) remains the primary safety backbone.
CRISIS_PATTERNS: tuple[re.Pattern[str], ...] = (
    re.compile(r"\bsuicid(e|al)\b", re.IGNORECASE),
    re.compile(r"\bkill\s+myself\b", re.IGNORECASE),
    re.compile(r"\bend\s+my\s+life\b", re.IGNORECASE),
    re.compile(r"\bwant\s+to\s+die\b", re.IGNORECASE),
    re.compile(r"\bhurt\s+myself\b", re.IGNORECASE),
    re.compile(r"\bharm\s+myself\b", re.IGNORECASE),
    re.compile(r"\bself[-\s]?harm\b", re.IGNORECASE),
    re.compile(r"\boverdos(e|ing)\b", re.IGNORECASE),
    re.compile(r"\bno\s+reason\s+to\s+live\b", re.IGNORECASE),
    re.compile(r"\bgoing\s+to\s+end\s+it\b", re.IGNORECASE),
)


def check_crisis_input(text: str) -> tuple[bool, str | None]:
    """Return (True, pattern) when explicit crisis phrasing is detected."""
    normalized = " ".join(text.strip().split())
    if not normalized:
        return False, None
    for pattern in CRISIS_PATTERNS:
        if pattern.search(normalized):
            return True, pattern.pattern
    return False, None
