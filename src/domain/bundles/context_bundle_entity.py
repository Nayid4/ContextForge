"""Context Bundle entity: greedy, token-budgeted, hash-verifiable compilation of published documents (RF-BND-001)."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
import hashlib
from typing import Sequence
import uuid

from domain.bundles.bundle_candidate_doc_vo import BundleCandidateDocVO
from domain.bundles.bundle_manifest_item_vo import BundleManifestItemVO
from domain.bundles.bundle_renderer import SUPPORTED_EXPORT_FORMATS, render_bundle
from domain.bundles.token_estimator import estimate_token_count
from domain.common import DomainError, ErrorOr


@dataclass(frozen=True)
class ContextBundleEntity:
    bundle_id: str
    project_slug: str
    name: str
    export_format: str
    content: str
    max_tokens: int
    estimated_tokens: int
    bundle_hash: str
    items: tuple[BundleManifestItemVO, ...] = ()
    created_by: str = "system"
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))

    @property
    def included_paths(self) -> tuple[str, ...]:
        return tuple(i.path for i in self.items if i.included)

    @property
    def omitted_paths(self) -> tuple[str, ...]:
        return tuple(i.path for i in self.items if not i.included)

    @classmethod
    def compile(
        cls,
        *,
        project_slug: str,
        name: str,
        candidates: Sequence[BundleCandidateDocVO],
        max_tokens: int,
        export_format: str = "markdown",
        created_by: str = "system",
    ) -> ErrorOr[ContextBundleEntity]:
        fmt = export_format.strip().lower()
        if fmt not in SUPPORTED_EXPORT_FORMATS:
            return ErrorOr.fail(DomainError.validation("unknown_export_format", f"Formato no soportado: '{export_format}'."))
        if max_tokens < 1:
            return ErrorOr.fail(DomainError.validation("invalid_max_tokens", "max_tokens debe ser mayor que cero."))
        if not candidates:
            return ErrorOr.fail(DomainError.validation("no_documents_to_bundle", "No hay documentos publicados para compilar."))

        included: list[BundleCandidateDocVO] = []
        for cand in candidates:
            trial = render_bundle(fmt, name, project_slug, [*included, cand])
            if estimate_token_count(trial) <= max_tokens:
                included.append(cand)
        if not included:
            return ErrorOr.fail(
                DomainError.validation(
                    "token_budget_too_small",
                    f"El presupuesto de {max_tokens} tokens no alcanza para incluir ningún documento.",
                    max_tokens=max_tokens,
                )
            )

        content = render_bundle(fmt, name, project_slug, included)
        included_ids = {d.doc_id for d in included}
        manifest = tuple(
            BundleManifestItemVO(
                doc_id=d.doc_id,
                path=d.path,
                version_number=d.version_number,
                content_hash=d.content_hash,
                included=d.doc_id in included_ids,
                token_count=estimate_token_count(d.content_markdown),
            )
            for d in candidates
        )
        return ErrorOr.ok(
            cls(
                bundle_id=f"bnd-{uuid.uuid4().hex[:12]}",
                project_slug=project_slug,
                name=name,
                export_format=fmt,
                content=content,
                max_tokens=max_tokens,
                estimated_tokens=estimate_token_count(content),
                bundle_hash=hashlib.sha256(content.encode("utf-8")).hexdigest(),
                items=manifest,
                created_by=created_by,
            )
        )
