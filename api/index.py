"""Vercel Serverless entrypoint (Fluid compute / Python runtime): exposes the FastAPI ASGI app as `app`.

Vercel routes every request here through the rewrite in vercel.json. The src/ layout is added to sys.path so the
existing Clean Architecture packages (application, domain, infrastructure, presentation) import unchanged.
"""

from __future__ import annotations

from pathlib import Path
import sys

_SRC = Path(__file__).resolve().parent.parent / "src"
if str(_SRC) not in sys.path:
    sys.path.insert(0, str(_SRC))

from main import app  # noqa: E402  (sys.path must be prepared first)

__all__ = ["app"]
