from __future__ import annotations
from application.bundles.queries.McpQueryContext.McpQueryContextQuery import McpQueryContextQuery
from domain.common import DomainError

class McpQueryContextQueryValidation:
    def validate(self, request: McpQueryContextQuery) -> list[DomainError]:
        errs: list[DomainError] = []
        if not request.query.strip():
            errs.append(DomainError.validation("empty_mcp_query", "La consulta MCP no puede estar vacía."))
        if not 1 <= request.top_k <= 20:
            errs.append(DomainError.validation("invalid_top_k", "top_k debe estar entre 1 y 20."))
        return errs
