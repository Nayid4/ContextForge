from __future__ import annotations
from application.bundles.queries.GetContextBundleById.GetContextBundleByIdQuery import GetContextBundleByIdQuery
from domain.common import DomainError

class GetContextBundleByIdQueryValidation:
    def validate(self, request: GetContextBundleByIdQuery) -> list[DomainError]:
        return [] if request.bundle_id.strip() else [DomainError.validation("empty_bundle_id", "bundle_id es obligatorio.")]
