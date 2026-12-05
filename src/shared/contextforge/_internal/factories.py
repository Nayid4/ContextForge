"""Simple Factory / Registry collaborators for Chunking, Ranking, and polymorphic Retrieval modes."""

from __future__ import annotations

from typing import Callable

from contextforge._internal.constants import (
    DEFAULT_CHUNK_OVERLAP_CHARS,
    DEFAULT_MAX_CHUNK_CHARS,
    HYBRID_CANDIDATE_FACTOR,
    MIN_HYBRID_CANDIDATES,
)
from contextforge._internal.strategies import (
    HeadingAwareChunkingStrategy,
    ReciprocalRankFusionStrategy,
    SlidingWindowChunkingStrategy,
    WeightedLinearRankingStrategy,
)
from contextforge.contracts import (
    IChunkingStrategy,
    IHybridRankingStrategy,
    ILexicalStore,
    IVectorStore,
)
from contextforge.exceptions import UnknownStrategyError
from contextforge.models import SearchHit

RetrievalHandler = Callable[[str, int, str], list[SearchHit]]


class StrategyFactory:
    """Registry Factory for creating/resolving chunking and hybrid ranking strategies."""

    def __init__(
        self,
        max_chunk_chars: int = DEFAULT_MAX_CHUNK_CHARS,
        chunk_overlap_chars: int = DEFAULT_CHUNK_OVERLAP_CHARS,
    ) -> None:
        self._chunkers: dict[str, IChunkingStrategy] = {}
        self._rankers: dict[str, IHybridRankingStrategy] = {}

        self.register_chunker(HeadingAwareChunkingStrategy(max_chars=max_chunk_chars))
        self.register_chunker(
            SlidingWindowChunkingStrategy(window_chars=max_chunk_chars, overlap_chars=chunk_overlap_chars)
        )
        self.register_ranker(ReciprocalRankFusionStrategy())
        self.register_ranker(WeightedLinearRankingStrategy())

    def register_chunker(self, strategy: IChunkingStrategy, alias: str | None = None) -> None:
        self._chunkers[(alias or strategy.name).strip().lower()] = strategy

    def register_ranker(self, strategy: IHybridRankingStrategy, alias: str | None = None) -> None:
        self._rankers[(alias or strategy.name).strip().lower()] = strategy

    def get_chunker(self, name: str) -> IChunkingStrategy:
        key = name.strip().lower()
        strategy = self._chunkers.get(key)
        if strategy is None:
            raise UnknownStrategyError(name, kind="chunking strategy")
        return strategy

    def get_ranker(self, name: str) -> IHybridRankingStrategy:
        key = name.strip().lower()
        strategy = self._rankers.get(key)
        if strategy is None:
            raise UnknownStrategyError(name, kind="ranking strategy")
        return strategy

    @property
    def chunker_names(self) -> tuple[str, ...]:
        return tuple(sorted(self._chunkers.keys()))

    @property
    def ranker_names(self) -> tuple[str, ...]:
        return tuple(sorted(self._rankers.keys()))


class RetrieverFactory:
    """Polymorphic dispatch registry for ``lexical``, ``vector``, and ``hybrid`` retrieval modes."""

    def __init__(
        self,
        lexical_store: ILexicalStore,
        vector_store: IVectorStore,
        strategy_factory: StrategyFactory,
    ) -> None:
        self._lexical = lexical_store
        self._vector = vector_store
        self._strategies = strategy_factory
        self._modes: dict[str, RetrievalHandler] = {
            "lexical": self._retrieve_lexical,
            "vector": self._retrieve_vector,
            "hybrid": self._retrieve_hybrid,
        }

    def _retrieve_lexical(self, query: str, top_k: int, _ranking_strategy: str) -> list[SearchHit]:
        return self._lexical.search(query, top_k=top_k)

    def _retrieve_vector(self, query: str, top_k: int, _ranking_strategy: str) -> list[SearchHit]:
        return self._vector.search(query, top_k=top_k)

    def _retrieve_hybrid(self, query: str, top_k: int, ranking_strategy: str) -> list[SearchHit]:
        candidate_k = max(top_k * HYBRID_CANDIDATE_FACTOR, MIN_HYBRID_CANDIDATES)
        lex_hits = self._lexical.search(query, top_k=candidate_k)
        vec_hits = self._vector.search(query, top_k=candidate_k)
        ranker = self._strategies.get_ranker(ranking_strategy)
        return ranker.fuse(lex_hits, vec_hits, top_k=top_k)

    def retrieve(
        self,
        query: str,
        *,
        top_k: int,
        mode: str,
        ranking_strategy: str,
    ) -> list[SearchHit]:
        handler = self._modes.get(mode.strip().lower())
        if handler is None:
            raise UnknownStrategyError(mode, kind="retrieval mode")
        return handler(query, top_k, ranking_strategy)
