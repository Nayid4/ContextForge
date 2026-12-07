"""Punto de entrada STDIO portable (Windows, Linux y macOS) para ejecutar el servidor MCP de ContextForge localmente."""

from __future__ import annotations

from pathlib import Path
import sys

_ROOT = Path(__file__).resolve().parent
_SRC_DIR = _ROOT / "src"
for _path in (str(_SRC_DIR), str(_SRC_DIR / "shared")):
    if _path not in sys.path:
        sys.path.insert(0, _path)

from presentation.mcp.server import mcp_server  # noqa: E402

if __name__ == "__main__":
    mcp_server.run(transport="stdio")
