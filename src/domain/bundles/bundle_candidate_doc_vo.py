"""Published document snapshot offered to the bundle compiler."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class BundleCandidateDocVO:
    doc_id: str
    path: str
    title: str
    module_name: str
    version_number: int
    content_hash: str
    content_markdown: str
