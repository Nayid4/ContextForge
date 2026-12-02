"""Pure-Python default in-memory storage adapters (BM25 lexical and n-gram cosine vector)."""

from __future__ import annotations

from collections import Counter
import math
import re
from typing import Sequence

from contextforge._internal.constants import (
    DEFAULT_BM25_B,
    DEFAULT_BM25_K1,
    DEFAULT_VECTOR_DIMS,
    SCORE_PRECISION,
    VECTOR_NGRAM_SIZE,
    WORDS_TO_TOKENS_RATIO,
)
from contextforge.contracts import ILexicalStore, IVectorStore
from contextforge.models import DocumentChunk, SearchHit

_TOKEN_RE = re.compile(r"[a-zA-Z0-9_\u00C0-\u024F]+")


def tokenize(text: str) -> list[str]:
    """Tokenize text into normalized lowercase alphanumeric terms."""
    return [m.group(0).lower() for m in _TOKEN_RE.finditer(text)]


def estimate_tokens(text: str) -> int:
    """Estimate LLM token count using a deterministic words-to-tokens heuristic."""
    words = len(text.split())
    return max(1, int(words * WORDS_TO_TOKENS_RATIO)) if words else 0


class InMemoryLexicalStore(ILexicalStore):
    """Zero-dependency BM25 lexical index implementing :class:`ILexicalStore`."""

    def __init__(self, k1: float = DEFAULT_BM25_K1, b: float = DEFAULT_BM25_B) -> None:
        self._k1 = k1
        self._b = b
        self._chunks: dict[str, DocumentChunk] = {}
        self._doc_tokens: dict[str, list[str]] = {}
        self._term_freqs: dict[str, Counter[str]] = {}

    def index(self, chunks: Sequence[DocumentChunk]) -> None:
        for chunk in chunks:
            tokens = tokenize(f"{chunk.title} {' '.join(chunk.headers)} {chunk.text}")
            self._chunks[chunk.chunk_id] = chunk
            self._doc_tokens[chunk.chunk_id] = tokens
            self._term_freqs[chunk.chunk_id] = Counter(tokens)

    def _compute_doc_frequencies(self, query_terms: set[str]) -> Counter[str]:
        doc_freq: Counter[str] = Counter()
        for tf in self._term_freqs.values():
            for term in query_terms:
                if tf.get(term, 0) > 0:
                    doc_freq[term] += 1
        return doc_freq

    def _score_chunk(
        self,
        chunk_id: str,
        q_terms: list[str],
        doc_freq: Counter[str],
        n_docs: int,
        avg_dl: float,
    ) -> float:
        tf = self._term_freqs[chunk_id]
        dl = len(self._doc_tokens[chunk_id]) or 1
        score = 0.0
        for term in q_terms:
            freq = tf.get(term, 0)
            if freq == 0:
                continue
            df = doc_freq[term]
            idf = math.log((n_docs - df + 0.5) / (df + 0.5) + 1.0)
            denom = freq + self._k1 * (1.0 - self._b + self._b * (dl / max(1.0, avg_dl)))
            score += idf * ((freq * (self._k1 + 1.0)) / denom)
        return score

    def search(self, query: str, top_k: int) -> list[SearchHit]:
        q_terms = tokenize(query)
        if not q_terms or not self._chunks:
            return []

        n_docs = len(self._chunks)
        avg_dl = sum(len(t) for t in self._doc_tokens.values()) / max(1, n_docs)
        doc_freq = self._compute_doc_frequencies(set(q_terms))

        scored: list[SearchHit] = []
        for cid, chunk in self._chunks.items():
            score = self._score_chunk(cid, q_terms, doc_freq, n_docs, avg_dl)
            if score > 0.0:
                scored.append(
                    SearchHit(
                        chunk_id=chunk.chunk_id,
                        doc_id=chunk.doc_id,
                        title=chunk.title,
                        text=chunk.text,
                        score=round(score, SCORE_PRECISION),
                        source_type="lexical",
                        collection=chunk.collection,
                        headers=chunk.headers,
                    )
                )

        scored.sort(key=lambda h: h.score, reverse=True)
        return scored[: max(1, top_k)]

    def clear(self) -> None:
        self._chunks.clear()
        self._doc_tokens.clear()
        self._term_freqs.clear()


class InMemoryVectorStore(IVectorStore):
    """Zero-dependency character/token n-gram cosine vector store implementing :class:`IVectorStore`."""

    def __init__(self, dims: int = DEFAULT_VECTOR_DIMS) -> None:
        self._dims = dims
        self._chunks: dict[str, DocumentChunk] = {}
        self._vectors: dict[str, list[float]] = {}

    def _embed(self, text: str) -> list[float]:
        vec = [0.0] * self._dims
        tokens = tokenize(text)
        features: list[str] = list(tokens)
        for tok in tokens:
            if len(tok) >= VECTOR_NGRAM_SIZE:
                for i in range(len(tok) - VECTOR_NGRAM_SIZE + 1):
                    features.append(tok[i : i + VECTOR_NGRAM_SIZE])
        for feat in features:
            bucket = sum(ord(ch) * (idx + 1) for idx, ch in enumerate(feat)) % self._dims
            vec[bucket] += 1.0
        norm = math.sqrt(sum(v * v for v in vec))
        return [v / norm for v in vec] if norm > 0.0 else vec

    def index(self, chunks: Sequence[DocumentChunk]) -> None:
        for chunk in chunks:
            self._chunks[chunk.chunk_id] = chunk
            self._vectors[chunk.chunk_id] = self._embed(
                f"{chunk.title} {' '.join(chunk.tags)} {chunk.text}"
            )

    def search(self, query: str, top_k: int) -> list[SearchHit]:
        if not self._chunks or not query.strip():
            return []
        q_vec = self._embed(query)
        scored: list[SearchHit] = []
        for cid, chunk in self._chunks.items():
            sim = sum(a * b for a, b in zip(q_vec, self._vectors[cid]))
            if sim > 0.0:
                scored.append(
                    SearchHit(
                        chunk_id=chunk.chunk_id,
                        doc_id=chunk.doc_id,
                        title=chunk.title,
                        text=chunk.text,
                        score=round(sim, SCORE_PRECISION),
                        source_type="vector",
                        collection=chunk.collection,
                        headers=chunk.headers,
                    )
                )
        scored.sort(key=lambda h: h.score, reverse=True)
        return scored[: max(1, top_k)]

    def clear(self) -> None:
        self._chunks.clear()
        self._vectors.clear()
