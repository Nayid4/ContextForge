"""API reference data (typed rows) rendered as tables; mirrors src/contextforge/client.py and models.py."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Param:
    name: str
    type: str
    default: str
    description: str
    required: bool = False


@dataclass(frozen=True)
class ApiMethod:
    anchor: str
    signature: str
    summary: str
    params: tuple[Param, ...]
    returns: str
    raises: tuple[str, ...] = ()


CLIENT_CONFIG: tuple[Param, ...] = (
    Param("config", "ContextForgeConfig | None", "None", "Valores por defecto: chunking, ranking, modo de recuperación y formato de exportación."),
    Param("llm_provider", "ILLMProvider | None", "extractivo", "Proveedor LLM. Sin él, ask() responde de forma extractiva y determinista."),
    Param("lexical_store", "ILexicalStore | None", "BM25 en memoria", "Almacén léxico reemplazable (DIP)."),
    Param("vector_store", "IVectorStore | None", "n-gramas en memoria", "Almacén vectorial reemplazable (DIP)."),
)

METHODS: tuple[ApiMethod, ...] = (
    ApiMethod(
        "api-ingest",
        "engine.ingest(documents, *, chunking_strategy=None) -> IngestionReport",
        "Valida reglas documentales, segmenta e indexa en ambos almacenes. Emite el evento knowledge.ingested.",
        (
            Param("documents", "Sequence[KnowledgeDocument]", "—", "Documentos a indexar.", True),
            Param("chunking_strategy", "str | None", "heading_aware", "heading_aware | sliding_window | alias registrado."),
        ),
        "IngestionReport",
        ("DocumentValidationError", "UnknownStrategyError"),
    ),
    ApiMethod(
        "api-search",
        "engine.search(query, *, top_k=5, mode=None, ranking=None, collection=None) -> list[SearchHit]",
        "Recupera fragmentos relevantes ordenados por score descendente.",
        (
            Param("query", "str", "—", "Consulta en lenguaje natural o términos exactos.", True),
            Param("top_k", "int", "5", "Máximo de resultados (≥ 1)."),
            Param("mode", "'lexical' | 'vector' | 'hybrid'", "hybrid", "Estrategia de recuperación."),
            Param("ranking", "'rrf' | 'weighted'", "rrf", "Fusión del modo híbrido."),
            Param("collection", "str | None", "None", "Filtra por colección."),
        ),
        "list[SearchHit]",
        ("ValueError", "UnknownStrategyError"),
    ),
    ApiMethod(
        "api-ask",
        "engine.ask(question, *, top_k=5, mode=None, ranking=None, system_prompt=None) -> RagResponse",
        "Responde con fragmentos recuperados y citas exactas (SourceCitation).",
        (
            Param("question", "str", "—", "Pregunta del usuario o del agente.", True),
            Param("top_k", "int", "5", "Fragmentos de contexto."),
            Param("mode / ranking", "str | None", "config", "Igual que search()."),
            Param("system_prompt", "str | None", "None", "Instrucción de sistema para el LLM."),
        ),
        "RagResponse",
        ("EmptyKnowledgeBaseError", "ProviderUnavailableError"),
    ),
    ApiMethod(
        "api-bundle",
        "engine.compile_bundle(name, *, query=None, document_ids=None, max_tokens=4000, export_format=None) -> ContextBundle",
        "Compila un paquete de contexto que respeta estimated_tokens ≤ max_tokens e informa incluidos y omitidos.",
        (
            Param("name", "str", "—", "Nombre del bundle.", True),
            Param("query", "str | None", "None", "Selecciona documentos relevantes por búsqueda."),
            Param("document_ids", "Sequence[str] | None", "None", "Lista explícita de documentos."),
            Param("max_tokens", "int", "4000", "Presupuesto de tokens (≥ 50)."),
            Param("export_format", "str | None", "markdown", "markdown | json | xml | alias registrado."),
        ),
        "ContextBundle",
        ("TokenBudgetExceededError", "UnknownExportFormatError", "EmptyKnowledgeBaseError"),
    ),
)

MODELS: tuple[tuple[str, str], ...] = (
    ("KnowledgeDocument", "doc_id, title, content, collection='general', tags=(), metadata={}"),
    ("SearchHit", "chunk_id, doc_id, title, text, score, source_type, collection, headers"),
    ("RagResponse", "question, answer, citations, provider_name, retrieval_mode, ranking_strategy, grounded, latency_ms"),
    ("SourceCitation", "doc_id, title, chunk_id, score, excerpt, headers"),
    ("ContextBundle", "bundle_id, name, export_format, content, included_doc_ids, omitted_doc_ids, estimated_tokens, max_tokens"),
    ("IngestionReport", "documents_indexed, chunks_created, chunking_strategy, doc_ids, latency_ms"),
)

ERRORS: tuple[tuple[str, str], ...] = (
    ("DocumentValidationError", "Un documento incumple una IDocumentRule."),
    ("UnknownStrategyError", "Chunker o ranker no registrado."),
    ("UnknownExportFormatError", "Formato de bundle no registrado."),
    ("TokenBudgetExceededError", "max_tokens inválido o insuficiente."),
    ("ProviderUnavailableError", "El proveedor LLM falló y no hay respaldo."),
    ("EmptyKnowledgeBaseError", "Se consultó antes de ingerir documentos."),
)

CONTRACTS: tuple[tuple[str, str, str], ...] = (
    ("IChunkingStrategy", "register_chunking_strategy()", "Nueva forma de segmentar documentos."),
    ("IHybridRankingStrategy", "register_ranking_strategy()", "Nuevo algoritmo de fusión léxico+vectorial."),
    ("IBundleExporter", "register_exporter()", "Nuevo formato de exportación (YAML, CSV…)."),
    ("IDocumentRule", "register_rule()", "Regla de validación documental."),
    ("IKnowledgeObserver", "subscribe()", "Observador de eventos (auditoría, métricas)."),
    ("ILLMProvider", "set_llm_provider()", "Cualquier LLM, local o en la nube."),
)
