"""Deterministic, dependency-free token estimator (≈4 chars/token) shared by bundles and rule exporters."""

from __future__ import annotations

import math

CHARS_PER_TOKEN = 4


def estimate_token_count(text: str) -> int:
    """Conservative token estimate. Empty text costs 0 tokens."""
    if not text:
        return 0
    return max(1, math.ceil(len(text) / CHARS_PER_TOKEN))
