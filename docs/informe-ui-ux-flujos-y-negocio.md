# Informe Detallado de UI/UX, Páginas, Acciones y Flujos de Negocio — ContextForge

> **Alcance:** Mapa completo y verificado (AS-IS) de la interfaz gráfica (**Screaming Web Architecture** bajo `src/presentation/web/features/`), sus vistas HTML, controladores JS, endpoints REST/SSE/WebSocket/MCP, permisos RBAC y reglas de negocio (`BR-01` a `BR-24`).

---

## 1. Arquitectura UI/UX y Sistema de Diseño

- **Arquitectura Frontend:** *Screaming Web Architecture* — cada capacidad de negocio vive aislada en `src/presentation/web/features/<modulo>/` con sus propias rutas (`routes.py`), vistas (`views/`), componentes (`components/`) y módulo JS dedicado en `src/presentation/web/shared/assets/js/modules/`.
- **Stack UI:** Jinja2 (SSR) + Alpine.js (estado reactivo sin build obligatorio) + Tailwind CSS + HTMX (previews parciales) + Mermaid (diagramas en vivo) + FontAwesome/SVG.
- **Principios de Diseño e Interacción:**
  - **Política 0 emojis Unicode:** todos los iconos son vectoriales SVG / FontAwesome.
  - **Modo Claro / Oscuro persistente:** gestionado en `base_toast_theme.js` y `landing_theme.js` (`data-theme` / `localStorage`).
  - **Feedback no intrusivo:** notificaciones *toast* globales (`base_toast_theme.js`), modales de confirmación accesibles (`confirm_modal.js`), estados de carga con *skeletons* (`skeleton_loader.js`) y presencia en tiempo real por WebSocket (`realtime_client.js`).
  - **Aislamiento multi-proyecto global:** barra superior (`base.html` + `navbar_project_selector.html`) con selector buscable (`searchable_combobox.js`) que fija el proyecto activo (`?project=<slug>` / cookie) en todas las pantallas del workspace.
  - **Errores estructurados:** respuestas RFC 7807 (`application/problem+json` con `trace_id`) en `/api/v1/*` y formato estándar OpenAI (`{"error": {...}}`) en `/v1/*`.

---

## 2. Mapa Maestro de Páginas y Navegación

| # | Módulo (Feature) | Ruta(s) Web | Vista Principal | JS Principal | Acceso / Rol Mínimo |
|---:|---|---|---|---|---|
| 1 | **Landing & Sandbox** | `/`, `/app` | `landing/views/landing.html` | `landing/landing_*.js` | Público (`/`), `/app` → redirige `307` a `/docs/browser` |
| 2 | **Autenticación** | `/login`, `/change-password` | `auth/views/login.html`, `change_password.html` | inline + `/api/v1/login` | Público (`/login`), autenticado (`/change-password`) |
| 3 | **Proyectos** | `/projects` | `projects/views/projects_list.html` | `projects_list_app.js` | `Consumer` (ver), `Curator`/`Owner`/`Admin` (gestionar) |
| 4 | **Explorador Documental** | `/docs/browser` | `documents/views/docs_browser.html` | `base_1.js`, `base_2.js` | `Consumer` (`READ_KNOWLEDGE`) |
| 5 | **Lector Documental** | `/docs/view/{doc_path}` | `documents/views/doc_detail.html` | `markdown_renderer.js`, `base_attachment_cards.js` | `Consumer` (leer/comentar), `Curator+` (editar/publicar) |
| 6 | **Editor Tri-Modal** | `/books/editor`, `/docs/new` | `editor/views/editor.html` | `editor_app.js`, `editor_wysiwyg_mixin.js`, `editor_taxonomy_mixin.js` | `Curator` / `Owner` / `Admin` |
| 7 | **Chat IA RAG** | `/chat`, `/asistente-ia` | `rag_chat/views/chat.html` | `rag_chat_view.js` | `Consumer` (`READ_KNOWLEDGE`) |
| 8 | **Agent Studio** | `/agents` | `agents/views/agents_studio.html` | `agents_studio_app.js`, `contextforge-chat-widget.js` | `Consumer` (ver/probar), `Curator+` (crear/editar/evals) |
| 9 | **Context Bundler** | `/bundles` | `context_bundler/views/bundler.html` | `cf_ui_kit.js` | `Consumer` (compilar/descargar) |
| 10 | **Salud del Conocimiento** | `/knowledge-health` | `knowledge_health/views/knowledge_health.html` | `knowledge_health_app.js` | `Curator` / `Owner` / `Admin` |
| 11 | **Guía de Integración** | `/docs/integration-guide` | `integrations/views/integration_guide.html` | `integration_guide_1.js` | `Consumer` |
| 12 | **Configuración & Seguridad** | `/settings` | `settings/views/settings.html` | `settings_app.js`, `settings_infra_mixin.js` | `Admin` (`MANAGE_INFRA_AND_SECURITY`) |

---

## 3. Detalle Pantalla por Pantalla: UI, Acciones y Reglas de Negocio

### 3.1 Landing Pública de Documentación y Sandbox (`/`, `/app`)
- **Propósito UX:** Punto de entrada público (especialmente útil en despliegues Vercel) para conocer el componente reutilizable `contextforge`, probar sus 4 operaciones sin crear cuenta y navegar al workspace operativo (`/app`).
- **Secciones (componentes):** `topbar`, `sidebar` con navegación anclada, `hero`, `intro`, `quickstart` (snippets ejecutables probados en CI), `api_reference`, `sandbox` interactivo, `manual` visual (capturas reales servidas desde `/docs/screenshots`), `platform` y `deploy`.
- **Acciones del usuario:**
  - Cambiar tema Claro/Oscuro (`landing_theme.js`) y copiar fragmentos de código con botón de copia (`landing_ui.js`).
  - Ejecutar el **Sandbox interactivo** (`landing_sandbox.js` → `POST /api/v1/playground/run`): probar en vivo `search`, `ask` (RAG con citas) y `compile_bundle` (`markdown`, `json`, `xml`) ajustando `query`, `max_tokens` y `export_format` sobre un corpus en memoria.
  - Botón **Abrir Workspace** (`/app` → `307` → `/docs/browser`).

### 3.2 Autenticación y Rotación de Contraseña (`/login`, `/change-password`)
- **Propósito UX:** Proteger el acceso cuando `AUTH_MODE=enterprise_rbac` (modo por defecto en Docker y Vercel; en local `127.0.0.1` opera `AUTH_MODE=local` sin login).
- **Acciones del usuario:**
  - Iniciar sesión con correo y contraseña (`POST /api/v1/login`) → emite cookie `HttpOnly` `cf_access_token` + JWT Bearer.
  - Si `must_change_password=true` (ej. primer acceso del Admin bootstrap), redirige obligatoriamente a `/change-password` (`POST /api/v1/change-password`).
  - Cerrar sesión (`POST /api/v1/logout`).

### 3.3 Gestión de Proyectos, Membresía RBAC y Portabilidad (`/projects`)
- **Propósito UX:** Administrar espacios de conocimiento aislados por `slug` (`BR-10`), gestionar miembros y portabilidad de proyectos.
- **Acciones del usuario (`projects_list_app.js`):**
  - **Crear proyecto** (`POST /projects/new` o `POST /api/v1/projects`): define `name`, `slug`, `path` seguro (`BR-01`), cuota máxima (`max_quota_mb >= 10`) y política **`sovereign_only`** (si está activa, bloquea cualquier LLM con egreso `cloud` según `BR-21`).
  - **Buscar y paginar** proyectos (paginación SQL real) y **activar/cambiar proyecto activo** (`POST /ui/projects/switch`, `POST /api/v1/projects/{slug}/activate`).
  - **Sincronizar desde disco (3-way sync)** (`POST /api/v1/projects/{slug}/sync`): detecta archivos `.md` nuevos, modificados, conflictos (`in_conflict`) y eliminados (`deleted_on_disk`) bloqueando path traversal/symlinks (`BR-01`).
  - **Gestionar miembros RBAC por proyecto** (`GET/POST/DELETE /api/v1/projects/{slug}/members`): asigna roles (`Owner`, `Curator`, `Consumer`, `AgentClient`) que prevalecen sobre el rol global no-Admin (`BR-12`).
  - **Exportar / Importar paquete portable JSON** (`GET /api/v1/projects/{slug}/export`, `POST /api/v1/projects/import`): valida rutas y fuerza `visibility="private"` en agentes importados por seguridad.

### 3.4 Explorador Documental (`/docs/browser`)
- **Propósito UX:** Catálogo navegable de toda la base de conocimiento del proyecto activo.
- **Acciones del usuario:**
  - Buscar en vivo con *debounce*, filtrar por **módulo** (taxonomía), estado editorial (`draft`, `in_review`, `published`, `deprecated`) y navegar por páginas SQL.
  - **Reindexar corpus** (`POST /docs/reindex`): reconstruye los índices híbridos SQLite FTS5 + Vector Store.
  - Accesos rápidos: **Nuevo documento** (`/books/editor`), abrir lectura (`/docs/view/{path}`), ver indicadores de frescura (`freshness_status`) y estado de sincronización.

### 3.5 Lector Documental, Versionamiento, Colaboración y Drawer IA (`/docs/view/{doc_path}`)
- **Propósito UX:** Lectura enriquecida de documentos técnicos con control editorial completo, colaboración y asistencia IA acotada al documento.
- **Renderizado (`markdown_renderer.js`):** Markdown GFM completo (tablas, task lists, alertas `[!NOTE]`/`[!TIP]`/`[!WARNING]`/`[!CAUTION]`), bloques de código con copia, diagramas **Mermaid** en vivo y tabla de contenidos (TOC) dinámica.
- **Acciones del usuario:**
  - **Ciclo editorial (`BR-04`):** cambiar estado (`PATCH /api/v1/documents/state`: `draft ↔ in_review → published → deprecated`), crear **revisión borrador** de un documento publicado (`POST /api/v1/documents/draft-revision`, manteniendo `published_version` viva en RAG hasta nueva publicación) y resolver conflictos disco/BD (`POST /api/v1/documents/sync-resolve`).
  - **Historial inmutable (`version_history_modal.html`, `BR-02`):** listar versiones (`GET /api/v1/documents/versions`), ver **`diff` unificado** entre versiones (`GET /api/v1/documents/diff`) y ejecutar **`rollback`** (`POST /api/v1/documents/rollback`).
  - **Adjuntos multimodales (`attachment_card.html`, `BR-11`):** previsualizar modalmente PDF, DOCX, XLSX/CSV, imágenes y texto (`GET /api/v1/assets/{project}/{key}`), descargar o eliminar. Su texto extraído queda indexado automáticamente en RAG con cita `{doc_path}#{file_name}`.
  - **Colaboración y Calificación:** calificar documento 1–5 estrellas (`POST /api/v1/collaboration/ratings`), abrir hilos de comentarios anclados por sección (`POST /api/v1/collaboration/threads`), resolver hilos (`PATCH .../resolve`) y eliminar comentarios propios o como `Admin` (`DELETE .../comments/{id}`).
  - **Drawer lateral "Preguntar a la IA":** consulta acotada exclusivamente al documento abierto (`POST /api/v1/rag/scoped`).
  - **Presencia en tiempo real:** conexión WebSocket (`WS /api/v1/ws/collaboration`) mostrando usuarios activos o editando.

### 3.6 Editor Tri-Modal Sincronizado (`/books/editor`, `/docs/new`)
- **Propósito UX:** Autoría sin fricción sobre Markdown canónico con preservación sin pérdidas de frontmatter YAML y bloques Mermaid.
- **3 Modos sincronizados (`editor_app.js`, `editor_wysiwyg_mixin.js`):**
  1. **Markdown + Preview en vivo** (`POST /docs/preview-htmx`).
  2. **Visual WYSIWYG en español** (`editor_wysiwyg_canvas.html`): encabezados, negrita/cursiva, selector de color `<input type="color">`, tablas GFM, insertar bloque Mermaid y limpiar formato.
  3. **Editor de Bloques** (`editor_blocks_canvas.html`): tarjetas reordenables (`heading`, `paragraph`, `code`, `mermaid`, `attachment`) convertidas bidireccionalmente con `POST /api/v1/books/parse-markdown` y `POST /api/v1/books/compile-blocks`.
- **Acciones del usuario:**
  - Editar metadatos (`editor_metadata_card.html`): título, ruta POSIX (`BR-01`), módulo y etiquetas (con creación inline vía `editor_taxonomy_mixin.js` → `POST /api/v1/projects/{slug}/taxonomy`), descripción y estado editorial.
  - **Adjuntar archivo** (`POST /api/v1/books/upload-attachment`): valida extensión, MIME, *magic bytes* y cuota (`BR-11`), extrae texto y lo inserta como tarjeta/anexo.
  - **Guardar (`Ctrl+S`)** (`POST /api/v1/books/save` / `PUT /api/v1/documents`): respeta concurrencia optimista **`ETag` / `If-Match`** (`409 Conflict` si hubo edición paralela, `BR-03`), registra nueva versión inmutable y dispara indexación incremental + webhooks.
  - **Asistente IA de redacción:** genera o refina secciones usando el contexto del proyecto.

### 3.7 Chat IA RAG Multi-Turno (`/chat`, `/asistente-ia`)
- **Propósito UX:** Permitir que cualquier integrante del equipo consulte proyectos en lenguaje natural sin depender del conocimiento tácito de otros compañeros.
- **Acciones del usuario (`rag_chat_view.js`):**
  - **Seleccionar Agente IA** del proyecto activo (cambia `system_prompt`, alcance documental, modelo LLM y mensaje de bienvenida/preguntas sugeridas).
  - **Enviar preguntas con streaming SSE token-a-token** (`GET/POST /api/v1/rag/stream`, `GET /chat/stream`) con memoria multi-turno (`QueryRewriterPolicy`).
  - **Inspeccionar citas verificables (`BR-08`):** cada respuesta agrupa enlaces clicables a los documentos/adjuntos fuente; las citas inventadas se reemplazan automáticamente en streaming por `[cita no verificada]` y los fragmentos se envuelven con escape XML anti-prompt-injection (`<untrusted_document_context>`).
  - **Abstención controlada (`BR-08`):** si ningún fragmento supera `min_grounding_score`, el asistente se abstiene de inventar y registra automáticamente un vacío documental en `knowledge_gaps` (con redacción DLP).
  - **Votar respuesta (*Útil / No útil*)** (`POST /api/v1/projects/{slug}/feedback`): alimenta las métricas de calidad y el panel de Salud del Conocimiento.
  - **Gestionar sesiones** (`GET/DELETE /api/v1/rag/sessions/{id}`).

### 3.8 Agent Studio, Evaluaciones y Vista Previa del Widget (`/agents`)
- **Propósito UX:** Crear, versionar, evaluar y desplegar agentes IA especializados por proyecto (ej. *Arquitecto Backend*, *Soporte Cliente*, *Auditor*).
- **5 Pestañas interactivas (`agents_studio.html` + `agents_studio_app.js`):**
  1. **Configuración (`tab = 'config'`):**
     - Aplicar **plantillas predefinidas** (`GET /api/v1/agents/templates`).
     - Definir `name`, `slug`, `system_prompt`, motor LLM/modelo propio, `temperature`, `max_tokens`, `top_k`, `min_grounding_score`, `welcome_message`, `suggested_questions` y `topic_boundaries`.
     - Acotar alcance documental por `allowed_modules`, `allowed_tags` y `allowed_statuses` con **contador en vivo de documentos cubiertos** (`GET /api/v1/projects/{slug}/agents/preview-doc-count`).
     - Definir `visibility` (`private` / `internal` / `public` — agentes `public` nunca indexan borradores, `BR-05`/`BR-18`) y cuota diaria (`daily_quota_requests`).
     - Guardar agente (`POST/PUT /api/v1/projects/{slug}/agents/*`) o eliminar (`DELETE`).
  2. **Playground (`tab = 'playground'`):**
     - Chat de prueba directa contra el agente (`POST /api/v1/projects/{slug}/agents/{agent_slug}/chat`).
     - **Retrieval Inspector** (visible para `Curator`/`Admin`): muestra los *chunks* exactos recuperados, puntajes de fusión y latencia.
  3. **Desplegar (`tab = 'deploy'`):**
     - Snippets listos de consumo por **Gateway OpenAI** (`model="<project_slug>/<agent_slug>"` → `POST /v1/chat/completions`), **REST** y **`<script>` del Widget embebible**.
     - **Emitir clave publicable (`cf_pub_*`)** restringida por `allowed_origins` y agente (`BR-18`).
     - **Vista previa interactiva en vivo del Widget** (`launchWidgetPreview()`): permite elegir color de acento (`widgetColor`) y probar el widget flotante real (`contextforge-chat-widget.js`) en la misma página.
  4. **Versiones (`tab = 'versions'`):**
     - Historial inmutable (`GET .../versions`) y **`Rollback`** a cualquier versión anterior (`POST .../rollback`).
  5. **Evaluaciones (`tab = 'evals'`):**
     - Crear/listar/borrar casos de prueba (`GET/POST/DELETE .../evals`) con pregunta, subcadenas esperadas y citas requeridas.
     - **Ejecutar suite de evaluación** (`POST .../evals/run`) con reporte de tasa de éxito, grounding y latencia.

### 3.9 Context Bundler y Reglas para IDEs/Agentes (`/bundles`)
- **Propósito UX:** Empaquetar documentación curada respetando un presupuesto estricto de tokens (`BR-07`) y exportar archivos de reglas para copilotos de código.
- **Acciones del usuario (`bundler.html`, `bundler_options_panel.html`, `agent_sync_panel.html`):**
  - Seleccionar módulos/documentos con estimador visual de tokens y presets (Cursor, Copilot, Windsurf, Claude/Aider).
  - **Compilar Context Bundle** (`POST /bundles/compile` o `POST /api/v1/bundles/compile`) en formato `markdown`, `cursorrules`, `json` o `xml`, generando firma SHA-256 e informe de documentos incluidos/omitidos.
  - **Descargar bundle** (`GET /bundles/{bundle_id}/download` o `GET /api/v1/bundles/{id}/export`) y consultar historial paginado.
  - **Exportar archivos de reglas CLI** (`POST /api/v1/bundles/export-agent-rules`): genera `CLAUDE.md`, `.cursorrules`, `AGENTS.md` y `.windsurfrules`.

### 3.10 Salud del Conocimiento y Vacíos Documentales (`/knowledge-health`)
- **Propósito UX:** Cerrar el ciclo de mejora continua detectando qué preguntas no logra responder la IA y qué documentos están vencidos.
- **Acciones del usuario (`knowledge_health_app.js`):**
  - **KPIs de salud** (`GET /api/v1/projects/{slug}/knowledge-health`): cobertura, tasa de feedback positivo, vacíos abiertos y documentos expirados.
  - **Panel de Vacíos Documentales (`knowledge_gaps`):**
    - Ver preguntas agrupadas por tópico y recurrencia (`occurrences`), filtrar por estado.
    - **Acciones individuales y en lote (bulk)** (`POST .../knowledge-gaps/bulk`, `PATCH .../{gap_id}/resolve|assign|ignore`): asignar responsable, ignorar con motivo, marcar como resuelto o **generar borrador de documento con IA** (`POST .../knowledge-gaps/{gap_id}/draft`) para cubrir el hueco.
    - Reportar manualmente un vacío (`POST .../knowledge-gaps/report`).
  - **Documentos Vencidos y Responsables (*Stewards*):**
    - Ver documentos con fecha de revisión vencida y hacer clic en **"Marcar revisado hoy"** (`PATCH /api/v1/projects/{slug}/documents/governance`).

### 3.11 Guía de Integración Externa (`/docs/integration-guide`)
- **Propósito UX:** Centralizar en una sola vista todo lo necesario para conectar servicios externos, IDEs y portales web a ContextForge.
- **Secciones (`integration_rest_snippets.html`, `mcp_guide_section.html`, `integration_widget_section.html`, `integration_guide_1.js`):**
  - **API REST v1 & Gateway OpenAI (`/v1/models`, `/v1/chat/completions`)**: ejemplos copiables en `curl`, Python (`openai` SDK) y Node/TypeScript con streaming SSE.
  - **Servidor MCP Universal:** configuración lista para Claude Code, Cursor y Antigravity tanto en **SSE** (`/mcp/sse`) como en **STDIO** (`python run_mcp.py`). Expone exactamente **3 herramientas**: `search_project_context`, `get_document_full` y `list_project_structure` *(no expone compilación de bundles)*.
  - **Widget Embebible (`contextforge-chat-widget.js`):** flujo seguro de clave publicable `cf_pub_*` → intercambio por JWT efímero (`POST /api/v1/widget/session`) → chat con citas y votación.
  - **Descarga directa de Colección Postman v2.1** (`GET /api/v1/integrations/postman-collection`).

### 3.12 Configuración Multi-LLM, Infraestructura, Seguridad y Auditoría (`/settings`)
- **Propósito UX:** Consola administrativa organizada en **5 pestañas** (`settings.html`, `settings_app.js`, `settings_infra_mixin.js`):
  1. **Motores IA (`settingsTab = 'llm'`):**
     - Catálogo de 14 presets (Local HTTP: Ollama/LM Studio; Cloud API: OpenAI, Gemini, Anthropic, OpenRouter, DeepSeek; Local CLI con allowlist `BR-17`; y `extractive_fallback`).
     - **Descubrir modelos en vivo** (`POST /api/v1/settings/llm/models`, `POST /settings/refresh-models`, `GET /api/v1/settings/llm/discover-cli`).
     - **Guardar configuración** (`POST /api/v1/settings/llm`): cifra API keys en reposo con AES-256-GCM (`BR-15`) o usa las definidas en `.env` sin exponerlas al navegador.
     - **Probar conexión real (`OK`)** (`POST /api/v1/settings/llm/test`, `BR-16`).
     - **Activar motor** (`POST /api/v1/settings/llm/activate`): si tiene egreso `cloud`, pide confirmación explícita de DLP/soberanía (`BR-13`/`BR-21`) y actualiza el modelo activo inmutablemente.
  2. **RAG & Embeddings (`settingsTab = 'rag'`):**
     - Ajustar `temperature`, `min_grounding_score`, `enable_dlp_redaction`, `enable_extractive_fallback` y modelo de embeddings (`PUT /api/v1/settings`).
     - Ver estado de embeddings (`GET /api/v1/settings/embeddings/status`), lanzar **reindexación completa** (`POST /api/v1/settings/embeddings/reindex`) y gestionar **cola DLQ** (`GET /api/v1/rag/jobs`, `POST /api/v1/rag/dlq/retry`, `BR-09`).
  3. **Base de Datos y Storage (`settingsTab = 'storage'`):**
     - Muestra el adaptador de BD activo (**SQLite WAL** o **PostgreSQL — Vercel Postgres / Neon / Supabase** con URL redactada) y el almacenamiento (**Local FS**, **Vercel Blob `context-forge-blob`** con `access=private`, o **S3/R2**).
     - Botones **Probar BD** (`POST /api/v1/settings/database/test`) y **Probar Storage** (`POST /api/v1/settings/storage/test`).
  4. **Seguridad, Usuarios, API Keys y Auditoría (`settingsTab = 'security'`):**
     - Crear/listar usuarios RBAC (`GET/POST /api/v1/users`).
     - Emitir y revocar **API Keys** `cf_live_*` (servicios/MCP) y `cf_pub_*` (widget, con `allowed_origins`, `allowed_agents` y cuota diaria) (`GET/POST/DELETE /api/v1/api-keys`).
     - Consultar **Bitácora de Auditoría Append-Only** (`GET /api/v1/audit-logs`) y ejecutar **verificación criptográfica de cadena SHA-256** (`GET /api/v1/audit-logs/verify`, `BR-14`).
  5. **Webhooks del Proyecto (`settingsTab = 'project'`):**
     - Crear, listar y eliminar **Webhooks HMAC-SHA256** con protección SSRF y timestamp anti-replay (`GET/POST/DELETE /api/v1/projects/{slug}/webhooks`, `BR-22`).

---

## 4. Flujos de Negocio End-to-End Principales

### Flujo 1: Ciclo de Vida Documental → Indexación RAG → Consulta sin Alucinación
```text
[1] Curador crea/edita doc en /books/editor (Markdown / WYSIWYG / Bloques) + adjuntos (PDF/DOCX/IMG)
        │  PUT /api/v1/documents (valida ETag BR-03 + ruta segura BR-01 + versión inmutable BR-02)
        ▼
[2] Transición editorial a "published" (PATCH /api/v1/documents/state, BR-04)
        │  Chunking por encabezados (BR-06) + extracción texto adjuntos (BR-11)
        │  Upsert en SQLite FTS5 + Vector Store (si falla -> reintento backoff -> DLQ BR-09)
        │  Disparo de Webhooks HMAC-SHA256 (BR-22) y notificación WebSocket
        ▼
[3] Integrante pregunta en /chat o Servicio Externo llama POST /v1/chat/completions
        │  QueryRewriter (multi-turno) -> Búsqueda Híbrida (FTS5 + Vector -> RRF/Weighted)
        │  Filtro por project_slug + alcance del agente + solo published en agentes públicos (BR-05/BR-10)
        ▼
[4] Evaluación de Grounding (BR-08) y Soberanía (BR-13/BR-21):
        ├── Si evidencia < min_grounding_score -> Abstención controlada + auto-registro en knowledge_gaps
        └── Si evidencia suficiente -> Escape XML + DLP (si egreso cloud) -> LLM (o Fallback extractivo)
                └── Streaming SSE con validación de citas en tiempo real + registro en audit_logs (BR-14)
        ▼
[5] Mejora Continua en /knowledge-health:
        └── Curador revisa feedback negativo y knowledge_gaps -> genera borrador con IA -> publica -> gap auto-resuelto
```

### Flujo 2: Consumo por Servicios Externos e Integración de Agentes
1. **SDK OpenAI / LangChain / Bots:** autentican con `Authorization: Bearer cf_live_...`, consultan `GET /v1/models` y envían `POST /v1/chat/completions` con `model="<project_slug>/<agent_slug>"` (JSON o `stream: true`).
2. **IDEs con IA (Claude Code, Cursor, Antigravity):** conectan al servidor **MCP** vía `/mcp/sse` o STDIO (`python run_mcp.py`) mediante sus 3 herramientas (`search_project_context`, `get_document_full`, `list_project_structure`) para buscar contexto, leer documentos completos y explorar la estructura del proyecto *(la compilación de bundles vive en `/bundles`, REST y el paquete Python)*.
3. **Sitios Web Externos (Widget):** incrustan `contextforge-chat-widget.js` con clave `cf_pub_*` restringida por `Origin` y agente → `POST /api/v1/widget/session` intercambia la clave por un JWT efímero → chat con citas y feedback sin exponer nunca secretos administrativos (`BR-18`).
4. **Proyectos Python (Componente Reutilizable `contextforge v1.0.0`):** instalan `pip install -e .` (0 dependencias externas) y consumen `from contextforge import ContextForge, ContextForgeBuilder, ...` directamente en memoria o extendiendo cualquiera de los 10 contratos ABC.

---

## 5. Matriz de Seguridad y Roles RBAC (`BR-12`)

| Rol | Explorar / Leer / Chat / Bundles | Editar / Publicar Docs / Crear Agentes / Salud | Gestionar Miembros y Webhooks del Proyecto | Configurar Multi-LLM / Usuarios / API Keys / Auditoría / `/metrics` |
|---|:---:|:---:|:---:|:---:|
| **`Consumer`** | Sí | No | No | No |
| **`AgentClient`** | Sí (acotado a `allowed_projects` / `allowed_agents`) | No | No | No |
| **`Curator`** | Sí | Sí | No | No |
| **`Owner`** *(por proyecto)* | Sí | Sí | Sí | No |
| **`Admin`** *(global)* | Sí | Sí | Sí | Sí |

> En modo `AUTH_MODE=local` (exclusivo en `127.0.0.1`), la sesión opera como `local-admin`. En `AUTH_MODE=enterprise_rbac` (obligatorio en Docker y Vercel), toda ruta protegida exige JWT o `X-API-Key` y las claves `JWT_SECRET_KEY` / `MASTER_VAULT_KEY` de desarrollo son rechazadas en producción.
