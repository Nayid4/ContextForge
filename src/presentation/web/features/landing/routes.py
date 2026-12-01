"""Landing / documentation hub (public) and the sandbox API. The workspace lives under /app (0 classes)."""

from __future__ import annotations

from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse, RedirectResponse

from infrastructure.options.runtime_environment import public_app_url
from presentation.web.features.landing import content_api, content_deploy, content_manual, content_nav, content_snippets
from presentation.web.features.landing.icons import icon
from presentation.web.features.landing.playground_service import PlaygroundRequest, PlaygroundResult, run_playground
from presentation.web.features.landing.sandbox_corpus import DEFAULT_QUERY, SAMPLE_DOCUMENTS
from presentation.web.shared.jinja_templates import templates

templates.env.globals["icon"] = icon

router = APIRouter(tags=["Web: Landing & Docs"])
api_router = APIRouter(prefix="/api/v1/playground", tags=["Playground (público, sin estado)"])


@router.get("/", response_class=HTMLResponse, include_in_schema=False)
async def landing_page(request: Request) -> HTMLResponse:
    context = {
        "nav": content_nav.NAV,
        "top_links": content_nav.TOP_LINKS,
        "badges": content_nav.HERO_BADGES,
        "install_options": content_nav.INSTALL_OPTIONS,
        "features": content_nav.FEATURES,
        "platform_endpoints": content_nav.PLATFORM_ENDPOINTS,
        "github_url": content_nav.GITHUB_URL,
        "app_path": content_nav.APP_PATH,
        "component_version": content_nav.COMPONENT_VERSION,
        "platform_version": content_nav.PLATFORM_VERSION,
        "client_config": content_api.CLIENT_CONFIG,
        "methods": content_api.METHODS,
        "models": content_api.MODELS,
        "errors": content_api.ERRORS,
        "contracts": content_api.CONTRACTS,
        "snippets": content_snippets,
        "manual": content_manual.MANUAL,
        "env_vars": content_deploy.ENV_VARS,
        "sample_docs": SAMPLE_DOCUMENTS,
        "default_query": DEFAULT_QUERY,
        "public_url": public_app_url(),
    }
    return templates.TemplateResponse(request=request, name="features/landing/views/landing.html", context=context)


@router.get("/app", include_in_schema=False)
async def open_workspace() -> RedirectResponse:
    """Workspace entry point: the document browser (the original home of the platform)."""
    return RedirectResponse(url="/docs/browser", status_code=307)


@api_router.post("/run", response_model=PlaygroundResult)
async def run_sandbox(payload: PlaygroundRequest) -> PlaygroundResult:
    return run_playground(payload)
