"""In-process GoF Observer event bus with exception isolation and optional async dispatch."""

from __future__ import annotations

from concurrent.futures import Future, ThreadPoolExecutor
import logging
from typing import Callable

from contextforge._internal.clock import SystemClock
from contextforge.contracts import IClock, IKnowledgeObserver
from contextforge.models import KnowledgeEvent

logger = logging.getLogger("contextforge.events")

ErrorHandler = Callable[[IKnowledgeObserver, KnowledgeEvent, Exception], None]


class KnowledgeEventBus:
    """GoF Observer dispatcher isolating observer exceptions and supporting optional async delivery."""

    def __init__(
        self,
        clock: IClock | None = None,
        *,
        async_dispatch: bool = False,
        on_observer_error: ErrorHandler | None = None,
    ) -> None:
        self._observers: list[IKnowledgeObserver] = []
        self._clock: IClock = clock or SystemClock()
        self._async_dispatch = async_dispatch
        self._on_observer_error = on_observer_error
        self._observer_errors: list[tuple[str, str]] = []
        self._executor: ThreadPoolExecutor | None = (
            ThreadPoolExecutor(max_workers=2, thread_name_prefix="cf-event") if async_dispatch else None
        )
        self._pending: list[Future[None]] = []

    def subscribe(self, observer: IKnowledgeObserver) -> None:
        if observer not in self._observers:
            self._observers.append(observer)

    def unsubscribe(self, observer: IKnowledgeObserver) -> None:
        if observer in self._observers:
            self._observers.remove(observer)

    @property
    def observer_errors(self) -> tuple[tuple[str, str], ...]:
        """Snapshot of isolated observer failures as ``(observer_class, error_message)``."""
        return tuple(self._observer_errors)

    def _safe_notify(self, observer: IKnowledgeObserver, event: KnowledgeEvent) -> None:
        try:
            observer.on_event(event)
        except Exception as exc:  # noqa: BLE001 - isolate buggy third-party observers from core ops
            obs_name = type(observer).__name__
            self._observer_errors.append((obs_name, str(exc)))
            logger.warning("Observer '%s' failed on event '%s': %s", obs_name, event.event_type, exc)
            if self._on_observer_error is not None:
                self._on_observer_error(observer, event, exc)

    def publish(self, event_type: str, payload: dict[str, object]) -> KnowledgeEvent:
        event = KnowledgeEvent(
            event_type=event_type,
            payload=payload,
            occurred_at=self._clock.now_iso(),
        )
        for observer in list(self._observers):
            if self._executor is not None:
                self._pending.append(self._executor.submit(self._safe_notify, observer, event))
            else:
                self._safe_notify(observer, event)
        return event

    def flush(self) -> None:
        """Wait for any queued asynchronous observer notifications to complete."""
        for fut in list(self._pending):
            fut.result()
        self._pending.clear()

    def close(self) -> None:
        """Flush pending notifications and release background worker threads."""
        self.flush()
        if self._executor is not None:
            self._executor.shutdown(wait=True)
            self._executor = None
