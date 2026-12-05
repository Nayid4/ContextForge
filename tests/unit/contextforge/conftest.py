"""Shared test doubles (Fakes, Stubs, Spies) and custom third-party extensions for ContextForge unit tests."""

from __future__ import annotations

from pathlib import Path
from typing import Sequence

from contextforge import (
    DocumentChunk,
    DocumentValidationError,
    IBundleExporter,
    IChunkingStrategy,
    IClock,
    IDocumentLoader,
    IDocumentRule,
    IHybridRankingStrategy,
    IKnowledgeObserver,
    ILexicalStore,
    ILLMProvider,
    IVectorStore,
    KnowledgeDocument,
    KnowledgeEvent,
    SearchHit,
)


class StubLLMProvider(ILLMProvider):
    def __init__(self, reply: str = "Respuesta verificada [1]") -> None:
        self._reply = reply
        self.received_prompts: list[str] = []
        self.received_systems: list[str | None] = []

    @property
    def provider_name(self) -> str:
        return "stub-llm"

    def generate(self, prompt: str, *, system_prompt: str | None = None) -> str:
        self.received_prompts.append(prompt)
        self.received_systems.append(system_prompt)
        return self._reply


class FailingLLMProvider(ILLMProvider):
    @property
    def provider_name(self) -> str:
        return "failing-llm"

    def generate(self, prompt: str, *, system_prompt: str | None = None) -> str:
        raise RuntimeError("upstream timeout")


class FakeLexicalStore(ILexicalStore):
    def __init__(self) -> None:
        self.indexed: list[DocumentChunk] = []

    def index(self, chunks: Sequence[DocumentChunk]) -> None:
        self.indexed.extend(chunks)

    def search(self, query: str, top_k: int) -> list[SearchHit]:
        return [
            SearchHit(
                chunk_id=c.chunk_id,
                doc_id=c.doc_id,
                title=c.title,
                text=c.text,
                score=0.95,
                source_type="lexical",
                collection=c.collection,
                headers=c.headers,
            )
            for c in self.indexed[:top_k]
        ]

    def clear(self) -> None:
        self.indexed.clear()


class FakeVectorStore(IVectorStore):
    def __init__(self) -> None:
        self.indexed: list[DocumentChunk] = []

    def index(self, chunks: Sequence[DocumentChunk]) -> None:
        self.indexed.extend(chunks)

    def search(self, query: str, top_k: int) -> list[SearchHit]:
        return [
            SearchHit(
                chunk_id=c.chunk_id,
                doc_id=c.doc_id,
                title=c.title,
                text=c.text,
                score=0.88,
                source_type="vector",
                collection=c.collection,
                headers=c.headers,
            )
            for c in reversed(self.indexed)
        ][:top_k]

    def clear(self) -> None:
        self.indexed.clear()


class SpyObserver(IKnowledgeObserver):
    def __init__(self) -> None:
        self.events: list[KnowledgeEvent] = []

    def on_event(self, event: KnowledgeEvent) -> None:
        self.events.append(event)


class CrashingObserver(IKnowledgeObserver):
    def on_event(self, event: KnowledgeEvent) -> None:
        raise RuntimeError(f"observer crashed on {event.event_type}")


class FakeClock(IClock):
    def __init__(self, iso_time: str = "2026-12-01T12:00:00+00:00", step_sec: float = 0.01) -> None:
        self._iso = iso_time
        self._step = step_sec
        self._ticks = 0.0

    def now_iso(self) -> str:
        return self._iso

    def perf_counter(self) -> float:
        current = self._ticks
        self._ticks += self._step
        return current


class FakeDocumentLoader(IDocumentLoader):
    def __init__(self, docs: list[KnowledgeDocument]) -> None:
        self._docs = docs
        self.requested_patterns: list[str] = []

    def load_directory(self, directory: Path, *, pattern: str = "*.md") -> list[KnowledgeDocument]:
        self.requested_patterns.append(pattern)
        return list(self._docs)


class SingleParagraphChunker(IChunkingStrategy):
    @property
    def name(self) -> str:
        return "single_paragraph"

    def chunk(self, document: KnowledgeDocument) -> list[DocumentChunk]:
        return [
            DocumentChunk(
                chunk_id=f"{document.doc_id}#p0",
                doc_id=document.doc_id,
                title=document.title,
                text=document.content.strip(),
                collection=document.collection,
            )
        ]


class CsvBundleExporter(IBundleExporter):
    @property
    def format_name(self) -> str:
        return "csv"

    def export(
        self,
        name: str,
        documents: Sequence[KnowledgeDocument],
        estimated_tokens: int,
        max_tokens: int,
    ) -> str:
        rows = ["doc_id,title,collection"]
        rows.extend(f"{d.doc_id},{d.title},{d.collection}" for d in documents)
        return "\n".join(rows) + "\n"


class FixedBoostRanker(IHybridRankingStrategy):
    @property
    def name(self) -> str:
        return "fixed_boost"

    def fuse(
        self,
        lexical_hits: Sequence[SearchHit],
        vector_hits: Sequence[SearchHit],
        top_k: int,
    ) -> list[SearchHit]:
        return list(lexical_hits[:top_k]) or list(vector_hits[:top_k])


class NoDraftRule(IDocumentRule):
    @property
    def rule_name(self) -> str:
        return "no_draft_tag"

    def validate(self, document: KnowledgeDocument) -> None:
        if "draft" in document.tags:
            raise DocumentValidationError("Draft documents are blocked.", rule_name=self.rule_name)


def sample_docs() -> list[KnowledgeDocument]:
    return [
        KnowledgeDocument(
            doc_id="arch/webhooks.md",
            title="Webhooks Retry Policy",
            collection="engineering",
            tags=("webhooks", "retries"),
            content="# Retry Policy\n\nExponential backoff with 5 retries and dead-letter queue.",
        ),
        KnowledgeDocument(
            doc_id="product/onboarding.md",
            title="AI Agent Onboarding",
            collection="product",
            tags=("agents", "guide"),
            content="# Agent Setup\n\nConnect agents via hybrid RAG search and context bundles.",
        ),
    ]
