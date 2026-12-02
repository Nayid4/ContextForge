"""RAG & Hybrid Retrieval Bounded Context (lazy compatibility re-exports for domain.chat)."""

from __future__ import annotations

import importlib
from typing import Any

from domain.rag.chunk_vo import ChunkVO
from domain.rag.embedding_provider_port import IEmbeddingProviderPort
from domain.rag.grounding_policy import GroundingPolicy
from domain.rag.hybrid_fusion_strategy import HybridFusionStrategy
from domain.rag.indexing_job_entity import IndexingJobEntity
from domain.rag.indexing_job_repository_port import IIndexingJobRepositoryPort
from domain.rag.indexing_job_status import IndexingJobStatus
from domain.rag.lexical_index_port import ILexicalIndexPort
from domain.rag.llm_provider_port import ILLMProviderPort
from domain.rag.query_rewriter_policy import QueryRewriterPolicy
from domain.rag.rag_answer_vo import RagAnswerVO
from domain.rag.ranking_policy import RankingPolicy
from domain.rag.search_hit_vo import SearchHitVO
from domain.rag.search_mode import SearchMode
from domain.rag.source_citation_vo import SourceCitationVO
from domain.rag.sovereign_routing_policy import SovereignRoutingPolicy
from domain.rag.vector_store_port import IVectorStorePort

_CHAT_EXPORTS = {
    "AnswerFeedbackEntity",
    "ChatMessageEntity",
    "ChatSessionEntity",
    "IChatRepositoryPort",
    "IFeedbackAndGapRepositoryPort",
    "KnowledgeGapEntity",
}


def __getattr__(name: str) -> Any:
    if name in _CHAT_EXPORTS:
        chat_mod = importlib.import_module("domain.chat")
        return getattr(chat_mod, name)
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")

__all__ = [
    "AnswerFeedbackEntity",
    "ChatMessageEntity",
    "ChatSessionEntity",
    "ChunkVO",
    "GroundingPolicy",
    "HybridFusionStrategy",
    "IChatRepositoryPort",
    "IEmbeddingProviderPort",
    "IFeedbackAndGapRepositoryPort",
    "IIndexingJobRepositoryPort",
    "ILLMProviderPort",
    "ILexicalIndexPort",
    "IVectorStorePort",
    "IndexingJobEntity",
    "IndexingJobStatus",
    "KnowledgeGapEntity",
    "QueryRewriterPolicy",
    "RagAnswerVO",
    "RankingPolicy",
    "SearchHitVO",
    "SearchMode",
    "SourceCitationVO",
    "SovereignRoutingPolicy",
]
