#!/usr/bin/env python3
"""Small stdlib-only installer for the contextforge-knowledge skill into a target repository.

Copies `.opencode/skills/contextforge-knowledge/` into the target repo's skill directory,
creates an initial `.contextforge/map.yaml` (if missing), and ensures `.contextforge/cache.json`
is ignored in `.gitignore`. Supports `--dry-run` without touching disk.

Usage:
    python scripts/install_skill.py --target /path/to/repo --platform agents --dry-run
    python scripts/install_skill.py --target /path/to/repo --platform agents --project pagos-core
"""

from __future__ import annotations

import argparse
from dataclasses import dataclass
from pathlib import Path
import re
import shutil

ROOT = Path(__file__).resolve().parent.parent
SKILL_NAME = "contextforge-knowledge"
SOURCE_SKILL_DIR = ROOT / ".opencode" / "skills" / SKILL_NAME

PLATFORM_DIRS: dict[str, tuple[str, ...]] = {
    "agents": (".agents", "skills", SKILL_NAME),
    "opencode": (".opencode", "skills", SKILL_NAME),
    "github": (".github", "skills", SKILL_NAME),
}

GITIGNORE_ENTRY = ".contextforge/cache.json"


@dataclass(frozen=True)
class InstallAction:
    kind: str  # COPY | CREATE | APPEND | SKIP
    path: Path
    detail: str


def _slugify(name: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", name.strip().lower()).strip("-")
    return slug or "default"


def _initial_map_yaml(project_slug: str) -> str:
    return (
        "# Configuracion inicial generada por scripts/install_skill.py\n"
        "# Ejecuta `bootstrap --plan` para detectar el stack y poblar los modulos por capacidad.\n"
        "version: 1\n"
        f"project_slug: {project_slug}\n"
        "max_open_drafts: 10\n"
        "max_files_per_doc: 40\n"
        "deterministic_auto_publish: false\n"
        "stack: {}\n"
        "modules: []\n"
    )


def _ignore_pycache(_dir: str, names: list[str]) -> set[str]:
    return {n for n in names if n == "__pycache__" or n.endswith(".pyc")}


def install_skill(
    target_repo: Path,
    *,
    platform: str = "agents",
    project_slug: str | None = None,
    dry_run: bool = False,
    force: bool = False,
    source_dir: Path = SOURCE_SKILL_DIR,
) -> list[InstallAction]:
    """Installs contextforge-knowledge into target_repo and returns the list of actions taken/planned."""
    if not source_dir.is_dir():
        raise FileNotFoundError(f"No se encontro la skill fuente en {source_dir}")

    target = target_repo.resolve()
    if not target.is_dir():
        raise FileNotFoundError(f"El repositorio destino no existe o no es directorio: {target}")

    platforms = list(PLATFORM_DIRS.keys()) if platform == "all" else [platform]
    actions: list[InstallAction] = []

    for plat in platforms:
        if plat not in PLATFORM_DIRS:
            raise ValueError(f"Plataforma no soportada: {plat}")
        dest = target.joinpath(*PLATFORM_DIRS[plat])
        if dest.exists() and not force:
            actions.append(InstallAction("SKIP", dest, "ya existe (usa --force para sobrescribir)"))
        else:
            actions.append(InstallAction("COPY", dest, f"copiar desde {source_dir.relative_to(ROOT) if source_dir.is_relative_to(ROOT) else source_dir}"))
            if not dry_run:
                if dest.exists():
                    shutil.rmtree(dest)
                dest.parent.mkdir(parents=True, exist_ok=True)
                shutil.copytree(source_dir, dest, ignore=_ignore_pycache)

    map_path = target / ".contextforge" / "map.yaml"
    slug = _slugify(project_slug or target.name)
    if map_path.exists():
        actions.append(InstallAction("SKIP", map_path, "ya existe (conservado intacto)"))
    else:
        actions.append(InstallAction("CREATE", map_path, f"crear mapa inicial para project_slug='{slug}'"))
        if not dry_run:
            map_path.parent.mkdir(parents=True, exist_ok=True)
            map_path.write_text(_initial_map_yaml(slug), encoding="utf-8")

    gitignore_path = target / ".gitignore"
    existing_lines: list[str] = []
    if gitignore_path.is_file():
        existing_lines = [line.strip() for line in gitignore_path.read_text(encoding="utf-8").splitlines()]
    if GITIGNORE_ENTRY in existing_lines:
        actions.append(InstallAction("SKIP", gitignore_path, f"ya contiene '{GITIGNORE_ENTRY}'"))
    else:
        kind = "APPEND" if gitignore_path.is_file() else "CREATE"
        actions.append(InstallAction(kind, gitignore_path, f"agregar '{GITIGNORE_ENTRY}'"))
        if not dry_run:
            prev = gitignore_path.read_text(encoding="utf-8") if gitignore_path.is_file() else ""
            sep = "" if (not prev or prev.endswith("\n")) else "\n"
            gitignore_path.write_text(f"{prev}{sep}{GITIGNORE_ENTRY}\n", encoding="utf-8")

    return actions


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--target", required=True, type=Path, help="Ruta del repositorio destino.")
    parser.add_argument(
        "--platform",
        choices=("agents", "opencode", "github", "all"),
        default="agents",
        help="Carpeta de skills destino (default: agents -> .agents/skills/).",
    )
    parser.add_argument("--project", default=None, help="Slug de proyecto para .contextforge/map.yaml.")
    parser.add_argument("--dry-run", action="store_true", help="Muestra las acciones sin escribir archivos.")
    parser.add_argument("--force", action="store_true", help="Sobrescribe la carpeta de la skill si ya existe.")
    args = parser.parse_args()

    actions = install_skill(
        args.target,
        platform=args.platform,
        project_slug=args.project,
        dry_run=args.dry_run,
        force=args.force,
    )
    prefix = "[DRY-RUN] " if args.dry_run else ""
    for act in actions:
        print(f"{prefix}[{act.kind}] {act.path} — {act.detail}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
