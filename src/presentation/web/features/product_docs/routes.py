"""Product Documentation Portal Web Routes (/docs, /docs/{section}/{slug}, /ui/docs/search, /ui/docs/ask) (0 classes)."""

from __future__ import annotations

from functools import lru_cache
from typing import Literal

from fastapi import APIRouter, HTTPException, Query, Request
from fastapi.responses import HTMLResponse
from pydantic import BaseModel, Field

from presentation.web.features.landing import content_nav
from presentation.web.features.product_docs.content import PAGES, SECTIONS, find_page, get_pages_by_section, search_pages
from presentation.web.shared.jinja_templates import templates
from shared.contextforge import ContextForge, KnowledgeDocument

router = APIRouter(tags=["Web: Product Documentation"])

DocSectionKey = Literal["empezar", "guias", "referencia", "conceptos"]


class DocsAskRequest(BaseModel):
    question: str = Field(..., min_length=2, max_length=300)


@lru_cache(maxsize=1)
def _get_docs_engine() -> ContextForge:
    engine = ContextForge()
    docs = [
        KnowledgeDocument(
            doc_id=f"/docs/{p.section}/{p.slug}",
            title=p.title,
            metadata={"section": p.section},
            content="\n\n".join(
                [p.summary, f"Objetivo: {p.goal}"]
                + [
                    "\n".join(
                        [f"## {b.heading}", b.body]
                        + ([" | ".join(b.table_headers)] if b.table_headers else [])
                        + [" | ".join(row) for row in b.table_rows]
                    )
                    for b in p.blocks
                ]
                + [f"Verificación: {p.verification}"]
            ),
        )
        for p in PAGES
    ]
    engine.ingest(docs)
    return engine


@router.get("/docs", response_class=HTMLResponse, include_in_schema=False)
async def docs_portal_index(request: Request) -> HTMLResponse:
    return templates.TemplateResponse(
        request=request,
        name="features/product_docs/views/docs_index.html",
        context={
            "sections": SECTIONS,
            "pages_by_section": get_pages_by_section(),
            "github_url": content_nav.GITHUB_URL,
            "component_version": content_nav.COMPONENT_VERSION,
            "platform_version": content_nav.PLATFORM_VERSION,
            "active_section": "empezar",
            "active_slug": "",
        },
    )


@router.get("/docs/{section}/{slug}", response_class=HTMLResponse, include_in_schema=False)
async def docs_portal_page(
    request: Request,
    section: DocSectionKey,
    slug: str,
) -> HTMLResponse:
    page = find_page(section, slug)
    if page is None:
        raise HTTPException(status_code=404, detail="Página de documentación no encontrada.")
    section_meta = next((s for s in SECTIONS if s["key"] == section), SECTIONS[0])
    return templates.TemplateResponse(
        request=request,
        name="features/product_docs/views/docs_page.html",
        context={
            "page": page,
            "section_meta": section_meta,
            "sections": SECTIONS,
            "pages_by_section": get_pages_by_section(),
            "github_url": content_nav.GITHUB_URL,
            "component_version": content_nav.COMPONENT_VERSION,
            "platform_version": content_nav.PLATFORM_VERSION,
            "active_section": section,
            "active_slug": slug,
            "total_pages": len(PAGES),
        },
    )


@router.get("/ui/docs/search", include_in_schema=False)
async def docs_portal_search(q: str = Query("", max_length=120)) -> dict[str, object]:
    return {"query": q, "groups": search_pages(q)}


@router.post("/ui/docs/ask", include_in_schema=False)
async def docs_portal_ask(payload: DocsAskRequest) -> dict[str, object]:
    engine = _get_docs_engine()
    rag = engine.ask(payload.question.strip(), top_k=3, mode="hybrid", ranking="rrf")
    citations = [
        {"doc_id": c.doc_id, "title": c.title, "href": c.doc_id}
        for c in rag.citations
    ]
    return {
        "answer": rag.answer,
        "grounded": rag.grounded,
        "citations": citations,
        "processing_label": "Documentación oficial en memoria",
    }
