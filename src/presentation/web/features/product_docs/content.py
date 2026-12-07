"""Structured Spanish product documentation catalog organized by intent (Empezar, Guias, Referencia, Conceptos)."""

from __future__ import annotations

from dataclasses import dataclass

from presentation.web.features.product_docs.live_catalog import (
    build_mcp_tools_table,
    build_skill_modes_table,
    get_default_write_rate_limit,
)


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
    table_headers: tuple[str, ...] = ()
    table_rows: tuple[tuple[str, ...], ...] = ()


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
    {"key": "empezar", "label": "Empezar", "desc": "De cero a una base de conocimiento viva y conectada en minutos."},
    {"key": "guias", "label": "Guías", "desc": "Recetas paso a paso para la skill, MCP, Gateway OpenAI, widget y seguridad."},
    {"key": "referencia", "label": "Referencia", "desc": "Contratos exactos de la skill, claves, Python, REST, OpenAI, MCP y errores."},
    {"key": "conceptos", "label": "Conceptos", "desc": "Ciclo de conocimiento vivo, canales, RAG verificable y calidad."},
)

_MCP_TOOLS_ROWS = build_mcp_tools_table()
_SKILL_MODES_ROWS = build_skill_modes_table()
_DEFAULT_WRITE_RPM = get_default_write_rate_limit()

PAGES: tuple[DocPage, ...] = (
    # --- EMPEZAR ---
    DocPage(
        section="empezar",
        slug="que-es-contextforge",
        title="Qué es ContextForge",
        summary="Visión general en 2 minutos del ciclo documentar con la skill, revisar y publicar, consumir con citas y cerrar vacíos.",
        goal="Comprender qué problema resuelve ContextForge y elegir el camino adecuado (plataforma con skill y MCP o paquete Python).",
        prerequisites=("Ninguno; lectura de 2 minutos.",),
        estimated_minutes=2,
        level="Básico",
        reviewed_at="2026-12-06",
        blocks=(
            DocSectionBlock(
                anchor="historia",
                heading="La historia de negocio",
                body=(
                    "El conocimiento de tus proyectos vive centralizado en una base de conocimiento por proyecto (100% en base de datos, "
                    "sin archivos .md sueltos en el repositorio) y siempre al alcance de tu equipo y de tu IA. Todo gira sobre un ciclo "
                    "continuo: documentar con la skill contextforge-knowledge, revisar y publicar en el workspace, consumir por chat, "
                    "MCP, API o widget con citas verificables, detectar preguntas sin respuesta y volver a documentar."
                ),
            ),
            DocSectionBlock(
                anchor="dos-piezas",
                heading="Dos piezas alineadas",
                body=(
                    "1) Plataforma web self-hosted (v2.0.0) con base de conocimiento centralizada en SQLite o PostgreSQL, "
                    "skill contextforge-knowledge para mantener la documentación alineada con el código, agentes versionados, "
                    "Gateway OpenAI, servidor MCP de solo lectura y widget embebible. "
                    "2) Paquete Python reutilizable contextforge (v1.0.0, cero dependencias externas, 4 operaciones públicas y 10 contratos extensibles)."
                ),
            ),
            DocSectionBlock(
                anchor="canales",
                heading="Canales de consumo y captura",
                body=(
                    "Captura y mantenimiento: Editor web (/books/editor) y skill contextforge-knowledge (borradores en revisión). "
                    "Consumo con citas verificables: Chat del workspace (/chat), servidor MCP (/mcp/sse y STDIO, solo lectura sobre publicados), "
                    "API REST v1 y Gateway OpenAI (/v1/*), widget embebible con clave cf_pub_*, Paquetes de contexto con reglas para IDE y paquete Python."
                ),
            ),
        ),
        verification="Al terminar esta lectura sabes si iniciar por Tu primer proyecto (10 min), la guía de la skill o el Quickstart Python (5 min).",
        next_links=(
            ("/docs/empezar/tu-primer-proyecto", "Tu primer proyecto en 10 minutos"),
            ("/docs/guias/documentar-con-la-skill", "Documentar con la skill contextforge-knowledge"),
            ("/docs/empezar/quickstart-paquete-python", "Quickstart del paquete Python (5 min)"),
        ),
    ),
    DocPage(
        section="empezar",
        slug="tu-primer-proyecto",
        title="Tu primer proyecto en 10 minutos",
        summary="Crea tu proyecto, genera la base inicial con la skill (opcional), revisa y publica, haz tu primera pregunta con citas y conecta MCP.",
        goal="Completar el ciclo completo de ContextForge desde un proyecto vacío hasta tu IDE conectado por MCP.",
        prerequisites=(
            "Instancia de ContextForge corriendo en local o Docker.",
            "Opcional: Python 3.11+ en tu repositorio si deseas generar borradores con la skill.",
        ),
        estimated_minutes=10,
        level="Básico",
        reviewed_at="2026-12-06",
        blocks=(
            DocSectionBlock(
                anchor="crear-proyecto",
                heading="1. Crea el proyecto en el workspace",
                body=(
                    "Abre Proyectos (/projects) y crea tu proyecto con un slug claro (por ejemplo pagos-core). "
                    "Todos sus documentos Markdown, versiones e índices de búsqueda quedarán aislados en la base de datos del proyecto."
                ),
            ),
            DocSectionBlock(
                anchor="generar-base",
                heading="2. Genera la base con la skill (opcional) o crea un documento",
                body=(
                    "Si quieres poblar la base desde tu código fuente, configura CONTEXTFORGE_URL, CONTEXTFORGE_PROJECT y una clave "
                    "cf_live_* con rol Curator limitada a ese proyecto y ejecuta un plan sin escribir antes de crear los primeros borradores."
                ),
                code=(
                    "python scripts/cli.py bootstrap --plan --repo /ruta/a/tu/repo\n"
                    "python scripts/cli.py bootstrap --module pagos --max-tokens 8000"
                ),
                code_lang="bash",
                code_label="Terminal (skill opcional)",
                callout_kind="TIP",
                callout_text="Si prefieres empezar manualmente, abre Editor (/books/editor) y redacta tu primera guía directamente en el navegador.",
            ),
            DocSectionBlock(
                anchor="revisar-publicar",
                heading="3. Revisa y publica",
                body=(
                    "Los borradores creados por la skill o por tu equipo llegan en estado Borrador o En revisión. "
                    "Revísalos en Biblioteca (/docs/browser) o Editor (/books/editor) y cámbialos a Publicado. "
                    "Hasta que se publiquen, ni el chat público ni el servidor MCP los expondrán."
                ),
            ),
            DocSectionBlock(
                anchor="preguntar",
                heading="4. Pregunta con citas y detecta vacíos",
                body=(
                    "Abre Preguntar (/chat) y formula una pregunta sobre una regla de tu proyecto. Verifica el Sello de confianza "
                    "con citas clicables. Si haces una pregunta que aún no está documentada, el agente se abstendrá (BR-08) y la registrará en Salud (/knowledge-health)."
                ),
            ),
            DocSectionBlock(
                anchor="conectar-mcp",
                heading="5. Conecta tu IDE o CLI por MCP",
                body=(
                    "Abre Conectar (/docs/integration-guide) o sigue la guía de MCP para conectar Claude Code, Cursor o Antigravity "
                    "a /mcp/sse con una clave cf_live_* de rol AgentClient (solo lectura sobre documentos publicados)."
                ),
            ),
        ),
        verification="Tu proyecto tiene al menos un documento publicado, responde con citas verificadas en /chat y aparece al llamar list_project_structure por MCP.",
        next_links=(
            ("/docs/guias/documentar-con-la-skill", "Guía completa: Documentar con la skill"),
            ("/docs/guias/conectar-mcp-ide", "Conectar tu CLI o IDE por MCP"),
            ("/docs/conceptos/ciclo-conocimiento-y-canales", "Ciclo de conocimiento y qué ve cada canal"),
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
        reviewed_at="2026-12-06",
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
        summary="Levanta la plataforma self-hosted completa (Base de conocimiento 100% en BD, Web UI, API REST, Gateway OpenAI y MCP) en 10 minutos.",
        goal="Ejecutar la plataforma web de ContextForge en modo local o con Docker Compose y verificar /health.",
        prerequisites=("Python 3.11+ o Docker Desktop.",),
        estimated_minutes=10,
        level="Básico",
        reviewed_at="2026-12-06",
        blocks=(
            DocSectionBlock(
                anchor="local",
                heading="1. Arranque local seguro (127.0.0.1)",
                body=(
                    "Clona el repositorio oficial y arranca en modo local enlazado solo a 127.0.0.1. "
                    "Los documentos Markdown viven exclusivamente en la base de datos SQLite local (o PostgreSQL vía DATABASE_URL), "
                    "sin leer ni escribir archivos .md en el disco del servidor."
                ),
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
                body="Docker Compose arranca por defecto en AUTH_MODE=enterprise_rbac persistiendo la base de datos y los adjuntos binarios en el volumen ./data.",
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
            ("/docs/empezar/tu-primer-proyecto", "Tu primer proyecto en 10 minutos"),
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
        reviewed_at="2026-12-06",
        blocks=(
            DocSectionBlock(
                anchor="paso-1",
                heading="1. Crea y publica tu primer documento",
                body="Abre Editor (/books/editor) o genera borradores con la skill contextforge-knowledge, revísalos y cámbialos a estado Publicado. Solo los documentos publicados alimentan a los agentes públicos y al servidor MCP.",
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
            ("/docs/guias/documentar-con-la-skill", "Documentar con la skill contextforge-knowledge"),
            ("/docs/guias/conectar-mcp-ide", "Conectar tu CLI o IDE por MCP"),
            ("/docs/guias/gateway-openai", "Usar el Gateway OpenAI"),
        ),
    ),
    # --- GUIAS ---
    DocPage(
        section="guias",
        slug="documentar-con-la-skill",
        title="Documentar con la skill contextforge-knowledge",
        summary="Genera, audita, sincroniza y cierra vacíos de documentación directo contra la base de datos de ContextForge, protegiendo lo escrito a mano.",
        goal="Instalar, configurar y operar la skill contextforge-knowledge en tu repositorio local y en CI/CD sin tocar archivos .md locales ni pisar documentos manuales.",
        prerequisites=(
            "Python 3.11 o superior (solo biblioteca estándar; cero dependencias externas).",
            "Proyecto creado en ContextForge y, en AUTH_MODE=enterprise_rbac, una clave cf_live_* emitida por un Admin con rol Curator acotada a ese proyecto.",
        ),
        estimated_minutes=12,
        level="Intermedio",
        reviewed_at="2026-12-06",
        blocks=(
            DocSectionBlock(
                anchor="credenciales",
                heading="1. Emitir la clave Curator y configurar el entorno",
                body=(
                    "Pide a un Admin que emita una clave cf_live_* desde Ajustes (/settings) o POST /api/v1/auth/api-keys con rol Curator "
                    "y allowed_projects restringido únicamente al slug de tu proyecto. No uses una clave AgentClient (solo lee publicados) "
                    "ni una clave Admin sin restricciones de proyecto."
                ),
                code=(
                    "export CONTEXTFORGE_URL=\"https://tu-instancia\"\n"
                    "export CONTEXTFORGE_API_KEY=\"cf_live_REEMPLAZAR\"\n"
                    "export CONTEXTFORGE_PROJECT=\"pagos-core\""
                ),
                code_lang="bash",
                code_label="Variables de entorno (bash/zsh)",
                callout_kind="WARNING",
                callout_text="La skill ejecuta un escaneo heurístico de secretos (patrones comunes de claves cf_live_*, tokens, PEM y credenciales en URLs) antes de enviar cada petición para reducir el riesgo de fuga accidental; no garantiza cobertura absoluta ni sustituye escáneres dedicados en CI.",
            ),
            DocSectionBlock(
                anchor="instalacion",
                heading="2. Instalación hoy con scripts/install_skill.py (sin paquete pip)",
                body=(
                    "Hoy la skill vive dentro del repositorio de ContextForge en tres rutas homologadas: "
                    ".opencode/skills/contextforge-knowledge/ (fuente), .agents/skills/contextforge-knowledge/ (Antigravity) y "
                    ".github/skills/contextforge-knowledge/ (GitHub Copilot), y usa solo la biblioteca estándar de Python 3.11+. "
                    "Puedes instalarla en cualquier repositorio destino con scripts/install_skill.py: copia la skill, crea un "
                    ".contextforge/map.yaml inicial (si no existe) y agrega .contextforge/cache.json a .gitignore."
                ),
                code=(
                    "# Previsualizar sin modificar archivos (--dry-run)\n"
                    "python scripts/install_skill.py --target /ruta/a/tu/repo --platform agents --dry-run\n\n"
                    "# Instalar en el repositorio destino (agents | opencode | github | all)\n"
                    "python scripts/install_skill.py --target /ruta/a/tu/repo --platform agents\n\n"
                    "# Verificar que el CLI responde sin dependencias externas\n"
                    "python /ruta/a/tu/repo/.agents/skills/contextforge-knowledge/scripts/cli.py --help"
                ),
                code_lang="bash",
                code_label="Instalación con scripts/install_skill.py",
                callout_kind="NOTE",
                callout_text="Nota de roadmap: todavía no se distribuye como paquete pip independiente; scripts/install_skill.py resuelve la copia inicial con --dry-run.",
            ),
            DocSectionBlock(
                anchor="modos",
                heading="3. Los 6 modos reales y flags del CLI",
                body=(
                    "Esta tabla se lee directamente de la definición oficial de la skill. "
                    "Flags comunes aceptados por scripts/cli.py: --repo, --url, --project, --dry-run, --max-tokens (por defecto 8000), "
                    "--max-writes-per-min (por defecto 20), --narrative-file y --refresh-stack. "
                    "Flags específicos: bootstrap (--plan, --module), sync (--module, --force-skill-upgrade, --propose-manual-revision), "
                    "update-doc (--path obligatorio, --propose-manual-revision) y close-gaps (--limit, por defecto 10)."
                ),
                table_headers=("Modo", "Comando", "Propósito", "Costo LLM"),
                table_rows=_SKILL_MODES_ROWS,
            ),
            DocSectionBlock(
                anchor="map-yaml",
                heading="4. Perfil de stack y .contextforge/map.yaml por capacidad de negocio",
                body=(
                    "Al ejecutar bootstrap --plan por primera vez, la skill detecta tu stack (lenguajes, frameworks, ORM y migraciones "
                    "como SQLAlchemy/Alembic, Django, EF Core, JPA, Prisma, TypeORM o Laravel, además de OpenAPI si existe) y propone "
                    ".contextforge/map.yaml agrupando módulos por capacidad de negocio con un tope configurable de archivos por documento "
                    "(max_files_per_doc: 40). El stack se guarda una sola vez y solo se recalcula si pasas --refresh-stack."
                ),
                code=(
                    "python scripts/cli.py bootstrap --plan --repo .\n"
                    "python scripts/cli.py bootstrap --module pagos --max-tokens 8000"
                ),
                code_lang="bash",
                code_label="Planificar y generar un módulo",
            ),
            DocSectionBlock(
                anchor="aprobacion-manuales",
                heading="5. Flujo de aprobación y convivencia con documentos manuales",
                body=(
                    "La skill no borra ni publica directamente: su cliente no implementa DELETE ni publicación directa, por lo que cada "
                    "creación o actualización entra como borrador o revisión en estado in_review (vía POST /api/v1/documents o "
                    "POST /api/v1/documents/draft-revision) para que una persona la apruebe en el workspace. Ten en cuenta que la clave "
                    "Curator sí tiene permisos para publicar o borrar si se invoca la API REST directamente fuera de la skill; por eso "
                    "conviene acotarla a un solo proyecto en allowed_projects. Si un documento fue redactado a mano (no tiene la etiqueta "
                    "auto-generated), la skill lo deja intacto; si mezcla contenido humano y automático, solo reemplaza lo que esté entre "
                    "<!-- cf:auto:start --> y <!-- cf:auto:end -->. Con --propose-manual-revision únicamente sugiere una revisión paralela."
                ),
            ),
            DocSectionBlock(
                anchor="limites-errores",
                heading="6. Límites, cuotas y manejo de conflictos",
                body=(
                    f"Para proteger el servidor y evitar ruido editorial, el cliente detiene nuevas propuestas si hay más de 10 borradores "
                    f"abiertos (max_open_drafts: 10), dosifica escrituras a 20/min por defecto (--max-writes-per-min) y respeta el límite "
                    f"del servidor de {_DEFAULT_WRITE_RPM} escrituras/min por clave (HTTP 429 con cabecera Retry-After, configurable con "
                    f"RATE_LIMIT_WRITE_PER_MINUTE). Toda edición envía If-Match / expected_version para evitar sobrescrituras silenciosas "
                    f"(HTTP 409 concurrent_modification)."
                ),
            ),
            DocSectionBlock(
                anchor="ci-workflow",
                heading="7. Flujo recomendado en CI/CD (check en PR + sync tras merge)",
                body=(
                    "En cada Pull Request ejecuta check --dry-run: tarda segundos, cuesta 0 tokens de LLM y no escribe nada en ContextForge, "
                    "solo informa qué módulos cambiaron de source_hash o faltan por documentar. Tras el merge a main, ejecuta sync para "
                    "proponer revisiones únicamente de los módulos modificados."
                ),
                code=(
                    "# En Pull Request (0 tokens, solo lectura)\n"
                    "python .agents/skills/contextforge-knowledge/scripts/cli.py check --dry-run --repo .\n\n"
                    "# Tras merge a main (propone borradores solo de módulos con cambios)\n"
                    "python .agents/skills/contextforge-knowledge/scripts/cli.py sync --repo . --max-tokens 8000"
                ),
                code_lang="bash",
                code_label="CI/CD (PR + post-merge)",
            ),
        ),
        verification="Al ejecutar check --dry-run ves la tabla de módulos y el conteo de cambios con measured_llm=0; al ejecutar bootstrap --module aparece un borrador in_review en Biblioteca sin tocar documentos manuales.",
        next_links=(
            ("/docs/referencia/api-skill-y-claves", "Referencia: API para la skill y tabla de claves"),
            ("/docs/guias/conectar-mcp-ide", "Conectar tu CLI o IDE por MCP"),
            ("/docs/conceptos/ciclo-conocimiento-y-canales", "Ciclo de conocimiento y canales"),
        ),
    ),
    DocPage(
        section="guias",
        slug="conectar-mcp-ide",
        title="Conectar tu CLI o IDE por MCP",
        summary="Conecta Claude Code, Cursor o Antigravity al servidor MCP de solo lectura sobre documentos publicados (SSE o STDIO).",
        goal="Configurar el servidor MCP de ContextForge en tu cliente favorito y comprobar la recuperación de documentos publicados.",
        prerequisites=(
            "Instancia activa de ContextForge.",
            "En AUTH_MODE=enterprise_rbac, una clave privada cf_live_* (rol AgentClient recomendado) acotada a tus proyectos.",
        ),
        estimated_minutes=8,
        level="Intermedio",
        reviewed_at="2026-12-06",
        blocks=(
            DocSectionBlock(
                anchor="solo-lectura",
                heading="1. Qué hace MCP y por qué NO escribe",
                body=(
                    "El servidor MCP de ContextForge expone exactamente 3 herramientas de solo lectura (search_project_context, "
                    "get_document_full y list_project_structure) y devuelve únicamente documentos en estado published de los proyectos "
                    "autorizados por tu clave. Por diseño de seguridad (principio de mínimo privilegio), MCP no crea borradores, no edita "
                    "ni publica: así cualquier IDE o CLI conectado puede consultar el conocimiento sin riesgo de alterar la base."
                ),
                callout_kind="NOTE",
                callout_text="Si necesitas ver borradores, proponer revisiones o escribir documentación desde tu flujo de desarrollo, usa la skill contextforge-knowledge o la API REST (/api/v1/documents) con una clave Curator.",
            ),
            DocSectionBlock(
                anchor="antigravity",
                heading="2. Configuración para Antigravity — HTTP y STDIO (verificado en agy 1.5.25)",
                body=(
                    "Verificado en vivo con Antigravity CLI (agy 1.5.25) tanto por Streamable HTTP (/mcp/) como por STDIO portable "
                    "(python run_mcp.py en Windows), descubriendo en ambos casos las 3 herramientas reales "
                    "(search_project_context, get_document_full y list_project_structure). "
                    "En AUTH_MODE=local sobre 127.0.0.1 puedes omitir --header."
                ),
                code=(
                    "# Opcion A — Streamable HTTP (/mcp/) — verificado en agy 1.5.25\n"
                    "agy mcp add --type http --header \"X-API-Key: cf_live_REEMPLAZAR\" contextforge http://127.0.0.1:8000/mcp/\n\n"
                    "# Opcion B — STDIO local (run_mcp.py) — verificado en Windows + agy 1.5.25\n"
                    "agy mcp add --type stdio --env AUTH_MODE=local contextforge python run_mcp.py\n"
                    "agy mcp list"
                ),
                code_lang="bash",
                code_label="Antigravity CLI (verificado en agy 1.5.25)",
            ),
            DocSectionBlock(
                anchor="claude-code",
                heading="3. Configuración para Claude Code (no verificado)",
                body=(
                    "Configuración de referencia para Claude Code por transporte SSE (/mcp/sse). "
                    "Estado: no verificado en este entorno (CLI no instalado en la máquina de pruebas)."
                ),
                code=(
                    "# No verificado en este entorno\n"
                    "claude mcp add --transport sse contextforge http://127.0.0.1:8000/mcp/sse \\\n"
                    "  --header \"X-API-Key: cf_live_REEMPLAZAR\""
                ),
                code_lang="bash",
                code_label="Claude Code CLI (no verificado)",
            ),
            DocSectionBlock(
                anchor="cursor",
                heading="4. Configuración para Cursor y OpenCode (no verificado)",
                body=(
                    "Configuración de referencia para .cursor/mcp.json apuntando a /mcp/sse (equivalente en OpenCode). "
                    "Estado: no verificado en este entorno (Cursor y OpenCode no instalados en la máquina de pruebas)."
                ),
                code=(
                    "{\n"
                    "  \"mcpServers\": {\n"
                    "    \"contextforge\": {\n"
                    "      \"url\": \"http://127.0.0.1:8000/mcp/sse\",\n"
                    "      \"headers\": { \"X-API-Key\": \"cf_live_REEMPLAZAR\" }\n"
                    "    }\n"
                    "  }\n"
                    "}"
                ),
                code_lang="json",
                code_label="Cursor (.cursor/mcp.json — no verificado)",
            ),
            DocSectionBlock(
                anchor="ejemplo-conversacion",
                heading="5. Ejemplo de conversación real en tu IDE",
                body=(
                    "Cuando preguntas algo específico de tu dominio, tu cliente MCP encadena las herramientas publicadas de forma automática:"
                ),
                code=(
                    "Tu: \"¿Cómo maneja pagos-core los reintentos de webhook y qué regla de negocio aplica?\"\n"
                    "IDE -> list_project_structure(project_slug=\"pagos-core\")\n"
                    "IDE -> search_project_context(query=\"reintentos webhook\", project_slug=\"pagos-core\", top_k=5)\n"
                    "IDE -> get_document_full(doc_path=\"modules/pagos.md\", project_slug=\"pagos-core\")\n"
                    "IDE: \"Según modules/pagos.md (publicado), los webhooks reintentan hasta 3 veces con backoff exponencial...\""
                ),
                code_lang="text",
                code_label="Flujo real de consulta",
            ),
        ),
        verification="Pide a tu cliente que liste la estructura de tu proyecto; debe invocar list_project_structure y devolver solo rutas de documentos publicados.",
        next_links=(
            ("/docs/referencia/herramientas-mcp", "Referencia exacta de las 3 herramientas MCP"),
            ("/docs/guias/documentar-con-la-skill", "Documentar con la skill (para escribir borradores)"),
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
        reviewed_at="2026-12-06",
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
        reviewed_at="2026-12-06",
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
        summary="Compila Paquetes de contexto acotados en tokens y descarga CLAUDE.md, .cursorrules o AGENTS.md generados en memoria.",
        goal="Entregar reglas y arquitectura actualizadas a tus copilotos de código sin desbordar la ventana de contexto.",
        prerequisites=("Al menos un documento publicado en el proyecto.",),
        estimated_minutes=5,
        level="Básico",
        reviewed_at="2026-12-06",
        blocks=(
            DocSectionBlock(
                anchor="compilar",
                heading="1. Compilar y descargar desde Paquetes de contexto",
                body=(
                    "Abre Paquetes de contexto (/bundles), define tu presupuesto máximo de tokens y exporta el paquete en Markdown, "
                    "JSON o XML, o descarga en memoria el archivo de reglas para tus copilotos entre los tres objetivos soportados: "
                    "CLAUDE.md, .cursorrules y AGENTS.md."
                ),
                callout_kind="NOTE",
                callout_text="Las reglas se compilan en memoria desde los documentos publicados en la base de datos y se descargan bajo demanda; el servidor no escribe archivos .md en disco.",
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
        reviewed_at="2026-12-06",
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
        reviewed_at="2026-12-06",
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
        reviewed_at="2026-12-06",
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
        slug="api-skill-y-claves",
        title="API para la skill, permisos, límites y tipos de clave",
        summary="Endpoints exactos consumidos por contextforge-knowledge, permisos RBAC, códigos de error y tabla de qué clave sirve para qué.",
        goal="Consultar sin ambigüedad qué endpoint, rol y tipo de clave usar al integrar la skill, MCP, API REST o el widget.",
        prerequisites=("Conocimientos básicos de HTTP y RBAC de ContextForge.",),
        estimated_minutes=7,
        level="Intermedio",
        reviewed_at="2026-12-06",
        blocks=(
            DocSectionBlock(
                anchor="endpoints-skill",
                heading="1. Endpoints usados por la skill contextforge-knowledge",
                body=(
                    "Todas las rutas exigen proyecto autorizado (allowed_projects en la API key y/o membresía en project_members en modo enterprise_rbac). "
                    "El campo opcional metadata se almacena fuera del content_hash, del chunking/RAG y del historial de versiones."
                ),
                table_headers=("Endpoint", "Permiso / Rol mínimo", "Uso por la skill"),
                table_rows=(
                    ("GET /api/v1/documents", "READ_DOCUMENT (sin WRITE_DOCUMENT solo devuelve publicados)", "Inventario remoto con metadata, tags y source_hash."),
                    ("GET /api/v1/documents/detail", "READ_DOCUMENT (borradores exigen WRITE_DOCUMENT)", "Leer contenido actual, version, etag, tags y metadata."),
                    ("POST /api/v1/documents", "WRITE_DOCUMENT (Curator, Owner o Admin en el proyecto)", "Crear borrador inicial (draft o in_review) con tags y metadata."),
                    ("PUT /api/v1/documents", "WRITE_DOCUMENT + If-Match o expected_version", "Actualizar borrador no publicado evitando pisar cambios."),
                    ("POST /api/v1/documents/draft-revision", "WRITE_DOCUMENT + If-Match o expected_version", "Proponer revisión in_review sobre un documento publicado sin sobrescribirlo."),
                    ("PATCH /api/v1/documents/metadata", "WRITE_DOCUMENT", "Actualizar solo metadata (ej. source_hash o skill_version) sin re-indexar."),
                    ("GET /api/v1/projects/{slug}/knowledge-gaps", "READ_DOCUMENT", "Listar preguntas sin respuesta abiertas para close-gaps."),
                    ("POST /api/v1/rag/search", "READ_DOCUMENT (solo publicados para AgentClient)", "Recuperación híbrida en modo query citando [doc_path]."),
                ),
            ),
            DocSectionBlock(
                anchor="limites-errores",
                heading="2. Límites y códigos de error RFC 7807",
                body="Los endpoints /api/v1/* devuelven errores estructurados RFC 7807 con trace_id verificable.",
                table_headers=("Código", "Tipo / Motivo", "Acción esperada"),
                table_rows=(
                    ("401", "No autenticado", "Verificar cabecera X-API-Key o Authorization: Bearer."),
                    ("403", "Sin permiso o proyecto fuera de alcance", "Confirmar rol Curator y que el slug esté en allowed_projects."),
                    ("409", "concurrent_modification", "Releer GET /api/v1/documents/detail y reintentar con el último ETag / expected_version."),
                    ("410", "disk_sync_retired", "El antiguo POST /api/v1/projects/{slug}/sync fue retirado (modo 100% BD); usa la skill o /api/v1/documents."),
                    ("429", f"Límite de escritura ({_DEFAULT_WRITE_RPM}/min por clave)", "Esperar los segundos indicados en la cabecera Retry-After o bajar --max-writes-per-min."),
                ),
            ),
            DocSectionBlock(
                anchor="que-clave",
                heading="3. Qué clave sirve para qué",
                body="Emite siempre la credencial de menor privilegio posible y acotada a los proyectos estrictamente necesarios.",
                table_headers=("Tipo de clave / Rol", "Dónde usarla", "Qué puede hacer", "Qué NO puede hacer"),
                table_rows=(
                    ("cf_live_* (AgentClient)", "MCP (/mcp/sse), SDK OpenAI (/v1/*), bots de consulta", "Leer y preguntar sobre documentos publicados de sus proyectos.", "No ve borradores ni escribe, edita o publica."),
                    ("cf_live_* (Curator + 1 proyecto)", "Skill contextforge-knowledge y pipelines CI/CD", "En REST: leer borradores y publicados, crear/editar, publicar y borrar en ese proyecto. Usada desde la skill, esta solo propone borradores, draft-revision y PATCH metadata (la skill no borra ni publica).", "No administra usuarios, claves ni otros proyectos."),
                    ("cf_live_* (Owner / Admin)", "Automatización administrativa controlada", "Gestionar proyectos, miembros, claves y ajustes (Admin).", "No debe usarse en repositorios ni en navegadores."),
                    ("cf_pub_* (publicable)", "Widget web embebible en sitios externos", "Abrir sesión efímera vía /api/v1/widget/session solo en allowed_origins.", "Solo agentes visibility=public y solo lectura."),
                ),
            ),
        ),
        verification="GET /api/v1/documents con una clave AgentClient solo devuelve documentos published; con una clave Curator del proyecto permite crear un borrador in_review y recibir HTTP 201.",
        next_links=(
            ("/docs/guias/documentar-con-la-skill", "Guía práctica de la skill"),
            ("/docs/referencia/api-rest-openai", "Referencia REST completa y Gateway OpenAI"),
            ("/docs/referencia/widget-errores-rbac", "Matriz RBAC y variables de entorno"),
        ),
    ),
    DocPage(
        section="referencia",
        slug="api-python",
        title="Referencia de la API Python",
        summary="Las 4 operaciones públicas (ingest, search, ask, compile_bundle), modelos inmutables, errores y 10 contratos ABC.",
        goal="Consultar firmas exactas y frontera pública (__all__) de src/shared/contextforge/.",
        prerequisites=("Conocimientos básicos de Python tipado.",),
        estimated_minutes=6,
        level="Intermedio",
        reviewed_at="2026-12-06",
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
        summary="Grupos principales de endpoints HTTP, flujo editorial 100% en BD, exportación bajo demanda y compatibilidad OpenAI.",
        goal="Localizar los endpoints exactos para automatizaciones, la skill, SDKs y monitoreo.",
        prerequisites=("Instancia corriendo o Swagger en /api/docs.",),
        estimated_minutes=5,
        level="Intermedio",
        reviewed_at="2026-12-06",
        blocks=(
            DocSectionBlock(
                anchor="grupos",
                heading="Endpoints principales",
                body=(
                    "OpenAI Gateway: GET /v1/models, POST /v1/chat/completions · "
                    "Documentos (100% BD): GET/POST/PUT /api/v1/documents, GET /api/v1/documents/detail, POST /api/v1/documents/draft-revision, "
                    "PATCH /api/v1/documents/metadata, PATCH /api/v1/documents/state, GET /api/v1/documents/export · "
                    "Exportación sin encierro: GET /api/v1/projects/{slug}/export (.zip con .md o JSON) · "
                    "Agentes y RAG: /api/v1/projects/{slug}/agents, POST /api/v1/rag/search, POST /api/v1/rag/scoped · "
                    "Salud y feedback: /api/v1/projects/{slug}/knowledge-gaps, /feedback · "
                    "Seguridad y claves: /api/v1/auth/login, /api/v1/auth/me, /api/v1/auth/api-keys, /api/v1/audit-logs/verify · "
                    "Salud del servicio: /health, /health/ready, /metrics."
                ),
                callout_kind="NOTE",
                callout_text="El antiguo endpoint POST /api/v1/projects/{slug}/sync fue retirado y responde HTTP 410 Gone (disk_sync_retired): ContextForge opera 100% en base de datos para Markdown.",
            ),
        ),
        verification="Abre /api/docs para explorar el esquema OpenAPI interactivo actualizado en vivo.",
        next_links=(
            ("/api/docs", "Abrir Swagger OpenAPI"),
            ("/docs/referencia/api-skill-y-claves", "Endpoints exactos de la skill y tabla de claves"),
            ("/docs/guias/gateway-openai", "Guía del Gateway OpenAI"),
        ),
    ),
    DocPage(
        section="referencia",
        slug="herramientas-mcp",
        title="Herramientas del servidor MCP",
        summary="Tabla generada directamente desde src/presentation/mcp/server.py con las 3 herramientas reales de solo lectura.",
        goal="Conocer las firmas exactas, el alcance de solo lectura sobre publicados y el transporte (SSE y STDIO) del servidor MCP.",
        prerequisites=("Cliente MCP compatible.",),
        estimated_minutes=4,
        level="Intermedio",
        reviewed_at="2026-12-06",
        blocks=(
            DocSectionBlock(
                anchor="tools",
                heading="Las 3 herramientas expuestas (sincronizadas desde código)",
                body=(
                    "Esta tabla se construye en tiempo real inspeccionando src/presentation/mcp/server.py para evitar desfase "
                    "con el servidor. Todas son de solo lectura y filtran exclusivamente documentos publicados."
                ),
                table_headers=("Herramienta y firma", "Modo", "Visibilidad", "Descripción"),
                table_rows=_MCP_TOOLS_ROWS,
                callout_kind="NOTE",
                callout_text="El servidor MCP no escribe documentos ni compila paquetes de contexto. Para proponer cambios usa la skill contextforge-knowledge o /api/v1/documents; para paquetes usa /bundles o el paquete Python.",
            ),
        ),
        verification="GET /mcp/info confirma la disponibilidad del servidor y en enterprise_rbac /mcp/sse exige X-API-Key o Bearer JWT.",
        next_links=(
            ("/docs/guias/conectar-mcp-ide", "Guía paso a paso para Claude Code, Cursor y Antigravity"),
            ("/docs/referencia/api-skill-y-claves", "Qué clave sirve para qué"),
            ("/docs/integration-guide", "Abrir Conectar"),
        ),
    ),
    DocPage(
        section="referencia",
        slug="widget-errores-rbac",
        title="Widget, errores RFC 7807, RBAC y variables de entorno",
        summary="Matriz de roles, formato de errores estructurados y variables reales de despliegue.",
        goal="Diagnosticar permisos, cuotas y configuración de entorno sin ambigüedades.",
        prerequisites=("Ninguno.",),
        estimated_minutes=6,
        level="Intermedio",
        reviewed_at="2026-12-06",
        blocks=(
            DocSectionBlock(
                anchor="rbac",
                heading="Roles RBAC (BR-12)",
                body="Consumer: leer publicados, preguntar, paquetes de contexto y ver/probar agentes. Curator: además lee borradores, escribe, propone revisiones, publica y cierra preguntas sin respuesta. Owner: gestiona miembros, proyectos y webhooks. Admin: exclusivo para motores IA, infraestructura, auditoría y emisión/revocación de claves cf_live_* y cf_pub_*. AgentClient: consumo máquina solo lectura sobre publicados vía API/MCP sin UI.",
            ),
            DocSectionBlock(
                anchor="errores",
                heading="Errores estructurados",
                body="Los endpoints /api/v1/* devuelven Problem Details (RFC 7807: type, title, status, detail, trace_id). El Gateway /v1/* devuelve formato OpenAI ({error: {message, type, code}}).",
            ),
            DocSectionBlock(
                anchor="env",
                heading="Variables de entorno principales",
                body=(
                    "AUTH_MODE (local | enterprise_rbac), DATABASE_URL (SQLite o PostgreSQL; fuente única de Markdown), "
                    "MASTER_VAULT_KEY (AES-256-GCM), JWT_SECRET_KEY, STORAGE_PROVIDER (local | vercel_blob, reservado solo a adjuntos binarios), "
                    f"OLLAMA_BASE_URL, RATE_LIMIT_WRITE_PER_MINUTE ({_DEFAULT_WRITE_RPM} por defecto por API key) y ALLOW_PUBLIC_CLI_AGENTS."
                ),
            ),
        ),
        verification="Ante cualquier error 401/403/409/410/429 la respuesta incluye trace_id verificable en la bitácora del servidor.",
        next_links=(
            ("/docs/referencia/api-skill-y-claves", "Endpoints de la skill y tabla de claves"),
            ("/docs/guias/soberania-dlp", "Guía de soberanía y auditoría"),
            ("/settings", "Abrir Ajustes"),
        ),
    ),
    # --- CONCEPTOS ---
    DocPage(
        section="conceptos",
        slug="ciclo-conocimiento-y-canales",
        title="Ciclo de conocimiento vivo y qué ve cada canal",
        summary="Cómo se retroalimenta la documentación con la skill, la revisión humana y los vacíos reales, y qué exactamente ve cada canal.",
        goal="Comprender el bucle completo del producto y los límites exactos de visibilidad y escritura por canal.",
        prerequisites=("Ninguno.",),
        estimated_minutes=5,
        level="Básico",
        reviewed_at="2026-12-06",
        blocks=(
            DocSectionBlock(
                anchor="ciclo",
                heading="1. El ciclo de conocimiento vivo",
                body=(
                    "La documentación falla cuando queda congelada en archivos olvidados. En ContextForge el flujo es continuo: "
                    "1) Documentar con la skill contextforge-knowledge (propone borradores desde el código sin sobrescribir texto manual). "
                    "2) Revisar y publicar en el workspace (control humano antes de exponer cambios). "
                    "3) Consumir por chat, MCP, API REST, Gateway OpenAI o widget con citas verificables. "
                    "4) Detectar preguntas sin respuesta (BR-08 registra automáticamente los vacíos en Salud). "
                    "5) Documentar de nuevo con close-gaps o sync tras cada cambio relevante."
                ),
            ),
            DocSectionBlock(
                anchor="que-ve-cada-canal",
                heading="2. Qué ve cada canal",
                body="Cada superficie respeta el estado editorial del documento y el alcance del proyecto:",
                table_headers=("Canal", "Acceso", "Qué documentos ve", "Escritura / Gobernanza"),
                table_rows=(
                    ("MCP (/mcp/sse y STDIO)", "Solo lectura (cf_live_*)", "Solo documentos published de los proyectos autorizados.", "No escribe ni publica; seguro para cualquier IDE o CLI."),
                    ("Chat y Agentes (/chat, /v1/*)", "Solo lectura", "Solo publicados dentro del alcance del agente (módulos/etiquetas).", "Valida citas y registra vacíos si falta evidencia (BR-08)."),
                    ("Widget web (cf_pub_*)", "Solo lectura (JWT efímero)", "Solo publicados y solo agentes visibility=public.", "Restringido por allowed_origins y cuota diaria (BR-18)."),
                    ("API REST y Skill (Curator)", "Lectura + escritura", "Publicados y borradores del proyecto asignado.", "La skill no borra ni publica (solo propone draft/in_review y respeta manuales); por REST directa, una clave Curator sí tiene permisos editoriales completos en su proyecto."),
                    ("Exportación (.md, .zip, JSON)", "Descarga bajo demanda", "Contenido Markdown almacenado en SQLite o PostgreSQL.", "Cero encierro: tus documentos son siempre portables."),
                ),
            ),
        ),
        verification="Puedes comprobar la separación en vivo creando un borrador en /books/editor: aparece en Biblioteca para curadores, pero ni /mcp/sse ni un agente público lo devuelven hasta publicarlo.",
        next_links=(
            ("/docs/guias/documentar-con-la-skill", "Documentar con la skill contextforge-knowledge"),
            ("/docs/guias/conectar-mcp-ide", "Conectar tu CLI o IDE por MCP"),
            ("/docs/conceptos/rag-citas-abstencion", "RAG con citas verificadas y abstención"),
        ),
    ),
    DocPage(
        section="conceptos",
        slug="rag-citas-abstencion",
        title="RAG con citas verificadas y abstención",
        summary="Cómo ContextForge evita alucinaciones con umbral mínimo de respaldo y registro automático de preguntas sin respuesta.",
        goal="Entender por qué una respuesta muestra Sello de confianza verificado, parcial o sin respaldo.",
        prerequisites=("Ninguno.",),
        estimated_minutes=5,
        level="Básico",
        reviewed_at="2026-12-06",
        blocks=(
            DocSectionBlock(
                anchor="grounding",
                heading="Respaldo documental y abstención (BR-08)",
                body="Antes de generar una respuesta, cada fragmento recuperado se evalúa contra el umbral mínimo de respaldo. Si ningún fragmento alcanza evidencia suficiente, el agente se abstiene de forma explícita y registra automáticamente la consulta en Salud para que un curador o la skill (close-gaps) la documente.",
            ),
            DocSectionBlock(
                anchor="citas",
                heading="Validación de citas y Sello de confianza",
                body="Cada cita emitida se contrasta contra los documentos recuperados reales. El Sello de confianza bajo cada respuesta muestra cuántas citas fueron verificadas, su frescura y si el procesamiento ocurrió en tu equipo o en la nube.",
            ),
        ),
        verification="Puedes comprobar este comportamiento en /#sandbox o /chat haciendo una pregunta fuera de los documentos del proyecto.",
        next_links=(
            ("/docs/conceptos/ciclo-conocimiento-y-canales", "Ciclo de conocimiento y canales"),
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
        reviewed_at="2026-12-06",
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
        summary="Base de datos única para Markdown, separación entre borrador y publicado, Clean Architecture y Screaming Architecture.",
        goal="Entender cómo se protege la calidad documental y cómo se organiza el repositorio.",
        prerequisites=("Ninguno.",),
        estimated_minutes=6,
        level="Intermedio",
        reviewed_at="2026-12-06",
        blocks=(
            DocSectionBlock(
                anchor="editorial",
                heading="Ciclo editorial inmutable 100% en BD (BR-02 / BR-04)",
                body=(
                    "Todos los documentos Markdown viven en la base de datos (SQLite en local, PostgreSQL en producción/serverless) "
                    "y cada guardado genera una versión inmutable con diff y rollback. Los documentos transitan por Borrador, En revisión, "
                    "Publicado y Obsoleto: cuando la skill o un editor propone una actualización sobre un documento ya publicado, "
                    "lo hace mediante draft-revision para no alterar la versión publicada hasta su aprobación humana."
                ),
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
        reviewed_at="2026-12-06",
        blocks=(
            DocSectionBlock(
                anchor="chequeos",
                heading="Chequeos verificables en CI",
                body="Cada ejecución valida pruebas unitarias modulares con cobertura (>= 70% en CI), tipado estricto mypy --strict sobre src/shared/contextforge/, auditoría de modularidad (archivos <= 300 líneas, 0 dependencias externas, 0 fugas fuera de __all__) y verificador anti-drift de Context.md, herramientas MCP y modos de la skill.",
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
        parts = [page.title, page.summary, page.goal]
        for b in page.blocks:
            parts.append(b.heading)
            parts.append(b.body)
            if b.table_headers:
                parts.extend(b.table_headers)
            for row in b.table_rows:
                parts.extend(row)
        haystack = " ".join(parts).lower()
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
