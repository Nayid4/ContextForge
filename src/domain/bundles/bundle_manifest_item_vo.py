"""Manifest line of a compiled bundle: which document/version was included or omitted (BR-15)."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class BundleManifestItemVO:
    doc_id: str
    path: str
    version_number: int
    content_hash: str
    included: bool
    token_count: int
