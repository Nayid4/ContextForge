"""Default collaborator composition factory (GRASP Creator / DIP composition root)."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Sequence

from contextforge._internal.clock import SystemClock
from contextforge._internal.events import KnowledgeEventBus
from contextforge._internal.exporters import BundleExporterRegistry
from contextforge._internal.factories import RetrieverFactory, StrategyFactory
from contextforge._internal.llm import ExtractiveFallbackLLMProvider
from contextforge._internal.loaders import MarkdownDirectoryLoader
from contextforge._internal.rules import (
    DocumentRuleChain,
    MaxDocumentSizeRule,
    NonEmptyContentRule,
    TitleRequiredRule,
)
from contextforge._internal.stores import InMemoryLexicalStore, InMemoryVectorStore
from contextforge.contracts import (
    IClock,
    IDocumentLoader,
    IDocumentRule,
    ILexicalStore,
    ILLMProvider,
    IVectorStore,
)
from contextforge.models import ContextForgeConfig


@dataclass
class RuntimeCollaborators:
    """Internal container grouping wired collaborators behind abstract ports."""

    config: ContextForgeConfig
    lexical: ILexicalStore
    vector: IVectorStore
    llm: ILLMProvider
    loader: IDocumentLoader
    clock: IClock
    strategies: StrategyFactory
    retriever: RetrieverFactory
    exporters: BundleExporterRegistry
    events: KnowledgeEventBus
    rule_chain: DocumentRuleChain


def create_runtime_collaborators(
    *,
    config: ContextForgeConfig | None = None,
    lexical_store: ILexicalStore | None = None,
    vector_store: IVectorStore | None = None,
    llm_provider: ILLMProvider | None = None,
    document_loader: IDocumentLoader | None = None,
    clock: IClock | None = None,
    rules: Sequence[IDocumentRule] | None = None,
) -> RuntimeCollaborators:
    """Assemble collaborators using injected abstractions or zero-dependency defaults."""
    resolved_config = config or ContextForgeConfig()
    resolved_clock: IClock = clock or SystemClock()
    resolved_lexical: ILexicalStore = lexical_store or InMemoryLexicalStore()
    resolved_vector: IVectorStore = vector_store or InMemoryVectorStore()
    resolved_llm: ILLMProvider = llm_provider or ExtractiveFallbackLLMProvider()
    resolved_loader: IDocumentLoader = document_loader or MarkdownDirectoryLoader()

    strategies = StrategyFactory(
        max_chunk_chars=resolved_config.max_chunk_chars,
        chunk_overlap_chars=resolved_config.chunk_overlap_chars,
    )
    retriever = RetrieverFactory(resolved_lexical, resolved_vector, strategies)
    exporters = BundleExporterRegistry()
    events = KnowledgeEventBus(
        clock=resolved_clock,
        async_dispatch=resolved_config.async_event_dispatch,
    )

    default_rules: list[IDocumentRule] = (
        list(rules)
        if rules is not None
        else [
            TitleRequiredRule(),
            NonEmptyContentRule(),
            MaxDocumentSizeRule(resolved_config.max_document_chars),
        ]
    )
    return RuntimeCollaborators(
        config=resolved_config,
        lexical=resolved_lexical,
        vector=resolved_vector,
        llm=resolved_llm,
        loader=resolved_loader,
        clock=resolved_clock,
        strategies=strategies,
        retriever=retriever,
        exporters=exporters,
        events=events,
        rule_chain=DocumentRuleChain(
            default_rules,
            collect_all=resolved_config.collect_all_validation_errors,
        ),
    )
