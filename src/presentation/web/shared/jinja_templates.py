"""Shared Jinja2Templates registry and active-project cookie resolver."""

from __future__ import annotations

from pathlib import Path
from fastapi import Request
from fastapi.templating import Jinja2Templates

from infrastructure.di import DependencyContainer
from presentation.web.features.landing.icons import icon
from shared.contextforge import __version__ as CONTEXTFORGE_COMPONENT_VERSION

PLATFORM_VERSION = "2.0.0"

_EDITORIAL_STATUS_LABELS: dict[str, str] = {
    "draft": "Borrador",
    "in_review": "En revisión",
    "published": "Publicado",
    "deprecated": "Obsoleto",
}


def editorial_status_label(value: object) -> str:
    key = str(getattr(value, "value", value) or "").strip().lower()
    return _EDITORIAL_STATUS_LABELS.get(key, key or "Borrador")


WEB_TEMPLATES_DIR = Path(__file__).resolve().parent.parent
templates = Jinja2Templates(directory=str(WEB_TEMPLATES_DIR))
templates.env.globals["component_version"] = CONTEXTFORGE_COMPONENT_VERSION
templates.env.globals["platform_version"] = PLATFORM_VERSION
templates.env.globals["icon"] = icon
templates.env.filters["editorial_status_label"] = editorial_status_label


async def resolve_active_project_slug(request: Request, c: DependencyContainer, explicit_project: str | None = None) -> str:
    if explicit_project and explicit_project.strip():
        return explicit_project.strip()
    cookie_proj = request.cookies.get("cf_active_project", "").strip()
    if cookie_proj:
        found = await c.project_repo.get_by_slug(cookie_proj)
        if found is not None:
            return found.slug
    active = await c.project_repo.get_active()
    return active.slug
