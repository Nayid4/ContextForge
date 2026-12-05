"""Unit tests for document ingestion, chunking strategies, and governance rules (fail-fast & collect-all)."""

from __future__ import annotations

from pathlib import Path
import pytest

from contextforge import (
    ContextForge,
    ContextForgeConfig,
    DocumentValidationError,
    KnowledgeDocument,
    UnknownStrategyError,
)

from .conftest import NoDraftRule, sample_docs


def test_ingest_directory_and_sliding_window_chunker(tmp_path: Path) -> None:
    md = tmp_path / "guide.md"
    md.write_text(
        "---\ntitle: Local Architecture\ncollection: engineering\ntags: [rag, clean]\n---\n\n"
        + ("ContextForge enables reusable local RAG for AI agents. " * 25),
        encoding="utf-8",
    )
    engine = ContextForge(config=ContextForgeConfig(max_chunk_chars=250, chunk_overlap_chars=40))
    report = engine.ingest_directory(tmp_path, chunking_strategy="sliding_window")
    assert report.documents_indexed == 1
    assert report.chunks_created >= 2
    assert report.chunking_strategy == "sliding_window"


def test_validation_fail_fast_and_unknown_chunker_errors() -> None:
    engine = ContextForge(config=ContextForgeConfig(max_document_chars=120))
    with pytest.raises(DocumentValidationError):
        engine.ingest([KnowledgeDocument(doc_id="", title="No ID", content="body")])
    with pytest.raises(DocumentValidationError):
        engine.ingest([KnowledgeDocument(doc_id="a.md", title="", content="body")])
    with pytest.raises(DocumentValidationError):
        engine.ingest([KnowledgeDocument(doc_id="a.md", title="Empty", content="   ")])
    with pytest.raises(DocumentValidationError):
        engine.ingest([KnowledgeDocument(doc_id="big.md", title="Big", content="x" * 200)])
    with pytest.raises(UnknownStrategyError):
        engine.ingest(sample_docs(), chunking_strategy="missing_chunker")


def test_validation_collect_all_mode_aggregates_all_rule_violations() -> None:
    engine = ContextForge(config=ContextForgeConfig(collect_all_validation_errors=True))
    engine.register_rule(NoDraftRule())

    invalid = KnowledgeDocument(doc_id="bad.md", title="", content="   ", tags=("draft",))
    with pytest.raises(DocumentValidationError) as exc_info:
        engine.ingest([invalid])

    err = exc_info.value
    assert len(err.violations) == 3
    assert "title_required" in err.rule_name
    assert "non_empty_content" in err.rule_name
    assert "no_draft_tag" in err.rule_name
