"""Stack detection (reusing technical-audit seed if available) and stdlib-only .contextforge/map.yaml persistence."""

from __future__ import annotations

from dataclasses import dataclass, field
import json
from pathlib import Path
import re
from typing import Any

MAP_RELATIVE_PATH = Path(".contextforge") / "map.yaml"
CACHE_RELATIVE_PATH = Path(".contextforge") / "cache.json"

_IGNORE_DIRS: frozenset[str] = frozenset(
    {".git", ".venv", "venv", "node_modules", "__pycache__", "dist", "build", "bin", "obj", "target", ".mypy_cache", ".pytest_cache", "vendor"}
)


@dataclass(frozen=True)
class StackProfile:
    languages: tuple[str, ...] = ()
    frameworks: tuple[str, ...] = ()
    orms_and_migrations: tuple[str, ...] = ()
    openapi_specs: tuple[str, ...] = ()
    openapi_live_url: str = ""
    test_locations: tuple[str, ...] = ()
    manifests: tuple[str, ...] = ()
    technical_audit_seed: str = ""

    def to_dict(self) -> dict[str, Any]:
        return {
            "languages": list(self.languages),
            "frameworks": list(self.frameworks),
            "orms_and_migrations": list(self.orms_and_migrations),
            "openapi_specs": list(self.openapi_specs),
            "openapi_live_url": self.openapi_live_url,
            "test_locations": list(self.test_locations),
            "manifests": list(self.manifests),
            "technical_audit_seed": self.technical_audit_seed,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> StackProfile:
        return cls(
            languages=tuple(str(x) for x in data.get("languages", [])),
            frameworks=tuple(str(x) for x in data.get("frameworks", [])),
            orms_and_migrations=tuple(str(x) for x in data.get("orms_and_migrations", [])),
            openapi_specs=tuple(str(x) for x in data.get("openapi_specs", [])),
            openapi_live_url=str(data.get("openapi_live_url", "") or ""),
            test_locations=tuple(str(x) for x in data.get("test_locations", [])),
            manifests=tuple(str(x) for x in data.get("manifests", [])),
            technical_audit_seed=str(data.get("technical_audit_seed", "") or ""),
        )


def _read_text_safe(path: Path, limit: int = 128_000) -> str:
    try:
        return path.read_text(encoding="utf-8", errors="replace")[:limit]
    except OSError:
        return ""


def _load_technical_audit_seed(repo_root: Path) -> tuple[dict[str, Any], str]:
    """Reuses project-docs/project-spec.json (or project-spec.yaml) produced by technical-audit if present."""
    for candidate in (
        repo_root / "project-docs" / "project-spec.json",
        repo_root / "project-spec.json",
        repo_root / "project-docs" / "project-spec.yaml",
        repo_root / "project-spec.yaml",
    ):
        if not candidate.exists():
            continue
        raw = _read_text_safe(candidate)
        if candidate.suffix == ".json":
            try:
                parsed = json.loads(raw)
                if isinstance(parsed, dict):
                    return parsed, candidate.relative_to(repo_root).as_posix()
            except json.JSONDecodeError:
                pass
        else:
            parsed = parse_simple_yaml(raw)
            if isinstance(parsed, dict) and parsed:
                return parsed, candidate.relative_to(repo_root).as_posix()
    return {}, ""


def _iter_repo_files(repo_root: Path, max_depth: int = 4) -> list[Path]:
    found: list[Path] = []

    def _walk(curr: Path, depth: int) -> None:
        if depth > max_depth:
            return
        try:
            entries = sorted(curr.iterdir(), key=lambda p: p.name)
        except OSError:
            return
        for entry in entries:
            if entry.name in _IGNORE_DIRS or (entry.name.startswith(".") and entry.name not in (".env.example", ".github", ".contextforge")):
                continue
            if entry.is_dir():
                _walk(entry, depth + 1)
            else:
                found.append(entry)

    _walk(repo_root, 0)
    return found


def detect_stack(repo_root: Path) -> StackProfile:
    """Detects languages, frameworks, ORMs/migrations, OpenAPI specs, and test roots using technical-audit seed + manifests."""
    seed, seed_path = _load_technical_audit_seed(repo_root)
    languages: set[str] = set()
    frameworks: set[str] = set()
    orms: set[str] = set()
    openapi_specs: set[str] = set()
    test_locs: set[str] = set()
    manifests: set[str] = set()

    # Seed from technical-audit if present
    rt = seed.get("runtime") if isinstance(seed.get("runtime"), dict) else {}
    if isinstance(rt, dict) and rt.get("language"):
        languages.add(str(rt["language"]).lower())
    st = seed.get("structure") if isinstance(seed.get("structure"), dict) else {}
    if isinstance(st, dict) and st.get("testDir"):
        test_locs.add(str(st["testDir"]).strip("/"))

    files = _iter_repo_files(repo_root, max_depth=4)
    rel_paths = [f.relative_to(repo_root).as_posix() for f in files]

    # 1. Python manifests & frameworks/ORMs
    for name in ("pyproject.toml", "requirements.txt", "setup.py", "Pipfile"):
        p = repo_root / name
        if p.exists():
            manifests.add(name)
            languages.add("python")
            txt = _read_text_safe(p).lower()
            if "fastapi" in txt:
                frameworks.add("fastapi")
            if "django" in txt:
                frameworks.add("django")
                orms.add("django-orm")
            if "flask" in txt:
                frameworks.add("flask")
            if "sqlalchemy" in txt:
                orms.add("sqlalchemy")
            if "alembic" in txt:
                orms.add("alembic")

    if (repo_root / "alembic.ini").exists() or any(rp.startswith("migrations/versions/") for rp in rel_paths):
        manifests.add("alembic.ini" if (repo_root / "alembic.ini").exists() else "migrations/versions")
        orms.add("alembic")
        if "sqlalchemy" not in orms and any("sqlalchemy" in _read_text_safe(repo_root / rp).lower() for rp in rel_paths if rp.endswith("env.py")):
            orms.add("sqlalchemy")
    if (repo_root / "manage.py").exists():
        languages.add("python")
        frameworks.add("django")
        orms.add("django-orm")

    # 2. Node / JS / TS manifests & frameworks/ORMs
    for rp in rel_paths:
        if Path(rp).name == "package.json":
            manifests.add(rp)
            txt = _read_text_safe(repo_root / rp).lower()
            languages.add("typescript" if "typescript" in txt or any(x.endswith(".ts") or x.endswith(".tsx") for x in rel_paths) else "javascript")
            for fw_key, fw_name in (
                ("@nestjs/", "nestjs"),
                ("express", "express"),
                ("next", "nextjs"),
                ("@angular/core", "angular"),
                ("react", "react"),
                ("vue", "vue"),
            ):
                if fw_key in txt:
                    frameworks.add(fw_name)
            if "prisma" in txt:
                orms.add("prisma")
            if "typeorm" in txt:
                orms.add("typeorm")
        elif rp.endswith("schema.prisma"):
            manifests.add(rp)
            orms.add("prisma")

    # 3. .NET / C# / EF Core
    for rp in rel_paths:
        if rp.endswith((".csproj", ".sln")):
            manifests.add(rp)
            languages.add("csharp")
            txt = _read_text_safe(repo_root / rp).lower()
            if "microsoft.aspnetcore" in txt or "sdk.web" in txt:
                frameworks.add("aspnet-core")
            if "entityframeworkcore" in txt or "entityframework" in txt:
                orms.add("ef-core")

    # 4. Java / Kotlin / Spring / JPA
    for rp in rel_paths:
        if Path(rp).name in ("pom.xml", "build.gradle", "build.gradle.kts"):
            manifests.add(rp)
            languages.add("kotlin" if rp.endswith(".kts") else "java")
            txt = _read_text_safe(repo_root / rp).lower()
            if "spring-boot" in txt or "springframework" in txt:
                frameworks.add("spring-boot")
            if "spring-boot-starter-data-jpa" in txt or "jakarta.persistence" in txt or "hibernate" in txt:
                orms.add("jpa")

    # 5. PHP / Laravel
    for rp in rel_paths:
        if Path(rp).name == "composer.json":
            manifests.add(rp)
            languages.add("php")
            txt = _read_text_safe(repo_root / rp).lower()
            if "laravel/framework" in txt:
                frameworks.add("laravel")
                orms.add("laravel-eloquent")
    if (repo_root / "artisan").exists():
        languages.add("php")
        frameworks.add("laravel")
        orms.add("laravel-eloquent")

    # 6. Go / Rust fallback detection
    if (repo_root / "go.mod").exists():
        manifests.add("go.mod")
        languages.add("go")
    if (repo_root / "Cargo.toml").exists():
        manifests.add("Cargo.toml")
        languages.add("rust")

    # 7. OpenAPI / Swagger discovery
    for rp in rel_paths:
        low = Path(rp).name.lower()
        if low in ("openapi.json", "openapi.yaml", "openapi.yml", "swagger.json", "swagger.yaml", "swagger.yml"):
            openapi_specs.add(rp)

    # 8. Test directory discovery
    for candidate in ("tests", "test", "__tests__", "spec", "src/test"):
        if (repo_root / candidate).is_dir():
            test_locs.add(candidate)

    # Fallback language detection by extension if no manifests matched
    if not languages:
        ext_map = {".py": "python", ".ts": "typescript", ".js": "javascript", ".cs": "csharp", ".java": "java", ".php": "php", ".go": "go", ".rb": "ruby"}
        for rp in rel_paths:
            suf = Path(rp).suffix.lower()
            if suf in ext_map:
                languages.add(ext_map[suf])

    return StackProfile(
        languages=tuple(sorted(languages)),
        frameworks=tuple(sorted(frameworks)),
        orms_and_migrations=tuple(sorted(orms)),
        openapi_specs=tuple(sorted(openapi_specs)),
        test_locations=tuple(sorted(test_locs)),
        manifests=tuple(sorted(manifests)),
        technical_audit_seed=seed_path,
    )


def _scalar_to_yaml(val: Any) -> str:
    if val is None:
        return "null"
    if isinstance(val, bool):
        return "true" if val else "false"
    if isinstance(val, (int, float)):
        return str(val)
    s = str(val)
    if s == "" or any(ch in s for ch in (":", "#", "[", "]", "{", "}", ",", "\n", '"', "'")) or s.lower() in ("true", "false", "null"):
        return json.dumps(s, ensure_ascii=False)
    return s


def dump_simple_yaml(data: Any, indent: int = 0) -> str:
    """Renders clean, human-readable YAML using stdlib only (no PyYAML dependency)."""
    pad = " " * indent
    if isinstance(data, dict):
        lines: list[str] = []
        for k, v in data.items():
            if isinstance(v, (dict, list)) and v:
                lines.append(f"{pad}{k}:")
                lines.append(dump_simple_yaml(v, indent + 2))
            elif isinstance(v, list):
                lines.append(f"{pad}{k}: []")
            elif isinstance(v, dict):
                lines.append(f"{pad}{k}: {{}}")
            else:
                lines.append(f"{pad}{k}: {_scalar_to_yaml(v)}")
        return "\n".join(lines)
    if isinstance(data, list):
        lines = []
        for item in data:
            if isinstance(item, dict) and item:
                first = True
                for k, v in item.items():
                    prefix = f"{pad}- " if first else f"{pad}  "
                    first = False
                    if isinstance(v, (dict, list)) and v:
                        lines.append(f"{prefix}{k}:")
                        lines.append(dump_simple_yaml(v, indent + 4))
                    elif isinstance(v, list):
                        lines.append(f"{prefix}{k}: []")
                    elif isinstance(v, dict):
                        lines.append(f"{prefix}{k}: {{}}")
                    else:
                        lines.append(f"{prefix}{k}: {_scalar_to_yaml(v)}")
            else:
                lines.append(f"{pad}- {_scalar_to_yaml(item)}")
        return "\n".join(lines)
    return f"{pad}{_scalar_to_yaml(data)}"


def _parse_scalar(raw: str) -> Any:
    s = raw.strip()
    if not s or s == "null" or s == "~":
        return None
    if s == "true":
        return True
    if s == "false":
        return False
    if s == "[]":
        return []
    if s == "{}":
        return {}
    if (s.startswith('"') and s.endswith('"')) or (s.startswith("[") and s.endswith("]")) or (s.startswith("{") and s.endswith("}")):
        try:
            return json.loads(s)
        except json.JSONDecodeError:
            pass
    if s.startswith("'") and s.endswith("'"):
        return s[1:-1]
    if re.fullmatch(r"-?\d+", s):
        return int(s)
    return s


def parse_simple_yaml(text: str) -> dict[str, Any]:
    """Parses JSON or the clean YAML subset generated by dump_simple_yaml (stdlib-only)."""
    stripped = text.strip()
    if not stripped:
        return {}
    if stripped.startswith("{"):
        parsed = json.loads(stripped)
        return parsed if isinstance(parsed, dict) else {}

    lines = [
        ln
        for ln in text.replace("\r\n", "\n").split("\n")
        if ln.strip() and not ln.lstrip().startswith("#")
    ]

    def _parse_block(idx: int, min_indent: int) -> tuple[Any, int]:
        if idx >= len(lines):
            return {}, idx
        cur_indent = len(lines[idx]) - len(lines[idx].lstrip(" "))
        is_list = lines[idx].lstrip(" ").startswith("- ")
        if is_list:
            arr: list[Any] = []
            while idx < len(lines):
                ind = len(lines[idx]) - len(lines[idx].lstrip(" "))
                s = lines[idx].lstrip(" ")
                if ind < min_indent or not s.startswith("- "):
                    break
                rest = s[2:].strip()
                if ":" in rest and not rest.startswith(('"', "'")):
                    key, _, val_part = rest.partition(":")
                    item: dict[str, Any] = {}
                    val_part = val_part.strip()
                    idx += 1
                    if val_part:
                        item[key.strip()] = _parse_scalar(val_part)
                    else:
                        child, idx = _parse_block(idx, ind + 4)
                        item[key.strip()] = child
                    while idx < len(lines):
                        n_ind = len(lines[idx]) - len(lines[idx].lstrip(" "))
                        ns = lines[idx].lstrip(" ")
                        if n_ind <= ind or ns.startswith("- "):
                            break
                        nk, _, nv = ns.partition(":")
                        nv = nv.strip()
                        idx += 1
                        if nv:
                            item[nk.strip()] = _parse_scalar(nv)
                        else:
                            child, idx = _parse_block(idx, n_ind + 2)
                            item[nk.strip()] = child
                    arr.append(item)
                else:
                    arr.append(_parse_scalar(rest))
                    idx += 1
            return arr, idx

        obj: dict[str, Any] = {}
        while idx < len(lines):
            ind = len(lines[idx]) - len(lines[idx].lstrip(" "))
            s = lines[idx].lstrip(" ")
            if ind < min_indent or ind < cur_indent or s.startswith("- "):
                break
            key, _, val_part = s.partition(":")
            val_part = val_part.strip()
            idx += 1
            if val_part:
                obj[key.strip()] = _parse_scalar(val_part)
            else:
                if idx < len(lines) and (len(lines[idx]) - len(lines[idx].lstrip(" "))) > ind:
                    child, idx = _parse_block(idx, ind + 2)
                    obj[key.strip()] = child
                else:
                    obj[key.strip()] = {}
        return obj, idx

    result, _ = _parse_block(0, 0)
    return result if isinstance(result, dict) else {}


_CAPABILITY_IGNORED_DIRS: frozenset[str] = frozenset(
    {"common", "ports", "shared", "static", "assets", "utils", "helpers", "types", "interfaces", "base", "__pycache__"}
)


def _discover_capability_sources(repo_root: Path, max_files_per_doc: int) -> list[dict[str, Any]]:
    """Groups source files by business capability/bounded context across layers, splitting if > max_files_per_doc."""
    cap_dirs: dict[str, list[str]] = {}
    layer_roots = (
        repo_root / "src" / "domain",
        repo_root / "src" / "application",
        repo_root / "src" / "presentation" / "web" / "features",
        repo_root / "src" / "features",
        repo_root / "src" / "modules",
        repo_root / "features",
        repo_root / "modules",
    )
    for root in layer_roots:
        if not root.is_dir():
            continue
        for child in sorted(root.iterdir(), key=lambda p: p.name):
            if not child.is_dir() or child.name.startswith((".", "_")) or child.name.lower() in _CAPABILITY_IGNORED_DIRS:
                continue
            cap = child.name.lower()
            rel_glob = f"{child.relative_to(repo_root).as_posix()}/**/*"
            cap_dirs.setdefault(cap, []).append(rel_glob)

    # Attach matching API router files (e.g., documents_router.py -> capability 'documents')
    api_v1 = repo_root / "src" / "presentation" / "api" / "v1"
    if api_v1.is_dir():
        for pyf in sorted(api_v1.glob("*_router.py"), key=lambda p: p.name):
            stem = pyf.stem.replace("_router", "").lower()
            for cap in cap_dirs:
                if stem == cap or stem.startswith(cap + "_") or cap.startswith(stem):
                    rel_file = pyf.relative_to(repo_root).as_posix()
                    if rel_file not in cap_dirs[cap]:
                        cap_dirs[cap].append(rel_file)

    # Also detect standalone reusable packages under src/shared/<pkg>
    shared_dir = repo_root / "src" / "shared"
    if shared_dir.is_dir():
        for child in sorted(shared_dir.iterdir(), key=lambda p: p.name):
            if child.is_dir() and not child.name.startswith((".", "_")) and child.name not in _IGNORE_DIRS:
                cap = child.name.lower()
                cap_dirs.setdefault(cap, []).append(f"{child.relative_to(repo_root).as_posix()}/**/*")

    modules: list[dict[str, Any]] = []
    for cap in sorted(cap_dirs):
        globs = cap_dirs[cap]
        # Count matched concrete files to enforce max_files_per_doc granularity cap
        matched_files: list[str] = []
        for g in globs:
            direct = repo_root / g
            if direct.is_file():
                matched_files.append(g)
            else:
                for p in sorted(repo_root.glob(g)):
                    if p.is_file() and not any(part in _IGNORE_DIRS for part in p.relative_to(repo_root).parts):
                        matched_files.append(p.relative_to(repo_root).as_posix())
        matched_files = sorted(set(matched_files))
        if not matched_files:
            continue

        if len(matched_files) <= max_files_per_doc:
            modules.append(
                {
                    "name": cap,
                    "doc_path": f"capabilities/{cap}.md",
                    "title": f"Capacidad de Negocio: {cap.replace('_', ' ').title()}",
                    "module_name": cap,
                    "kind": "narrative",
                    "deterministic_auto_publish": False,
                    "deep_module_pack": False,
                    "sources": globs,
                }
            )
        else:
            # Split cleanly into chunks bounded by max_files_per_doc
            total_parts = (len(matched_files) + max_files_per_doc - 1) // max_files_per_doc
            for idx in range(total_parts):
                chunk = matched_files[idx * max_files_per_doc : (idx + 1) * max_files_per_doc]
                part_no = idx + 1
                modules.append(
                    {
                        "name": f"{cap}_part{part_no}",
                        "doc_path": f"capabilities/{cap}-part{part_no}.md",
                        "title": f"Capacidad de Negocio: {cap.replace('_', ' ').title()} (Parte {part_no}/{total_parts})",
                        "module_name": cap,
                        "kind": "narrative",
                        "deterministic_auto_publish": False,
                        "deep_module_pack": False,
                        "sources": chunk,
                    }
                )
    return modules


def build_default_map(
    repo_root: Path,
    stack: StackProfile,
    project_slug: str,
    *,
    max_files_per_doc: int = 40,
) -> dict[str, Any]:
    """Builds .contextforge/map.yaml grouped by business capability (capped by max_files_per_doc) + macro architecture docs."""
    modules = _discover_capability_sources(repo_root, max_files_per_doc=max(5, int(max_files_per_doc)))

    # Macro architectural & deterministic documents (layers belong strictly to architecture)
    modules.extend(
        [
            {
                "name": "architecture_overview",
                "doc_path": "engineering/01-architecture-and-patterns.md",
                "title": "Arquitectura Macro y Patrones",
                "module_name": "engineering",
                "kind": "narrative",
                "deterministic_auto_publish": False,
                "deep_module_pack": False,
                "sources": ["src/main.py", "src/infrastructure/di/**/*", "src/domain/common/**/*", "src/application/common/**/*"],
            },
            {
                "name": "config_env",
                "doc_path": "engineering/08-config-and-deployment.md",
                "title": "Configuracion y Despliegue",
                "module_name": "engineering",
                "kind": "deterministic",
                "deterministic_auto_publish": True,
                "deep_module_pack": False,
                "sources": [".env.example", "Dockerfile", "docker-compose.yml", "pyproject.toml", "package.json"],
            },
            {
                "name": "data_model",
                "doc_path": "engineering/03-data-model-and-dictionary.md",
                "title": "Diccionario y Modelo de Datos",
                "module_name": "engineering",
                "kind": "deterministic",
                "deterministic_auto_publish": True,
                "deep_module_pack": False,
                "sources": ["migrations/versions/*.py", "prisma/**/*", "src/infrastructure/persistence/models/*.py"],
            },
            {
                "name": "business_rules",
                "doc_path": "engineering/06-business-rules.md",
                "title": "Catalogo de Reglas de Negocio",
                "module_name": "engineering",
                "kind": "deterministic",
                "deterministic_auto_publish": False,
                "deep_module_pack": False,
                "sources": ["Context.md", "src/domain/**/*policies*.py", "src/domain/**/*rules*.py"],
            },
        ]
    )

    return {
        "project_slug": project_slug,
        "max_open_drafts": 10,
        "max_files_per_doc": max(5, int(max_files_per_doc)),
        "max_writes_per_minute": 20,
        "ignore_globs": [
            "**/*.lock",
            "**/package-lock.json",
            "**/yarn.lock",
            "**/pnpm-lock.yaml",
            "**/poetry.lock",
            "**/*.png",
            "**/*.jpg",
            "**/*.svg",
            "**/*.ico",
            "**/*.map",
            "**/__pycache__/**",
            "**/.venv/**",
            "**/node_modules/**",
        ],
        "stack": stack.to_dict(),
        "modules": modules,
    }


def load_or_init_map(
    repo_root: Path,
    project_slug: str,
    *,
    refresh_stack: bool = False,
    write_if_missing: bool = False,
) -> tuple[dict[str, Any], StackProfile]:
    """Loads .contextforge/map.yaml (detecting stack once if absent; refreshing ONLY when refresh_stack=True)."""
    map_path = repo_root / MAP_RELATIVE_PATH
    if map_path.exists():
        cfg = parse_simple_yaml(_read_text_safe(map_path, limit=512_000))
        if refresh_stack or not isinstance(cfg.get("stack"), dict) or not cfg["stack"]:
            stack = detect_stack(repo_root)
            cfg["stack"] = stack.to_dict()
            if write_if_missing:
                save_map(repo_root, cfg)
        else:
            stack = StackProfile.from_dict(cfg["stack"])
        cfg.setdefault("project_slug", project_slug)
        cfg.setdefault("max_open_drafts", 10)
        return cfg, stack

    stack = detect_stack(repo_root)
    cfg = build_default_map(repo_root, stack, project_slug)
    if write_if_missing:
        save_map(repo_root, cfg)
    return cfg, stack


def save_map(repo_root: Path, cfg: dict[str, Any]) -> Path:
    map_path = repo_root / MAP_RELATIVE_PATH
    map_path.parent.mkdir(parents=True, exist_ok=True)
    header = "# ContextForge Knowledge Map — versionado en Git (stack detectado una vez; refrescar con --refresh-stack)\n"
    map_path.write_text(header + dump_simple_yaml(cfg) + "\n", encoding="utf-8")
    return map_path
