"""Role-based Workspace Home Web Routes (/app) with real DB metrics and 6-step onboarding (0 classes)."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, Query, Request
from fastapi.responses import HTMLResponse

from domain.users import UserRole
from infrastructure.di import DependencyContainer, get_container
from presentation.api.dependencies import get_current_user
from presentation.web.shared.jinja_templates import resolve_active_project_slug, templates

router = APIRouter(tags=["Web: Workspace Home"])


async def _resolve_home_role(request: Request, c: DependencyContainer) -> tuple[str, str]:
    try:
        principal = await get_current_user(request=request, c=c)
        return principal.role.value, principal.display_name
    except Exception:
        if c.settings.env.auth_mode == "local":
            return UserRole.ADMIN.value, "Desarrollador Local"
        return UserRole.CONSUMER.value, "Integrante"


@router.get("/app", response_class=HTMLResponse)
async def workspace_home(
    request: Request,
    project: str | None = Query(None),
    c: DependencyContainer = Depends(get_container),
) -> HTMLResponse:
    active_slug = await resolve_active_project_slug(request, c, project)
    role, display_name = await _resolve_home_role(request, c)

    projects = await c.project_repo.list_projects()
    docs = await c.doc_repo.list_all(project_slug=active_slug)
    agents = await c.agent_repo.list_all(project_slug=active_slug)
    open_gaps = await c.feedback_repo.list_gaps(active_slug, status="open")
    active_llm = await c.llm_config_repo.get_active()

    published_docs = [d for d in docs if getattr(d.status, "value", str(d.status)) == "published"]
    draft_or_review_docs = [
        d for d in docs if getattr(d.status, "value", str(d.status)) in {"draft", "in_review"}
    ]
    sovereign_projects = [p for p in projects if bool(getattr(p, "sovereign_only", False))]
    public_agents = [a for a in agents if str(getattr(a, "visibility", "internal")) == "public"]

    egress_class = str(getattr(active_llm, "egress_class", "local") or "local")
    llm_name = str(getattr(active_llm, "name", None) or getattr(active_llm, "provider", "Motor local"))
    llm_model = str(getattr(active_llm, "default_model", "") or "")
    sovereign_cloud_warning = egress_class == "cloud" and len(sovereign_projects) > 0

    recent_docs = sorted(
        docs,
        key=lambda d: str(getattr(d, "updated_at", "") or ""),
        reverse=True,
    )[:5]

    onboarding_steps: list[dict[str, Any]] = [
        {
            "id": "project",
            "title": "Crea un proyecto",
            "desc": "Espacio aislado con política de IA local.",
            "done": len(projects) >= 1,
            "href": "/projects",
            "cta": "Crear proyecto",
        },
        {
            "id": "docs",
            "title": "Trae tus documentos",
            "desc": "Sincroniza tu carpeta Markdown o escribe el primero.",
            "done": len(docs) >= 1,
            "href": "/books/editor",
            "cta": "Escribir documento",
        },
        {
            "id": "publish",
            "title": "Publica para la IA",
            "desc": "Solo los documentos publicados respaldan a tus agentes.",
            "done": len(published_docs) >= 1,
            "href": "/docs/browser",
            "cta": "Ir a Biblioteca",
        },
        {
            "id": "ask",
            "title": "Haz tu primera pregunta",
            "desc": "Obtén una respuesta con citas verificables.",
            "done": len(published_docs) >= 1 and len(open_gaps) > 0,
            "href": "/chat",
            "cta": "Preguntar",
        },
        {
            "id": "agent",
            "title": "Crea tu primer agente",
            "desc": "Define alcance documental y reglas de respuesta.",
            "done": len(agents) >= 1,
            "href": "/agents",
            "cta": "Crear agente",
        },
        {
            "id": "connect",
            "title": "Conéctalo a tu software",
            "desc": "Integra API OpenAI, MCP para tu IDE o widget web.",
            "done": len(public_agents) >= 1,
            "href": "/docs/integration-guide",
            "cta": "Abrir Conectar",
        },
    ]

    completed_count = sum(1 for s in onboarding_steps if s["done"])
    onboarding_pct = int(round((completed_count / len(onboarding_steps)) * 100))

    return templates.TemplateResponse(
        request=request,
        name="features/home/views/home.html",
        context={
            "active_project": active_slug,
            "role": role,
            "display_name": display_name,
            "total_projects": len(projects),
            "sovereign_projects_count": len(sovereign_projects),
            "total_docs": len(docs),
            "published_docs_count": len(published_docs),
            "draft_or_review_count": len(draft_or_review_docs),
            "recent_docs": recent_docs,
            "total_agents": len(agents),
            "public_agents_count": len(public_agents),
            "agents": agents[:4],
            "open_gaps_count": len(open_gaps),
            "open_gaps": open_gaps[:4],
            "active_llm_name": llm_name,
            "active_llm_model": llm_model,
            "active_llm_egress": egress_class,
            "sovereign_cloud_warning": sovereign_cloud_warning,
            "auth_mode": c.settings.env.auth_mode,
            "db_provider": c.settings.db.db_provider,
            "storage_provider": c.settings.storage.storage_provider,
            "onboarding_steps": onboarding_steps,
            "onboarding_completed": completed_count,
            "onboarding_total": len(onboarding_steps),
            "onboarding_pct": onboarding_pct,
        },
    )
