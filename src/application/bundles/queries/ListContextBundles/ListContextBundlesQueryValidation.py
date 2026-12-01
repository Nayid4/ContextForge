from __future__ import annotations
from application.bundles.queries.ListContextBundles.ListContextBundlesQuery import ListContextBundlesQuery
from domain.common import DomainError

class ListContextBundlesQueryValidation:
    def validate(self, request: ListContextBundlesQuery) -> list[DomainError]:
        if request.page < 1 or not 1 <= request.page_size <= 100:
            return [DomainError.validation("invalid_pagination", "page >= 1 y page_size entre 1 y 100.")]
        return []
