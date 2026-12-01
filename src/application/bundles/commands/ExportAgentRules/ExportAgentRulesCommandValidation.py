from __future__ import annotations
from application.bundles.commands.ExportAgentRules.ExportAgentRulesCommand import ExportAgentRulesCommand
from domain.common import DomainError

class ExportAgentRulesCommandValidation:
    def validate(self, request: ExportAgentRulesCommand) -> list[DomainError]:
        if not request.project_slug.strip():
            return [DomainError.validation("empty_project_slug", "El proyecto es obligatorio.")]
        return []
