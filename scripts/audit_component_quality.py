"""Automated quality audit for ContextForge reusable component (src/shared/contextforge/).

Verifies every architectural invariant declared in docs/02-arquitectura-y-diseno.md:
1. Every source module has <= 300 lines (Modularity / ISO 25010).
2. Zero third-party imports (100% Python standard library, ADR-002).
3. Public __all__ exposes zero _internal symbols (ADR-001).
4. Zero NotImplementedError stubs in concrete implementations (LSP).
5. Zero if/elif type-switching chains >= 4 branches (OCP).
"""

from __future__ import annotations

import ast
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
PKG_DIR = ROOT / "src" / "shared" / "contextforge"
MAX_LINES_PER_FILE = 300


def main() -> int:
    sys.path.insert(0, str(ROOT / "src" / "shared"))
    import contextforge  # noqa: PLC0415

    errors: list[str] = []
    stdlib = sys.stdlib_module_names
    files = sorted(PKG_DIR.rglob("*.py"))

    print(f"Auditing {len(files)} source files in {PKG_DIR.relative_to(ROOT)} ...")
    for path in files:
        rel = path.relative_to(ROOT)
        text = path.read_text(encoding="utf-8")
        line_count = len(text.splitlines())
        status = "OK" if line_count <= MAX_LINES_PER_FILE else "FAIL"
        print(f"  [{status}] {str(rel):58s} {line_count:3d} lines")
        if line_count > MAX_LINES_PER_FILE:
            errors.append(f"{rel}: {line_count} lines exceeds max {MAX_LINES_PER_FILE}")

        tree = ast.parse(text)
        for node in ast.walk(tree):
            if isinstance(node, (ast.Import, ast.ImportFrom)):
                mods = (
                    [alias.name.split(".")[0] for alias in node.names]
                    if isinstance(node, ast.Import)
                    else ([node.module.split(".")[0]] if node.module else [])
                )
                for mod in mods:
                    if mod not in stdlib and mod != "contextforge":
                        errors.append(f"{rel}:{node.lineno}: forbidden third-party import '{mod}'")
            if isinstance(node, ast.Raise) and isinstance(node.exc, ast.Call):
                if isinstance(node.exc.func, ast.Name) and node.exc.func.id == "NotImplementedError":
                    errors.append(f"{rel}:{node.lineno}: NotImplementedError stub violates LSP")
            if isinstance(node, ast.If):
                branches, cur = 1, node
                while len(cur.orelse) == 1 and isinstance(cur.orelse[0], ast.If):
                    branches += 1
                    cur = cur.orelse[0]
                if branches >= 4:
                    errors.append(f"{rel}:{node.lineno}: {branches}-branch if/elif chain")

    leaked = [name for name in contextforge.__all__ if name.startswith("_") and name != "__version__"]
    for name in contextforge.__all__:
        obj = getattr(contextforge, name, None)
        mod_name = getattr(obj, "__module__", "")
        if isinstance(mod_name, str) and mod_name.startswith("contextforge._internal"):
            leaked.append(f"{name} ({mod_name})")
    if leaked:
        errors.append(f"__all__ leaks internal symbols: {leaked}")

    if errors:
        print("\nAUDIT FAILED:")
        for err in errors:
            print(f"  - {err}")
        return 1

    print(
        f"\nAUDIT PASSED: {len(files)} files <= {MAX_LINES_PER_FILE} lines, "
        f"0 third-party imports, 0 __all__ leaks ({len(contextforge.__all__)} public symbols), "
        "0 LSP stubs, 0 if/elif chains."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
