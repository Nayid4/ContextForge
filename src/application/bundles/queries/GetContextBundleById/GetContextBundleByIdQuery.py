from __future__ import annotations
from dataclasses import dataclass
from application.common import IQuery
from domain.bundles import ContextBundleEntity

@dataclass(frozen=True)
class GetContextBundleByIdQuery(IQuery[ContextBundleEntity]):
    bundle_id: str
    project_slug: str | None = None
