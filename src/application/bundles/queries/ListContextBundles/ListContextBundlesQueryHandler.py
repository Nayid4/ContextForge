from __future__ import annotations
from application.bundles.queries.ListContextBundles.ListContextBundlesQuery import ListContextBundlesQuery
from domain.bundles import ContextBundleEntity, IBundleRepositoryPort
from domain.common import ErrorOr, PagedResult, PageParams

class ListContextBundlesQueryHandler:
    def __init__(self, bundle_repo: IBundleRepositoryPort) -> None:
        self._bundles = bundle_repo

    async def handle(self, request: ListContextBundlesQuery) -> ErrorOr[PagedResult[ContextBundleEntity]]:
        paged = await self._bundles.list_paginated(
            project_slug=request.project_slug, pagination=PageParams(page=request.page, page_size=request.page_size)
        )
        return ErrorOr.ok(paged)
