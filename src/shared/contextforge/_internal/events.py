"""In-process GoF Observer event bus for ContextForge lifecycle events (SRP)."""

from __future__ import annotations

from contextforge._internal.clock import SystemClock
from contextforge.contracts import IClock, IKnowledgeObserver
from contextforge.models import KnowledgeEvent


class KnowledgeEventBus:
    """In-process GoF Observer dispatcher broadcasting :class:`KnowledgeEvent` records."""

    def __init__(self, clock: IClock | None = None) -> None:
        self._observers: list[IKnowledgeObserver] = []
        self._clock: IClock = clock or SystemClock()

    def subscribe(self, observer: IKnowledgeObserver) -> None:
        if observer not in self._observers:
            self._observers.append(observer)

    def unsubscribe(self, observer: IKnowledgeObserver) -> None:
        if observer in self._observers:
            self._observers.remove(observer)

    def publish(self, event_type: str, payload: dict[str, object]) -> KnowledgeEvent:
        event = KnowledgeEvent(
            event_type=event_type,
            payload=payload,
            occurred_at=self._clock.now_iso(),
        )
        for observer in list(self._observers):
            observer.on_event(event)
        return event
