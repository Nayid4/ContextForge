"""Unit tests for ContextForge public API boundary (__all__) and ContextForgeBuilder."""

from __future__ import annotations

import pytest

import contextforge
from contextforge import ContextForgeBuilder, DocumentValidationError, KnowledgeDocument

from .conftest import (
    CsvBundleExporter,
    FakeLexicalStore,
    FakeVectorStore,
    FixedBoostRanker,
    NoDraftRule,
    SingleParagraphChunker,
    SpyObserver,
    StubLLMProvider,
    sample_docs,
)


def test_public_api_boundary_hides_internals() -> None:
    assert contextforge.__version__ == "1.0.0"
    assert all(not name.startswith("_internal") for name in contextforge.__all__)
    assert "ContextForge" in contextforge.__all__
    assert "ContextForgeBuilder" in contextforge.__all__


def test_builder_with_test_doubles_and_third_party_extensions() -> None:
    fake_lex = FakeLexicalStore()
    fake_vec = FakeVectorStore()
    spy = SpyObserver()

    engine = (
        ContextForgeBuilder()
        .with_stores(lexical_store=fake_lex, vector_store=fake_vec)
        .with_llm_provider(StubLLMProvider("Custom extension answer [1]"))
        .with_chunking_strategy(SingleParagraphChunker())
        .with_ranking_strategy(FixedBoostRanker())
        .with_exporter(CsvBundleExporter())
        .with_rule(NoDraftRule())
        .with_observer(spy)
        .build()
    )

    assert "single_paragraph" in engine.available_chunkers
    assert "fixed_boost" in engine.available_rankers
    assert "csv" in engine.available_export_formats

    engine.ingest(sample_docs(), chunking_strategy="single_paragraph")
    assert len(fake_lex.indexed) == 2
    assert len(fake_vec.indexed) == 2

    hits = engine.search("anything", top_k=1, ranking="fixed_boost")
    assert len(hits) == 1

    bundle = engine.compile_bundle("CSV Pack", export_format="csv", max_tokens=500)
    assert "doc_id,title,collection" in bundle.content

    with pytest.raises(DocumentValidationError) as exc_info:
        engine.ingest([KnowledgeDocument(doc_id="d.md", title="Draft", content="x", tags=("draft",))])
    assert exc_info.value.rule_name == "no_draft_tag"

    event_types = [e.event_type for e in spy.events]
    assert "knowledge.ingested" in event_types
    assert "knowledge.searched" in event_types
    assert "knowledge.bundle_compiled" in event_types
