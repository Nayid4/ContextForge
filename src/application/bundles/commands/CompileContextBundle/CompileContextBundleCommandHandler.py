"""Selects published documents, compiles a token-budgeted bundle, persists it and archives a copy in file storage."""

from __future__ import annotations

import logging
import re

from application.bundles.commands.CompileContextBundle.CompileContextBundleCommand import CompileContextBundleCommand
from domain.bundles import BundleCandidateDocVO, ContextBundleEntity, IBundleRepositoryPort
from domain.common import ErrorOr
from domain.documents import DocumentAggregate, IDocumentRepositoryPort
from domain.documents.document_policies import compute_sha256_text
from domain.ports import IFileStorageService

logger = logging.getLogger("contextforge.bundles")
_WORD = re.compile(r"\w{3,}", re.UNICODE)
_EXT = {"markdown": "md", "cursorrules": "cursorrules", "json": "json", "xml": "xml"}
_MIME = {"markdown": "text/markdown", "cursorrules": "text/plain", "json": "application/json", "xml": "application/xml"}


def _relevance(doc: DocumentAggregate, terms: set[str]) -> int:
    haystack = f"{doc.title} {doc.summary} {doc.content_markdown}".lower()
    return sum(haystack.count(t) for t in terms)


class CompileContextBundleCommandHandler:
    def __init__(self, doc_repo: IDocumentRepositoryPort, bundle_repo: IBundleRepositoryPort, storage: IFileStorageService) -> None:
        self._docs = doc_repo
        self._bundles = bundle_repo
        self._storage = storage

    async def handle(self, request: CompileContextBundleCommand) -> ErrorOr[ContextBundleEntity]:
        published = await self._docs.list_all(project_slug=request.project_slug, only_published=True)
        selected = self._select(published, request)
        candidates = [
            BundleCandidateDocVO(
                doc_id=d.id,
                path=d.path,
                title=d.title,
                module_name=d.module_name or "general",
                version_number=d.current_version,
                content_hash=d.content_hash or compute_sha256_text(d.content_markdown),
                content_markdown=d.content_markdown,
            )
            for d in selected
        ]
        compiled = ContextBundleEntity.compile(
            project_slug=request.project_slug,
            name=request.name.strip(),
            candidates=candidates,
            max_tokens=request.max_tokens,
            export_format=request.export_format,
            created_by=request.created_by,
        )
        if compiled.is_error:
            return compiled
        bundle = await self._bundles.save(compiled.value)
        await self._archive(bundle)
        return ErrorOr.ok(bundle)

    @staticmethod
    def _select(published: list[DocumentAggregate], request: CompileContextBundleCommand) -> list[DocumentAggregate]:
        if request.document_paths:
            wanted = set(request.document_paths)
            return [d for d in published if d.path in wanted]
        terms = {t.lower() for t in _WORD.findall(request.query or "")}
        if terms:
            scored = sorted(((_relevance(d, terms), d) for d in published), key=lambda p: p[0], reverse=True)
            return [d for score, d in scored if score > 0]
        return sorted(published, key=lambda d: d.path)

    async def _archive(self, bundle: ContextBundleEntity) -> None:
        try:  # best-effort: the DB row is the source of truth, storage is an exportable copy
            await self._storage.save_bytes(
                category="bundles",
                project_slug=bundle.project_slug,
                file_name=f"{bundle.bundle_id}.{_EXT.get(bundle.export_format, 'txt')}",
                content=bundle.content.encode("utf-8"),
                mime_type=_MIME.get(bundle.export_format, "text/plain"),
            )
        except Exception as exc:  # noqa: BLE001
            logger.warning("Bundle %s archived without storage copy: %s", bundle.bundle_id, exc)
