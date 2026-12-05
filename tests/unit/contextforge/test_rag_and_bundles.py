"""Unit tests for grounded RAG Q&A (ask) and token-budgeted Context Bundle compilation."""

from __future__ import annotations

import json
import pytest

from contextforge import (
    ContextForge,
    EmptyKnowledgeBaseError,
    KnowledgeDocument,
    ProviderUnavailableError,
    TokenBudgetExceededError,
    UnknownExportFormatError,
)

from .conftest import FailingLLMProvider, StubLLMProvider, sample_docs


def test_ask_with_stub_llm_fallback_and_failure_double() -> None:
    stub = StubLLMProvider(reply="Backoff exponencial hasta 5 reintentos [1].")
    engine = ContextForge(llm_provider=stub)
    with pytest.raises(EmptyKnowledgeBaseError):
        engine.ask("retry policy")

    engine.ingest(sample_docs())
    resp = engine.ask("What is the webhook retry policy?", top_k=2)
    assert resp.grounded is True
    assert resp.provider_name == "stub-llm"
    assert resp.citations and resp.citations[0].doc_id == "arch/webhooks.md"
    assert len(stub.received_prompts) == 1

    # Default extractive fallback works without external LLM
    fallback_engine = ContextForge()
    fallback_engine.ingest(sample_docs())
    fb_resp = fallback_engine.ask("webhook retry")
    assert fb_resp.provider_name == "extractive-local"
    assert "Grounded synthesis" in fb_resp.answer

    # Failing provider raises ProviderUnavailableError and logs audit failure
    engine.set_llm_provider(FailingLLMProvider())
    with pytest.raises(ProviderUnavailableError):
        engine.ask("trigger failure")
    assert any(not rec["succeeded"] for rec in engine.audit_trail)


def test_compile_bundle_formats_and_token_budget() -> None:
    engine = ContextForge()
    engine.ingest(
        [
            KnowledgeDocument(doc_id="small.md", title="Small", content="Short rule for agents."),
            KnowledgeDocument(doc_id="huge.md", title="Huge", content="token " * 300),
        ]
    )
    md_bundle = engine.compile_bundle("Agent Pack", document_ids=["small.md", "huge.md"], max_tokens=80)
    assert md_bundle.export_format == "markdown"
    assert md_bundle.included_doc_ids == ("small.md",)
    assert md_bundle.omitted_doc_ids == ("huge.md",)

    json_bundle = engine.compile_bundle("Json Pack", query="Short rule", max_tokens=500, export_format="json")
    parsed = json.loads(json_bundle.content)
    assert parsed["bundle_name"] == "Json Pack"

    xml_bundle = engine.compile_bundle("Xml Pack", max_tokens=500, export_format="xml")
    assert "<context_bundle" in xml_bundle.content

    with pytest.raises(TokenBudgetExceededError):
        engine.compile_bundle("Invalid Budget", max_tokens=10)
    with pytest.raises(UnknownExportFormatError):
        engine.compile_bundle("Unknown Format", export_format="pdf")
