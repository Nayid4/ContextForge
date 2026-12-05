"""Structured Spanish product documentation catalog organized by intent (Empezar, Guias, Referencia, Conceptos)."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class DocSectionBlock:
    anchor: str
    heading: str
    body: str
    code: str = ""
    code_lang: str = "python"
    code_label: str = ""
    callout_kind: str = ""
    callout_text: str = ""


@dataclass(frozen=True)
class DocPage:
    section: str
    slug: str
    title: str
    summary: str
    goal: str
    prerequisites: tuple[str, ...]
    estimated_minutes: int
    level: str
    reviewed_at: str
    blocks: tuple[DocSectionBlock, ...]
    verification: str
    next_links: tuple[tuple[str, str], ...]


SECTIONS: tuple[dict[str, str], ...] = (
    {"key": "empezar", "label": "Empezar", "desc": "De cero a una primera respuesta con citas en minutos."},
    {"key": "guias", "label": "Guías", "desc": "Recetas paso a paso para conectar canales, motores y seguridad."},
    {"key": "referencia", "label": "Referencia", "desc": "Contratos exactos de Python, REST, OpenAI, MCP y errores."},
    {"key": "conceptos", "label": "Conceptos", "desc": "Cómo funcionan el RAG verificable, los paquetes de contexto y la calidad."},
)

PAGES: tuple[DocPage, ...] = (
    # --- EMPEZAR ---
    DocPage(
        section="empezar",
        slug="que-es-contextforge",
        title="Qué es ContextForge",
        summary="Visión general en 2 minutos del ciclo documentar, publicar, preguntar con citas y mejorar.",
        goal="Comprender qué problema resuelve ContextForge y elegir el camino adecuado (paquete Python o plataforma self-hosted).",
        prerequisites=("Ninguno; lectura de 2 minutos.",),
        estimated_minutes=2,
        level="Básico",
        reviewed_at="2026-12-05",
        blocks=(
            DocSectionBlock(
                anchor="historia",
                heading="La historia de negocio",
                body="Tu equipo deja de depender de preguntarse entre sí, y cualquier software puede consultar el conocimiento de tu proyecto con IA verificable. Todo gira sobre un ciclo continuo: documentar, publicar, preguntar con citas, detectar preguntas sin respuesta y volver a documentar.",
            ),
            DocSectionBlock(
                anchor="dos-piezas",
                heading="Dos piezas alineadas",
                body="1) Paquete Python reutilizable contextforge (v1.0.0, cero dependencias externas, 4 operaciones públicas y 10 contratos extensibles). 2) Plataforma web self-hosted opcional (v2.0.0) con workspace multiproyecto, agentes versionados, Gateway OpenAI, servidor MCP y widget embebible.",
            ),
            DocSectionBlock(
                anchor="canales",
                heading="Seis canales de consumo",
                body="Chat del workspace (/chat), paquete Python, API REST v1 y Gateway OpenAI (/v1/*), servidor MCP (/mcp/sse y STDIO), widget embebible con clave cf_pub_* y Paquetes de contexto con reglas para IDE.",
            ),
        ),
        verification="Al terminar esta lectura puedes identificar si empezar por el Quickstart del paquete Python (5 min) o por la plataforma con Docker (10 min).",
        next_links=(
            ("/docs/empezar/quickstart-paquete-python", "Quickstart del paquete Python (5 min)"),
            ("/docs/empezar/quickstart-plataforma-docker", "Levantar la plataforma con Docker (10 min)"),
            ("/app", "Abrir el workspace"),
        ),
    ),
    DocPage(
        section="empezar",
        slug="quickstart-paquete-python",
        title="Quickstart del paquete Python",
        summary="Instala contextforge (0 dependencias) y obtén tu primera respuesta con citas en menos de 5 minutos.",
        goal="Instalar el componente Python reutilizable y ejecutar ingest(), search(), ask() y compile_bundle() en memoria.",
        prerequisites=("Python 3.11 o superior.", "Git o copia local del repositorio."),
        estimated_minutes=5,
        level="Básico",
        reviewed_at="2026-12-05",
        blocks=(
            DocSectionBlock(
                anchor="instalar",
                heading="1. Clonar e instalar el paquete",
                body="El núcleo del paquete vive en src/shared/contextforge/ dentro del repositorio oficial https://github.com/Nayid4/ContextForge y no exige ninguna dependencia externa obligatoria.",
                code=(
                    "# Instalación directa desde GitHub\n"
                    "pip install git+https://github.com/Nayid4/ContextForge.git\n\n"
                    "# O en modo editable clonando el repositorio\n"
                    "git clone https://github.com/Nayid4/ContextForge.git\n"
                    "cd ContextForge && pip install -e ."
                ),
                code_lang="bash",
                code_label="Terminal",
            ),
            DocSectionBlock(
                anchor="primera-consulta",
                heading="2. Indexar, preguntar con citas y compilar un paquete",
                body="Usa la fachada ContextForge para ingerir documentos, ejecutar búsqueda híbrida (BM25 + vectorial) y obtener respuestas fundamentadas.",
                code=(
                    "from contextforge import ContextForge, KnowledgeDocument\n\n"
                    "engine = ContextForge()\n"
                    "engine.ingest([\n"
                    "    KnowledgeDocument(\n"
                    "        doc_id='guides/webhooks.md',\n"
                    "        title='Política de reintentos',\n"
                    "        content='Los webhooks reintentan hasta 3 veces con backoff exponencial.',\n"
                    "        metadata={'module': 'integrations'},\n"
                    "    )\n"
                    "])\n"
                    "rag = engine.ask('¿Cuántas veces reintenta un webhook?')\n"
                    "print(rag.answer)\n"
                    "print([(c.doc_id, c.title) for c in rag.citations])"
                ),
                code_lang="python",
                code_label="Python (verificado en CI)",
            ),
            DocSectionBlock(
                anchor="cli-ejemplo",
                heading="3. Ejecutar el ejemplo CLI incluido",
                body="El repositorio incluye una aplicación de consola que consume únicamente la API pública declarada en __all__.",
                code="python examples/agent_knowledge_cli.py",
                code_lang="bash",
                code_label="Terminal",
            ),
        ),
        verification="Debes ver la respuesta generada junto con la cita a guides/webhooks.md y código de salida 0 sin instalar servicios externos.",
        next_links=(
            ("/docs/referencia/api-python", "Referencia completa de la API Python"),
            ("/docs/guias/extender-paquete", "Extender el paquete con contratos OCP"),
            ("/#sandbox", "Probar en el sandbox sin instalar"),
        ),
    ),
    DocPage(
        section="empezar",
        slug="quickstart-plataforma-docker",
        title="Quickstart de la plataforma con Docker",
        summary="Levanta la plataforma self-hosted completa (Web UI, API REST, Gateway OpenAI y MCP) en 10 minutos.",
        goal="Ejecutar la plataforma web de ContextForge en modo local o con Docker Compose y verificar /health.",
        prerequisites=("Python 3.11+ o Docker Desktop.",),
        estimated_minutes=10,
        level="Básico",
        reviewed_at="2026-12-05",
        blocks=(
            DocSectionBlock(
                anchor="local",
                heading="1. Arranque local seguro (127.0.0.1)",
                body="Clona el repositorio oficial y arranca en modo local enlazado solo a 127.0.0.1 para proteger el acceso monousuario.",
                code=(
                    "git clone https://github.com/Nayid4/ContextForge.git\n"
                    "cd ContextForge\n"
                    "pip install -r requirements.txt\n"
                    "python -m uvicorn main:app --app-dir src --host 127.0.0.1 --port 8000"
                ),
                code_lang="bash",
                code_label="Local",
            ),
            DocSectionBlock(
                anchor="docker",
                heading="2. Arranque con Docker Compose (equipo con RBAC)",
                body="Docker Compose arranca por defecto en AUTH_MODE=enterprise_rbac con persistencia en volumen.",
                code=(
                    "git clone https://github.com/Nayid4/ContextForge.git\n"
                    "cd ContextForge\n"
                    "docker compose up -d --build"
                ),
                code_lang="bash",
                code_label="Docker",
                callout_kind="NOTE",
                callout_text="Usa http://127.0.0.1:8000/ para la landing, /docs para esta documentación y /app para entrar al workspace.",
            ),
        ),
        verification="GET http://127.0.0.1:8000/health devuelve {\"status\": \"healthy\"} y /app abre el Inicio por rol.",
        next_links=(
            ("/docs/empezar/tu-primer-agente", "Tu primer agente conectado (15 min)"),
            ("/app", "Abrir el workspace"),
        ),
    ),
    DocPage(
        section="empezar",
        slug="tu-primer-agente",
        title="Tu primer agente conectado",
        summary="Crea un documento, publícalo, configura un agente y pruébalo con citas verificables.",
        goal="Completar el recorrido de negocio de extremo a extremo dentro del workspace.",
        prerequisites=("Plataforma corriendo en local o Docker.",),
        estimated_minutes=15,
        level="Básico",
        reviewed_at="2026-12-05",
        blocks=(
            DocSectionBlock(
                anchor="paso-1",
                heading="1. Crea y publica tu primer documento",
                body="Abre Editor (/books/editor), redacta una guía técnica con encabezados claros y cámbiala a estado Publicado. Solo los documentos publicados alimentan a los agentes públicos.",
            ),
            DocSectionBlock(
                anchor="paso-2",
                heading="2. Configura y prueba tu agente",
                body="En Agentes (/agents), pulsa Crear agente, define su alcance por módulos y prueba una consulta en la pestaña Probar e Inspector para verificar los fragmentos recuperados.",
            ),
            DocSectionBlock(
                anchor="paso-3",
                heading="3. Conecta tu canal",
                body="Abre Conectar (/docs/integration-guide) para copiar el snippet listo con tu proyecto y agente reales (OpenAI SDK, MCP o Widget web) y pulsa Probar conexión en vivo.",
            ),
        ),
        verification="Al preguntar al agente en /chat o mediante API recibes una respuesta con el Sello de confianza en estado verificado.",
        next_links=(
            ("/docs/guias/conectar-mcp-ide", "Conectar tu CLI o IDE por MCP"),
            ("/docs/guias/gateway-openai", "Usar el Gateway OpenAI"),
            ("/agents", "Abrir Agentes en el workspace"),
        ),
    ),
    # --- GUIAS ---
    DocPage(
        section="guias",
        slug="conectar-mcp-ide",
        title="Conectar tu CLI o IDE por MCP",
        summary="Da acceso directo a los documentos de tu proyecto a Claude Code, Cursor o Antigravity vía SSE o STDIO.",
        goal="Configurar el servidor MCP de ContextForge en tu IDE o CLI de IA.",
        prerequisites=("Instancia activa de ContextForge.", "En modo enterprise_rbac, una clave privada cf_live_* emitida por un Admin."),
        estimated_minutes=8,
        level="Intermedio",
        reviewed_at="2026-12-05",
        blocks=(
            DocSectionBlock(
                anchor="sse",
                heading="1. Configuración por transporte SSE (/mcp/sse)",
                body="Agrega el servidor MCP en la configuración de tu cliente apuntando a /mcp/sse. En modo enterprise_rbac incluye el encabezado X-API-Key.",
                code=(
                    "{\n"
                    '  "mcpServers": {\n'
                    '    "contextforge": {\n'
                    '      "url": "http://127.0.0.1:8000/mcp/sse",\n'
                    '      "headers": { "X-API-Key": "cf_live_REEMPLAZAR" }\n'
                    "    }\n"
                    "  }\n"
                    "}"
                ),
                code_lang="json",
                code_label="mcp.json (SSE)",
            ),
            DocSectionBlock(
                anchor="stdio",
                heading="2. Configuración local por STDIO",
                body="Si prefieres ejecutar el servidor como subproceso local sin abrir puertos HTTP, usa run_mcp.py.",
                code="python run_mcp.py",
                code_lang="bash",
                code_label="STDIO",
                callout_kind="NOTE",
                callout_text="El servidor MCP expone exactamente 3 herramientas: search_project_context, get_document_full y list_project_structure.",
            ),
        ),
        verification="Pide a tu CLI que liste la estructura del proyecto o busque una política; debe invocar list_project_structure o search_project_context y devolver rutas reales.",
        next_links=(
            ("/docs/referencia/herramientas-mcp", "Ver referencia de las 3 herramientas MCP"),
            ("/docs/integration-guide", "Abrir Conectar en el workspace"),
        ),
    ),
    DocPage(
        section="guias",
        slug="gateway-openai",
        title="Usar el Gateway OpenAI con tu SDK",
        summary="Consume cualquier agente de ContextForge desde el SDK oficial de OpenAI, LangChain o curl usando model='<proyecto>/<agente>'.",
        goal="Enviar una solicitud a /v1/chat/completions con citas verificables y soporte de streaming.",
        prerequisites=("Un agente creado en tu proyecto.", "Clave cf_live_* si AUTH_MODE=enterprise_rbac."),
        estimated_minutes=6,
        level="Intermedio",
        reviewed_at="2026-12-05",
        blocks=(
            DocSectionBlock(
                anchor="python-sdk",
                heading="1. Cliente con SDK oficial de OpenAI",
                body="Apunta base_url a /v1 y selecciona tu agente como model='<project_slug>/<agent_slug>'.",
                code=(
                    "from openai import OpenAI\n\n"
                    "client = OpenAI(base_url='http://127.0.0.1:8000/v1', api_key='cf_live_REEMPLAZAR')\n"
                    "resp = client.chat.completions.create(\n"
                    "    model='default/assistant',\n"
                    "    messages=[{'role': 'user', 'content': 'Resume la arquitectura del proyecto'}],\n"
                    ")\n"
                    "print(resp.choices[0].message.content)"
                ),
                code_lang="python",
                code_label="Python (OpenAI SDK)",
            ),
        ),
        verification="GET /v1/models lista tus agentes visibles y POST /v1/chat/completions responde HTTP 200 con la respuesta fundamentada.",
        next_links=(
            ("/docs/referencia/api-rest-openai", "Referencia REST y Gateway OpenAI"),
            ("/docs/integration-guide", "Abrir Conectar en el workspace"),
        ),
    ),
    DocPage(
        section="guias",
        slug="embeber-widget",
        title="Embeber el widget de forma segura",
        summary="Inserta un chat flotante en un sitio externo usando clave publicable cf_pub_* restringida por origen y agente.",
        goal="Incrustar contextforge-chat-widget.js sin exponer nunca credenciales administrativas.",
        prerequisites=("Agente con visibility='public'.", "Clave publicable cf_pub_* emitida por un Admin con allowed_origins configurado."),
        estimated_minutes=8,
        level="Intermedio",
        reviewed_at="2026-12-05",
        blocks=(
            DocSectionBlock(
                anchor="snippet",
                heading="1. Insertar la etiqueta script",
                body="El widget intercambia la clave cf_pub_* por un JWT efímero mediante POST /api/v1/widget/session validando el header Origin y el agente permitido (BR-18).",
                code=(
                    "<script\n"
                    "  src='https://tu-instancia/static/js/contextforge-chat-widget.js'\n"
                    "  data-project='default'\n"
                    "  data-agent='assistant'\n"
                    "  data-endpoint='https://tu-instancia'\n"
                    "  data-publishable-key='cf_pub_REEMPLAZAR'\n"
                    "  data-title='Asistente'\n"
                    "  defer></script>"
                ),
                code_lang="html",
                code_label="HTML",
                callout_kind="WARNING",
                callout_text="Solo el rol Admin puede emitir claves cf_pub_*. Los agentes públicos nunca usan borradores ni motores CLI sin autorización explícita.",
            ),
        ),
        verification="El botón flotante abre el chat en el dominio permitido y devuelve respuestas con citas sin pedir cuenta al visitante.",
        next_links=(
            ("/agents", "Probar vista previa en vivo del widget en Agentes"),
            ("/docs/referencia/widget-errores-rbac", "Atributos del widget y errores"),
        ),
    ),
    DocPage(
        section="guias",
        slug="reglas-ide",
        title="Exportar reglas para tu IDE",
        summary="Compila Paquetes de contexto acotados en tokens y genera CLAUDE.md, .cursorrules, AGENTS.md o .windsurfrules.",
        goal="Entregar reglas y arquitectura actualizadas a tus copilotos de código sin desbordar la ventana de contexto.",
        prerequisites=("Al menos un documento publicado en el proyecto.",),
        estimated_minutes=5,
        level="Básico",
        reviewed_at="2026-12-05",
        blocks=(
            DocSectionBlock(
                anchor="compilar",
                heading="1. Compilar desde Paquetes de contexto",
                body="Abre Paquetes de contexto (/bundles), elige el presupuesto máximo de tokens y selecciona el formato de exportación (Markdown, JSON o XML) o sincroniza directamente archivos de reglas para Cursor, Claude o Windsurf.",
            ),
        ),
        verification="El paquete generado respeta max_tokens, muestra los documentos incluidos/omitidos y calcula su huella determinista SHA-256.",
        next_links=(
            ("/bundles", "Abrir Paquetes de contexto"),
            ("/docs/conceptos/busqueda-hibrida-bundles", "Cómo funciona el presupuesto de tokens"),
        ),
    ),
    DocPage(
        section="guias",
        slug="extender-paquete",
        title="Extender el paquete Python (OCP)",
        summary="Registra tus propios exportadores, estrategias de chunking, rankers, reglas, almacenes o proveedores LLM sin editar el núcleo.",
        goal="Implementar un contrato de contextforge.contracts y registrarlo con ContextForgeBuilder.",
        prerequisites=("Paquete contextforge instalado.",),
        estimated_minutes=10,
        level="Avanzado",
        reviewed_at="2026-12-05",
        blocks=(
            DocSectionBlock(
                anchor="ejemplo-exportador",
                heading="1. Implementar un contrato y registrarlo en el Builder",
                body="Todos los puntos de extensión validan tipo en tiempo de registro y siguen estrictamente el principio Abierto/Cerrado (OCP).",
                code=(
                    "from contextforge import ContextForgeBuilder, IBundleExporter, ContextBundle\n\n"
                    "class PlainTextExporter(IBundleExporter):\n"
                    "    @property\n"
                    "    def format_name(self) -> str:\n"
                    "        return 'txt'\n\n"
                    "    def export(self, bundle: ContextBundle) -> str:\n"
                    "        return f'{bundle.name}: {len(bundle.included_doc_ids)} docs'\n\n"
                    "engine = ContextForgeBuilder().with_exporter(PlainTextExporter()).build()"
                ),
                code_lang="python",
                code_label="Python (OCP)",
            ),
        ),
        verification="engine.compile_bundle('demo', query='...', export_format='txt') ejecuta tu exportador personalizado sin modificar src/shared/contextforge/.",
        next_links=(
            ("/docs/referencia/api-python", "Ver los 10 contratos de extensión"),
            ("/docs/conceptos/calidad-pruebas", "Pruebas LSP y calidad del componente"),
        ),
    ),
    DocPage(
        section="guias",
        slug="configurar-motor-ia",
        title="Elegir y configurar motores IA, RAG y Embeddings",
        summary="Configura cualquiera de los 14 motores LLM (OpenAI, Gemini, Anthropic, OpenRouter, DeepSeek, LM Studio, Ollama, CLIs o fallback) y presets multi-proveedor de embeddings.",
        goal="Probar y activar un proveedor de generación y un proveedor de embeddings desde Ajustes verificando su clase de egreso.",
        prerequisites=("Rol Admin en la plataforma.",),
        estimated_minutes=7,
        level="Intermedio",
        reviewed_at="2026-12-05",
        blocks=(
            DocSectionBlock(
                anchor="seleccion",
                heading="1. Motores de generación multi-proveedor (Local, Cloud API o CLI)",
                body="En Ajustes (/settings), pestaña Workspace: Motores IA, puedes elegir entre 14 proveedores (Google Gemini API, OpenAI GPT-4o/o3, Anthropic Claude, OpenRouter, DeepSeek, LM Studio Local, Ollama Local, CLIs locales o motor extractivo sin red). Cada proveedor muestra su catálogo de modelos en vivo y su clase de egreso (Local o Nube). Las claves se cifran con AES-256-GCM en reposo o se leen desde .env.",
                callout_kind="TIP",
                callout_text="Si no necesitas un LLM externo para validar búsquedas y citas, extractive_fallback opera 100% en local sin costo ni egreso de red.",
            ),
            DocSectionBlock(
                anchor="embeddings-rag",
                heading="2. Embeddings y parámetros RAG multi-proveedor",
                body="En la pestaña Workspace: RAG y Embeddings puedes elegir presets de embeddings para OpenAI (text-embedding-3-small/large), Google Gemini (text-embedding-004), OpenRouter, LM Studio Local, Ollama Local (nomic-embed-text, mxbai-embed-large, bge-m3) o Soberano 4-gram sin red, además de ajustar temperatura, umbral mínimo de respaldo (BR-08), ocultación DLP (BR-13) y degradación automática (BR-16).",
            ),
        ),
        verification="El chip superior izquierdo del workspace cambia automáticamente a IA local o IA nube según el motor activado.",
        next_links=(
            ("/docs/guias/soberania-dlp", "Solo IA local, DLP y auditoría"),
            ("/settings", "Abrir Ajustes"),
        ),
    ),
    DocPage(
        section="guias",
        slug="soberania-dlp",
        title="Solo IA local, DLP y auditoría",
        summary="Protege proyectos sensibles bloqueando egreso a la nube, ocultando secretos antes de enviar y verificando la cadena SHA-256.",
        goal="Configurar sovereign_only por proyecto y auditar la integridad criptográfica de los registros.",
        prerequisites=("Rol Owner (proyecto) o Admin (workspace).",),
        estimated_minutes=8,
        level="Avanzado",
        reviewed_at="2026-12-05",
        blocks=(
            DocSectionBlock(
                anchor="soberania",
                heading="1. Activar Solo IA local en un proyecto",
                body="En Proyecto y equipo (/projects), marca sovereign_only en proyectos con información confidencial. Cualquier consulta que intente salir hacia un motor en la nube quedará bloqueada por política (BR-13 / BR-21).",
            ),
            DocSectionBlock(
                anchor="dlp-auditoria",
                heading="2. Redacción DLP y verificación de auditoría",
                body="En Ajustes (/settings), verifica que la ocultación de datos sensibles (DLP) esté activa antes de enviar fragmentos a proveedores Cloud y usa Verificar cadena SHA-256 en la pestaña Seguridad para comprobar que la bitácora append-only no fue alterada (BR-14).",
            ),
        ),
        verification="GET /api/v1/audit-logs/verify devuelve valid: true y los proyectos soberanos rechazan motores con egreso cloud.",
        next_links=(
            ("/app", "Ver postura de seguridad en Inicio"),
            ("/settings", "Abrir Ajustes de seguridad"),
        ),
    ),
    # --- REFERENCIA ---
    DocPage(
        section="referencia",
        slug="api-python",
        title="Referencia de la API Python",
        summary="Las 4 operaciones públicas (ingest, search, ask, compile_bundle), modelos inmutables, errores y 10 contratos ABC.",
        goal="Consultar firmas exactas y frontera pública (__all__) de src/shared/contextforge/.",
        prerequisites=("Conocimientos básicos de Python tipado.",),
        estimated_minutes=6,
        level="Intermedio",
        reviewed_at="2026-12-05",
        blocks=(
            DocSectionBlock(
                anchor="operaciones",
                heading="Las 4 operaciones de ContextForge",
                body="ingest(documents) -> IngestionReport · search(query, top_k=5, mode='hybrid', ranking='rrf') -> list[SearchHit] · ask(query, top_k=5, mode='hybrid', ranking='rrf') -> RagResponse · compile_bundle(name, query, max_tokens=2000, export_format='markdown') -> ContextBundle.",
            ),
            DocSectionBlock(
                anchor="contratos",
                heading="10 contratos extensibles (contextforge.contracts)",
                body="IDocumentLoader, IChunkingStrategy, IEmbeddingProvider, ILexicalIndex, IVectorStore, IHybridRankingStrategy, IDocumentRule, ILLMProvider, IBundleExporter e IKnowledgeObserver.",
            ),
        ),
        verification="python -m mypy --strict src/shared/contextforge devuelve 0 errores y scripts/audit_component_quality.py verifica 0 fugas fuera de __all__.",
        next_links=(
            ("/docs/empezar/quickstart-paquete-python", "Volver al Quickstart Python"),
            ("/docs/guias/extender-paquete", "Guía de extensión OCP"),
        ),
    ),
    DocPage(
        section="referencia",
        slug="api-rest-openai",
        title="Referencia REST /api/v1 y Gateway OpenAI /v1",
        summary="Grupos principales de endpoints HTTP y compatibilidad OpenAI.",
        goal="Localizar los endpoints exactos para automatizaciones, SDKs y monitoreo.",
        prerequisites=("Instancia corriendo o Swagger en /api/docs.",),
        estimated_minutes=5,
        level="Intermedio",
        reviewed_at="2026-12-05",
        blocks=(
            DocSectionBlock(
                anchor="grupos",
                heading="Endpoints principales",
                body="OpenAI Gateway: GET /v1/models, POST /v1/chat/completions · Documentos: GET/POST/PUT /api/v1/documents, PATCH /api/v1/documents/state · Agentes: /api/v1/projects/{slug}/agents · RAG: POST /api/v1/rag/scoped · Salud y feedback: /api/v1/projects/{slug}/knowledge-gaps, /feedback · Seguridad: /api/v1/auth/login, /api/v1/auth/me, /api/v1/api-keys, /api/v1/audit-logs/verify · Salud del servicio: /health, /health/ready, /metrics.",
            ),
        ),
        verification="Abre /api/docs para explorar el esquema OpenAPI interactivo actualizado en vivo.",
        next_links=(
            ("/api/docs", "Abrir Swagger OpenAPI"),
            ("/docs/guias/gateway-openai", "Guía del Gateway OpenAI"),
        ),
    ),
    DocPage(
        section="referencia",
        slug="herramientas-mcp",
        title="Herramientas del servidor MCP",
        summary="Especificación exacta de las 3 herramientas reales expuestas por src/presentation/mcp/server.py.",
        goal="Conocer los parámetros y alcance real del servidor MCP (SSE y STDIO).",
        prerequisites=("Cliente MCP compatible.",),
        estimated_minutes=4,
        level="Intermedio",
        reviewed_at="2026-12-05",
        blocks=(
            DocSectionBlock(
                anchor="tools",
                heading="Las 3 herramientas expuestas",
                body="1) search_project_context(query, project_slug='default', top_k=5): búsqueda híbrida BM25 + vectorial sobre documentos del proyecto. 2) get_document_full(doc_path, project_slug='default'): recupera el contenido Markdown completo de un documento. 3) list_project_structure(project_slug='default'): lista la estructura de rutas y módulos del proyecto.",
                callout_kind="NOTE",
                callout_text="El servidor MCP no expone compilación de bundles; para compilar Paquetes de contexto usa /bundles, la API REST o el paquete Python.",
            ),
        ),
        verification="GET /mcp/info confirma la disponibilidad del servidor y en enterprise_rbac /mcp/sse exige X-API-Key o Bearer JWT.",
        next_links=(
            ("/docs/guias/conectar-mcp-ide", "Guía paso a paso para tu IDE"),
            ("/docs/integration-guide", "Abrir Conectar"),
        ),
    ),
    DocPage(
        section="referencia",
        slug="widget-errores-rbac",
        title="Widget, errores RFC 7807, RBAC y variables de entorno",
        summary="Matriz de roles, formato de errores estructurados y variables clave de despliegue.",
        goal="Diagnosticar permisos, cuotas y configuración de entorno sin ambigüedades.",
        prerequisites=("Ninguno.",),
        estimated_minutes=6,
        level="Intermedio",
        reviewed_at="2026-12-05",
        blocks=(
            DocSectionBlock(
                anchor="rbac",
                heading="Roles RBAC (BR-12)",
                body="Consumer: leer, preguntar, paquetes de contexto y ver/probar agentes. Curator: además escribe, publica y cierra preguntas sin respuesta. Owner: gestiona miembros, proyectos y webhooks. Admin: exclusivo para motores IA, infraestructura, auditoría y emisión/revocación de claves cf_live_* y cf_pub_*. AgentClient: consumo máquina vía API/MCP sin UI.",
            ),
            DocSectionBlock(
                anchor="errores",
                heading="Errores estructurados",
                body="Los endpoints /api/v1/* devuelven Problem Details (RFC 7807: type, title, status, detail, trace_id). El Gateway /v1/* devuelve formato OpenAI ({error: {message, type, code}}).",
            ),
            DocSectionBlock(
                anchor="env",
                heading="Variables de entorno principales",
                body="AUTH_MODE (local | enterprise_rbac), DATABASE_URL (SQLite o PostgreSQL), MASTER_VAULT_KEY (AES-256-GCM), JWT_SECRET_KEY, STORAGE_PROVIDER (local | vercel_blob | s3), OLLAMA_URL y ALLOW_PUBLIC_CLI_AGENTS.",
            ),
        ),
        verification="Ante cualquier error 401/403/429 la respuesta incluye trace_id verificable en la bitácora del servidor.",
        next_links=(
            ("/docs/guias/soberania-dlp", "Guía de soberanía y auditoría"),
            ("/settings", "Abrir Ajustes"),
        ),
    ),
    # --- CONCEPTOS ---
    DocPage(
        section="conceptos",
        slug="rag-citas-abstencion",
        title="RAG con citas verificadas y abstención",
        summary="Cómo ContextForge evita alucinaciones con umbral mínimo de respaldo y registro automático de preguntas sin respuesta.",
        goal="Entender por qué una respuesta muestra Sello de confianza verificado, parcial o sin respaldo.",
        prerequisites=("Ninguno.",),
        estimated_minutes=5,
        level="Básico",
        reviewed_at="2026-12-05",
        blocks=(
            DocSectionBlock(
                anchor="grounding",
                heading="Respaldo documental y abstención (BR-08)",
                body="Antes de generar una respuesta, cada fragmento recuperado se evalúa contra el umbral mínimo de respaldo. Si ningún fragmento alcanza evidencia suficiente, el agente se abstiene de forma explícita y registra automáticamente la consulta en Salud para que un curador la documente.",
            ),
            DocSectionBlock(
                anchor="citas",
                heading="Validación de citas y Sello de confianza",
                body="Cada cita emitida se contrasta contra los documentos recuperados reales. El Sello de confianza bajo cada respuesta muestra cuántas citas fueron verificadas, su frescura y si el procesamiento ocurrió en tu equipo o en la nube.",
            ),
        ),
        verification="Puedes comprobar este comportamiento en /#sandbox o /chat haciendo una pregunta fuera de los documentos del proyecto.",
        next_links=(
            ("/docs/conceptos/busqueda-hibrida-bundles", "Búsqueda híbrida y Paquetes de contexto"),
            ("/knowledge-health", "Abrir Salud en el workspace"),
        ),
    ),
    DocPage(
        section="conceptos",
        slug="busqueda-hibrida-bundles",
        title="Búsqueda híbrida y Paquetes de contexto",
        summary="Combinación de búsqueda léxica BM25 (FTS5) y semántica vectorial mediante RRF o fusión ponderada.",
        goal="Comprender cuándo usar RRF, fusión ponderada y presupuestos de tokens en Paquetes de contexto.",
        prerequisites=("Ninguno.",),
        estimated_minutes=5,
        level="Intermedio",
        reviewed_at="2026-12-05",
        blocks=(
            DocSectionBlock(
                anchor="rrf",
                heading="Por qué híbrida (BM25 + vectorial)",
                body="BM25 encuentra identificadores exactos (códigos de error, nombres de funciones, siglas BR-18), mientras la búsqueda vectorial captura sinónimos e intención semántica. Reciprocal Rank Fusion (RRF) combina ambos rankings sin depender de escalas de puntaje incompatibles.",
            ),
            DocSectionBlock(
                anchor="bundles",
                heading="Presupuesto de tokens determinista",
                body="Al compilar un Paquete de contexto, ContextForge prioriza fragmentos por relevancia y los empaca respetando estrictamente max_tokens, informando qué documentos entraron y cuáles quedaron fuera.",
            ),
        ),
        verification="En /#sandbox alterna entre los modos lexical, vector y hybrid para observar cómo cambian los resultados.",
        next_links=(
            ("/docs/guias/reglas-ide", "Exportar reglas para tu IDE"),
            ("/bundles", "Abrir Paquetes de contexto"),
        ),
    ),
    DocPage(
        section="conceptos",
        slug="ciclo-editorial-arquitectura",
        title="Ciclo editorial, versiones y arquitectura C4",
        summary="Separación entre borrador y versión publicada, Clean Architecture en backend y Screaming Architecture en Web UI.",
        goal="Entender cómo se protege la calidad documental y cómo se organiza el repositorio.",
        prerequisites=("Ninguno.",),
        estimated_minutes=6,
        level="Intermedio",
        reviewed_at="2026-12-05",
        blocks=(
            DocSectionBlock(
                anchor="editorial",
                heading="Ciclo editorial inmutable (BR-02 / BR-04)",
                body="Cada guardado genera una versión inmutable con diff y rollback. Los documentos transitan por Borrador, En revisión, Publicado y Obsoleto, separando la versión publicada visible para la IA del borrador en edición.",
            ),
            DocSectionBlock(
                anchor="arquitectura",
                heading="Arquitectura por capas y Screaming Web",
                body="El backend separa domain/, application/, infrastructure/, presentation/ y shared/contextforge/. La interfaz web se organiza por capacidad de negocio en src/presentation/web/features/.",
            ),
        ),
        verification="Consulta docs/02-arquitectura-y-diseno.md en el repositorio para ver los diagramas C4 y UML completos.",
        next_links=(
            ("/docs/conceptos/calidad-pruebas", "Calidad, pruebas y tipado estricto"),
            ("/docs/browser", "Abrir Biblioteca"),
        ),
    ),
    DocPage(
        section="conceptos",
        slug="calidad-pruebas",
        title="Calidad ISO/IEC 25010, pruebas y tipado estricto",
        summary="Cómo se verifica automáticamente el componente Python y la plataforma web en cada cambio.",
        goal="Ejecutar localmente los mismos controles de calidad que corren en CI.",
        prerequisites=("Entorno Python del repositorio instalado.",),
        estimated_minutes=5,
        level="Intermedio",
        reviewed_at="2026-12-05",
        blocks=(
            DocSectionBlock(
                anchor="chequeos",
                heading="Chequeos verificables en CI",
                body="Cada ejecución valida pruebas unitarias modulares con cobertura, tipado estricto mypy --strict sobre src/shared/contextforge/, auditoría de modularidad (archivos <= 300 líneas, 0 dependencias externas, 0 fugas fuera de __all__) y verificador anti-drift de Context.md.",
                code=(
                    "pytest tests/unit/contextforge --cov=contextforge --cov-fail-under=70\n"
                    "python -m mypy --strict src/shared/contextforge\n"
                    "python scripts/audit_component_quality.py\n"
                    "python scripts/verify_context_drift.py"
                ),
                code_lang="bash",
                code_label="Verificación CI",
            ),
        ),
        verification="Los cuatro comandos terminan con código de salida 0 y el reporte de CI en .github/workflows/ci.yml confirma el cumplimiento.",
        next_links=(
            ("/docs/empezar/quickstart-paquete-python", "Quickstart del paquete Python"),
            ("/#sandbox", "Probar el sandbox en vivo"),
        ),
    ),
)


def get_pages_by_section() -> dict[str, list[DocPage]]:
    grouped: dict[str, list[DocPage]] = {s["key"]: [] for s in SECTIONS}
    for page in PAGES:
        grouped.setdefault(page.section, []).append(page)
    return grouped


def find_page(section: str, slug: str) -> DocPage | None:
    for page in PAGES:
        if page.section == section and page.slug == slug:
            return page
    return None


def search_pages(query: str) -> list[dict[str, object]]:
    q = (query or "").strip().lower()
    section_labels = {s["key"]: s["label"] for s in SECTIONS}
    grouped: dict[str, list[dict[str, str]]] = {s["key"]: [] for s in SECTIONS}
    for page in PAGES:
        haystack = " ".join(
            [page.title, page.summary, page.goal] + [b.heading + " " + b.body for b in page.blocks]
        ).lower()
        if not q or q in haystack:
            grouped[page.section].append(
                {
                    "title": page.title,
                    "summary": page.summary,
                    "href": f"/docs/{page.section}/{page.slug}",
                    "level": page.level,
                    "minutes": f"{page.estimated_minutes} min",
                }
            )
    return [
        {"section": s["key"], "label": section_labels[s["key"]], "items": grouped[s["key"]]}
        for s in SECTIONS
        if grouped[s["key"]]
    ]
