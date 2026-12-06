#!/usr/bin/env python3
"""Generates, sanitizes and verifies literal CLI outputs of contextforge-knowledge for the landing page.

Usage:
    python scripts/capture_literal_skill_outputs.py           # print captured literal outputs + hygiene scan
    python scripts/capture_literal_skill_outputs.py --write   # refresh content_snippets.py (with skill version & date)
    python scripts/capture_literal_skill_outputs.py --check   # fail (exit 1) if published snippets drift or leak data
"""

from __future__ import annotations

import argparse
from datetime import date
import getpass
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import threading

ROOT = Path(__file__).resolve().parent.parent
SKILL_MD = ROOT / ".opencode" / "skills" / "contextforge-knowledge" / "SKILL.md"
SKILL_CLI = ROOT / ".agents" / "skills" / "contextforge-knowledge" / "scripts" / "cli.py"
SNIPPETS_FILE = ROOT / "src" / "presentation" / "web" / "features" / "landing" / "content_snippets.py"

FIXTURE_PROJECT_SLUG = "pagos-core"
FIXTURE_FILES: dict[str, str] = {
    "pyproject.toml": (
        '[project]\nname = "pagos-core"\nversion = "1.0.0"\n'
        'dependencies = ["fastapi>=0.115", "sqlalchemy>=2.0", "alembic>=1.14"]\n'
    ),
    ".env.example": "DATABASE_URL=postgresql+asyncpg://user:pass@localhost/pagos\nWEBHOOK_MAX_RETRIES=3\n",
    "alembic.ini": "[alembic]\nscript_location = migrations\n",
    "src/domain/payments/service.py": (
        '"""Payment settlement domain rules."""\n'
        "MAX_SETTLEMENT_RETRIES = 3\n\n"
        "def settle_payment(amount_cents: int, currency: str = 'USD') -> dict[str, object]:\n"
        "    if amount_cents <= 0:\n"
        "        raise ValueError('amount_cents must be positive')\n"
        "    return {'status': 'settled', 'amount_cents': amount_cents, 'currency': currency}\n"
    ),
    "src/domain/webhooks/dispatcher.py": (
        '"""HMAC-SHA256 webhook dispatcher with exponential backoff."""\n'
        "MAX_RETRIES = 3\n\n"
        "def compute_backoff_seconds(attempt: int) -> int:\n"
        "    return 2 ** max(0, attempt)\n"
    ),
    "src/api/payments_router.py": (
        '"""FastAPI payments endpoints."""\n'
        "from fastapi import APIRouter\n\n"
        "router = APIRouter(prefix='/api/v1/payments')\n\n"
        "@router.post('/settle')\n"
        "async def settle_endpoint() -> dict[str, str]:\n"
        "    return {'status': 'ok'}\n"
    ),
}


def read_skill_version() -> str:
    """Reads declared skill version (e.g. 'v1.0.0') from SKILL.md."""
    if not SKILL_MD.is_file():
        return "v1.0.0"
    for line in SKILL_MD.read_text(encoding="utf-8").splitlines()[:15]:
        m = re.search(r"\((v\d+\.\d+\.\d+)\)", line)
        if m:
            return m.group(1)
    return "v1.0.0"


def scan_output_hygiene(text: str) -> list[str]:
    """Scans captured CLI output for local paths, usernames, internal slugs and secret patterns."""
    issues: list[str] = []
    username = getpass.getuser()
    checks: list[tuple[str, str]] = [
        (r"[A-Za-z]:\\", "Ruta absoluta de Windows detectada"),
        (r"/Users/|/home/", "Ruta absoluta Unix con directorio de usuario detectada"),
        (r"IntegrationLibrary|Proyecto\s*-", "Slug o ruta interna del repositorio detectada"),
        (r"cf_live_[A-Za-z0-9_-]{4,}|cf_pub_[A-Za-z0-9_-]{4,}", "Posible clave API ContextForge detectada"),
        (r"\bsk-[A-Za-z0-9]{10,}|\bghp_[A-Za-z0-9]{10,}|AIza[0-9A-Za-z_-]{10,}", "Posible secreto de proveedor detectado"),
        (r"BEGIN\s+[A-Z ]*PRIVATE KEY", "Llave privada PEM detectada"),
        (r"Bearer\s+[A-Za-z0-9._-]{16,}", "Token Bearer detectado"),
    ]
    if username and len(username) >= 3 and username.lower() not in ("root", "user", "runner", "admin"):
        checks.append((re.escape(username), f"Nombre de usuario local '{username}' detectado"))
    for pattern, reason in checks:
        if re.search(pattern, text, flags=re.IGNORECASE):
            issues.append(reason)
    return issues


class _EmptyProjectHandler(BaseHTTPRequestHandler):
    """Minimal stdlib stub of an empty ContextForge project for deterministic dry-run/plan capture."""

    def do_GET(self) -> None:  # noqa: N802
        body = json.dumps({"items": [], "total": 0, "has_more": False}).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, format: str, *args: object) -> None:  # noqa: A002
        return


def _build_fixture(base_dir: Path) -> Path:
    repo = base_dir / FIXTURE_PROJECT_SLUG
    for rel, content in FIXTURE_FILES.items():
        target = repo / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content, encoding="utf-8")
    return repo


def capture_outputs() -> tuple[str, str]:
    """Executes real skill CLI check --dry-run and bootstrap --plan against the synthetic fixture."""
    server = ThreadingHTTPServer(("127.0.0.1", 0), _EmptyProjectHandler)
    port = int(server.server_address[1])
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()

    tmp_root = Path(tempfile.mkdtemp(prefix="cf-skill-fixture-"))
    try:
        repo = _build_fixture(tmp_root)
        env = {
            **os.environ,
            "NO_PROXY": "127.0.0.1,localhost",
            "HTTP_PROXY": "",
            "HTTPS_PROXY": "",
            "CONTEXTFORGE_URL": f"http://127.0.0.1:{port}",
            "CONTEXTFORGE_PROJECT_SLUG": FIXTURE_PROJECT_SLUG,
            "PYTHONUTF8": "1",
        }
        check_proc = subprocess.run(
            [sys.executable, str(SKILL_CLI), "check", "--repo", str(repo), "--dry-run"],
            capture_output=True,
            text=True,
            encoding="utf-8",
            env=env,
            check=True,
            timeout=30,
        )
        plan_proc = subprocess.run(
            [sys.executable, str(SKILL_CLI), "bootstrap", "--repo", str(repo), "--plan"],
            capture_output=True,
            text=True,
            encoding="utf-8",
            env=env,
            check=True,
            timeout=30,
        )
    finally:
        server.shutdown()
        server.server_close()
        shutil.rmtree(tmp_root, ignore_errors=True)

    check_lines = [line.rstrip() for line in check_proc.stdout.strip().splitlines() if line.strip()]
    plan_lines = [line.rstrip() for line in plan_proc.stdout.strip().splitlines() if line.strip()]

    check_text = (
        f"$ python .agents/skills/contextforge-knowledge/scripts/cli.py check --repo ./{FIXTURE_PROJECT_SLUG} --dry-run\n"
        + "\n".join(check_lines)
    )
    plan_text = (
        f"$ python .agents/skills/contextforge-knowledge/scripts/cli.py bootstrap --repo ./{FIXTURE_PROJECT_SLUG} --plan\n"
        + "\n".join(plan_lines)
    )
    return check_text, plan_text


def update_snippets_file(version: str, captured_on: str, check_text: str, plan_text: str) -> None:
    """Replaces the SKILL_* constants block in content_snippets.py cleanly."""
    src = SNIPPETS_FILE.read_text(encoding="utf-8")
    marker = "# --- BEGIN GENERATED SKILL SAMPLES"
    if marker in src:
        head = src[: src.index(marker)].rstrip()
    else:
        head = src[: src.index("SKILL_CHECK_SAMPLE =")].rstrip()

    generated = (
        f"\n\n{marker} (regenerar con: python scripts/capture_literal_skill_outputs.py --write) ---\n"
        f"SKILL_SAMPLE_VERSION = {version!r}\n"
        f"SKILL_SAMPLE_DATE = {captured_on!r}\n"
        f"SKILL_SAMPLE_GENERATOR_CMD = 'python scripts/capture_literal_skill_outputs.py --write'\n"
        f"SKILL_CHECK_SAMPLE = {check_text!r}\n"
        f"SKILL_BOOTSTRAP_PLAN_SAMPLE = {plan_text!r}\n"
        "# --- END GENERATED SKILL SAMPLES ---\n"
    )
    SNIPPETS_FILE.write_text(head + generated, encoding="utf-8")


def verify_published_snippets() -> list[str]:
    """Verifies version match, hygiene scan and exact match against live fixture capture."""
    errors: list[str] = []
    if str(ROOT / "src") not in sys.path:
        sys.path.insert(0, str(ROOT / "src"))
    from presentation.web.features.landing import content_snippets  # noqa: PLC0415

    live_version = read_skill_version()
    pub_version = getattr(content_snippets, "SKILL_SAMPLE_VERSION", "")
    if pub_version != live_version:
        errors.append(
            f"SKILL_SAMPLE_VERSION en content_snippets.py ('{pub_version}') no coincide con SKILL.md ('{live_version}')."
        )

    check_live, plan_live = capture_outputs()
    for label, text in (("SKILL_CHECK_SAMPLE", content_snippets.SKILL_CHECK_SAMPLE), ("SKILL_BOOTSTRAP_PLAN_SAMPLE", content_snippets.SKILL_BOOTSTRAP_PLAN_SAMPLE)):
        for issue in scan_output_hygiene(text):
            errors.append(f"Higiene fallida en {label}: {issue}")

    if content_snippets.SKILL_CHECK_SAMPLE.strip() != check_live.strip():
        errors.append(
            "SKILL_CHECK_SAMPLE en content_snippets.py difiere de la salida real del proyecto de prueba "
            "(ejecuta: python scripts/capture_literal_skill_outputs.py --write)."
        )
    if content_snippets.SKILL_BOOTSTRAP_PLAN_SAMPLE.strip() != plan_live.strip():
        errors.append(
            "SKILL_BOOTSTRAP_PLAN_SAMPLE en content_snippets.py difiere de la salida real del proyecto de prueba "
            "(ejecuta: python scripts/capture_literal_skill_outputs.py --write)."
        )
    return errors


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--write", action="store_true", help="Actualiza content_snippets.py con la salida capturada.")
    parser.add_argument("--check", action="store_true", help="Verifica que content_snippets.py coincide con la salida real.")
    args = parser.parse_args()

    if args.check:
        errs = verify_published_snippets()
        if errs:
            print("SKILL OUTPUT DRIFT:")
            for e in errs:
                print(f"  - {e}")
            return 1
        print(f"OK: SKILL_CHECK_SAMPLE y SKILL_BOOTSTRAP_PLAN_SAMPLE coinciden con {read_skill_version()} y pasan higiene.")
        return 0

    version = read_skill_version()
    captured_on = date.today().isoformat()
    check_text, plan_text = capture_outputs()
    hygiene = scan_output_hygiene(check_text + "\n" + plan_text)
    if hygiene:
        print("HYGIENE ERROR:")
        for h in hygiene:
            print(f"  - {h}")
        return 1

    if args.write:
        update_snippets_file(version, captured_on, check_text, plan_text)
        print(f"UPDATED: {SNIPPETS_FILE.relative_to(ROOT)} (skill {version}, fecha {captured_on}, higiene OK)")
    else:
        print(f"# Skill {version} ({captured_on}) — higiene OK\n")
        print(check_text)
        print("\n---\n")
        print(plan_text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
