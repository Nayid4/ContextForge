"""Product Documentation Portal Web Routes (/docs and /docs/{empezar|guias|referencia|conceptos}/{slug}) (0 classes)."""

from __future__ import annotations

from typing import Literal

from fastapi import APIRouter, HTTPException, Query, Request
from fastapi.responses import HTMLResponse

from presentation.web.features.landing import content_nav
from presentation.web.features.product_docs.content import PAGES, SECTIONS, find_page, get_pages_by_section, search_pages
from presentation.web.shared.jinja_templates import templates

router = APIRouter(tags=["Web: Product Documentation"])

DocSectionKey = Literal["empezar", "guias", "referencia", "conceptos"]


@router.get("/docs", response_class=HTMLResponse, include_in_schema=False)
async def docs_portal_index(request: Request) -> HTMLResponse:
    return templates.TemplateResponse(
        request=request,
        name="features/product_docs/views/docs_index.html",
        context={
            "sections": SECTIONS,
            "pages_by_section": get_pages_by_section(),
            "github_url": content_nav.GITHUB_URL,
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
            "active_section": section,
            "active_slug": slug,
            "total_pages": len(PAGES),
        },
    )


@router.get("/ui/docs/search", include_in_schema=False)
async def docs_portal_search(q: str = Query("", max_length=120)) -> dict[str, object]:
    return {"query": q, "groups": search_pages(q)}
