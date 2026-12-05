"""Contract tests verifying Dependency Inversion (IClock, IDocumentLoader) and Liskov Substitution (LSP)."""

from __future__ import annotations

from contextforge import ContextForgeBuilder, SearchHit

from .conftest import (
    CsvBundleExporter,
    FakeClock,
    FakeDocumentLoader,
    FixedBoostRanker,
    SingleParagraphChunker,
    SpyObserver,
    sample_docs,
)


def test_deterministic_clock_and_fake_document_loader_dip_seams() -> None:
    fake_clock = FakeClock(iso_time="2026-12-02T10:00:00+00:00", step_sec=0.005)
    fake_loader = FakeDocumentLoader(sample_docs())
    spy = SpyObserver()

    engine = (
        ContextForgeBuilder()
        .with_clock(fake_clock)
        .with_document_loader(fake_loader)
        .with_observer(spy)
        .build()
    )

    report = engine.ingest_directory("/virtual/non-existent/path", pattern="*.markdown")
    assert report.documents_indexed == 2
    assert report.latency_ms == 5.0
    assert fake_loader.requested_patterns == ["*.markdown"]

    bundle = engine.compile_bundle("Deterministic Bundle", max_tokens=500)
    assert bundle.created_at == "2026-12-02T10:00:00+00:00"
    assert all(ev.occurred_at == "2026-12-02T10:00:00+00:00" for ev in spy.events)
    assert all(rec["timestamp"] == "2026-12-02T10:00:00+00:00" for rec in engine.audit_trail)


def test_liskov_substitution_across_builtin_and_custom_strategies() -> None:
    docs = sample_docs()
    engine = (
        ContextForgeBuilder()
        .with_chunking_strategy(SingleParagraphChunker())
        .with_ranking_strategy(FixedBoostRanker())
        .with_exporter(CsvBundleExporter())
        .build()
    )

    for chunker_name in engine.available_chunkers:
        rep = engine.ingest(docs, chunking_strategy=chunker_name)
        assert rep.documents_indexed == len(docs)
        assert rep.chunks_created >= len(docs)

    for ranker_name in engine.available_rankers:
        hits = engine.search("webhooks", top_k=2, mode="hybrid", ranking=ranker_name)
        assert len(hits) <= 2
        assert all(isinstance(h, SearchHit) for h in hits)

    for fmt in engine.available_export_formats:
        bnd = engine.compile_bundle("LSP Pack", max_tokens=500, export_format=fmt)
        assert bnd.export_format == fmt
        assert bnd.content.strip() != ""
