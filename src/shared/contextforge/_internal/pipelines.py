"""Internal RAG Q&A and Context Bundle compilation pipelines delegated by ContextForge Facade."""

from __future__ import annotations

from typing import Callable, Sequence
import uuid

from contextforge._internal.clock import SystemClock
from contextforge._internal.constants import (
    BUNDLE_ID_HEX_LENGTH,
    DEFAULT_EXCERPT_CHARS,
    LATENCY_PRECISION,
    MIN_BUNDLE_QUERY_HITS,
)
from contextforge._internal.exporters import BundleExporterRegistry
from contextforge._internal.factories import StrategyFactory
from contextforge._internal.rules import DocumentRuleChain
from contextforge._internal.stores import estimate_tokens
from contextforge.contracts import IClock, ILexicalStore, ILLMProvider, IVectorStore
from contextforge.exceptions import ProviderUnavailableError
from contextforge.models import (
    ContextBundle,
    IngestionReport,
    KnowledgeDocument,
    RagResponse,
    SearchHit,
    SourceCitation,
)

DEFAULT_RAG_SYSTEM_PROMPT = (
    "Answer strictly using the provided knowledge context and cite source numbers like [1]."
)


def execute_ingest_pipeline(
    *,
    documents: Sequence[KnowledgeDocument],
    chunking_strategy: str,
    strategies: StrategyFactory,
    rule_chain: DocumentRuleChain,
    lexical_store: ILexicalStore,
    vector_store: IVectorStore,
    documents_by_id: dict[str, KnowledgeDocument],
    clock: IClock | None = None,
) -> IngestionReport:
    """Validate, chunk, and index documents into lexical and vector stores."""
    active_clock: IClock = clock or SystemClock()
    started = active_clock.perf_counter()
    chunker = strategies.get_chunker(chunking_strategy)
    total_chunks = 0
    doc_ids: list[str] = []

    for doc in documents:
        rule_chain.validate_all(doc)
        chunks = chunker.chunk(doc)
        lexical_store.index(chunks)
        vector_store.index(chunks)
        documents_by_id[doc.doc_id] = doc
        total_chunks += len(chunks)
        doc_ids.append(doc.doc_id)

    elapsed = round((active_clock.perf_counter() - started) * 1000.0, LATENCY_PRECISION)
    return IngestionReport(
        documents_indexed=len(doc_ids),
        chunks_created=total_chunks,
        chunking_strategy=chunker.name,
        doc_ids=tuple(doc_ids),
        latency_ms=elapsed,
    )


def execute_rag_pipeline(
    *,
    question: str,
    hits: Sequence[SearchHit],
    llm_provider: ILLMProvider,
    retrieval_mode: str,
    ranking_strategy: str,
    system_prompt: str | None = None,
    clock: IClock | None = None,
) -> RagResponse:
    """Assemble grounded context prompt, invoke ILLMProvider, and attach SourceCitations."""
    active_clock: IClock = clock or SystemClock()
    started = active_clock.perf_counter()
    citations = tuple(
        SourceCitation(
            doc_id=h.doc_id,
            title=h.title,
            chunk_id=h.chunk_id,
            score=h.score,
            excerpt=h.text[:DEFAULT_EXCERPT_CHARS],
            headers=h.headers,
        )
        for h in hits
    )
    context_block = "\n".join(
        f"[{idx}] ({c.doc_id} - {c.title}): {c.excerpt}"
        for idx, c in enumerate(citations, start=1)
    )
    prompt = (
        f"Context:\n{context_block}\n\nQuestion: {question}"
        if context_block
        else f"Question: {question}"
    )
    sys_msg = system_prompt or DEFAULT_RAG_SYSTEM_PROMPT

    try:
        answer = llm_provider.generate(prompt, system_prompt=sys_msg)
    except Exception as exc:
        raise ProviderUnavailableError(llm_provider.provider_name, str(exc)) from exc

    elapsed = round((active_clock.perf_counter() - started) * 1000.0, LATENCY_PRECISION)
    return RagResponse(
        question=question,
        answer=answer,
        citations=citations,
        provider_name=llm_provider.provider_name,
        retrieval_mode=retrieval_mode,
        ranking_strategy=ranking_strategy,
        grounded=len(citations) > 0,
        latency_ms=elapsed,
    )


def _select_bundle_candidates(
    documents_by_id: dict[str, KnowledgeDocument],
    *,
    query: str | None,
    document_ids: Sequence[str] | None,
    search_fn: Callable[[str, int], list[SearchHit]],
) -> list[KnowledgeDocument]:
    if document_ids is not None:
        return [documents_by_id[did] for did in document_ids if did in documents_by_id]
    if query and query.strip():
        hits = search_fn(query, max(MIN_BUNDLE_QUERY_HITS, len(documents_by_id)))
        seen: set[str] = set()
        selected: list[KnowledgeDocument] = []
        for hit in hits:
            if hit.doc_id not in seen and hit.doc_id in documents_by_id:
                seen.add(hit.doc_id)
                selected.append(documents_by_id[hit.doc_id])
        return selected
    return list(documents_by_id.values())


def execute_bundle_pipeline(
    *,
    name: str,
    documents_by_id: dict[str, KnowledgeDocument],
    exporters: BundleExporterRegistry,
    export_format: str,
    max_tokens: int,
    query: str | None,
    document_ids: Sequence[str] | None,
    search_fn: Callable[[str, int], list[SearchHit]],
    clock: IClock | None = None,
) -> ContextBundle:
    """Select documents within token budget and serialize via registered IBundleExporter."""
    active_clock: IClock = clock or SystemClock()
    exporter = exporters.get(export_format)
    ordered_docs = _select_bundle_candidates(
        documents_by_id,
        query=query,
        document_ids=document_ids,
        search_fn=search_fn,
    )

    included: list[KnowledgeDocument] = []
    omitted: list[str] = []
    used_tokens = 0
    for doc in ordered_docs:
        doc_tokens = estimate_tokens(f"{doc.title}\n{doc.content}")
        if used_tokens + doc_tokens <= max_tokens:
            included.append(doc)
            used_tokens += doc_tokens
        else:
            omitted.append(doc.doc_id)

    serialized = exporter.export(
        name=name,
        documents=included,
        estimated_tokens=used_tokens,
        max_tokens=max_tokens,
    )
    return ContextBundle(
        bundle_id=f"bnd-{uuid.uuid4().hex[:BUNDLE_ID_HEX_LENGTH]}",
        name=name,
        export_format=exporter.format_name,
        content=serialized,
        included_doc_ids=tuple(d.doc_id for d in included),
        omitted_doc_ids=tuple(omitted),
        estimated_tokens=used_tokens,
        max_tokens=max_tokens,
        created_at=active_clock.now_iso(),
    )
