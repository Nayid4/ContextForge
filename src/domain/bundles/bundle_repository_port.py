"""Context Bundle repository port (DIP)."""

from __future__ import annotations

from typing import Protocol

from domain.bundles.context_bundle_entity import ContextBundleEntity
from domain.common import PagedResult, PageParams


class IBundleRepositoryPort(Protocol):
    async def save(self, bundle: ContextBundleEntity) -> ContextBundleEntity: ...
    async def get_by_id(self, bundle_id: str, project_slug: str | None = None) -> ContextBundleEntity | None: ...
    async def list_by_project(self, project_slug: str) -> list[ContextBundleEntity]: ...
    async def list_paginated(
        self, *, project_slug: str, pagination: PageParams = PageParams()
    ) -> PagedResult[ContextBundleEntity]: ...
