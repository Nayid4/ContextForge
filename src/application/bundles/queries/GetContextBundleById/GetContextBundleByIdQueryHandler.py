from __future__ import annotations
from application.bundles.queries.GetContextBundleById.GetContextBundleByIdQuery import GetContextBundleByIdQuery
from domain.bundles import ContextBundleEntity, IBundleRepositoryPort
from domain.common import DomainError, ErrorOr

class GetContextBundleByIdQueryHandler:
    def __init__(self, bundle_repo: IBundleRepositoryPort) -> None:
        self._bundles = bundle_repo

    async def handle(self, request: GetContextBundleByIdQuery) -> ErrorOr[ContextBundleEntity]:
        found = await self._bundles.get_by_id(request.bundle_id, request.project_slug)
        if found is None:
            return ErrorOr.fail(DomainError.not_found("bundle_not_found", f"Bundle '{request.bundle_id}' no existe."))
        return ErrorOr.ok(found)
