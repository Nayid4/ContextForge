"""Built-in GoF Strategy implementations for Chunking and Hybrid Ranking (deduplicated)."""

from __future__ import annotations

import re
from typing import Sequence

from contextforge._internal.constants import (
    DEFAULT_LEXICAL_WEIGHT,
    DEFAULT_MAX_CHUNK_CHARS,
    DEFAULT_RRF_K,
    DEFAULT_SLIDING_OVERLAP_CHARS,
    DEFAULT_SLIDING_WINDOW_CHARS,
    DEFAULT_VECTOR_WEIGHT,
    MIN_HEADING_CHUNK_CHARS,
    MIN_SLIDING_WINDOW_CHARS,
    MIN_WEIGHT_SUM,
    SCORE_PRECISION,
)
from contextforge._internal.stores import estimate_tokens
from contextforge.contracts import IChunkingStrategy, IHybridRankingStrategy
from contextforge.models import DocumentChunk, KnowledgeDocument, SearchHit

_HEADING_RE = re.compile(r"^(#{1,6})\s+(.+)$")


def _make_chunk(
    document: KnowledgeDocument,
    chunk_id: str,
    text: str,
    headers: tuple[str, ...],
) -> DocumentChunk:
    return DocumentChunk(
        chunk_id=chunk_id,
        doc_id=document.doc_id,
        title=document.title,
        text=text,
        collection=document.collection,
        headers=headers,
        tags=document.tags,
        token_estimate=estimate_tokens(text),
    )


def _build_fused_hits(
    scores: dict[str, float],
    best_hit: dict[str, SearchHit],
    sources: dict[str, set[str]],
    top_k: int,
) -> list[SearchHit]:
    ranked_ids = sorted(scores.keys(), key=lambda cid: scores[cid], reverse=True)[: max(1, top_k)]
    return [
        SearchHit(
            chunk_id=best_hit[cid].chunk_id,
            doc_id=best_hit[cid].doc_id,
            title=best_hit[cid].title,
            text=best_hit[cid].text,
            score=round(scores[cid], SCORE_PRECISION),
            source_type="hybrid" if len(sources[cid]) > 1 else next(iter(sources[cid])),
            collection=best_hit[cid].collection,
            headers=best_hit[cid].headers,
        )
        for cid in ranked_ids
    ]


def _split_markdown_sections(document: KnowledgeDocument) -> list[tuple[tuple[str, ...], str]]:
    sections: list[tuple[tuple[str, ...], str]] = []
    current_headers: list[str] = [document.title]
    buffer: list[str] = []

    for line in document.content.splitlines():
        match = _HEADING_RE.match(line.strip())
        if not match:
            buffer.append(line)
            continue
        if buffer:
            sections.append((tuple(current_headers), "\n".join(buffer).strip()))
            buffer = []
        level = len(match.group(1))
        current_headers = current_headers[: max(1, level - 1)] + [match.group(2).strip()]

    if buffer:
        sections.append((tuple(current_headers), "\n".join(buffer).strip()))
    return sections


class HeadingAwareChunkingStrategy(IChunkingStrategy):
    """Splits Markdown documents along heading boundaries while respecting max char length."""

    def __init__(self, max_chars: int = DEFAULT_MAX_CHUNK_CHARS) -> None:
        self._max_chars = max(MIN_HEADING_CHUNK_CHARS, max_chars)

    @property
    def name(self) -> str:
        return "heading_aware"

    def chunk(self, document: KnowledgeDocument) -> list[DocumentChunk]:
        chunks: list[DocumentChunk] = []
        idx = 0
        for headers, text in _split_markdown_sections(document):
            if not text:
                continue
            for start in range(0, len(text), self._max_chars):
                segment = text[start : start + self._max_chars].strip()
                if segment:
                    chunks.append(_make_chunk(document, f"{document.doc_id}#c{idx}", segment, headers))
                    idx += 1

        if not chunks and document.content.strip():
            chunks.append(_make_chunk(document, f"{document.doc_id}#c0", document.content.strip(), (document.title,)))
        return chunks


class SlidingWindowChunkingStrategy(IChunkingStrategy):
    """Splits text into overlapping fixed-size character windows."""

    def __init__(
        self,
        window_chars: int = DEFAULT_SLIDING_WINDOW_CHARS,
        overlap_chars: int = DEFAULT_SLIDING_OVERLAP_CHARS,
    ) -> None:
        self._window = max(MIN_SLIDING_WINDOW_CHARS, window_chars)
        self._overlap = max(0, min(overlap_chars, self._window // 2))

    @property
    def name(self) -> str:
        return "sliding_window"

    def chunk(self, document: KnowledgeDocument) -> list[DocumentChunk]:
        text = document.content.strip()
        if not text:
            return []
        step = max(1, self._window - self._overlap)
        chunks: list[DocumentChunk] = []
        for idx, start in enumerate(range(0, len(text), step)):
            segment = text[start : start + self._window].strip()
            if segment:
                chunks.append(_make_chunk(document, f"{document.doc_id}#w{idx}", segment, (document.title,)))
            if start + self._window >= len(text):
                break
        return chunks


class ReciprocalRankFusionStrategy(IHybridRankingStrategy):
    """Reciprocal Rank Fusion (RRF) combining lexical and vector rankings."""

    def __init__(self, k: int = DEFAULT_RRF_K) -> None:
        self._k = max(1, k)

    @property
    def name(self) -> str:
        return "rrf"

    def fuse(
        self,
        lexical_hits: Sequence[SearchHit],
        vector_hits: Sequence[SearchHit],
        top_k: int,
    ) -> list[SearchHit]:
        scores: dict[str, float] = {}
        best_hit: dict[str, SearchHit] = {}
        sources: dict[str, set[str]] = {}

        for source_name, hits in (("lexical", lexical_hits), ("vector", vector_hits)):
            for rank, hit in enumerate(hits, start=1):
                scores[hit.chunk_id] = scores.get(hit.chunk_id, 0.0) + 1.0 / (self._k + rank)
                best_hit.setdefault(hit.chunk_id, hit)
                sources.setdefault(hit.chunk_id, set()).add(source_name)

        return _build_fused_hits(scores, best_hit, sources, top_k)


class WeightedLinearRankingStrategy(IHybridRankingStrategy):
    """Normalized weighted linear combination of lexical and vector scores."""

    def __init__(
        self,
        lexical_weight: float = DEFAULT_LEXICAL_WEIGHT,
        vector_weight: float = DEFAULT_VECTOR_WEIGHT,
    ) -> None:
        total = max(MIN_WEIGHT_SUM, lexical_weight + vector_weight)
        self._lw = lexical_weight / total
        self._vw = vector_weight / total

    @property
    def name(self) -> str:
        return "weighted"

    def fuse(
        self,
        lexical_hits: Sequence[SearchHit],
        vector_hits: Sequence[SearchHit],
        top_k: int,
    ) -> list[SearchHit]:
        max_lex = max((h.score for h in lexical_hits), default=1.0) or 1.0
        max_vec = max((h.score for h in vector_hits), default=1.0) or 1.0
        scores: dict[str, float] = {}
        best_hit: dict[str, SearchHit] = {}
        sources: dict[str, set[str]] = {}

        weighted_inputs = (
            ("lexical", lexical_hits, self._lw, max_lex),
            ("vector", vector_hits, self._vw, max_vec),
        )
        for source_name, hits, weight, scale in weighted_inputs:
            for hit in hits:
                scores[hit.chunk_id] = scores.get(hit.chunk_id, 0.0) + weight * (hit.score / scale)
                best_hit.setdefault(hit.chunk_id, hit)
                sources.setdefault(hit.chunk_id, set()).add(source_name)

        return _build_fused_hits(scores, best_hit, sources, top_k)
