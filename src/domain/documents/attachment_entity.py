"""Binary document attachment entity with SHA-256 checksum and extracted text (RF-DOC-005)."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone


@dataclass(frozen=True)
class AttachmentEntity:
    id: str
    book_id: str
    project_slug: str
    file_name: str
    storage_key: str
    mime_type: str
    size_bytes: int
    sha256_checksum: str
    extracted_text: str = ""
    uploaded_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))

    @property
    def is_image(self) -> bool:
        return self.mime_type.lower().startswith("image/")

    @property
    def has_extracted_text(self) -> bool:
        return bool(self.extracted_text.strip())

    @property
    def size_kb(self) -> float:
        return round(max(0, self.size_bytes) / 1024.0, 2)

    def citation_path(self, doc_path: str) -> str:
        """Canonical RAG citation identifier for indexed attachment text (BR-11)."""
        return f"{doc_path}#{self.file_name}"
