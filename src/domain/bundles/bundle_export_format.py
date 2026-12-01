"""Supported Context Bundle export formats (Markdown, CursorRules, JSON, XML)."""

from __future__ import annotations

from enum import Enum

from domain.common import DomainError, ErrorOr


class BundleExportFormat(str, Enum):
    MARKDOWN = "markdown"
    CURSORRULES = "cursorrules"
    JSON = "json"
    XML = "xml"

    @classmethod
    def parse(cls, raw: str) -> ErrorOr[BundleExportFormat]:
        norm = raw.strip().lower()
        for member in cls:
            if member.value == norm:
                return ErrorOr.ok(member)
        return ErrorOr.fail(
            DomainError.validation(
                "unknown_export_format",
                f"Formato de exportación '{raw}' no registrado. Soportados: markdown, cursorrules, json, xml.",
            )
        )
