"""Stack-aware skeleton extractors (Python AST + regex registry + optional tree-sitter) and 0-token deterministic doc generators."""

from __future__ import annotations

import ast
from dataclasses import dataclass, field
import importlib.util
import json
from pathlib import Path
import re
from typing import Any, Callable
import urllib.request

from secrets_scanner import scan_and_redact
from stack_detector import StackProfile


@dataclass(frozen=True)
class FileSkeleton:
    path: str
    language: str
    classes: tuple[str, ...] = ()
    functions: tuple[str, ...] = ()
    enums: tuple[str, ...] = ()
    routes: tuple[str, ...] = ()
    orm_models: tuple[str, ...] = ()
    business_rules: tuple[str, ...] = ()
    uncovered_stack: bool = False


ExtractorFn = Callable[[Path, str], FileSkeleton]

_BR_RE = re.compile(r"\bBR-[A-Z0-9_-]{1,24}\b")
_ROUTE_RE = re.compile(
    r"""(?:@(?:router|app)\.(?:get|post|put|patch|delete)|@(?:Get|Post|Put|Patch|Delete)Mapping|\[Http(?:Get|Post|Put|Patch|Delete)|Route::(?:get|post|put|patch|delete))\s*\(\s*['"]([^'"]+)['"]""",
    re.IGNORECASE,
)


def has_tree_sitter() -> bool:
    """Checks whether optional tree-sitter dependency is installed without imposing it."""
    return importlib.util.find_spec("tree_sitter") is not None


def _extract_python_ast(path: Path, rel_path: str) -> FileSkeleton:
    raw = path.read_text(encoding="utf-8", errors="replace")
    classes: list[str] = []
    functions: list[str] = []
    enums: list[str] = []
    orm_models: list[str] = []
    routes = sorted(set(_ROUTE_RE.findall(raw)))
    rules = sorted(set(_BR_RE.findall(raw)))
    try:
        tree = ast.parse(raw)
        for node in tree.body:
            if isinstance(node, ast.ClassDef):
                bases = [ast.unparse(b) for b in node.bases] if hasattr(ast, "unparse") else []
                sig = f"{node.name}({', '.join(bases)}) L{node.lineno}" if bases else f"{node.name} L{node.lineno}"
                classes.append(sig)
                if any("Enum" in b for b in bases):
                    enums.append(node.name)
                if any(b.endswith(("Base", "Model", "DeclarativeBase")) for b in bases):
                    orm_models.append(f"{node.name} ({rel_path}:{node.lineno})")
                for item in node.body:
                    if isinstance(item, (ast.FunctionDef, ast.AsyncFunctionDef)) and not item.name.startswith("__"):
                        args = ", ".join(a.arg for a in item.args.args if a.arg != "self")
                        functions.append(f"{node.name}.{item.name}({args}) L{item.lineno}")
            elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                args = ", ".join(a.arg for a in node.args.args)
                functions.append(f"{node.name}({args}) L{node.lineno}")
    except SyntaxError:
        pass
    return FileSkeleton(
        path=rel_path,
        language="python",
        classes=tuple(classes),
        functions=tuple(functions[:60]),
        enums=tuple(enums),
        routes=tuple(routes),
        orm_models=tuple(orm_models),
        business_rules=tuple(rules),
    )


def _extract_ts_js_regex(path: Path, rel_path: str) -> FileSkeleton:
    raw = path.read_text(encoding="utf-8", errors="replace")
    classes = [f"{m.group(1)} L{raw[:m.start()].count(chr(10))+1}" for m in re.finditer(r"\bclass\s+([A-Za-z_]\w*)", raw)]
    enums = [m.group(1) for m in re.finditer(r"\benum\s+([A-Za-z_]\w*)", raw)]
    funcs = [
        f"{m.group(1)} L{raw[:m.start()].count(chr(10))+1}"
        for m in re.finditer(r"\b(?:async\s+)?function\s+([A-Za-z_]\w*)\s*\(", raw)
    ]
    orms = [
        f"{m.group(1)} ({rel_path})"
        for m in re.finditer(r"@Entity\([^)]*\)\s*(?:export\s+)?class\s+([A-Za-z_]\w*)", raw, re.DOTALL)
    ]
    return FileSkeleton(
        path=rel_path,
        language="typescript" if path.suffix in (".ts", ".tsx") else "javascript",
        classes=tuple(classes),
        functions=tuple(funcs[:60]),
        enums=tuple(enums),
        routes=tuple(sorted(set(_ROUTE_RE.findall(raw)))),
        orm_models=tuple(orms),
        business_rules=tuple(sorted(set(_BR_RE.findall(raw)))),
    )


def _extract_csharp_regex(path: Path, rel_path: str) -> FileSkeleton:
    raw = path.read_text(encoding="utf-8", errors="replace")
    classes = [f"{m.group(1)} L{raw[:m.start()].count(chr(10))+1}" for m in re.finditer(r"\b(?:class|record|interface)\s+([A-Za-z_]\w*)", raw)]
    enums = [m.group(1) for m in re.finditer(r"\benum\s+([A-Za-z_]\w*)", raw)]
    orms = [f"{m.group(1)} ({rel_path})" for m in re.finditer(r"DbSet<([A-Za-z_]\w*)>", raw)]
    funcs = [
        f"{m.group(1)} L{raw[:m.start()].count(chr(10))+1}"
        for m in re.finditer(r"\b(?:public|internal)\s+(?:async\s+)?[A-Za-z0-9_<>,\?\s]+\s+([A-Za-z_]\w*)\s*\(", raw)
    ]
    return FileSkeleton(
        path=rel_path,
        language="csharp",
        classes=tuple(classes),
        functions=tuple(funcs[:60]),
        enums=tuple(enums),
        routes=tuple(sorted(set(_ROUTE_RE.findall(raw)))),
        orm_models=tuple(orms),
        business_rules=tuple(sorted(set(_BR_RE.findall(raw)))),
    )


def _extract_java_regex(path: Path, rel_path: str) -> FileSkeleton:
    raw = path.read_text(encoding="utf-8", errors="replace")
    classes = [f"{m.group(1)} L{raw[:m.start()].count(chr(10))+1}" for m in re.finditer(r"\b(?:class|interface|record)\s+([A-Za-z_]\w*)", raw)]
    enums = [m.group(1) for m in re.finditer(r"\benum\s+([A-Za-z_]\w*)", raw)]
    orms = [f"{m.group(1)} ({rel_path})" for m in re.finditer(r"@Entity[\s\S]{0,120}?class\s+([A-Za-z_]\w*)", raw)]
    funcs = [
        f"{m.group(1)} L{raw[:m.start()].count(chr(10))+1}"
        for m in re.finditer(r"\bpublic\s+[A-Za-z0-9_<>,\s]+\s+([A-Za-z_]\w*)\s*\(", raw)
    ]
    return FileSkeleton(
        path=rel_path,
        language="java",
        classes=tuple(classes),
        functions=tuple(funcs[:60]),
        enums=tuple(enums),
        routes=tuple(sorted(set(_ROUTE_RE.findall(raw)))),
        orm_models=tuple(orms),
        business_rules=tuple(sorted(set(_BR_RE.findall(raw)))),
    )


def _extract_php_regex(path: Path, rel_path: str) -> FileSkeleton:
    raw = path.read_text(encoding="utf-8", errors="replace")
    classes = [f"{m.group(1)} L{raw[:m.start()].count(chr(10))+1}" for m in re.finditer(r"\bclass\s+([A-Za-z_]\w*)", raw)]
    enums = [m.group(1) for m in re.finditer(r"\benum\s+([A-Za-z_]\w*)", raw)]
    orms = [f"{m.group(1)} ({rel_path})" for m in re.finditer(r"\bclass\s+([A-Za-z_]\w*)\s+extends\s+(?:Model|Authenticatable)", raw)]
    funcs = [f"{m.group(1)} L{raw[:m.start()].count(chr(10))+1}" for m in re.finditer(r"\bfunction\s+([A-Za-z_]\w*)\s*\(", raw)]
    return FileSkeleton(
        path=rel_path,
        language="php",
        classes=tuple(classes),
        functions=tuple(funcs[:60]),
        enums=tuple(enums),
        routes=tuple(sorted(set(_ROUTE_RE.findall(raw)))),
        orm_models=tuple(orms),
        business_rules=tuple(sorted(set(_BR_RE.findall(raw)))),
    )


def _extract_go_regex(path: Path, rel_path: str) -> FileSkeleton:
    raw = path.read_text(encoding="utf-8", errors="replace")
    classes = [f"{m.group(1)} L{raw[:m.start()].count(chr(10))+1}" for m in re.finditer(r"\btype\s+([A-Za-z_]\w*)\s+(?:struct|interface)", raw)]
    funcs = [f"{m.group(1)} L{raw[:m.start()].count(chr(10))+1}" for m in re.finditer(r"\bfunc\s+(?:\([^)]+\)\s*)?([A-Za-z_]\w*)\s*\(", raw)]
    return FileSkeleton(
        path=rel_path,
        language="go",
        classes=tuple(classes),
        functions=tuple(funcs[:60]),
        business_rules=tuple(sorted(set(_BR_RE.findall(raw)))),
    )


def _extract_prisma_regex(path: Path, rel_path: str) -> FileSkeleton:
    raw = path.read_text(encoding="utf-8", errors="replace")
    models = [f"{m.group(1)} ({rel_path})" for m in re.finditer(r"\bmodel\s+([A-Za-z_]\w*)\s*\{", raw)]
    enums = [m.group(1) for m in re.finditer(r"\benum\s+([A-Za-z_]\w*)\s*\{", raw)]
    return FileSkeleton(path=rel_path, language="prisma", orm_models=tuple(models), enums=tuple(enums))


def _extract_generic_fallback(path: Path, rel_path: str) -> FileSkeleton:
    raw = path.read_text(encoding="utf-8", errors="replace")
    classes = [f"{m.group(1)} L{raw[:m.start()].count(chr(10))+1}" for m in re.finditer(r"\b(?:class|struct|type|module)\s+([A-Za-z_]\w*)", raw)]
    funcs = [f"{m.group(1)} L{raw[:m.start()].count(chr(10))+1}" for m in re.finditer(r"\b(?:def|fn|func|function)\s+([A-Za-z_]\w*)\s*\(", raw)]
    return FileSkeleton(
        path=rel_path,
        language=path.suffix.lstrip(".") or "unknown",
        classes=tuple(classes[:40]),
        functions=tuple(funcs[:40]),
        business_rules=tuple(sorted(set(_BR_RE.findall(raw)))),
        uncovered_stack=True,
    )


EXTRACTOR_REGISTRY: dict[str, ExtractorFn] = {
    ".py": _extract_python_ast,
    ".ts": _extract_ts_js_regex,
    ".tsx": _extract_ts_js_regex,
    ".js": _extract_ts_js_regex,
    ".jsx": _extract_ts_js_regex,
    ".cs": _extract_csharp_regex,
    ".java": _extract_java_regex,
    ".php": _extract_php_regex,
    ".go": _extract_go_regex,
    ".prisma": _extract_prisma_regex,
}

SUPPORTED_STACK_LANGUAGES: frozenset[str] = frozenset({"python", "typescript", "javascript", "csharp", "java", "php", "go"})
SUPPORTED_ORMS: frozenset[str] = frozenset({"sqlalchemy", "alembic", "django-orm", "ef-core", "jpa", "prisma", "typeorm", "laravel-eloquent"})


def list_uncovered_stacks(stack: StackProfile) -> list[str]:
    uncovered: list[str] = []
    for lang in stack.languages:
        if lang not in SUPPORTED_STACK_LANGUAGES:
            uncovered.append(f"language:{lang}")
    for orm in stack.orms_and_migrations:
        if orm not in SUPPORTED_ORMS:
            uncovered.append(f"orm:{orm}")
    return sorted(uncovered)


def extract_skeletons_for_files(repo_root: Path, rel_paths: list[str]) -> tuple[list[FileSkeleton], list[str]]:
    skeletons: list[FileSkeleton] = []
    uncovered_exts: set[str] = set()
    for rel in rel_paths:
        full = repo_root / rel
        if not full.is_file():
            continue
        ext = full.suffix.lower()
        extractor = EXTRACTOR_REGISTRY.get(ext, _extract_generic_fallback)
        sk = extractor(full, rel)
        if sk.uncovered_stack and ext not in (".md", ".json", ".yaml", ".yml", ".toml", ".txt", ".example", ".ini"):
            uncovered_exts.add(ext or "no_ext")
        skeletons.append(sk)
    return skeletons, sorted(uncovered_exts)


def extract_env_var_names(repo_root: Path) -> list[str]:
    """Deterministic 0-token extractor: reads ONLY variable names from .env.example (never values)."""
    env_example = repo_root / ".env.example"
    if not env_example.is_file():
        return []
    names: list[str] = []
    for line in env_example.read_text(encoding="utf-8", errors="replace").splitlines():
        st = line.strip()
        if not st or st.startswith("#") or "=" not in st:
            continue
        key = st.split("=", 1)[0].strip()
        if re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", key):
            names.append(key)
    return sorted(set(names))


def extract_openapi_endpoints(repo_root: Path, stack: StackProfile) -> list[str]:
    """Deterministic 0-token OpenAPI/Swagger route extractor (local file or optional configured live URL)."""
    endpoints: list[str] = []
    for rel in stack.openapi_specs:
        full = repo_root / rel
        if not full.is_file():
            continue
        raw = full.read_text(encoding="utf-8", errors="replace")
        if full.suffix.lower() == ".json":
            try:
                spec = json.loads(raw)
                for p, ops in (spec.get("paths") or {}).items():
                    if isinstance(ops, dict):
                        for m in ops:
                            if m.lower() in ("get", "post", "put", "patch", "delete"):
                                endpoints.append(f"{m.upper()} {p} ({rel})")
            except json.JSONDecodeError:
                pass
        else:
            for m in re.finditer(r"^\s{2}(/[^\s:]+):", raw, re.MULTILINE):
                endpoints.append(f"PATH {m.group(1)} ({rel})")

    if not endpoints and stack.openapi_live_url:
        try:
            with urllib.request.urlopen(stack.openapi_live_url, timeout=4) as resp:
                spec = json.loads(resp.read().decode("utf-8"))
                for p, ops in (spec.get("paths") or {}).items():
                    if isinstance(ops, dict):
                        for m in ops:
                            if m.lower() in ("get", "post", "put", "patch", "delete"):
                                endpoints.append(f"{m.upper()} {p} (live-openapi)")
        except Exception:
            pass
    return sorted(set(endpoints))


def render_deterministic_module_block(
    repo_root: Path,
    module_cfg: dict[str, Any],
    source_files: list[str],
    stack: StackProfile,
) -> tuple[str, list[str]]:
    """Generates a deterministic, evidence-traced Markdown block (0 LLM tokens, redacted for secrets)."""
    skeletons, uncovered = extract_skeletons_for_files(repo_root, source_files)
    lines: list[str] = []
    mod_name = str(module_cfg.get("name", "module"))

    lines.append(f"### Inventario Determinista (`{mod_name}`)")
    lines.append(f"- **Archivos fuente analizados:** {len(source_files)}")
    if stack.languages:
        lines.append(f"- **Stack detectado:** lenguajes={', '.join(stack.languages)}; frameworks={', '.join(stack.frameworks) or 'ninguno'}; ORMs={', '.join(stack.orms_and_migrations) or 'ninguno'}")

    classes_all = [(s.path, c) for s in skeletons for c in s.classes]
    if classes_all:
        lines.append("\n#### Clases y Tipos Detectados")
        for fpath, cname in classes_all[:40]:
            lines.append(f"- `{cname}` (`{fpath}`)")

    orms_all = [m for s in skeletons for m in s.orm_models]
    if orms_all:
        lines.append("\n#### Modelos ORM / Esquema")
        for m in sorted(set(orms_all))[:40]:
            lines.append(f"- `{m}`")

    enums_all = [(s.path, e) for s in skeletons for e in s.enums]
    if enums_all:
        lines.append("\n#### Maquinas de Estado / Enums")
        for fpath, e in enums_all[:25]:
            lines.append(f"- `{e}` (`{fpath}`)")

    routes_all = [(s.path, r) for s in skeletons for r in s.routes]
    if routes_all:
        lines.append("\n#### Endpoints Detectados en Codigo")
        for fpath, r in routes_all[:40]:
            lines.append(f"- `{r}` (`{fpath}`)")

    if mod_name == "config_env":
        env_names = extract_env_var_names(repo_root)
        if env_names:
            lines.append("\n#### Variables de Entorno (.env.example — solo nombres)")
            for n in env_names:
                lines.append(f"- `{n}`")

    rules_all = sorted({r for s in skeletons for r in s.business_rules})
    if rules_all:
        lines.append("\n#### Reglas de Negocio Referenciadas (`BR-*`)")
        lines.append("- " + ", ".join(f"`{r}`" for r in rules_all[:50]))

    if uncovered:
        lines.append(
            f"\n> **Por confirmar:** Extensiones sin extractor nativo ({', '.join(uncovered)}). Requiere revision de responsable del modulo."
        )

    raw_md = "\n".join(lines)
    safe_md, _ = scan_and_redact(raw_md)
    return safe_md, uncovered
