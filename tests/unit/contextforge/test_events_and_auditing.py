"""Unit tests for Observer event bus isolation, optional async dispatch, and operation auditing."""

from __future__ import annotations

from unittest.mock import MagicMock

from contextforge import ContextForgeBuilder, ContextForgeConfig, ILLMProvider

from .conftest import CrashingObserver, SpyObserver, sample_docs


def test_mock_llm_provider_and_exact_one_to_one_audit_events() -> None:
    mock_llm = MagicMock(spec=ILLMProvider)
    mock_llm.provider_name = "mock-llm"
    mock_llm.generate.return_value = "Respuesta generada por MagicMock [1]"
    spy = SpyObserver()

    engine = ContextForgeBuilder().with_llm_provider(mock_llm).with_observer(spy).build()
    engine.ingest(sample_docs())
    engine.search("webhooks", top_k=1)
    rag = engine.ask("How do webhooks retry?", top_k=1)
    engine.compile_bundle("Audit Pack", query="webhooks", max_tokens=500)

    assert rag.answer == "Respuesta generada por MagicMock [1]"
    mock_llm.generate.assert_called_once()
    assert [e.event_type for e in spy.events] == [
        "knowledge.ingested",
        "knowledge.searched",
        "knowledge.rag_answered",
        "knowledge.bundle_compiled",
    ]
    assert [rec["operation"] for rec in engine.audit_trail] == [
        "ingest",
        "search",
        "ask",
        "compile_bundle",
    ]


def test_observer_exceptions_are_isolated_from_core_operations() -> None:
    spy = SpyObserver()
    engine = (
        ContextForgeBuilder()
        .with_observer(CrashingObserver())
        .with_observer(spy)
        .build()
    )

    report = engine.ingest(sample_docs())
    assert report.documents_indexed == 2
    assert len(spy.events) == 1
    assert len(engine.observer_errors) == 1
    assert engine.observer_errors[0][0] == "CrashingObserver"


def test_optional_async_event_dispatch_delivers_and_isolates_errors() -> None:
    spy = SpyObserver()
    engine = (
        ContextForgeBuilder()
        .with_config(ContextForgeConfig(async_event_dispatch=True))
        .with_observer(CrashingObserver())
        .with_observer(spy)
        .build()
    )
    try:
        engine.ingest(sample_docs())
        engine.search("webhooks", top_k=1)
        engine.flush_events()
        assert [e.event_type for e in spy.events] == ["knowledge.ingested", "knowledge.searched"]
        assert len(engine.observer_errors) == 2
    finally:
        engine.close()
