"""Project webhook subscription entity for publication and reindexing events."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone


@dataclass(frozen=True)
class WebhookEntity:
    webhook_id: str
    project_slug: str
    url: str
    events: tuple[str, ...] = ("document.published", "document.indexed")
    secret: str = ""
    secret_encrypted: str = ""
    is_active: bool = True
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))

    def subscribes_to(self, event_name: str) -> bool:
        if not self.is_active:
            return False
        return "*" in self.events or event_name in self.events

    @property
    def has_signing_secret(self) -> bool:
        return bool(self.secret or self.secret_encrypted)
