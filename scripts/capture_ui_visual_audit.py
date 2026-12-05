"""Automated Visual Audit Script for ContextForge UI/UX (light/dark x desktop/mobile via Chrome CDP).

Usage:
    python scripts/capture_ui_visual_audit.py --out-dir ./artifacts/ui_audit
"""

from __future__ import annotations

import argparse
import asyncio
import base64
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
_OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}))

DEFAULT_VIEWS: list[tuple[str, str]] = [
    ("landing", "/"),
    ("home_app", "/app"),
    ("docs_index", "/docs"),
    ("docs_quickstart", "/docs/empezar/quickstart-paquete-python"),
    ("biblioteca", "/docs/browser"),
    ("preguntar", "/chat"),
    ("agentes", "/agents"),
    ("conectar", "/docs/integration-guide"),
    ("proyecto", "/projects"),
    ("ajustes", "/settings"),
]

DEFAULT_VIEWPORTS: list[tuple[str, int, int]] = [
    ("desktop", 1440, 900),
    ("mobile", 390, 844),
]

THEMES: tuple[str, str] = ("light", "dark")


def _find_chrome_executable() -> str:
    candidates = [
        os.getenv("CHROME_BIN", ""),
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
        shutil.which("google-chrome") or "",
        shutil.which("chromium") or "",
        shutil.which("chromium-browser") or "",
    ]
    for path in candidates:
        if path and Path(path).exists():
            return path
    raise RuntimeError("No se encontró Chrome/Chromium/Edge. Define CHROME_BIN.")


def _wait_http(url: str, timeout: float = 20.0) -> None:
    deadline = time.time() + timeout
    while time.time() < deadline:
        try:
            with _OPENER.open(url, timeout=2) as resp:
                if resp.status == 200:
                    return
        except Exception:
            time.sleep(0.25)
    raise RuntimeError(f"Timeout esperando {url}")


async def _cdp_call(ws: object, seq: list[int], method: str, params: dict[str, object] | None = None) -> dict[str, object]:
    seq[0] += 1
    cid = seq[0]
    await ws.send(json.dumps({"id": cid, "method": method, "params": params or {}}))  # type: ignore[attr-defined]
    while True:
        data = json.loads(await ws.recv())  # type: ignore[attr-defined]
        if data.get("id") == cid:
            if "error" in data:
                raise RuntimeError(f"CDP error ({method}): {data['error']}")
            return dict(data.get("result") or {})


async def _capture(out_dir: Path, base_url: str, cdp_port: int, views: list[tuple[str, str]]) -> dict[str, object]:
    import websockets  # noqa: PLC0415

    out_dir.mkdir(parents=True, exist_ok=True)
    with _OPENER.open(f"http://127.0.0.1:{cdp_port}/json/list", timeout=5) as resp:
        targets = json.loads(resp.read().decode("utf-8"))
    target = next((t for t in targets if t.get("type") == "page" and "webSocketDebuggerUrl" in t), None)
    if target is None:
        raise RuntimeError("No hay pestaña activa en CDP.")

    seq = [0]
    captured = 0
    async with websockets.connect(target["webSocketDebuggerUrl"], proxy=None, max_size=50 * 1024 * 1024) as ws:
        await _cdp_call(ws, seq, "Page.enable")
        await _cdp_call(ws, seq, "Runtime.enable")

        # Verify theme persistence across landing -> /app -> /docs
        await _cdp_call(ws, seq, "Page.navigate", {"url": f"{base_url}/"})
        await asyncio.sleep(0.8)
        await _cdp_call(ws, seq, "Runtime.evaluate", {"expression": "window.CFTheme && window.CFTheme.set('dark')"})
        await _cdp_call(ws, seq, "Page.navigate", {"url": f"{base_url}/docs"})
        await asyncio.sleep(0.8)
        persist_res = await _cdp_call(
            ws,
            seq,
            "Runtime.evaluate",
            {
                "expression": "JSON.stringify({dt: document.documentElement.getAttribute('data-theme'), cls: document.documentElement.classList.contains('dark')})",
                "returnByValue": True,
            },
        )
        theme_check = json.loads(str((persist_res.get("result") or {}).get("value", "{}")))  # type: ignore[union-attr]

        for name, route in views:
            for vp_name, width, height in DEFAULT_VIEWPORTS:
                await _cdp_call(
                    ws,
                    seq,
                    "Emulation.setDeviceMetricsOverride",
                    {"width": width, "height": height, "deviceScaleFactor": 1, "mobile": vp_name == "mobile"},
                )
                for theme in THEMES:
                    await _cdp_call(ws, seq, "Page.navigate", {"url": f"{base_url}{route}"})
                    await asyncio.sleep(0.75)
                    await _cdp_call(ws, seq, "Runtime.evaluate", {"expression": f"window.CFTheme && window.CFTheme.set('{theme}')"})
                    await asyncio.sleep(0.25)
                    shot = await _cdp_call(ws, seq, "Page.captureScreenshot", {"format": "png"})
                    (out_dir / f"{name}_{vp_name}_{theme}.png").write_bytes(base64.b64decode(str(shot["data"])))
                    captured += 1
    return {"captured": captured, "theme_persistence_dark": theme_check, "out_dir": str(out_dir)}


def run_visual_audit(out_dir: Path, views: list[tuple[str, str]] | None = None, app_port: int = 8021, cdp_port: int = 9231) -> dict[str, object]:
    chrome_exe = _find_chrome_executable()
    tmp_root = Path(tempfile.mkdtemp(prefix="cf_visual_audit_"))
    tmp_db = (tmp_root / "audit.db").as_posix()
    env = os.environ.copy()
    env["PYTHONPATH"] = str(ROOT / "src")
    env["AUTH_MODE"] = "local"
    env["DATABASE_URL"] = f"sqlite+aiosqlite:///{tmp_db}"

    server = subprocess.Popen(
        [
            sys.executable,
            "-c",
            f"import asyncio, uvicorn; from infrastructure.di import get_container; from main import app; asyncio.run(get_container().initialize_runtime()); uvicorn.run(app, host='127.0.0.1', port={app_port}, lifespan='off', log_level='warning')",
        ],
        cwd=str(ROOT),
        env=env,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    chrome = subprocess.Popen(
        [
            chrome_exe,
            "--headless=new",
            "--disable-gpu",
            "--no-sandbox",
            "--no-proxy-server",
            f"--remote-debugging-port={cdp_port}",
            f"--user-data-dir={tmp_root / 'chrome_profile'}",
            "about:blank",
        ],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    try:
        base_url = f"http://127.0.0.1:{app_port}"
        _wait_http(f"{base_url}/health", timeout=20.0)
        _wait_http(f"http://127.0.0.1:{cdp_port}/json/version", timeout=15.0)
        return asyncio.run(_capture(out_dir, base_url, cdp_port, views or DEFAULT_VIEWS))
    finally:
        for proc in (chrome, server):
            proc.terminate()
            try:
                proc.wait(timeout=5)
            except Exception:
                proc.kill()


def main() -> None:
    parser = argparse.ArgumentParser(description="Capture light/dark desktop/mobile UI audit screenshots.")
    parser.add_argument("--out-dir", default=str(ROOT / "artifacts" / "ui_visual_audit"))
    parser.add_argument("--views", nargs="*", help="Optional subset of view names (e.g. landing home_app docs_index)")
    args = parser.parse_args()
    selected = DEFAULT_VIEWS
    if args.views:
        allowed = set(args.views)
        selected = [v for v in DEFAULT_VIEWS if v[0] in allowed]
    summary = run_visual_audit(Path(args.out_dir), views=selected)
    print(json.dumps(summary, ensure_ascii=False))


if __name__ == "__main__":
    main()
