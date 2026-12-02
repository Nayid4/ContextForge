"""Default system clock adapter implementing :class:`IClock` (DIP)."""

from __future__ import annotations

from datetime import datetime, timezone
import time

from contextforge.contracts import IClock


class SystemClock(IClock):
    """Production clock delegating to UTC system time and monotonic perf_counter."""

    def now_iso(self) -> str:
        return datetime.now(timezone.utc).isoformat()

    def perf_counter(self) -> float:
        return time.perf_counter()
