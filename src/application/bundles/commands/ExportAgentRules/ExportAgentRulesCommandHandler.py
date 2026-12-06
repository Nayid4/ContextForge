"""Exports CLAUDE.md / .cursorrules / AGENTS.md from published docs (DIP: zero infrastructure imports)."""

from __future__ import annotations

from pathlib import Path
from typing import Any, Callable, Sequence

from application.bundles.commands.ExportAgentRules.ExportAgentRulesCommand import ExportAgentRulesCommand
from domain.common import ErrorOr
from domain.documents import DocumentAggregate, IDocumentRepositoryPort

Exporter = Callable[..., list[dict[str, Any]]]
DEFAULT_AGENT_RULES_DIR = Path("./data/storage/agent_rules")


class ExportAgentRulesCommandHandler:
    def __init__(
        self,
        doc_repo: IDocumentRepositoryPort,
        exporter: Exporter,
        *,
        allow_disk_write: bool = False,
        output_root: Path = DEFAULT_AGENT_RULES_DIR,
    ) -> None:
        self._docs = doc_repo
        self._export = exporter
        self._allow_disk_write = allow_disk_write
        self._output_root = output_root

    async def handle(self, request: ExportAgentRulesCommand) -> ErrorOr[list[dict[str, Any]]]:
        docs: Sequence[DocumentAggregate] = await self._docs.list_all(
            project_slug=request.project_slug,
            only_published=True,
        )
        if request.selected_modules:
            allowed = set(request.selected_modules)
            docs = [d for d in docs if (d.module_name or "general") in allowed]
        writable = request.write_to_project_root and self._allow_disk_write
        files = self._export(
            project_slug=request.project_slug,
            docs=docs,
            targets=request.targets,
            output_root=self._output_root,
            write_to_disk=writable,
        )
        return ErrorOr.ok(files)
