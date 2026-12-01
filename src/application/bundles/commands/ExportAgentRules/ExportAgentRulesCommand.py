from __future__ import annotations
from dataclasses import dataclass
from typing import Any
from application.common import ICommand

@dataclass(frozen=True)
class ExportAgentRulesCommand(ICommand[list[dict[str, Any]]]):
    project_slug: str = "default"
    targets: tuple[str, ...] = ("CLAUDE.md", ".cursorrules", "AGENTS.md")
    selected_modules: tuple[str, ...] = ()
    write_to_project_root: bool = True
