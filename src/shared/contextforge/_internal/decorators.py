"""Structural Decorator for cross-cutting operational auditing with injectable IClock."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Callable, Generic, TypeVar

from contextforge._internal.clock import SystemClock
from contextforge._internal.constants import LATENCY_PRECISION
from contextforge.contracts import IClock

TResult = TypeVar("TResult")


@dataclass(frozen=True)
class AuditRecord:
    """Single execution trace entry recorded by :class:`AuditingOperationDecorator`."""

    operation: str
    succeeded: bool
    latency_ms: float
    timestamp: str
    error_code: str | None = None


class OperationExecutor(Generic[TResult]):
    """Base callable wrapper representing an executable operation."""

    def __init__(self, operation_name: str, fn: Callable[[], TResult]) -> None:
        self.operation_name = operation_name
        self._fn = fn

    def execute(self) -> TResult:
        return self._fn()


class AuditingOperationDecorator(OperationExecutor[TResult]):
    """Structural Decorator that measures latency and appends structured audit records."""

    def __init__(
        self,
        wrapped: OperationExecutor[TResult],
        audit_sink: list[AuditRecord],
        *,
        enabled: bool = True,
        clock: IClock | None = None,
    ) -> None:
        self.operation_name = wrapped.operation_name
        self._wrapped = wrapped
        self._audit_sink = audit_sink
        self._enabled = enabled
        self._clock: IClock = clock or SystemClock()

    def _record(self, started: float, *, succeeded: bool, error_code: str | None = None) -> None:
        if not self._enabled:
            return
        elapsed = round((self._clock.perf_counter() - started) * 1000.0, LATENCY_PRECISION)
        self._audit_sink.append(
            AuditRecord(
                operation=self.operation_name,
                succeeded=succeeded,
                latency_ms=elapsed,
                timestamp=self._clock.now_iso(),
                error_code=error_code,
            )
        )

    def execute(self) -> TResult:
        started = self._clock.perf_counter()
        try:
            result = self._wrapped.execute()
            self._record(started, succeeded=True)
            return result
        except Exception as exc:
            self._record(started, succeeded=False, error_code=getattr(exc, "code", type(exc).__name__))
            raise
