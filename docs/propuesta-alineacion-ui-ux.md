# ContextForge: diagnóstico auditado y plan de alineación UI/UX

Página principal (`/`), documentación, workspace (`/app`) y widget · Diciembre de 2026 · Auditado contra el código fuente real (`src/presentation/web/`, `src/presentation/mcp/server.py`, `src/presentation/api/v1/auth_router.py`, `README.md`, `Context.md` y `docs/informe-ui-ux-flujos-y-negocio.md`).

> **Nota de auditoría:** Este documento incorpora las correcciones verificadas frente al código real (Paso 1) y las decisiones aprobadas del propietario del producto (Paso 2). Cero emojis en todo el documento y código.

---

## 1. Decisiones aprobadas de producto y arquitectura UI/UX

| Código | Decisión aprobada | Impacto |
| :-- | :-- | :-- |
| **Q1** | **Ambas audiencias en la landing:** el hero habla a equipos de desarrollo; el evaluador del componente Python aparece como uno de los 4 caminos principales. | Orden de secciones en Fase 1. |
| **Q2** | **Solo español** en landing, documentación y workspace. | Unifica tono, microcopy y glosario. |
| **Q3** | **Misma app FastAPI** sirve landing (`/`) y workspace (`/app`). | Sin despliegue dual separado. |
| **Q4** | **Emisión de claves exclusiva de `Admin`** (`PermissionAction.MANAGE_INFRA_AND_SECURITY`, sin tocar RBAC). | En UI, no-admins ven el botón de clave `cf_pub_*` deshabilitado con explicación clara (Fase 0) y flujo "Solicitar clave" en Fase 3. |
| **Q5** | **Citas en agentes públicos (widget):** etiqueta por defecto con opción configurable de mostrar título del documento. | Refinamiento del widget en Fase 2. |
| **Q6** | **Paleta única índigo/slate** centralizada en `src/presentation/web/shared/assets/css/tokens.css` (con variables `--brand-accent-*` para facilitar un rebrand futuro). | Unifica landing, auth y workspace en Fase 0. |
| **Q7** | **Alternativa ligera de URLs:** no mover todas las rutas del workspace a `/app/*` en Fase 0–2; resolver la colisión de `/docs` antes de abrir documentación bajo `/docs` en Fase 1, manteniendo `301` + test si se mueve cualquier URL. | Riesgo reducido en rutas e integraciones. |
| **Q8** | **Documentación renderizada en FastAPI + Jinja2** (reutiliza búsqueda híbrida y pruebas seguras en vivo). | Arquitectura de Fase 1 y Fase 3. |
| **Q9** | **Servidor MCP:** mantiene exactamente sus **3 herramientas actuales** (`search_project_context`, `get_document_full`, `list_project_structure`); solo se refinan sus descripciones para mejorar la selección por modelos IA sin cambiar contratos. | Sin romper clientes MCP existentes. |
| **Tema** | `theme.js` único: lee `contextforge_theme` → `cf-docs-theme` → `prefers-color-scheme`; sincroniza `data-theme` y clase `.dark`/`.light` en `<html>`. | Persistencia real entre landing, auth y workspace. |

---

## 2. Resumen ejecutivo de la auditoría frente al código real (F1–F15)

| # | Hallazgo original | Estado auditado | Evidencia verificada y corrección |
| :-: | :-- | :-- | :-- |
| **F1** | Sobrecarga del prefijo `docs` (`/`, `/docs/browser`, `/docs/view`, `/docs/new`, `/docs/integration-guide`, `/api/docs`, `/docs/screenshots`). | **Confirmado** | 6 usos solapados verificados en `routes.py` y `src/main.py`. Se resolverá la colisión antes de Fase 1 según **Q7**. |
| **F2** | Nombres heredados (`books`, `asistente-ia`) y etiquetas técnicas (`Agent Studio`, `Context Bundler`, estados en inglés). | **Confirmado** | Etiquetas de menú y vistas normalizadas al glosario en **Fase 0** (sin mover URLs). |
| **F3** | `/app` redirige `307` a `/docs/browser` sin inicio por rol ni onboarding. | **Confirmado** | `src/presentation/web/features/landing/routes.py:49-52`. Se aborda en **Fase 1**. |
| **F4** | *"12 módulos planos sin agrupar"* y sin visibilidad por rol en menú. | **Parcial (corregido)** | El menú real tenía **9 ítems ya agrupados en 2 bloques** (`Flujo Principal` y `Administración`), no 12 planos. Reorganizado en **4 grupos por tarea** en Fase 0; visibilidad por rol en Fase 1. |
| **F5** | «Conectar» repartido en 4 pantallas. | **Parcial (corregido)** | `/agents` ya emitía `cf_pub_*` y previsualizaba el widget; son 3 superficies (`/agents`, `/settings`, `/docs/integration-guide`). Hub guiado en Fase 2. |
| **F6** | Configuración sensible dispersa sin vista única de postura de seguridad. | **Parcial** | `/agents` ya muestra chip de egreso y alertas BR-17/BR-18; falta panel consolidado de postura para Admin en Inicio (Fase 1). |
| **F7** | Landing con múltiples secciones, audiencias mezcladas y varios CTAs primarios compitiendo. | **Confirmado (matiz)** | Tiene **8 secciones** (no 9), pero mostraba **3 botones `.cf-btn-primary` simultáneos** (`topbar`, `sidebar`, `hero`). Unificado a 1 CTA primario en Fase 0; reordenamiento en Fase 1. |
| **F8** | Dos sistemas de tema (`landing_theme.js` vs `base_toast_theme.js`) y dos sets de iconos (FontAwesome 216 usos vs 21 SVGs). | **Confirmado (ampliado)** | Además divergían las paletas (naranja/piedra vs índigo/slate) y las claves `localStorage`. `tokens.css` y `theme.js` unificados en Fase 0; migración SVG gradual en Fase 3. |
| **F9** | Falta indicador de `published_version` e indexación en Biblioteca y Lector. | **Confirmado** | `docs_browser.html` y `doc_detail.html` solo mostraban `current_version`. Se aborda en Fase 2. |
| **F10** | Agentes expone todos los hiperparámetros (`top_k`, `min_grounding_score`, `temperature`) sin modo simple/avanzado. | **Confirmado** | `agents_studio.html:165-201`. Se aborda en Fase 2. |
| **F11** | Ajustes mezcla workspace y proyecto en 5 pestañas y 14 motores sin recomendación. | **Parcial (corregido)** | Las pestañas **ya etiquetaban** `Workspace:` vs `Proyecto:`; sigue pendiente mover Webhooks/Portabilidad a `/projects` y añadir asistente de elección de motor (Fase 2). |
| **F12** | Falta diagnóstico guiado de integración. | **Parcial (corregido)** | `integration_guide.html` ya tiene botón `"Probar conexión en vivo"`; faltan errores guiados por causa (origen, clave revocada, agente privado, cuota) en Fase 2. |
| **F13** | *"Guía de integración es una sola vista larga."* | **Refutado** | `integration_guide.html` **ya usa 6 pestañas** con selector vivo de proyecto y agente. |
| **F14** | Contradicción entre `README.md` y `Context.md` sobre `/` y ruta del paquete (`src/contextforge/` vs `src/shared/contextforge/`). | **Confirmado** | Corregido en **Fase 0 (Tarea 0.4)**. |
| **F15** | Emoji (U+1F4D6) en `README.md:7`. | **Confirmado** | Eliminado en **Fase 0 (Tarea 0.4)**. |

### Correcciones adicionales detectadas en la auditoría del código
1. **Servidor MCP (`src/presentation/mcp/server.py`):** expone únicamente **3 herramientas** (`search_project_context`, `get_document_full`, `list_project_structure`) y **no** compila bundles. Corregido en `Context.md` y `docs/informe-ui-ux-flujos-y-negocio.md`.
2. **Badge `"Local"` y versión fija en sidebar (`sidebar_nav.html`):** mostraba `"Local"` y `v2.0.0` fijos incluso en despliegues cloud/Vercel. Corregido en Fase 0 para mostrar el egreso real (`IA local` / `IA nube`) y ambas versiones etiquetadas (`Componente v1.0.0` y `Plataforma v2.0.0`).
3. **Botón `Generar clave cf_pub_*` en `/agents`:** visible para todos los roles aunque `/api/v1/api-keys` es exclusivo de `Admin`. Restringido en UI para no-admins con mensaje claro en Fase 0 (Tarea 0.5) sin tocar RBAC.

---

## 3. Glosario canónico unificado (aplicado desde Fase 0)

| Término anterior | Término canónico en UI | Grupo de menú |
| :-- | :-- | :-- |
| Chat IA RAG / `asistente-ia` | **Preguntar** | Preguntar |
| Explorador documental / Documentos | **Biblioteca** | Preguntar |
| Editor tri-modal | **Editor** | Documentar |
| Salud y Vacíos / Knowledge Health | **Salud** | Documentar |
| Agent Studio / Agentes IA | **Agentes** | Construir y conectar |
| Context Bundler | **Paquetes de contexto** | Construir y conectar |
| Integración y MCP / Guía de integración | **Conectar** | Construir y conectar |
| Proyectos | **Proyecto y equipo** | Gobernar |
| Configuración | **Ajustes** | Gobernar |
| Vacío documental (`knowledge_gap`) | **Pregunta sin respuesta** | Salud / Preguntar |
| Umbral Grounding | **Respaldo en documentos** | Agentes / Ajustes |
| Estados `draft`/`in_review`/`published`/`deprecated` | **Borrador** / **En revisión** / **Publicado** / **Obsoleto** | Biblioteca / Lector |

---

## 4. Plan de ejecución por fases

| Fase | Alcance ajustado | Estado |
| :-- | :-- | :-- |
| **Fase 0 — Higiene** | `0.1` `tokens.css` (índigo/slate) + `theme.js` unificado (`contextforge_theme` → `cf-docs-theme` → `prefers-color-scheme`, `data-theme` + `.dark`); `0.2` menú en 4 grupos, glosario en títulos/etiquetas, badge de egreso real y versiones etiquetadas; `0.3` un único CTA primario en landing; `0.4` correcciones en `README.md`, `Context.md`, `informe-ui-ux` y guardado de este plan; `0.5` bloqueo UI de `Generar clave cf_pub_*` para no-admins. | **Completada** |
| **Fase 1 — Entrada y confianza** | Colisión `/docs` resuelta (`/docs/{empezar\|guias\|referencia\|conceptos}/{slug}`); landing rediseñada (hero a equipos + demo CSS + evaluador en 4 caminos, sandbox arriba con Python/`curl`); documentación por intención en FastAPI + Jinja2 con `Ctrl+K`; Inicio por rol en `/app` con onboarding de 6 pasos; Sello de confianza y reglas de skeletons (150 ms / 300 ms / cross-fade). | **Completada** |
| **Fase 2 — Conectar y gobernar** | Hub «Conectar» de 5 pasos con errores guiados y flujo Admin-only; modo simple/avanzado y barra de 4 pasos en Agentes; Webhooks/Portabilidad movidos a Proyecto y equipo; selector recomendado de motores IA en Ajustes; indicador `published_version` e indexación IA en Biblioteca/Lector; widget refinado con Q5 (etiqueta por defecto + título opt-in) y WCAG 2.2 AA. | **Completada** |
| **Fase 3 — Documentación ejecutable y calidad** | Botón «Probar» seguro en snippets, insignia CI y cajón «Pregúntale a la documentación» (`/ui/docs/ask` con `contextforge`); refinamiento de descripciones de las 3 tools MCP (Q9); comparador visual de versiones de agente; migración del shell (`base.html`, `sidebar_nav.html`, `icons.js`) al registro SVG propio; script reproducible de auditoría visual claro/oscuro (`scripts/capture_ui_visual_audit.py`). | **Completada** |
| **Ajustes post-Fase 3 — Alineación y pulido** | Unificación total claro/oscuro (superficies de código, `highlight.js` dual y re-render Mermaid); comboboxes teletransportados a `body` (`fixed z-[9999]` con `:style` objeto); Ajustes multi-proveedor para 14 motores LLM y 6 presets de RAG/Embeddings; alineación de barra superior, pie de página y comandos con `https://github.com/Nayid4/ContextForge.git` entre `/` y `/docs/*`, retirando el selector «Entorno de snippets» por decisión de producto; migración SVG de `/app`, `/login`, `/change-password` y modales. | **Completada** |

---

## 5. Reglas inmutables (qué NO se toca)

- Contratos de `/api/v1`, `/v1`, `/mcp` y la frontera pública `__all__` de `src/shared/contextforge/`.
- Reglas de negocio `BR-01` a `BR-24`, matriz RBAC y ciclo editorial.
- Ninguna URL se mueve sin redirección `301` y test automatizado.
- Cero emojis en código, plantillas, README y documentación.
- Colores desde tokens semánticos (`tokens.css`), soporte completo claro/oscuro y `prefers-reduced-motion`.
