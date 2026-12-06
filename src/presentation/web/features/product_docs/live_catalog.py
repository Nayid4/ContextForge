"""Live introspection helpers for Product Docs: builds MCP tools & skill modes tables straight from source."""

from __future__ import annotations

import re
from pathlib import Path


def build_mcp_tools_table() -> tuple[tuple[str, ...], ...]:
    """Introspects src/presentation/mcp/server.py via list_tools_metadata() to guarantee zero drift."""
    from presentation.mcp.server import mcp_server  # noqa: PLC0415

    rows: list[tuple[str, ...]] = []
    for meta in mcp_server.list_tools_metadata():
        name = str(meta["name"])
        props = dict((meta.get("inputSchema") or {}).get("properties") or {})
        params = ", ".join(
            f"{p_name}={p_spec['default']!r}" if "default" in p_spec else p_name
            for p_name, p_spec in props.items()
        )
        first_line = str(meta.get("description") or "").strip().splitlines()[0].strip()
        rows.append((f"{name}({params})", "Solo lectura", "Solo publicados", first_line))
    return tuple(rows)


_FALLBACK_SKILL_MODES: tuple[tuple[str, ...], ...] = (
    ("check", "python scripts/cli.py check [--dry-run]", "Pre-PR y CI: detecta faltantes o cambios en source_hash sin escribir.", "0 tokens"),
    ("bootstrap", "python scripts/cli.py bootstrap --plan | --module <m> --max-tokens N", "Auditoria inicial: detecta stack en .contextforge/map.yaml y genera solo faltantes.", "Acotado"),
    ("sync", "python scripts/cli.py sync [--module <m>] [--max-tokens N]", "Post-merge en main: actualiza solo modulos cuyo source_hash cambio.", "Minimo / 0"),
    ("query", 'python scripts/cli.py query "<pregunta>"', "Consulta jerarquica L0 -> L1 -> L2 citando [doc_path].", "Bajo"),
    ("update-doc", "python scripts/cli.py update-doc --path <ruta>", "Actualizacion puntual respetando If-Match y documentos manuales.", "Acotado"),
    ("close-gaps", "python scripts/cli.py close-gaps [--limit 10]", "Prioriza preguntas sin respuesta abiertas contra el codigo fuente.", "Acotado"),
)


def get_default_write_rate_limit() -> int:
    """Single source of truth for RATE_LIMIT_WRITE_PER_MINUTE from EnvironmentOptions."""
    from infrastructure.options.environment_options import EnvironmentOptions  # noqa: PLC0415

    return int(EnvironmentOptions.rate_limit_write_per_minute)


def get_skill_version() -> str:
    """Reads the declared version (e.g. 'v1.0.0') from .opencode/skills/contextforge-knowledge/SKILL.md."""
    root = Path(__file__).resolve().parents[5]
    skill_md = root / ".opencode" / "skills" / "contextforge-knowledge" / "SKILL.md"
    if not skill_md.is_file():
        return "v1.0.0"
    for line in skill_md.read_text(encoding="utf-8").splitlines()[:15]:
        m = re.search(r"\((v\d+\.\d+\.\d+)\)", line)
        if m:
            return m.group(1)
    return "v1.0.0"


def build_skill_modes_table() -> tuple[tuple[str, ...], ...]:
    """Reads the canonical mode table from .opencode/skills/contextforge-knowledge/SKILL.md when available."""
    root = Path(__file__).resolve().parents[5]
    skill_md = root / ".opencode" / "skills" / "contextforge-knowledge" / "SKILL.md"
    if not skill_md.is_file():
        return _FALLBACK_SKILL_MODES

    rows: list[tuple[str, ...]] = []
    for line in skill_md.read_text(encoding="utf-8").splitlines():
        m = re.match(r"^\|\s*\*\*`([a-z-]+)`\*\*\s*\|\s*`([^`]+)`\s*\|\s*([^|]+)\|\s*\*{0,2}([^|*]+)\*{0,2}\s*\|$", line.strip())
        if m:
            rows.append((m.group(1).strip(), m.group(2).strip(), m.group(3).strip(), m.group(4).strip()))
    return tuple(rows) if len(rows) >= 6 else _FALLBACK_SKILL_MODES
