# Informe Detallado de UI/UX, Páginas, Acciones y Flujos de Negocio — ContextForge

> **Repositorio oficial:** `https://github.com/Nayid4/ContextForge.git`  
> **Versiones vigentes:** Componente Python `v1.0.0` (`src/shared/contextforge/`, 0 dependencias) · Plataforma Web `v2.0.0`  
> **Alcance:** Mapa completo y verificado (**AS-IS**, actualizado tras completar Fases 0–3 de alineación UI/UX y mejoras posteriores) de la interfaz gráfica (**Screaming Web Architecture** bajo `src/presentation/web/features/`), vistas HTML, controladores JS, endpoints REST/SSE/WebSocket/MCP, permisos RBAC y reglas de negocio (`BR-01` a `BR-24`).

---

## 1. Arquitectura UI/UX y Sistema de Diseño

- **Arquitectura Frontend:** *Screaming Web Architecture* — cada capacidad de negocio vive aislada en `src/presentation/web/features/<modulo>/` con sus propias rutas (`routes.py`), vistas (`views/`), componentes (`components/`) y módulos JS dedicados en `src/presentation/web/shared/assets/js/modules/`.
- **Stack UI:** Jinja2 (SSR) + Alpine.js v3 (estado reactivo sin build obligatorio) + Tailwind CSS (`darkMode: 'class'` con tokens semánticos) + HTMX (actualizaciones parciales) + Mermaid (diagramas con re-render claro/oscuro) + registro SVG nativo (`src/presentation/web/features/landing/icons.py` y `icons.js`).
- **Principios de Diseño e Interacción:**
  - **Política 0 emojis Unicode:** toda iconografía en plantillas, JS y documentación es vectorial SVG (`icon(...)` en shell, landing, `/docs/*`, `/app`, `/login`, `/change-password`, comboboxes, modales y ajustes).
  - **Sistema de Tokens Unificado y Tema Claro/Oscuro (`tokens.css` + `theme.js`):**
    - Acento único índigo/slate centralizado en `--brand-accent-*` (`tokens.css`) para rebranding trivial.
    - Preferencia y persistencia única: `contextforge_theme` → `cf-docs-theme` → `prefers-color-scheme`, sincronizando `data-theme="light|dark"` y las clases `.dark`/`.light` en `<html>` en landing, `/docs/*`, auth y workspace.
    - Superficies de código adaptadas al tema activo (`--code-surface: #f1f5f9` en claro, `#0b0e17` en oscuro), hojas duales de `highlight.js` (`#cf-hljs-light` / `#cf-hljs-dark`) y re-renderizado automático de diagramas Mermaid al alternar tema.
  - **Comboboxes y paneles flotantes sin atrapamiento (`searchable_combobox.js`):**
    - Todos los desplegables buscables (selector global de proyecto en sidebar, filtro de módulos en Biblioteca, selector de proyecto en Paquetes, selector de modelos en Ajustes y selectores de módulo/proyecto/etiquetas/formato en el Editor) se teletransportan directamente a `<body>` (`<template x-teleport="body">`) con clases `fixed z-[9999]` y coordenadas calculadas como **objeto de estilo** (`cfFloatingPanelPos`) justo debajo del botón disparador (con volteo automático hacia arriba si falta espacio y reposicionamiento en `scroll`/`resize`).
  - **Retroalimentación, Confianza y Carga:**
    - Notificaciones *toast* globales (`base_toast_theme.js`), modales accesibles (`confirm_modal.js`), *skeletons* unificados (`skeleton_loader.js` con retardo de 150 ms, duración mínima de 300 ms y soporte `prefers-reduced-motion`), **Sello de confianza** (`trust_seal.js` bajo cada respuesta IA) y presencia en tiempo real por WebSocket (`realtime_client.js`).
  - **Navegación del Workspace agrupada por tarea (4 grupos + Inicio por rol):**
    - `Inicio` (`/app`) + grupos **Preguntar** (`Preguntar`, `Biblioteca`), **Documentar** (`Editor`, `Salud`), **Construir y conectar** (`Agentes`, `Paquetes de contexto`, `Conectar`) y **Gobernar** (`Proyecto y equipo`, `Ajustes`), con visibilidad adaptada al rol (`Consumer`, `Curator`, `Owner`, `Admin`) y barra inferior móvil de 4 accesos.
    - Insignia real de egreso en el sidebar (`IA local` / `IA nube` con tooltip del motor activo) y versiones etiquetadas (`Componente v1.0.0 · Plataforma v2.0.0`).
  - **Errores estructurados:** Problem Details RFC 7807 (`application/problem+json` con `trace_id`) en `/api/v1/*` y formato estándar OpenAI (`{"error": {...}}`) en `/v1/*`.

---

## 2. Mapa Maestro de Páginas y Navegación

| # | Módulo (Feature) | Ruta(s) Web | Vista Principal | JS Principal | Acceso / Rol Mínimo |
|---:|---|---|---|---|---|
| 1 | **Landing Pública & Sandbox** | `/` | `landing/views/landing.html` | `theme.js`, `landing/landing_*.js`, `skeleton_loader.js`, `trust_seal.js` | Público |
| 2 | **Portal de Documentación** | `/docs`, `/docs/{empezar\|guias\|referencia\|conceptos}/{slug}` | `product_docs/views/docs_index.html`, `docs_page.html` | `theme.js`, `docs_search.js`, `skeleton_loader.js`, `trust_seal.js` | Público |
| 3 | **Inicio del Workspace (por rol)** | `/app` | `home/views/home.html` | `base_1.js`, `theme.js` | Autenticado (`Consumer+`) |
| 4 | **Autenticación** | `/login`, `/change-password` | `auth/views/login.html`, `change_password.html` | inline + `/api/v1/auth/login` | Público (`/login`), autenticado (`/change-password`) |
| 5 | **Preguntar (Chat IA RAG)** | `/chat`, `/asistente-ia` | `rag_chat/views/chat.html` | `rag_chat_view.js`, `trust_seal.js` | `Consumer` (`READ_KNOWLEDGE`) |
| 6 | **Biblioteca** | `/docs/browser` | `documents/views/docs_browser.html` | `searchable_combobox.js`, `base_1.js`, `base_2.js` | `Consumer` (`READ_KNOWLEDGE`) |
| 7 | **Lector Documental** | `/docs/view/{doc_path}` | `documents/views/doc_detail.html` | `markdown_renderer.js`, `base_attachment_cards.js` | `Consumer` (leer/comentar), `Curator+` (editar/publicar) |
| 8 | **Editor Tri-Modal** | `/books/editor`, `/docs/new` | `editor/views/editor.html` | `editor_app.js`, `editor_wysiwyg_mixin.js`, `editor_taxonomy_mixin.js` | `Curator` / `Owner` / `Admin` |
| 9 | **Salud** | `/knowledge-health` | `knowledge_health/views/knowledge_health.html` | `knowledge_health_app.js` | `Curator` / `Owner` / `Admin` |
| 10 | **Agentes** | `/agents` | `agents/views/agents_studio.html` | `agents_studio_app.js`, `contextforge-chat-widget.js` | `Consumer` (ver/probar), `Curator+` (crear/editar/evals), `Admin` (`cf_pub_*`) |
| 11 | **Paquetes de contexto** | `/bundles` | `context_bundler/views/bundler.html` | `searchable_combobox.js`, `cf_ui_kit.js` | `Consumer` (compilar/descargar) |
| 12 | **Conectar** | `/docs/integration-guide` | `integrations/views/integration_guide.html` | `integration_guide_1.js` | `Consumer` |
| 13 | **Proyecto y equipo** | `/projects` (`#webhooks`) | `projects/views/projects_list.html` | `projects_list_app.js` | `Consumer` (ver), `Curator`/`Owner`/`Admin` (gestionar/webhooks/portabilidad) |
| 14 | **Ajustes** | `/settings` | `settings/views/settings.html` | `settings_app.js`, `settings_infra_mixin.js` | `Admin` (`MANAGE_INFRA_AND_SECURITY`) |

---

## 3. Detalle Pantalla por Pantalla: UI, Acciones y Reglas de Negocio

### 3.1 Landing Pública de Producto y Sandbox (`/`)
- **Propósito UX:** Punto de entrada unificado para equipos técnicos y evaluadores del componente Python `contextforge v1.0.0`, alineado visual y estructuralmente con `/docs/*` y el repositorio oficial `https://github.com/Nayid4/ContextForge`.
- **Navegación y pie alineados:** Barra superior (`Producto`, `Documentación`, `Sandbox`, `Integraciones`, `API`, enlace a GitHub, alternador claro/oscuro y `Abrir workspace`) y pie común con versiones `Componente v1.0.0 · Plataforma v2.0.0 · Licencia MIT`.
- **Secciones (`landing.html`):**
  - `hero.html`: hero dividido con 1 CTA primario (`Probar sin cuenta` → `#sandbox`), secundario (`Instalar paquete Python`), enlace terciario (`Ver cómo se conecta`) y demo ligera animada con citas verificables (estática con `prefers-reduced-motion`).
  - `trust_bar.html`: métricas reales verificables en CI (0 dependencias en el núcleo Python, `mypy --strict`, pruebas unitarias y E2E, self-hosted / IA local).
  - `paths.html`: 4 caminos según intención (`Preguntar al proyecto`, `Construir agentes`, `Conectar tu software`, `Evaluar el componente Python`).
  - `how_it_works.html`: ciclo de 4 pasos (`Documentar → Publicar → Preguntar con citas → Cerrar vacíos`).
  - `sandbox.html`: **Sandbox interactivo sin cuenta** (`POST /api/v1/playground/run`) con chips de ejemplo de un clic, parámetros avanzados plegables, Sello de confianza y código equivalente copiable en **Python** o **`curl`**.
  - `integrations_tabs.html`: pestañas por canal (`Gateway OpenAI`, `MCP (IDE / CLI)`, `Widget web`, `Paquete Python`).
  - `trust_gov.html`, `manual.html` (capturas reales desde `/docs/screenshots`) y `deploy.html` (pestañas `Local`, `Docker`, `Vercel` con comandos de clonado desde `https://github.com/Nayid4/ContextForge.git`).

### 3.2 Portal de Documentación por Intención (`/docs`, `/docs/{section}/{slug}`)
- **Propósito UX:** Documentación oficial en español organizada en **4 secciones por intención** (`Empezar`, `Guías`, `Referencia`, `Conceptos`) sin colisionar con las rutas del workspace (`/docs/browser`, `/docs/view/*`, `/docs/new`, `/docs/integration-guide`).
- **Alineación con Landing:** Comparte barra superior (`Producto`, `Documentación`, `Sandbox`, `Integraciones`, `API`, botón de GitHub, tema y `Abrir workspace`) y pie de página con la landing. Se eliminó el selector de entorno de snippets para mantener ejemplos directos, limpios y sin ruido visual.
- **Capacidades interactivas (`docs_search.js`, `product_docs/routes.py`):**
  - **Búsqueda agrupada `Ctrl+K`** (`GET /ui/docs/search?q=...`) por sección.
  - **Asistente lateral "Pregúntale a la documentación"** (`POST /ui/docs/ask`): ejecuta en vivo el paquete real `shared.contextforge.ContextForge` sobre el catálogo de páginas de `/docs` y devuelve respuestas con citas clicables y Sello de confianza.
  - **Bloques Python ejecutables:** botón `Probar` conectado al sandbox sin estado + insignia `Verificado en CI · v1.0.0` + botón `Copiar` + votación de utilidad en el pie de cada página.
  - **Guías actualizadas:** Quickstart Python y Docker con `https://github.com/Nayid4/ContextForge.git`, guía multi-proveedor de Motores IA, RAG y Embeddings, referencia exacta de las 3 herramientas MCP y referencia RBAC/RFC 7807.

### 3.3 Inicio del Workspace por Rol (`/app`)
- **Propósito UX:** Pantalla principal operativa tras entrar al workspace (`home.html`), adaptada al rol autenticado (`Admin`, `Owner`, `Curator`, `Consumer`) con un único CTA primario por rol.
- **Bloques por rol:**
  - `Admin`: tarjeta de postura de seguridad y operación (modo de autenticación, motor IA activo, proyectos solo IA local, BD/storage y alerta automática si hay proyectos `sovereign_only` con motor global en nube).
  - `Owner` / `Curator`: resumen del ciclo de mejora (documentos publicados vs borradores, preguntas sin respuesta y agentes activos).
  - Todos los roles: caja rápida **Pregunta a tu proyecto**, lista guiada de **6 primeros pasos** descartable y restaurable (`localStorage`), documentos recientes y agentes del proyecto.

### 3.4 Autenticación y Rotación de Contraseña (`/login`, `/change-password`)
- **Propósito UX:** Acceso protegido en `AUTH_MODE=enterprise_rbac` (Docker/Vercel) con modo directo local en `127.0.0.1` (`AUTH_MODE=local`), tema claro/oscuro heredado y 100% iconos SVG nativos.
- **Acciones:** `POST /api/v1/auth/login` (cookie `HttpOnly` + JWT Bearer), redirección obligatoria a `/change-password` (`POST /api/v1/auth/change-password`) si `must_change_password=true`, y `POST /api/v1/auth/logout`.

### 3.5 Preguntar — Chat IA RAG Multi-Turno (`/chat`, `/asistente-ia`)
- **Propósito UX:** Resolver preguntas sobre el proyecto activo en lenguaje natural con trazabilidad verificable.
- **Acciones (`rag_chat_view.js`):**
  - Seleccionar agente del proyecto, enviar consultas con streaming SSE (`GET/POST /api/v1/rag/stream`, `GET /chat/stream`) y memoria multi-turno (`QueryRewriterPolicy`).
  - **Citas verificables y Sello de confianza (`BR-08`):** contraste contra fragmentos recuperados reales, escape XML anti-prompt-injection (`<untrusted_document_context>`), abstención controlada con auto-registro en Salud (`knowledge_gaps`) y votación *Útil / No útil* (`POST /api/v1/projects/{slug}/feedback`).
  - Reinicio y gestión de sesiones (`GET/DELETE /api/v1/rag/sessions/{id}`).

### 3.6 Biblioteca (`/docs/browser`)
- **Propósito UX:** Catálogo navegable y buscable de documentos del proyecto activo con claridad inmediata sobre qué puede leer la IA.
- **Acciones:**
  - Búsqueda con *debounce*, combobox flotante de módulos (`x-teleport="body"`), píldoras rápidas de módulo, paginación SQL y reindexado manual (`POST /docs/reindex`).
  - Insignias explícitas de disponibilidad para la IA (`Disponible para la IA: vX`, aviso de borrador en curso frente a versión publicada, indicador de documento vencido).

### 3.7 Lector Documental (`/docs/view/{doc_path}`)
- **Propósito UX:** Lectura técnica con GFM, bloques de código adaptados a claro/oscuro, diagramas Mermaid dinámicos, TOC automático y gobierno editorial completo.
- **Acciones:**
  - **Franja de disponibilidad para IA:** muestra claramente `published_version` frente a borrador en curso (`current_version`) y acceso directo para publicar (`PATCH /api/v1/documents/state`).
  - **Ciclo editorial (`BR-04`):** `Borrador ↔ En revisión → Publicado → Obsoleto`, creación de revisión borrador (`POST /api/v1/documents/draft-revision`) y resolución de conflictos (`POST /api/v1/documents/sync-resolve`).
  - **Historial inmutable (`version_history_modal.html`, `BR-02`):** listado de versiones, diff unificado y rollback no destructivo.
  - **Adjuntos multimodales (`BR-11`):** previsualización modal (PDF, DOCX, XLSX/CSV, imágenes, texto) con indexación automática del texto extraído (`{doc_path}#{file_name}`).
  - **Colaboración y Drawer IA:** calificación 1–5 estrellas, hilos de comentarios por sección, presencia WebSocket (`WS /api/v1/ws/collaboration`) y cajón lateral **Preguntar a la IA** acotado al documento (`POST /api/v1/rag/scoped`).

### 3.8 Editor Tri-Modal (`/books/editor`, `/docs/new`)
- **Propósito UX:** Edición Markdown canónica sin pérdida de frontmatter ni Mermaid en 3 vistas sincronizadas: **Markdown + Preview**, **Visual WYSIWYG** y **Bloques**.
- **Acciones (`editor_app.js`, `editor_wysiwyg_mixin.js`, `editor_taxonomy_mixin.js`):**
  - Barra de metadatos con divulgación progresiva (`Propiedades`) y comboboxes flotantes teletransportados a `body` (Módulo con creación inline, Proyecto destino, Etiquetas multi-selección, Estilo de texto y Color en WYSIWYG).
  - Carga de adjuntos con validación de extensión/MIME/*magic bytes*/cuota (`BR-11`), guardado `Ctrl+S` con concurrencia optimista `ETag`/`If-Match` (`BR-03`) y asistente IA de redacción.

### 3.9 Salud (`/knowledge-health`)
- **Propósito UX:** Cerrar el ciclo de mejora continua atendiendo preguntas sin respuesta y documentos vencidos (`BR-24`).
- **Acciones (`knowledge_health_app.js`):**
  - 6 KPIs de salud (`GET /api/v1/projects/{slug}/knowledge-health`).
  - Gestión individual y en lote de **Preguntas sin respuesta** (`knowledge_gaps`): filtrar por estado, asignar, ignorar, resolver o abrir el Editor precargado (`Documentar pregunta` / `POST .../draft`).
  - Listado de documentos vencidos con responsable (*steward*) y acción **Marcar revisado hoy** (`PATCH /api/v1/projects/{slug}/documents/governance`).

### 3.10 Agentes y Widget Embebible (`/agents`)
- **Propósito UX:** Crear, probar, evaluar, versionar y desplegar agentes por proyecto con curva de entrada progresiva.
- **Flujo guiado y 5 pestañas (`agents_studio.html`, `agents_studio_app.js`):**
  - Barra guiada de 4 pasos (`1. Definir → 2. Probar → 3. Evaluar → 4. Conectar`) y conmutador **Modo simple / Modo avanzado** en Configuración (oculta hiperparámetros técnicos por defecto con valores seguros).
  - **Configurar:** plantillas predefinidas, prompt, motor LLM/modelo, alcance por módulos/etiquetas/estados con contador en vivo de documentos visibles, visibilidad (`private`/`internal`/`public`, `BR-18`) y chip de egreso (`Local` vs `Nube`).
  - **Probar e Inspector:** playground en vivo + inspector de fragmentos recuperados y puntajes para `Curator`/`Admin`.
  - **Desplegar API / OpenAI:** snippets listos (OpenAI SDK, REST, Widget HTML), vista previa en vivo del widget y emisión de `cf_pub_*` **habilitada en UI exclusivamente para `Admin`** con aviso explícito para otros roles.
  - **Versiones:** historial inmutable, **comparador visual lado a lado** entre dos versiones (`compareFrom` vs `compareTo`) y rollback.
  - **Evaluación:** casos de prueba automatizados y ejecución de suite con métricas de éxito, grounding y latencia.
  - **Widget embebible (`contextforge-chat-widget.js`):** tema automático (`prefers-color-scheme` + `data-theme`), citas con etiquetas anonimizadas por defecto (`Fuente 1`, `Fuente 2`; títulos opt-in con `data-show-citation-titles="true"`), objetivos táctiles WCAG 2.2 AA (`>= 44px`), cierre con `Escape` devolviendo el foco, reintento ante error y feedback.

### 3.11 Paquetes de contexto (`/bundles`)
- **Propósito UX:** Compilar contexto acotado en tokens (`BR-07`) y exportar reglas para IDEs/CLIs (`CLAUDE.md`, `.cursorrules`, `AGENTS.md`, `.windsurfrules`).
- **Acciones:** Selector de proyecto flotante (`x-teleport="body"`), pestañas `Compilar paquete` y `Sincronizar Agentes CLI`, compilación en `markdown`/`cursorrules`/`json`/`xml`, descarga por `bundle_id` (`GET /bundles/{bundle_id}/download`) e historial paginado con huella SHA-256.

### 3.12 Conectar (`/docs/integration-guide`)
- **Propósito UX:** Centro guiado de integración externa con el proyecto y agente activos ya preseleccionados.
- **Acciones (`integration_guide_1.js`):**
  - **Recorrido guiado de 5 pasos** (`1. Agente → 2. Canal → 3. Credencial → 4. Probar → 5. Verificar`) con diagnósticos guiados ante errores HTTP (`401`, `403`, `429`, `500`).
  - 6 pestañas: **Gateway OpenAI (`/v1/*`)** (Python/Node/cURL SSE), **IDEs y MCP** (Cursor, Claude Desktop, Claude Code CLI sobre las 3 tools reales: `search_project_context`, `get_document_full`, `list_project_structure`), **Widget Web** (con guarda explícita si el agente no es `public`), **Webhooks/Ops/Auth**, **API REST y colección Postman v2.1**, y **Arquitectura Mermaid** dinámica.

### 3.13 Proyecto y equipo (`/projects`)
- **Propósito UX:** Gobernanza por proyecto: creación, cambio de proyecto activo, miembros RBAC, sincronización disco/BD, **Webhooks HTTPS/HMAC** (`#webhooks`) y **Portabilidad JSON** (unificados aquí para separar gobierno de proyecto frente a ajustes globales del workspace).
- **Acciones (`projects_list_app.js`):** crear proyecto con cuota y política **`sovereign_only`** (`BR-21`), sincronización 3-way (`BR-01`), gestión de miembros por proyecto (`BR-12`), webhooks firmados HMAC-SHA256 con protección anti-SSRF (`BR-22`) y exportación/importación portable.

### 3.14 Ajustes — Multi-LLM, RAG/Embeddings, BD/Storage y Seguridad (`/settings`)
- **Propósito UX:** Consola global del workspace organizada en **4 pestañas** (con enlace directo a `/projects#webhooks` para webhooks y portabilidad de proyecto).
- **4 Pestañas (`settings.html`, `settings_app.js`, `settings_infra_mixin.js`):**
  1. **Workspace: Motores IA:**
     - **Asesor rápido ("¿Qué te importa más?"):** filtra y recomienda entre *Privacidad total*, *Máxima calidad* y *Sin costo ni API keys*.
     - **Catálogo de 14 proveedores** (HTTP Local: Ollama, LM Studio; Cloud API: Google Gemini, OpenAI, Anthropic, OpenRouter, DeepSeek; Local CLI con allowlist `BR-17`: Antigravity, Claude Code, Gemini CLI, Codex, OpenCode, Aider; y `extractive_fallback`).
     - Combobox flotante de modelos (`x-teleport="body"`) + panel dinámico **"Modelos disponibles para `<proveedor seleccionado>`"** con botón **Consultar modelos en vivo** (`POST /api/v1/settings/llm/models`), prueba real (`OK`), guardado cifrado AES-256-GCM (`BR-15`) y activación con confirmación de egreso nube/DLP (`BR-13`/`BR-21`).
  2. **Workspace: RAG y Embeddings (Multi-Proveedor):**
     - Franja de **Motor de generación RAG activo** con salto rápido para cambiar de motor.
     - Banner de estado del índice vectorial y reindexación (`GET /api/v1/settings/embeddings/status`, `POST /api/v1/settings/embeddings/reindex`).
     - **6 presets de Proveedor de Embeddings** seleccionables con un clic: **OpenAI Embeddings** (`text-embedding-3-small`, `text-embedding-3-large`), **Google Gemini Embeddings** (`text-embedding-004`, `gemini-embedding-001`), **OpenRouter / Proxy OpenAI**, **LM Studio Local**, **Ollama Local** (`nomic-embed-text`, `mxbai-embed-large`, `bge-m3`) y **Soberano 4-gram (Sin red)**.
     - Campos globales persistidos (`PUT /api/v1/settings`): ruta raíz de documentos, **Endpoint de Embeddings / Inferencia HTTP** (mapeado a `ollama_url` sin romper contrato API), modelo de embeddings con chips rápidos, umbral mínimo de evidencia (`BR-08`), temperatura, redacción DLP obligatoria (`BR-13`) y degradación automática a motor extractivo (`BR-16`).
  3. **Workspace: BD y Storage:** diagnóstico en vivo para **SQLite WAL / PostgreSQL** y **Local FS / Vercel Blob / S3**.
  4. **Workspace: Seguridad RBAC y Auditoría:** modo de arranque (`AUTH_MODE`), accesos a `/health/ready` y `/metrics`, emisión/revocación paginada de claves `cf_live_*` y `cf_pub_*`, cola de reintentos fallidos DLQ (`BR-09`) y bitácora append-only con botón **Verificar cadena SHA-256** (`BR-14`).

---

## 4. Flujos de Negocio End-to-End Principales

### Flujo 1: Ciclo de Vida Documental → Indexación RAG → Consulta Verificable
```text
[1] Curador crea/edita documento en /books/editor (Markdown / Visual / Bloques) + adjuntos
        │  PUT /api/v1/documents (ETag BR-03 + ruta segura BR-01 + versión inmutable BR-02)
        ▼
[2] Publicación editorial (PATCH /api/v1/documents/state -> published, BR-04)
        │  Chunking por encabezados (BR-06) + extracción texto adjuntos (BR-11)
        │  Upsert en SQLite FTS5 + Vector Store (reintentos backoff -> DLQ BR-09)
        │  Disparo de Webhooks HMAC-SHA256 (BR-22) y notificación WebSocket
        ▼
[3] Consulta en /chat, /v1/chat/completions, Widget o MCP
        │  QueryRewriter (multi-turno) -> Búsqueda Híbrida (FTS5 + Vector -> RRF/Weighted)
        │  Filtro por project_slug + alcance del agente + solo published en públicos (BR-05/BR-10)
        ▼
[4] Grounding (BR-08) y Soberanía (BR-13/BR-21):
        ├── Evidencia < min_grounding_score -> Abstención controlada + auto-registro en Salud
        └── Evidencia suficiente -> Escape XML + DLP (si egreso nube) -> Motor IA activo (o Fallback)
                └── Streaming SSE + Sello de confianza + auditoría encadenada SHA-256 (BR-14)
        ▼
[5] Mejora Continua en /knowledge-health:
        └── Curador revisa preguntas sin respuesta y docs vencidos -> documenta y publica -> vacío resuelto
```

### Flujo 2: Consumo Externo por los 4 Canales Estándar
1. **Gateway OpenAI (`/v1/*`):** SDK OpenAI / LangChain autenticado con `cf_live_*`, `GET /v1/models` y `POST /v1/chat/completions` con `model="<project_slug>/<agent_slug>"` (JSON o streaming SSE).
2. **Servidor MCP (`/mcp/sse` y STDIO `run_mcp.py`):** 3 herramientas exactas (`search_project_context`, `get_document_full`, `list_project_structure`) para Cursor, Claude Code y Antigravity.
3. **Widget Embebible (`contextforge-chat-widget.js`):** `cf_pub_*` acotada por origen y agente `public` → JWT efímero vía `POST /api/v1/widget/session` → chat con citas anonimizadas por defecto (`Fuente 1`, `Fuente 2`) y feedback (`BR-18`).
4. **Paquete Python (`contextforge v1.0.0`):** `pip install git+https://github.com/Nayid4/ContextForge.git` (0 dependencias externas) con 4 operaciones (`ingest`, `search`, `ask`, `compile_bundle`) y 10 contratos extensibles OCP.

---

## 5. Matriz de Seguridad y Roles RBAC (`BR-12`)

| Rol | Inicio / Preguntar / Biblioteca / Paquetes / Conectar | Editor / Publicar / Crear Agentes / Salud | Miembros, Proyectos, `sovereign_only` y Webhooks | Ajustes Multi-LLM, RAG, Claves `cf_live_*`/`cf_pub_*`, Auditoría y `/metrics` |
|---|:---:|:---:|:---:|:---:|
| **`Consumer`** | Sí | No | No | No |
| **`AgentClient`** | Sí (acotado por proyecto/agente) | No | No | No |
| **`Curator`** | Sí | Sí | No | No |
| **`Owner`** *(por proyecto)* | Sí | Sí | Sí | No |
| **`Admin`** *(global)* | Sí | Sí | Sí | Sí |

> En modo `AUTH_MODE=local` (exclusivo en `127.0.0.1`), la sesión opera como `local-admin`. En `AUTH_MODE=enterprise_rbac` (Docker y Vercel), toda ruta protegida exige JWT o `X-API-Key` y los secretos de desarrollo son rechazados en producción.
