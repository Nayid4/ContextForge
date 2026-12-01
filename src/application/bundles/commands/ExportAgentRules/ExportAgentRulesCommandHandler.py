"""Exports CLAUDE.md / .cursorrules / AGENTS.md from published docs (exporter injected: DIP, OCP)."""

from __future__ import annotations

from pathlib import Path
from typing import Any, Callable, Sequence

from application.bundles.commands.ExportAgentRules.ExportAgentRulesCommand import ExportAgentRulesCommand
from domain.common import ErrorOr
from domain.documents import DocumentAggregate, IDocumentRepositoryPort
from infrastructure.options.runtime_environment import RuntimeEnvironment

Exporter = Callable[..., list[dict[str, Any]]]


class ExportAgentRulesCommandHandler:
    def __init__(self, doc_repo: IDocumentRepositoryPort, exporter: Exporter) -> None:
        self._docs = doc_repo
        self._export = exporter

    async def handle(self, request: ExportAgentRulesCommand) -> ErrorOr[list[dict[str, Any]]]:
        docs: Sequence[DocumentAggregate] = await self._docs.list_all(project_slug=request.project_slug, only_published=True)
        if request.selected_modules:
            allowed = set(request.selected_modules)
            docs = [d for d in docs if (d.module_name or "general") in allowed]
        writable = request.write_to_project_root and not RuntimeEnvironment.detect().is_serverless  # read-only FS on Vercel
        files = self._export(
            project_slug=request.project_slug,
            docs=docs,
            targets=request.targets,
            output_root=Path("./data/storage/agent_rules"),
            write_to_disk=writable,
        )
        return ErrorOr.ok(files)
