"""Unit tests for lexical, vector, and hybrid search modes and ranking strategies."""

from __future__ import annotations

import pytest

from contextforge import ContextForge, UnknownStrategyError

from .conftest import sample_docs


def test_ingest_search_modes_and_ranking_strategies() -> None:
    engine = ContextForge()
    report = engine.ingest(sample_docs())
    assert report.documents_indexed == 2
    assert report.chunks_created >= 2
    assert engine.document_count == 2

    lex_hits = engine.search("exponential backoff webhooks", top_k=2, mode="lexical")
    vec_hits = engine.search("exponential backoff webhooks", top_k=2, mode="vector")
    rrf_hits = engine.search("exponential backoff webhooks", top_k=2, mode="hybrid", ranking="rrf")
    weighted_hits = engine.search("exponential backoff webhooks", top_k=2, mode="hybrid", ranking="weighted")
    filtered = engine.search("agent", top_k=5, collection="product")

    assert lex_hits and lex_hits[0].doc_id == "arch/webhooks.md"
    assert vec_hits and vec_hits[0].doc_id == "arch/webhooks.md"
    assert rrf_hits and rrf_hits[0].doc_id == "arch/webhooks.md"
    assert weighted_hits and weighted_hits[0].doc_id == "arch/webhooks.md"
    assert all(h.collection == "product" for h in filtered)


def test_search_validation_and_unknown_mode_errors() -> None:
    engine = ContextForge()
    with pytest.raises(ValueError):
        engine.search("   ")
    with pytest.raises(ValueError):
        engine.search("webhooks", top_k=0)
    with pytest.raises(UnknownStrategyError):
        engine.search("test", mode="invalid_mode")
