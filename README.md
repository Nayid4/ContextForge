# ContextForge (`v1.0.0`)

**Componente de Software Reutilizable en Python para Base de Conocimiento Local, Búsqueda Híbrida (BM25 + Vectorial), RAG con Citas y Compilación de Context Bundles para Agentes IA.**

ContextForge centraliza el conocimiento técnico de tus proyectos en una base de conocimiento por proyecto (**Markdown 100% en base de datos**, SQLite o PostgreSQL, sin archivos `.md` dispersos) siguiendo un ciclo continuo: **documentar con la skill `contextforge-knowledge` -> revisar y publicar -> consumir por chat, MCP, API o widget con citas verificables -> detectar preguntas sin respuesta -> documentar de nuevo**.

> **Navegación de la plataforma:** al levantar la plataforma web, **`/`** es la landing principal con el ciclo de conocimiento y el sandbox en vivo; **`/docs`** es el Portal de Documentación organizado por intención (*Empezar*, *Guías*, *Referencia*, *Conceptos*, subrutas `/docs/empezar`, `/docs/guias`, `/docs/referencia`, `/docs/conceptos`, búsqueda `Ctrl+K` y asistente *Pregúntale a la documentación*); y **`/app`** es el inicio del workspace adaptado por rol (*Admin*, *Owner*, *Curator*, *Consumer*).

> **Versión auditada del componente distribuible:** `contextforge v1.0.0` (paquete Python en `src/shared/contextforge/`, etiqueta Git `v1.0.0`). El repositorio incluye además la plataforma web self-hosted opcional (`v2.0.0`: FastAPI + Base de conocimiento 100% en BD + Skill `contextforge-knowledge` + API REST `/api/v1` + Gateway OpenAI `/v1/chat/completions` + Servidor MCP `/mcp` de solo lectura sobre publicados con 3 herramientas + Widget + Docker). El detalle completo de UI/UX y negocio está en [docs/informe-ui-ux-flujos-y-negocio.md](docs/informe-ui-ux-flujos-y-negocio.md), [docs/propuesta-alineacion-ui-ux.md](docs/propuesta-alineacion-ui-ux.md) y [Context.md](Context.md).

---

## 1. Propósito, Problemática y Objetivos

### Problemática que resuelve
1. **Dependencia del conocimiento entre integrantes del equipo (*silos / bus factor*)**: las reglas de negocio, decisiones de arquitectura y acuerdos técnicos suelen vivir en la memoria de unos pocos desarrolladores, generando cuellos de botella, interrupciones constantes y *onboarding* lento.
2. **Búsqueda lenta e ineficiente de información de los proyectos**: revisar manualmente repositorios, wikis y archivos dispersos retrasa el desarrollo; además, la búsqueda solo léxica pierde sinonimia y la búsqueda solo vectorial falla en nombres exactos de endpoints o códigos de error.
3. **Alucinaciones y falta de contexto acotado en IA**: consultar modelos sin contexto verificado produce respuestas inventadas sin citas y desborda la ventana de tokens.
4. **Dificultad para que servicios externos consuman el conocimiento e integren agentes**: cada aplicación externa (chats, bots, portales, microservicios o IDEs) termina reimplementando la indexación, el RAG y la conexión a LLMs.

### Objetivos

**Objetivo General**  
Proveer un componente Python reutilizable (`contextforge`) y una capa API opcional que centralicen la documentación de los proyectos y la hagan consultable con IA de forma rápida y verificable, reduciendo la dependencia de conocimiento entre integrantes del equipo y permitiendo que servicios externos consuman las bases de conocimiento o integren agentes sin modificar el código del componente.

**Objetivos Específicos**
1. **Reducir la dependencia entre integrantes**: convertir la documentación Markdown del proyecto en una base de conocimiento viva y consultable en lenguaje natural con citas exactas (`ask()`).
2. **Agilizar la búsqueda y consulta de información con IA**: combinar recuperación léxica (BM25) y semántica (vectorial) con fusión configurable (`search()`) y compilación de *Context Bundles* ajustados a un presupuesto de tokens (`compile_bundle()`).
3. **Habilitar consumo por servicios externos y agentes**: ofrecer una frontera pública Python (`from contextforge import ...`, `0` dependencias obligatorias) y una API opcional (REST `/api/v1`, Gateway OpenAI `/v1/*`, MCP `/mcp` y Widget) para que sistemas externos integren agentes o consulten bases de conocimiento.
4. **Garantizar extensibilidad y calidad verificable**: separar la API pública de la implementación interna (`_internal/`), exponer contratos abiertos (OCP/DIP) y respaldar el componente con tipado estricto (`mypy --strict`) y pruebas unitarias (`>= 70%` de cobertura).

### Escenarios de reutilización
- **Equipos de desarrollo**: resolver dudas de arquitectura, reglas y *onboarding* con IA en segundos sin interrumpir a otros compañeros.
- **Servicios externos y bots**: consumir la API (REST / OpenAI `/v1` / MCP) o importar el paquete `contextforge` para incrustar agentes con conocimiento del proyecto.
- **Pipelines CI/CD y asistentes de código**: compilar *Context Bundles* acotados en tokens (`compile_bundle()`).
- **Pruebas automatizadas de RAG**: reemplazar almacenes y proveedor LLM por dobles de prueba sin acceso a red.

---

## 2. Requisitos e Instalación

- **Python**: `>= 3.11`
- **Dependencias obligatorias del componente (`src/shared/contextforge/`)**: Ninguna (100% biblioteca estándar de Python).
- **Extras opcionales**:
  - `.[dev]`: `pytest`, `pytest-cov`, `pytest-asyncio`, `mypy`
  - `.[web]`: FastAPI, Uvicorn, Jinja2, SQLAlchemy (`aiosqlite` + `asyncpg`), `httpx`, `cryptography`, `PyJWT`, lectores multimodales (`pypdf`, `python-docx`)
  - `.[migrations]`: `alembic`
  - `.[vercel]`: `vercel` (soporte de adjuntos en Vercel Blob)

```bash
# 1. Clonar repositorio
git clone https://github.com/Nayid4/ContextForge.git
cd ContextForge

# 2. Instalar solo el componente reutilizable (0 dependencias externas)
pip install -e .

# 3. Instalar con herramientas de pruebas y tipado estricto
pip install -e ".[dev]"
```

> Plataforma web: `pip install -r requirements.txt` (runtime) o `pip install -r requirements-dev.txt` (runtime + pruebas).

---

## 3. Ejemplo de Uso Rápido y App de Consola

Consumiendo **únicamente la API pública** (`from contextforge import ...`):

```python
from contextforge import ContextForge, KnowledgeDocument

engine = ContextForge()

# 1. Ingesta e indexación dual (BM25 + vectorial)
engine.ingest([
    KnowledgeDocument(
        doc_id="engineering/retries.md",
        title="Política de Reintentos",
        collection="engineering",
        tags=("webhooks", "resilience"),
        content="# Reintentos\nBackoff exponencial hasta 5 intentos antes de DLQ.",
    ),
])

# 2. Búsqueda híbrida (RRF / Weighted)
hits = engine.search("backoff exponencial DLQ", top_k=3, mode="hybrid", ranking="rrf")

# 3. Consulta RAG con citas verificables
rag = engine.ask("¿Cuántos reintentos aplica un webhook?")
print(rag.answer)
print([c.doc_id for c in rag.citations])

# 4. Compilación de Context Bundle con presupuesto de tokens
bundle = engine.compile_bundle("Agent Context", query="webhooks", max_tokens=2000, export_format="markdown")
print(bundle.content)
```

### Ejecutar la aplicación de ejemplo (consola)

```bash
python examples/agent_knowledge_cli.py
```

Demuestra las **4 funcionalidades esenciales** y **4 extensiones externas** (exportador YAML, ranker con boost por colección, regla de validación y proveedor LLM simulado) sin modificar el código del componente.

---

## 4. Requerimientos Funcionales y Guía de Extensión

### Diagrama de Casos de Uso de la API Pública

![Casos de Uso API Pública](docs/diagramas/componente/01_casos_de_uso_api.png)

> Editable en Draw.io: [docs/diagramas/componente/01_casos_de_uso_api.drawio](docs/diagramas/componente/01_casos_de_uso_api.drawio)

| ID | Operación API | Entradas principales | Salida | Errores posibles | Criterios de aceptación |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **RF-01** | `ingest()` / `ingest_directory()` | `documents`, `chunking_strategy` | `IngestionReport` | `DocumentValidationError`, `UnknownStrategyError`, `FileNotFoundError` | Valida reglas documentales, segmenta con `IChunkingStrategy`, indexa en ambos almacenes y emite `knowledge.ingested`. |
| **RF-02** | `search()` | `query`, `top_k`, `mode`, `ranking`, `collection` | `list[SearchHit]` | `ValueError`, `UnknownStrategyError` | Soporta `lexical`, `vector`, `hybrid` (`rrf` / `weighted`), filtra por colección y ordena por `score` descendente. |
| **RF-03** | `ask()` | `question`, `top_k`, `mode`, `ranking`, `system_prompt` | `RagResponse` | `ValueError`, `EmptyKnowledgeBaseError`, `ProviderUnavailableError` | Recupera contexto relevante, retorna citas exactas (`SourceCitation`) y opera sin LLM externo vía `ExtractiveFallbackLLMProvider`. |
| **RF-04** | `compile_bundle()` | `name`, `query`/`document_ids`, `max_tokens`, `export_format` | `ContextBundle` | `ValueError`, `TokenBudgetExceededError`, `UnknownExportFormatError` | Respeta `estimated_tokens <= max_tokens`, reporta incluidos/omitidos y exporta en `markdown`, `json`, `xml` o formato custom. |
| **RF-05** | `register_*()` / `ContextForgeBuilder` | Subclases de `contextforge.contracts` | `ContextForge` | `TypeError` / `ValueError` | Permite registrar estrategias, reglas, exportadores, observadores, almacenes y LLMs sin editar `src/shared/contextforge/`. |

### Cómo extender el componente (sin modificar su código)

1. Importa el contrato desde `contextforge` (`IBundleExporter`, `IHybridRankingStrategy`, `IChunkingStrategy`, `IDocumentRule`, `ILLMProvider`, `IKnowledgeObserver`, `ILexicalStore`, `IVectorStore`).
2. Implementa tu clase en tu proyecto.
3. Regístrala con `ContextForgeBuilder().with_*()` o `engine.register_*()`.

```python
from typing import Sequence
from contextforge import ContextForgeBuilder, IBundleExporter, KnowledgeDocument

class YamlBundleExporter(IBundleExporter):
    @property
    def format_name(self) -> str:
        return "yaml"

    def export(self, name: str, documents: Sequence[KnowledgeDocument], estimated_tokens: int, max_tokens: int) -> str:
        lines = [f"bundle: {name}", f"tokens: {estimated_tokens}/{max_tokens}", "docs:"]
        lines.extend(f"  - id: {d.doc_id}" for d in documents)
        return "\n".join(lines) + "\n"

engine = ContextForgeBuilder().with_exporter(YamlBundleExporter()).build()
```

> Guía detallada con entradas, salidas y los 4 ejemplos completos de extensión: [docs/01-documentacion-funcional.md](docs/01-documentacion-funcional.md).

---

## 5. Arquitectura y Diseño Técnico

### 5.1 Calidad del Componente (ISO/IEC 25010)

| Característica | Enfoque en ContextForge | Verificación |
| :--- | :--- | :--- |
| **Reusabilidad** | Paquete Python independiente (`dependencies = []`, Python `>= 3.11`). | `pip install -e .` + `examples/agent_knowledge_cli.py` |
| **Modularidad** | Frontera estricta `__all__` (`src/shared/contextforge/`) separada de `src/shared/contextforge/_internal/`. | Pruebas de frontera pública y módulos enfocados |
| **Capacidad de prueba** | Stores, LLM y observadores inyectables mediante contratos ABC (DIP). | `pytest` con fakes/stubs y umbral de cobertura en CI (`>= 70%`) |
| **Facilidad de modificación** | Puntos de extensión abiertos (OCP) sin editar el núcleo. | Pruebas de extensión externa + `mypy --strict` |

### 5.2 Modelo C4 (Notación Oficial en Draw.io)

#### Nivel 1 — Diagrama de Contexto
![C4 Nivel 1 Contexto](docs/diagramas/componente/02_c4_contexto_n1.png)
*Justificación: Muestra cómo los integrantes del equipo y los servicios externos interactúan con ContextForge para consultar proyectos con IA e integrar agentes, aislando la lógica del repositorio Markdown y del proveedor LLM.* ([.drawio](docs/diagramas/componente/02_c4_contexto_n1.drawio))

#### Nivel 2 — Diagrama de Contenedores
![C4 Nivel 2 Contenedores](docs/diagramas/componente/03_c4_contenedores_n2.png)
*Justificación: Separa el paquete reutilizable (`API Pública` / `_internal/`), la capa opcional API/Web (para consumo externo vía REST, OpenAI `/v1` y MCP) y los almacenes de índices/documentos.* ([.drawio](docs/diagramas/componente/03_c4_contenedores_n2.drawio))

#### Nivel 3 — Diagrama de Componentes Internos
![C4 Nivel 3 Componentes](docs/diagramas/componente/04_c4_componentes_n3.png)
*Justificación: Descompone el paquete en componentes cohesivos conectados por interfaces para facilitar mantenimiento, pruebas unitarias y extensión.* ([.drawio](docs/diagramas/componente/04_c4_componentes_n3.drawio))

### 5.3 Diagramas de Clases UML y Patrones de Diseño GoF

Para facilitar tanto la lectura del **modelo de dominio** como la identificación de cada **patrón GoF implementado**, la documentación técnica separa dos diagramas UML de clases completos en [docs/02-arquitectura-y-diseno.md](docs/02-arquitectura-y-diseno.md):

1. **Diagrama de Clases UML — Dominio Puro** ([sección 3.1](docs/02-arquitectura-y-diseno.md#31-diagrama-de-clases-uml--dominio-puro-srcdomain-y-modelos-de-contextforge)): entidades, objetos de valor y agregados puros de `src/domain/` (Proyectos, Documentos, Ciclo Editorial, RAG/Agentes, Bundles, Seguridad y Ajustes) junto con los DTOs inmutables de `src/shared/contextforge/models.py`, sin infraestructura ni ruido de frameworks.
2. **Diagrama de Clases UML General — Seccionado por Patrones GoF** ([sección 3.2](docs/02-arquitectura-y-diseno.md#32-diagrama-de-clases-uml-general--seccionado-por-patrones-de-diseño-gof)): agrupa todas las clases del componente y de la plataforma en bloques explícitos por categoría GoF (**Creacionales**, **Estructurales** y **Comportamentales**).

![Diagrama de Clases UML con Patrones GoF](docs/diagramas/componente/05_uml_clases_gof.png)

> Editable en Draw.io: [docs/diagramas/componente/05_uml_clases_gof.drawio](docs/diagramas/componente/05_uml_clases_gof.drawio) · Catálogo completo con justificación, beneficios y costos: [docs/architecture/design-patterns.md](docs/architecture/design-patterns.md).

#### Resumen de Patrones GoF Implementados (Beneficios y Costos)

| Categoría GoF | Patrón | Evidencia Principal (Componente / Plataforma) | Beneficios Principales | Costos de Implementación (Trade-offs) |
| :--- | :--- | :--- | :--- | :--- |
| **Creacional** | **Builder** | `ContextForgeBuilder` (`src/shared/contextforge/builder.py`) | Ensamblaje fluido y legible de configuración, almacenes, LLM y extensiones sin constructores telescópicos; evita estados intermedios inválidos. | Agrega una clase constructora extra que debe mantenerse sincronizada con los argumentos de `ContextForge`. |
| **Creacional** | **Simple Factory / Registry** *(no Factory Method GoF)* | `StrategyFactory`, `RetrieverFactory`, `BundleExporterRegistry`, `AIStrategyFactory`, `FileStorageFactory`, `SettingsFactory`, `UnitOfWorkFactory` | Resuelve implementaciones por nombre/configuración en un solo punto, habilita extensibilidad en caliente (`register_*`) y elimina `if/elif` dispersos. | Introduce un nivel de indirección (el IDE no salta directo a la subclase concreta) y errores por nombre desconocido se descubren en tiempo de ejecución. |
| **Estructural** | **Facade** | `ContextForge` (`src/shared/contextforge/client.py`) | Oculta el pipeline interno (reglas, chunking, índices duales, RRF, LLM, auditoría y eventos) tras 4 operaciones simples (`ingest`, `search`, `ask`, `compile_bundle`). | Riesgo de convertirse en *God Object* si absorbe lógica en lugar de delegar a `_internal/`; requiere mantener `__all__` disciplinado. |
| **Estructural** | **Adapter** | `HttpMultiLlmAdapter`, `CliLlmAdapter`, `ExtractiveFallbackAdapter`, `LocalFileStorageService`, `VercelBlobStorageService`, `SqliteFts5LexicalIndex`, `SovereignVectorStoreAdapter` | Aísla el dominio y el componente de SDKs/protocolos heterogéneos (14 proveedores LLM, SQLite/Postgres, Disco/Vercel Blob) y permite sustituirlos por dobles en tests. | Prolifera código de traducción DTO/errores y oculta capacidades nativas específicas de un proveedor tras el mínimo común denominador de la interfaz. |
| **Estructural** | **Decorator** | `AuditingOperationDecorator` (`src/shared/contextforge/_internal/decorators.py`) + `IPipelineBehavior` (`ValidationPipelineBehavior`, `LoggingAndTimingBehavior`, `AuditEventStoreBehavior`) | Añade telemetría, validación y auditoría sin modificar la lógica del núcleo (SRP/OCP); combinable y testeable con `IClock` inyectable. | Añade capas de envoltura al *stack trace* y el orden de composición de comportamientos es crítico (validar antes de auditar o ejecutar). |
| **Comportamental** | **Strategy** | `IChunkingStrategy`, `IHybridRankingStrategy`, `IBundleExporter`, `DlpRedactionStrategy`, `ILLMProvider` | Permite intercambiar algoritmos de chunking, fusión híbrida (`rrf`/`weighted`), exportación (`markdown`/`json`/`xml`/custom) y redacción DLP sin tocar código existente. | Aumenta el número de clases pequeñas y exige al consumidor conocer el catálogo de estrategias disponibles. |
| **Comportamental** | **Chain of Responsibility** | `DocumentRuleChain` + `IDocumentRule` (`TitleRequiredRule`, `NonEmptyContentRule`, `MaxDocumentSizeRule` + reglas custom) | Desacopla validaciones documentales en orden FIFO determinista con modo *fail-fast* o agregación completa (`collect_all_validation_errors`). | El orden de registro importa y, si la cadena crece sin documentación, es menos evidente qué regla detuvo una ingesta. |
| **Comportamental** | **Mediator** | `Mediator` + `IRequestHandler` (`src/application/common/mediator.py`) | Desacopla routers HTTP/Web/MCP de los casos de uso CQRS e inyecta *behaviors* transversales en un único punto de entrada. | Oculta el grafo estático de llamadas (se requiere buscar por tipo de comando/query para ubicar el handler) y añade *boilerplate* en operaciones CRUD simples. |
| **Comportamental** | **Observer** | `KnowledgeEventBus` + `IKnowledgeObserver` (`src/shared/contextforge/_internal/events.py`) y `WebhookDispatcher` | Permite reaccionar a eventos (`knowledge.ingested`, `knowledge.asked`, `bundle.compiled`) con aislamiento de errores y despacho síncrono o asíncrono sin acoplar emisores y suscriptores. | Dificulta rastrear efectos colaterales y exige controlar fugas de memoria o *backpressure* si un suscriptor lento se ejecuta de forma síncrona. |
| **Comportamental** | **State** | `EditorialStateMachine` + `EditorialStatus` (`src/domain/documents/editorial_state_machine.py`) | Encapsula las reglas del ciclo editorial (`draft <-> in_review -> published -> deprecated`) evitando estados imposibles e invariantes rotas. | Añadir un nuevo estado o transición exige actualizar la matriz de transiciones, pruebas de regresión y vistas UI asociadas. |

> Análisis completo con beneficios, costos y límites pragmáticos de cada patrón en [docs/02-arquitectura-y-diseno.md](docs/02-arquitectura-y-diseno.md#43-catálogo-completo-de-patrones-de-diseño-gof-implementados-beneficios-y-costos) y [docs/architecture/design-patterns.md](docs/architecture/design-patterns.md).

### 5.4 Diagrama de Secuencia UML — Operación Principal `ask()`

![Diagrama de Secuencia UML ask()](docs/diagramas/componente/06_uml_secuencia_ask.png)

> Editable en Draw.io: [docs/diagramas/componente/06_uml_secuencia_ask.drawio](docs/diagramas/componente/06_uml_secuencia_ask.drawio)

### 5.5 Principios SOLID, GRASP y ADRs (Resumen)

- **SOLID**: **S** (módulos dedicados en `_internal/`: `stores`, `strategies`, `exporters`, `rules`, `decorators`) · **O** (contratos en `contracts.py` + `register_*()`) · **L** (estrategias y exportadores intercambiables) · **I** (interfaces mínimas de 1–3 métodos) · **D** (`ContextForge` y `ContextForgeBuilder` dependen solo de abstracciones).
- **GRASP**: *Information Expert* (`KnowledgeDocument.word_count`, `InMemoryLexicalStore`), *Creator* (`StrategyFactory`, `ContextForgeBuilder`), *Controller* (`ContextForge`), *Polymorphism* (contratos ABC), *Low Coupling / High Cohesion* (`_internal/`), *Protected Variations* (`contracts.py`, `exceptions.py`).
- **ADRs**: `ADR-001` Frontera pública `__all__` vs `_internal/` · `ADR-002` Cero dependencias externas en el núcleo · `ADR-003` Búsqueda híbrida pluggable (RRF/Weighted) · `ADR-004` Reglas extensibles (`IDocumentRule`) · `ADR-005` Unificación del paquete `contextforge v1.0.0`.

> Matrices completas y ADRs detallados: [docs/02-arquitectura-y-diseno.md](docs/02-arquitectura-y-diseno.md) y [docs/03-adrs-y-pruebas.md](docs/03-adrs-y-pruebas.md).

---

## 6. Compilación, Pruebas y Calidad (CI Automatizado)

```bash
# 1. Suite modular de pruebas unitarias con cobertura (>= 70% verificado en CI)
pytest tests/unit/contextforge --cov=contextforge --cov-report=term-missing --cov-fail-under=70

# 2. Verificación de tipado estricto (0 errores)
python -m mypy --strict src/shared/contextforge

# 3. Auditoría automática de modularidad (<= 300 líneas, 0 deps, 0 fugas __all__, 0 stubs LSP)
python scripts/audit_component_quality.py

# 4. Empaquetar distribución wheel / sdist en dist/
pip install build
python -m build
```

> Pipeline de CI verificable en [.github/workflows/ci.yml](.github/workflows/ci.yml) (publica el reporte de cobertura automáticamente en cada ejecución).

---

## 7. Ejecutar la Plataforma Web y API Opcional (Local y Docker)

Además del componente Python reutilizable, el repositorio incluye la plataforma web y los endpoints para que servicios externos consuman bases de conocimiento e integren agentes (`REST /api/v1`, `OpenAI /v1/chat/completions`, `MCP /mcp` y Widget embebible).

### 7.1 En Local (sin Docker)

```powershell
# Windows (PowerShell)
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
uvicorn main:app --app-dir src --host 127.0.0.1 --port 8000 --reload
```

```bash
# Linux / macOS
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
uvicorn main:app --app-dir src --host 127.0.0.1 --port 8000 --reload
```

- **Landing + Sandbox**: http://127.0.0.1:8000
- **Portal de Documentación**: http://127.0.0.1:8000/docs (subrutas: `/docs/empezar`, `/docs/guias`, `/docs/referencia`, `/docs/conceptos`, incluyendo `/docs/guias/documentar-con-la-skill` y `/docs/guias/conectar-mcp-ide`)
- **App / Workspace (Inicio por rol)**: http://127.0.0.1:8000/app
- **OpenAPI (Swagger)**: http://127.0.0.1:8000/api/docs
- **Health check**: http://127.0.0.1:8000/health/ready
- **Servidor MCP**: `http://127.0.0.1:8000/mcp/` (Streamable HTTP, verificado en `agy 1.5.25`), `python run_mcp.py` (STDIO portable, verificado en Windows + `agy 1.5.25`) o `/mcp/sse` (SSE) — expone exactamente 3 herramientas de solo lectura sobre documentos publicados (`search_project_context`, `get_document_full`, `list_project_structure`).
- **Skill `contextforge-knowledge`**: `.opencode/skills/contextforge-knowledge/` (homologada en `.agents/skills/` y `.github/skills/`, Python `>= 3.11` sin dependencias externas; instalable en otro repo con `python scripts/install_skill.py --target <repo> --dry-run`). La skill no borra ni publica directamente (crea borradores `in_review` y aplica escaneo heurístico de secretos para reducir el riesgo de fuga); el límite de escritura por clave API del servidor es `RATE_LIMIT_WRITE_PER_MINUTE=30` por defecto.

> **Multi-proveedor LLM y Embeddings:** en `/settings` puedes configurar **14 motores LLM** (OpenAI, Anthropic, Google Gemini, Groq, DeepSeek, OpenRouter, Ollama, LM Studio, CLIs locales y `extractive_fallback` sin API keys) y **6 presets de embeddings** para RAG (OpenAI, Google Gemini, OpenRouter, LM Studio Local, Ollama Local y Soberano 4-gram sin dependencias externas). Para operar sin claves ni modelos externos, usa `AI_PROVIDER=extractive_fallback` en `.env`.

### 7.2 Con Docker (`docker compose`)

Requisitos: Docker + Docker Compose v2.

```bash
cp .env.example .env        # En PowerShell: Copy-Item .env.example .env
docker compose up -d --build
```

- Disponible en http://127.0.0.1:8000 (base de datos y adjuntos binarios persistidos en el volumen `cf_data`; todos los documentos Markdown viven 100% en base de datos).
- Por defecto usa `AUTH_MODE=enterprise_rbac`; para pruebas locales sin login define `AUTH_MODE=local` en `.env`.
- **Perfiles opcionales**:
  - PostgreSQL: `docker compose --profile postgres up -d --build` (con `DB_PROVIDER=postgresql` y `DATABASE_URL=postgresql+asyncpg://cfadmin:cfsecret@postgres:5432/contextforge`).
  - Ollama en Docker: `OLLAMA_BASE_URL=http://ollama:11434 docker compose --profile ollama up -d --build`.
- **Gestión**: `docker compose logs -f contextforge` · `docker compose ps` · `docker compose down` (`-v` para borrar volúmenes).

---

## 7.3 Despliegue en Vercel (cloud-native)

El proyecto queda listo para `vercel --prod`: `api/index.py` (entrada ASGI), `vercel.json`, `.vercelignore` y `requirements.txt` reducido al runtime.

```bash
npm i -g vercel && vercel login && vercel link
vercel integration add neon        # PostgreSQL con pooler -> DATABASE_URL / POSTGRES_URL
vercel blob create-store           # Vercel Blob           -> BLOB_READ_WRITE_TOKEN
vercel env add JWT_SECRET_KEY production
vercel env add MASTER_VAULT_KEY production
vercel env add ANTHROPIC_API_KEY production   # o OPENAI_API_KEY / GEMINI_API_KEY (opcional)
vercel --prod
```

| Recurso | Variable | Comportamiento |
| :--- | :--- | :--- |
| Base de datos | `DATABASE_URL` / `POSTGRES_URL` | Se normaliza a `postgresql+asyncpg`; en serverless usa `NullPool` (el pooler gestiona conexiones). |
| Archivos | `BLOB_READ_WRITE_TOKEN` | Activa el adaptador `VercelBlobStorageService`; sin token, `/tmp` efímero. |
| IA | `AI_PROVIDER`, `<PROV>_API_KEY`, `<PROV>_MODEL` | Solo servidor. Sin claves: `extractive_fallback`. |
| Seguridad | `JWT_SECRET_KEY`, `MASTER_VAULT_KEY` | Obligatorias en producción (la app no arranca con valores de desarrollo). En Vercel `AUTH_MODE=enterprise_rbac` por defecto. |

Todas las variables están documentadas en [`.env.example`](.env.example). Decisiones y trade-offs: [docs/architecture/adrs/002_vercel_cloud_native.md](docs/architecture/adrs/002_vercel_cloud_native.md).

### Regenerar el manual visual y los diagramas

```bash
python scripts/capture_docs_screenshots.py --base-url http://127.0.0.1:8000   # capturas -> public/docs/screenshots/
python scripts/generate_architecture_drawio.py                               # diagramas -> docs/architecture/*.drawio
```

### Arquitectura (Draw.io + patrones + ADRs)

[`architecture-overview.drawio`](docs/architecture/architecture-overview.drawio) · [`design-patterns.drawio`](docs/architecture/design-patterns.drawio) · [`design-patterns.md`](docs/architecture/design-patterns.md) (por qué, beneficios y costos de cada patrón).

---

## 8. Estructura del Repositorio y Documentación

```text
├── pyproject.toml                         # Empaquetado distribuible (contextforge v1.0.0)
├── README.md                              # Guía principal del componente y ejecución
├── CHANGELOG.md                           # Historial de versiones (v1.0.0)
├── Context.md                             # Contexto integral AS-IS del ecosistema
├── Dockerfile / docker-compose.yml        # Despliegue self-hosted opcional
├── src/                                   # CLEAN ARCHITECTURE (4 capas + shared)
│   ├── domain/                            # Capa 1: Dominio puro (base de conocimiento, agentes, bundles, RAG, usuarios)
│   ├── application/                       # Capa 2: Casos de uso CQRS (depende únicamente de domain)
│   ├── infrastructure/                    # Capa 3: Persistencia SQLite/Postgres, Blob, Multi-LLM, Seguridad, DI
│   ├── presentation/                      # Capa 4: API REST /api/v1, Gateway OpenAI /v1, MCP /mcp y Screaming Web (web/features/)
│   ├── shared/
│   │   └── contextforge/                  # Librería Python autocontenida reutilizable (API Pública __all__ + _internal/)
│   └── main.py                            # Entrypoint FastAPI
├── examples/agent_knowledge_cli.py        # App de consola usando solo la API pública
├── tests/unit/contextforge/               # Suite modular por módulo + dobles + contrato LSP
├── scripts/
│   ├── audit_component_quality.py         # Auditoría automática de líneas, deps y __all__
│   ├── verify_context_drift.py            # Verificación de drift entre Context.md y el código
│   └── capture_ui_visual_audit.py         # Auditoría visual automatizada (claro/oscuro, móvil/escritorio)
├── .github/workflows/ci.yml               # CI con pytest + cobertura + mypy + auditoría
└── docs/
    ├── 01-documentacion-funcional.md      # Problemática, objetivos, RF, guía de uso y extensión
    ├── 02-arquitectura-y-diseno.md        # ISO 25010, C4, UML Dominio + UML GoF, SOLID/GRASP/GoF
    ├── 03-adrs-y-pruebas.md               # ADRs y guía de compilación/pruebas
    ├── 04-guia-sustentacion.md            # Guion de sustentación (10 min)
    ├── informe-ui-ux-flujos-y-negocio.md  # Informe completo de pantallas, flujos UI/UX y negocio
    ├── propuesta-alineacion-ui-ux.md      # Diagnóstico auditado y plan de alineación UI/UX
    ├── architecture/                      # Patrones GoF (beneficios/costos), Draw.io y ADRs de plataforma
    └── diagramas/componente/              # 6 diagramas nativos Draw.io (.drawio + .png)
```

- **Documentación Funcional**: [docs/01-documentacion-funcional.md](docs/01-documentacion-funcional.md)
- **Arquitectura, C4, UML (Dominio + GoF) y SOLID/GRASP/GoF**: [docs/02-arquitectura-y-diseno.md](docs/02-arquitectura-y-diseno.md)
- **Catálogo de Patrones GoF (Beneficios y Costos)**: [docs/architecture/design-patterns.md](docs/architecture/design-patterns.md) · [Índice de Arquitectura](docs/architecture/README.md)
- **ADRs, Compilación y Pruebas**: [docs/03-adrs-y-pruebas.md](docs/03-adrs-y-pruebas.md)
- **Guía de Sustentación (10 min)**: [docs/04-guia-sustentacion.md](docs/04-guia-sustentacion.md)
- **Informe UI/UX y Alineación**: [docs/informe-ui-ux-flujos-y-negocio.md](docs/informe-ui-ux-flujos-y-negocio.md) · [docs/propuesta-alineacion-ui-ux.md](docs/propuesta-alineacion-ui-ux.md)
- **Contexto Integral del Sistema**: [Context.md](Context.md)
- **Historial de Versiones**: [CHANGELOG.md](CHANGELOG.md) · **Licencia**: [LICENSE](LICENSE)
