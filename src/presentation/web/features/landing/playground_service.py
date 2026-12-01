"""Facade over the public `contextforge` component for the live sandbox (stateless, in-memory, no network).

Input is validated with Pydantic (the Python counterpart of Zod): ranges and enums are enforced before execution
(error prevention), and a fresh engine is built per request so serverless instances share no state.
"""

from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, Field, field_validator

from contextforge import ContextForge, ContextForgeError
from presentation.web.features.landing.sandbox_corpus import DEFAULT_QUERY, SAMPLE_DOCUMENTS

Operation = Literal["search", "ask", "bundle"]


class PlaygroundRequest(BaseModel):
    operation: Operation = "search"
    query: str = Field(DEFAULT_QUERY, min_length=2, max_length=300)
    top_k: int = Field(3, ge=1, le=10)
    mode: Literal["hybrid", "lexical", "vector"] = "hybrid"
    ranking: Literal["rrf", "weighted"] = "rrf"
    max_tokens: int = Field(400, ge=50, le=4000)
    export_format: Literal["markdown", "json", "xml"] = "markdown"

    @field_validator("query")
    @classmethod
    def _strip(cls, value: str) -> str:
        cleaned = value.strip()
        if len(cleaned) < 2:
            raise ValueError("La consulta debe tener al menos 2 caracteres.")
        return cleaned


class PlaygroundResult(BaseModel):
    ok: bool
    operation: Operation
    elapsed_ms: float
    data: dict[str, Any] = Field(default_factory=dict)
    error: str | None = None


def _build_engine() -> ContextForge:
    engine = ContextForge()
    engine.ingest(list(SAMPLE_DOCUMENTS))
    return engine


def _run_search(engine: ContextForge, req: PlaygroundRequest) -> dict[str, Any]:
    hits = engine.search(req.query, top_k=req.top_k, mode=req.mode, ranking=req.ranking)
    return {
        "hits": [
            {"doc_id": h.doc_id, "title": h.title, "score": round(h.score, 4), "source_type": h.source_type,
             "headers": list(h.headers), "text": h.text}
            for h in hits
        ]
    }


def _run_ask(engine: ContextForge, req: PlaygroundRequest) -> dict[str, Any]:
    rag = engine.ask(req.query, top_k=req.top_k, mode=req.mode, ranking=req.ranking)
    return {
        "answer": rag.answer,
        "grounded": rag.grounded,
        "provider": rag.provider_name,
        "citations": [{"doc_id": c.doc_id, "title": c.title, "score": round(c.score, 4), "excerpt": c.excerpt} for c in rag.citations],
    }


def _run_bundle(engine: ContextForge, req: PlaygroundRequest) -> dict[str, Any]:
    bundle = engine.compile_bundle("Sandbox Bundle", query=req.query, max_tokens=req.max_tokens, export_format=req.export_format)
    return {
        "content": bundle.content,
        "estimated_tokens": bundle.estimated_tokens,
        "max_tokens": bundle.max_tokens,
        "included": list(bundle.included_doc_ids),
        "omitted": list(bundle.omitted_doc_ids),
    }


_RUNNERS = {"search": _run_search, "ask": _run_ask, "bundle": _run_bundle}


def run_playground(req: PlaygroundRequest) -> PlaygroundResult:
    import time

    started = time.perf_counter()
    try:
        data = _RUNNERS[req.operation](_build_engine(), req)
        return PlaygroundResult(ok=True, operation=req.operation, elapsed_ms=round((time.perf_counter() - started) * 1000, 2), data=data)
    except (ContextForgeError, ValueError) as exc:  # domain/validation errors are user-facing, never a 500
        return PlaygroundResult(ok=False, operation=req.operation, elapsed_ms=round((time.perf_counter() - started) * 1000, 2), error=str(exc))
