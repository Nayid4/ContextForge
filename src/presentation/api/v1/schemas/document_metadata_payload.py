"""Document non-versioned metadata patch payload (INT-022)."""

from __future__ import annotations

from typing import Any
from pydantic import BaseModel, Field


class DocumentMetadataPayload(BaseModel):
    path: str = Field(..., min_length=1, max_length=300)
    project_slug: str = "default"
    metadata: dict[str, Any] | None = None
