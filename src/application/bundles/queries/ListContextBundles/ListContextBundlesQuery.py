from __future__ import annotations
from dataclasses import dataclass
from application.common import IQuery
from domain.bundles import ContextBundleEntity
from domain.common import PagedResult

@dataclass(frozen=True)
class ListContextBundlesQuery(IQuery[PagedResult[ContextBundleEntity]]):
    project_slug: str = "default"
    page: int = 1
    page_size: int = 10
