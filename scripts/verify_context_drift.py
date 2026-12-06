"""Automated CI Anti-Drift Verifier: ensures Context.md stays 100% aligned with live SQLAlchemy ORM, FastAPI routes & RBAC."""

from __future__ import annotations

from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parent.parent
SRC_DIR = ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))


def verify_context_drift() -> list[str]:
    """Returns a list of drift violations (empty list means 100% aligned)."""
    errors: list[str] = []
    context_path = ROOT / "Context.md"
    if not context_path.exists():
        return ["Context.md no existe en la raíz del proyecto."]

    text = context_path.read_text(encoding="utf-8")

    # 1. Introspect live SQLAlchemy ORM tables (source of truth)
    from infrastructure.persistence.models import Base  # noqa: PLC0415

    live_tables = sorted(Base.metadata.tables.keys())
    table_count = len(live_tables)

    if f"{table_count} modelos ORM" not in text:
        errors.append(f"Context.md §4 no declara el conteo exacto de '{table_count} modelos ORM'.")
    if f"{table_count} Tablas Reales SQLAlchemy" not in text:
        errors.append(f"Context.md §10 no declara el conteo exacto de '{table_count} Tablas Reales SQLAlchemy'.")

    er_match = re.search(r"```mermaid\s+erDiagram(.*?)```", text, flags=re.DOTALL)
    if not er_match:
        errors.append("No se encontró el bloque Mermaid erDiagram en Context.md §10.")
    else:
        er_block = er_match.group(1)
        for tbl in live_tables:
            if not re.search(rf"\b{re.escape(tbl)}\s*\{{", er_block):
                errors.append(f"Tabla ORM '{tbl}' falta en el diagrama ER de Context.md §10.")
        # Verify critical schema columns added in Bloques 1-4 are explicitly documented in ER
        required_er_columns = [
            "sovereign_only",
            "published_version",
            "last_synced_hash",
            "sync_status",
            "visibility",
            "daily_quota_requests",
            "allowed_agents_csv",
            "last_used_at",
            "agent_id",
            "agent_version",
            "author_id",
            "model_name",
            "tokens_used",
            "retrieved_chunk_ids_json",
            "must_change_password",
            "egress_class",
            "secret_encrypted",
            "steward_user_id",
            "review_interval_days",
            "last_reviewed_at",
            "assigned_to",
            "ignored_reason",
            "resolved_by_doc_path",
            "metadata_json",
        ]
        for col in required_er_columns:
            if not re.search(rf"\b{re.escape(col)}\b", er_block):
                errors.append(f"Columna ORM crítica '{col}' falta en el diagrama ER de Context.md §10.")

    # 2. Verify Class Diagram reflects hardened domain APIs (no obsolete denylist names)
    class_match = re.search(r"```mermaid\s+classDiagram(.*?)```", text, flags=re.DOTALL)
    if not class_match:
        errors.append("No se encontró el bloque Mermaid classDiagram en Context.md §9.")
    else:
        cls_block = class_match.group(1)
        for symbol in (
            "ALLOWED_FLAGS_BY_BINARY",
            "validate_citations",
            "QueryRewriterPolicy",
            "classify_egress",
            "IEmbeddingProviderPort",
        ):
            if symbol not in cls_block:
                errors.append(f"Símbolo de dominio '{symbol}' falta en el diagrama de clases (§9).")

    # 3. Forbid stale/contradictory identifiers anywhere in Context.md
    stale_tokens = [
        ("sovereign_mode", "Usar 'sovereign_only' en lugar de 'sovereign_mode'."),
        ("FORBIDDEN_ARG_TOKENS", "BR-17 usa allowlist positiva (ALLOWED_FLAGS_BY_BINARY), no FORBIDDEN_ARG_TOKENS."),
        ("21 Tablas Reales", "Conteo obsoleto de tablas (debe ser 25)."),
        ("21 modelos ORM", "Conteo obsoleto de modelos ORM (debe ser 25)."),
    ]
    for token, reason in stale_tokens:
        if token in text:
            errors.append(f"Identificador obsoleto encontrado ('{token}'): {reason}")

    # 4. Verify Business Rules BR-01 .. BR-24
    if "BR-01` a `BR-24" not in text:
        errors.append("El encabezado de §8 debe abarcar exactamente `BR-01` a `BR-24`.")
    for idx in range(1, 25):
        code = f"**BR-{idx:02d}**"
        if code not in text:
            errors.append(f"Falta la regla de negocio {code} en §8.")

    # 5. Verify Section 15 strictly follows the editorial rule (ONLY unimplemented TO-BE, no 'ya implementado' notes)
    sec15_idx = text.find("## 15.")
    if sec15_idx == -1:
        errors.append("No se encontró la Sección 15 en Context.md.")
    else:
        sec15 = text[sec15_idx:]
        for forbidden in ("ya fueron implementados", "ya están implementados", "ya implementado", "Post-Bloque"):
            if forbidden.lower() in sec15.lower():
                errors.append(f"La Sección 15 viola la regla editorial (contiene nota histórica '{forbidden}'; mover a CHANGELOG.md).")

    # 6. Verify live FastAPI route groups & RBAC roles appear in Context.md
    from domain.users import UserRole  # noqa: PLC0415
    from main import app  # noqa: PLC0415

    live_paths = set(app.openapi().get("paths", {}).keys())
    expected_routes = [
        "/v1/models",
        "/v1/chat/completions",
        "/api/v1/widget/session",
        "/api/v1/projects/{slug}/agents",
        "/api/v1/projects/{slug}/feedback",
        "/api/v1/projects/{slug}/knowledge-gaps",
        "/api/v1/projects/{slug}/webhooks",
        "/api/v1/projects/{slug}/export",
        "/api/v1/projects/import",
        "/metrics",
    ]
    for route in expected_routes:
        if route not in live_paths:
            errors.append(f"Ruta esperada '{route}' no existe en FastAPI app.routes.")
        if route not in text:
            errors.append(f"Ruta viva '{route}' no está documentada en Context.md §13.")

    for role in UserRole:
        if f"`{role.value}`" not in text:
            errors.append(f"Rol RBAC '{role.value}' no aparece en la matriz de permisos (§8.1).")

    # 7. Verify published Product Docs stay 100% aligned with live MCP server & contextforge-knowledge skill
    from presentation.mcp.server import mcp_server  # noqa: PLC0415
    from presentation.web.features.product_docs.content import find_page  # noqa: PLC0415

    mcp_page = find_page("referencia", "herramientas-mcp")
    if mcp_page is None:
        errors.append("Falta la página /docs/referencia/herramientas-mcp en product_docs/content.py.")
    else:
        mcp_blob = " ".join(
            [mcp_page.summary, mcp_page.goal]
            + [b.body + " " + " ".join(" ".join(r) for r in b.table_rows) for b in mcp_page.blocks]
        )
        for meta in mcp_server.list_tools_metadata():
            tool_name = str(meta["name"])
            if tool_name not in mcp_blob:
                errors.append(f"Herramienta MCP viva '{tool_name}' falta en /docs/referencia/herramientas-mcp.")

    skill_page = find_page("guias", "documentar-con-la-skill")
    skill_cli = ROOT / ".opencode" / "skills" / "contextforge-knowledge" / "scripts" / "cli.py"
    if skill_page is None:
        errors.append("Falta la página /docs/guias/documentar-con-la-skill en product_docs/content.py.")
    elif skill_cli.is_file():
        cli_src = skill_cli.read_text(encoding="utf-8")
        live_modes = re.findall(r'sub\.add_parser\(\s*"([a-z-]+)"', cli_src)
        skill_blob = " ".join(
            [skill_page.summary, skill_page.goal]
            + [b.body + " " + " ".join(" ".join(r) for r in b.table_rows) for b in skill_page.blocks]
        )
        for mode in live_modes:
            if mode not in skill_blob:
                errors.append(f"Modo vivo de la skill '{mode}' (cli.py) falta en /docs/guias/documentar-con-la-skill.")

    # 8. Forbid contradictory/stale tokens across README.md, Context.md and product_docs/content.py
    docs_content_path = ROOT / "src" / "presentation" / "web" / "features" / "product_docs" / "content.py"
    readme_path = ROOT / "README.md"
    for label, path in (("README.md", readme_path), ("Context.md", context_path), ("product_docs/content.py", docs_content_path)):
        if not path.is_file():
            continue
        blob = path.read_text(encoding="utf-8")
        for token, reason in (
            (".windsurfrules", "AgentRulesExporter solo soporta CLAUDE.md, .cursorrules y AGENTS.md."),
            ("/api/v1/api-keys", "La ruta real es /api/v1/auth/api-keys."),
            ("/docs/start", "Las subrutas reales de /docs son /docs/empezar, /docs/guias, /docs/referencia y /docs/conceptos."),
            ("ChromaDB", "ChromaDB no está en pyproject.toml ni en la arquitectura actual."),
        ):
            if token in blob:
                errors.append(f"Contradicción encontrada en {label} ('{token}'): {reason}")

    # 9. Verify RATE_LIMIT_WRITE_PER_MINUTE single source of truth (EnvironmentOptions) across env & docs
    from infrastructure.options.environment_options import EnvironmentOptions  # noqa: PLC0415

    default_write_rpm = int(EnvironmentOptions.rate_limit_write_per_minute)
    env_example_path = ROOT / ".env.example"
    if env_example_path.is_file():
        env_txt = env_example_path.read_text(encoding="utf-8")
        expected_env_line = f"RATE_LIMIT_WRITE_PER_MINUTE={default_write_rpm}"
        if expected_env_line not in env_txt:
            errors.append(f".env.example debe declarar '{expected_env_line}' (fuente única: EnvironmentOptions).")
    if f"`RATE_LIMIT_WRITE_PER_MINUTE` (default `{default_write_rpm}`/min" not in text:
        errors.append(
            f"Context.md debe declarar RATE_LIMIT_WRITE_PER_MINUTE default {default_write_rpm}/min (fuente única: EnvironmentOptions)."
        )
    if readme_path.is_file() and f"RATE_LIMIT_WRITE_PER_MINUTE={default_write_rpm}" not in readme_path.read_text(encoding="utf-8"):
        errors.append(
            f"README.md debe declarar RATE_LIMIT_WRITE_PER_MINUTE={default_write_rpm} (fuente única: EnvironmentOptions)."
        )
    widget_page = find_page("referencia", "widget-errores-rbac")
    if widget_page is None or f"RATE_LIMIT_WRITE_PER_MINUTE ({default_write_rpm} por defecto" not in " ".join(b.body for b in widget_page.blocks):
        errors.append(
            f"/docs/referencia/widget-errores-rbac debe reflejar RATE_LIMIT_WRITE_PER_MINUTE ({default_write_rpm} por defecto)."
        )

    # 10. Verify landing terminal skill samples match live fixture output, SKILL.md version & hygiene rules
    scripts_dir = str(ROOT / "scripts")
    if scripts_dir not in sys.path:
        sys.path.insert(0, scripts_dir)
    from capture_literal_skill_outputs import verify_published_snippets  # noqa: PLC0415

    errors.extend(verify_published_snippets())

    return errors


def main() -> int:
    errs = verify_context_drift()
    if errs:
        print(f"DRIFT DETECTED ({len(errs)} issues):")
        for e in errs:
            print(f"  - {e}")
        return 1
    print(
        "OK: Context.md, README.md y /docs están 100% alineados con ORM (25 tablas), rutas FastAPI, "
        "BR-01..BR-24, RBAC, herramientas MCP y modos de contextforge-knowledge."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
