from __future__ import annotations
from dataclasses import dataclass
from application.common import ICommand
from domain.bundles import ContextBundleEntity

@dataclass(frozen=True)
class CompileContextBundleCommand(ICommand[ContextBundleEntity]):
    name: str
    project_slug: str = "default"
    document_paths: tuple[str, ...] = ()
    query: str | None = None
    max_tokens: int = 4000
    export_format: str = "markdown"
    created_by: str = "system"
