"""Navigation, hero and feature copy for the documentation landing (no values hardcoded in templates)."""

from __future__ import annotations

from dataclasses import dataclass

GITHUB_URL = "https://github.com/Nayid4/ContextForge"
APP_PATH = "/app"
COMPONENT_VERSION = "1.0.0"
PLATFORM_VERSION = "2.0.0"


@dataclass(frozen=True)
class NavItem:
    anchor: str
    label: str
    children: tuple[tuple[str, str], ...] = ()


NAV: tuple[NavItem, ...] = (
    NavItem("intro", "Introducción", (("features", "Capacidades"), ("install", "Instalación"))),
    NavItem("quickstart", "Quick Start", (("qs-ingest", "1. Ingesta"), ("qs-search", "2. Búsqueda"), ("qs-ask", "3. RAG con citas"), ("qs-bundle", "4. Context Bundle"))),
    NavItem("api-reference", "API Reference", (("api-client", "ContextForge"), ("api-models", "Modelos"), ("api-errors", "Errores"), ("api-extend", "Extensión"))),
    NavItem("sandbox", "Sandbox en vivo"),
    NavItem("manual", "Manual visual"),
    NavItem("platform", "Plataforma web"),
    NavItem("deploy", "Despliegue en Vercel", (("deploy-steps", "Pasos"), ("deploy-env", "Variables de entorno"))),
)

TOP_LINKS: tuple[tuple[str, str], ...] = (
    ("#como-funciona", "Producto"),
    ("/docs", "Documentación"),
    ("#sandbox", "Sandbox"),
    ("#integraciones", "Integraciones"),
    ("/api/docs", "API"),
)


@dataclass(frozen=True)
class Badge:
    label: str
    value: str


HERO_BADGES: tuple[Badge, ...] = (
    Badge("componente", f"v{COMPONENT_VERSION}"),
    Badge("python", "≥ 3.11"),
    Badge("dependencias", "0"),
    Badge("tipado", "mypy --strict"),
    Badge("deploy", "Vercel"),
    Badge("licencia", "MIT"),
)


@dataclass(frozen=True)
class InstallOption:
    key: str
    label: str
    command: str


INSTALL_OPTIONS: tuple[InstallOption, ...] = (
    InstallOption("pip", "pip", f"pip install git+{GITHUB_URL}.git"),
    InstallOption("uv", "uv", f"uv add git+{GITHUB_URL}.git"),
    InstallOption("clone", "editable", f"git clone {GITHUB_URL}.git && cd ContextForge && pip install -e ."),
)


@dataclass(frozen=True)
class Feature:
    icon: str
    title: str
    body: str
    method: str


FEATURES: tuple[Feature, ...] = (
    Feature("layers", "Ingesta indexada", "Segmenta Markdown respetando encabezados e indexa en un almacén léxico (BM25) y uno vectorial a la vez.", "ingest()"),
    Feature("search", "Búsqueda híbrida", "Fusiona recuperación léxica y semántica con RRF o pesos configurables. Sin perder nombres exactos ni sinónimos.", "search()"),
    Feature("sparkles", "RAG con citas", "Responde con fragmentos verificables y funciona sin LLM externo gracias al proveedor extractivo de respaldo.", "ask()"),
    Feature("package", "Context Bundles", "Compila paquetes ajustados a un presupuesto de tokens y expórtalos en Markdown, JSON, XML o un formato propio.", "compile_bundle()"),
)

PLATFORM_ENDPOINTS: tuple[tuple[str, str, str], ...] = (
    ("REST API", "/api/v1", "Proyectos, documentos, RAG, bundles, agentes y ajustes. OpenAPI en /api/docs."),
    ("Gateway OpenAI", "/v1/chat/completions", "Compatible con el SDK de OpenAI: cada agente es un «modelo» (proyecto/agente)."),
    ("Servidor MCP", "/mcp", "Herramientas MCP para IDEs y agentes (search_project_context, get_document_full…)."),
    ("Widget embebible", "/static/js/contextforge-chat-widget.js", "Chat con citas para cualquier sitio, con claves publicables por origen."),
)
