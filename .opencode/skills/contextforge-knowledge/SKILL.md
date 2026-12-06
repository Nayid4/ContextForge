---
name: contextforge-knowledge
description: Use when auditing, generating, querying, synchronizing, or closing documentation gaps for any software project directly against ContextForge (DB-only Markdown, zero local .md files), preserving human-authored documents and minimizing LLM token consumption.
---

# Skill: ContextForge Knowledge — Documentacion Viva e Incremental en Base de Datos (v1.0.0)

Evolucion de `project-knowledge` diseñada para proyectos con logica de negocio compleja conectados a **ContextForge**. Todo el Markdown reside exclusivamente en la base de datos de ContextForge (`books` + `document_versions`); esta skill **nunca escribe archivos `.md` locales en el repositorio**.

---

## 1. Disparadores y Modos de Operacion

Todos los modos aceptan `--dry-run` (plan + estimacion de tokens sin escribir) y `--max-tokens N`.

| Modo | Comando CLI | Cuando usarlo | Consumo LLM |
| :--- | :--- | :--- | :---: |
| **`check`** | `python scripts/cli.py check [--dry-run]` | Pre-PR y CI: detecta documentos faltantes o con `source_hash` desfasado y comenta el PR. Nunca escribe en ContextForge. | **0 tokens** |
| **`bootstrap`** | `python scripts/cli.py bootstrap --plan` / `bootstrap --module <m> --max-tokens N` | Auditoria AS-IS del repositorio: detecta stack una sola vez en `.contextforge/map.yaml`, prioriza faltantes y genera solo lo que falta. | Acotado |
| **`sync`** | `python scripts/cli.py sync [--module <m>] [--max-tokens N]` | Post-merge en `main`: sincroniza unicamente modulos cuyo `source_hash` cambio, parcheando bloques gestionados. | Minimo / 0 |
| **`query`** | `python scripts/cli.py query "<pregunta>"` | Consulta jerarquica L0 (estructura) -> L1 (arquitectura) -> L2 (busqueda puntual). Cita siempre `[doc_path §Seccion]`. | Bajo |
| **`update-doc`** | `python scripts/cli.py update-doc --path <ruta>` | Actualizacion dirigida de un documento respetando `If-Match` y propiedad manual. | Acotado |
| **`close-gaps`** | `python scripts/cli.py close-gaps [--limit 10]` | Lee preguntas sin respuesta abiertas ordenadas por recurrencia y las contrasta contra el codigo fuente. | Acotado |

---

## 2. Configuracion, Autenticacion y Ejemplo MCP

### Variables de entorno (nunca commitear credenciales)
```bash
export CONTEXTFORGE_URL="https://docs.miempresa.com"
export CONTEXTFORGE_PROJECT_SLUG="pagos-core"
# Preferido: clave cf_live_* con role_scope=Curator y allowed_projects=["pagos-core"] (una clave por proyecto)
export CONTEXTFORGE_API_KEY="cf_live_xxxxxxxxxxxxxxxxxxxxxxxx"

# Alternativa opcional JWT (solo si no se usa cf_live_*; en AUTH_MODE=local no se requieren credenciales)
# export CONTEXTFORGE_TOKEN="<jwt>"
# export CONTEXTFORGE_BOT_EMAIL="doc-bot@miempresa.com"
# export CONTEXTFORGE_BOT_PASSWORD="<secreto>"
```

### Ejemplo de conexion MCP (para consultas L0/L2 en modo `query`)
```json
{
  "mcpServers": {
    "contextforge": {
      "url": "https://docs.miempresa.com/mcp/sse",
      "headers": {
        "X-API-Key": "${CONTEXTFORGE_API_KEY}"
      }
    }
  }
}
```

> **Regla de canales:** En `query` se intenta MCP primero (documentos publicados) con fallback automatico a REST. En `check`, `bootstrap`, `sync`, `update-doc` y `close-gaps` se usa **siempre REST como Curator** porque MCP solo muestra `published` y ocultaria borradores en curso.
> **Minimo privilegio:** `scripts/client.py` **no implementa ningun metodo de borrado (`DELETE`) ni de publicacion directa (`PATCH /state -> published`)**.

---

## 3. Superficie de Endpoints REST y Herramientas MCP

| Operacion | Canal | Ruta / Tool | Notas de Contrato |
| :--- | :---: | :--- | :--- |
| Listar docs + metadatos | REST | `GET /api/v1/documents?project=&page=&page_size=100` | Incluye `etag`, `content_hash`, `tags`, `status`, `metadata` (ver borradores como Curator). |
| Leer detalle + ETag | REST | `GET /api/v1/documents/detail?path=&project=` | Se llama **solo** si el modulo cambio. |
| Crear documento | REST | `POST /api/v1/documents` | Enviar **siempre** `status` y `tags` explicitos + `metadata` de procedencia. |
| Actualizar borrador / determinista | REST | `PUT /api/v1/documents` + `If-Match: <etag>` | Reenviar siempre `tags` completos (omitirlos los borra). `409 concurrent_modification` si diverge. |
| Proponer cambio sobre publicado | REST | `POST /api/v1/documents/draft-revision` + `If-Match: <etag>` | Preserva `published_version` y RAG vivo (BR-04); conserva `tags` si no se envian. |
| Registrar revisado sin cambios | REST | `PATCH /api/v1/documents/metadata` | Actualiza `books.metadata_json` **sin crear version ni reindexar RAG**. |
| Buscar contexto RAG | REST | `GET /api/v1/rag/search?q=&project=&top_k=&include_drafts=` | `include_drafts=true` solo para roles con `WRITE_DOCUMENT`. |
| Vacios documentales | REST | `GET /api/v1/projects/{slug}/knowledge-gaps?status=open` y `POST .../report` | Ordenados por `occurrences DESC`. |
| Lectura MCP (solo publicados) | MCP | `list_project_structure`, `search_project_context`, `get_document_full` | Ignoran borradores incluso autenticado como Curator. |

---

## 4. Deteccion de Stack, Estado de Sincronizacion y Separacion de Hashes

1. **Perfil de stack (`.contextforge/map.yaml`, seccion `stack`):** reutiliza `project-docs/project-spec.json`/`yaml` de `technical-audit` si existe y detecta manifiestos (`pyproject.toml`, `requirements.txt`, `package.json`, `*.csproj`, `pom.xml`, `build.gradle*`, `composer.json`, `go.mod`, `alembic.ini`, `prisma/schema.prisma`, `openapi.json`/`yaml`). Se detecta **una sola vez** y solo se refresca con `--refresh-stack`.
2. **Registro de extractores:** Python con `ast` (biblioteca estandar); TypeScript/JavaScript, C#, Java, PHP, Go y Prisma con extractores ligeros por expresiones regulares; `tree-sitter` estrictamente opcional. Cobertura ORM/migraciones: SQLAlchemy+Alembic, Django, EF Core, JPA, Prisma, TypeORM y Laravel. Cualquier stack sin extractor dedicado usa fallback regex, marca `Por confirmar` y aparece listado en el reporte.
3. **Separacion estricta de hashes:**
   - `metadata.source_hash`: SHA-256 **exclusivo del contenido de las fuentes mapeadas** (normalizado LF).
   - `metadata.skill_version`: version de la skill/plantilla/prompt por separado.
   - Cambiar `skill_version` **nunca** marca documentos como desactualizados (`check` lo muestra como `INFO_SKILL`); solo se regenera con `--force-skill-upgrade --max-tokens N`.
4. **Sin etiqueta `stale`:** la obsolescencia se calcula al vuelo comparando `source_hash` en `check`; nunca se mutan etiquetas para marcar obsolescencia.
5. **Caché local (`.contextforge/cache.json`):** ignorado en `.gitignore`; solo acelera, nunca es fuente de verdad.

---

## 5. Tabla de Decision por Estado Editorial (Obligatoria)

| Estado Remoto | Condicion | Accion Exacta |
| :--- | :--- | :--- |
| No existe | Determinista con `deterministic_auto_publish: true` | `POST /documents` con `status="published"`, `tags=["auto-generated","source:<mod>"]`, `metadata`. |
| No existe | Narrativa (o determinista conservador) | Si `open_drafts < max_open_drafts`: `POST /documents` con `status="in_review"`. Si alcanza tope: `skip_max_drafts`. |
| Existe sin `auto-generated` | Documento manual del equipo | **Nunca sobrescribir.** Solo leer como contexto; reportar `knowledge-gap` (o `draft-revision` solo con `--propose-manual-revision`). |
| Existe en `draft` o `in_review` con `auto-generated` | Contenido normalizado cambio | `PUT /documents` con `If-Match` sobre ese mismo borrador (sin duplicar borradores). |
| Existe en `published`, narrativa con `auto-generated` | Contenido normalizado cambio | Si `open_drafts < max_open_drafts`: `POST /documents/draft-revision` con `If-Match`. Si alcanza tope: `skip_max_drafts`. |
| Existe en `published`, determinista y `deterministic_auto_publish: true` | Contenido normalizado cambio | `PUT /documents` con `If-Match` (reescribe solo si el contenido normalizado cambio). |
| Cualquier existente con `auto-generated` | Contenido normalizado **sin cambios** | **`PATCH /documents/metadata`** (0 versiones nuevas, 0 reindexado RAG). |

---

## 6. Reglas de Ahorro de Tokens, Bloques Gestionados, Mermaid y Seguridad

- **Granularidad por capacidad de negocio (`map.yaml`):** agrupa por dominio/feature (`src/domain/<cap>`, `src/application/<cap>`, `features/<cap>`, `*_router.py`) en `capabilities/<cap>.md` respetando `max_files_per_doc` (default `40`, dividiendo en partes si se supera); los documentos por capa quedan exclusivamente para arquitectura macro (`engineering/01-architecture-and-patterns.md`).
- **Contabilidad de tokens transparente:** distingue siempre `estimado` (desglosado en `diff`, `skel`, `doc`, `out`; en `sync` usa el `git diff` acotado y no el modulo entero) de `medido_llm` (`0` si solo corrio el extractor determinista).
- **Ritmo de escritura del cliente:** `CONTEXTFORGE_MAX_WRITES_PER_MINUTE` (default `20` escrituras/min) y respeto automatico del header `Retry-After` ante `429 Too Many Requests`.
- **Bloques gestionados:** parchear exclusivamente dentro de `<!-- cf:auto:start id=<bloque> -->` y `<!-- cf:auto:end -->`. Todo contenido fuera de los marcadores pertenece al equipo humano.
- **Tope `max_open_drafts`:** configurable por proyecto en `.contextforge/map.yaml` (default `10`). Toda corrida termina con un **Resumen para Aprobacion** (documento, accion, motivo y enlace directo `/docs/view/<path>?project=<slug>`).
- **Concurrencia (`409 concurrent_modification`):** releer 1 vez, re-aplicar bloques gestionados sobre la nueva version; si vuelve a fallar o no se puede fusionar, saltar y reportar (nunca forzar).
- **Evidencia y trazabilidad:** cada afirmacion referencia `ruta:linea`; si no existe en codigo, escribir `Por confirmar`, asignar responsable y no publicar.
- **Sintaxis Mermaid estricta (heredada de `project-knowledge`):** IDs alfanumericos sin guiones (`nodeApi`), etiquetas entre comillas dobles (`nodeApi["API REST"]`), geometria semantica (`[]` servicio, `([])` actor, `[()]` BD, `{}` decision, `{{}}` middleware) y **cero emojis Unicode**.
- **Escaneo obligatorio de secretos (`secrets_scanner.py`):** redacta claves (`cf_live_`, `sk-`, `ghp_`, `AKIA`, `AIza`), JWTs, llaves PEM, DSNs con credenciales y valores de `.env` a `[REDACTED:<TIPO>]` antes de cualquier llamada LLM o HTTP.

---

## 7. Diseno Documentado (Pospuesto): Autenticacion STDIO para futura tool MCP `upsert_draft_document`

La herramienta MCP `upsert_draft_document` queda pospuesta. Cuando se habilite, el transporte STDIO (`FastMCP.run(transport="stdio")`) —que hoy no autentica— debe resolverse asi:
1. En `AUTH_MODE=enterprise_rbac`, `FastMCP.run("stdio")` debe leer `CONTEXTFORGE_API_KEY` o `CONTEXTFORGE_TOKEN` desde el entorno del proceso hijo al iniciar (fail-closed: abortar arranque o rechazar toda llamada con JSON-RPC `-32001 Unauthorized` si falta).
2. Resolver una sola vez (o revalidar en `tools/call`) el `AuthPrincipal` mediante el mismo verificador SHA-256/JWT de `resolve_principal_from_headers`.
3. En cada `tools/call` para `upsert_draft_document`, exigir `enforce_project_permission(principal, PermissionAction.WRITE_DOCUMENT, project_slug, container)` y aplicar `_enforce_api_key_write_rate_limit`, restringiendo el estado exclusivamente a `draft` o `draft-revision` (nunca `published` ni `DELETE`).
4. En `AUTH_MODE=local`, restringir STDIO al usuario local de la maquina (`local-admin`) sin exponerlo por red.

---

## 8. Checklist de Auditoria Final

- [ ] Cero archivos `.md` creados o modificados en disco en el repositorio.
- [ ] Cero documentos manuales (sin `auto-generated`) sobrescritos.
- [ ] Cero secretos enviados en payloads (`secrets_scanner.py` ejecutado).
- [ ] Todos los `POST`/`PUT` llevan `status` y `tags` explicitos; `PUT` y `draft-revision` llevan `If-Match`.
- [ ] `source_hash` calculado solo sobre fuentes; cambios de `skill_version` no disparan regeneracion automatica.
- [ ] Resumen para aprobacion emitido con enlace directo a cada documento tocado.
