"""MCP tool backend: hybrid (BM25 + vector, RRF) retrieval over PUBLISHED documents only, formatted for agents (BR-04)."""

from __future__ import annotations

from application.bundles.queries.McpQueryContext.McpQueryContextQuery import McpQueryContextQuery
from domain.common import ErrorOr
from domain.documents import IDocumentRepositoryPort
from domain.rag import HybridFusionStrategy, ILexicalIndexPort, IVectorStorePort

_SNIPPET_CHARS = 700


class McpQueryContextQueryHandler:
    def __init__(self, doc_repo: IDocumentRepositoryPort, lexical_index: ILexicalIndexPort, vector_store: IVectorStorePort) -> None:
        self._docs = doc_repo
        self._lexical = lexical_index
        self._vector = vector_store

    async def handle(self, request: McpQueryContextQuery) -> ErrorOr[str]:
        k = max(request.top_k * 2, 10)
        lex = await self._lexical.search(request.query, project_slug=request.project_slug, top_k=k, include_drafts=False)
        vec = await self._vector.search(request.query, project_slug=request.project_slug, top_k=k, include_drafts=False)
        hits = HybridFusionStrategy.fuse_rrf(lex, vec, request.top_k)
        blocks: list[str] = []
        for h in hits:
            heading = " > ".join(h.headers) if h.headers else h.title
            blocks.append(f"[{h.path}] {heading} (score={h.score:.4f})\n{h.text.strip()[:_SNIPPET_CHARS]}")
        return ErrorOr.ok("\n\n---\n\n".join(blocks))
