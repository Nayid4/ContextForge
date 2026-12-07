"""Alignment, anti-drift, link-integrity, zero-emoji & accessibility tests for Landing (/) and Docs (/docs/*)."""

from __future__ import annotations

from pathlib import Path
import re
import sys

from fastapi.testclient import TestClient

from main import app
from presentation.mcp.server import mcp_server
from presentation.web.features.product_docs.content import PAGES

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT / "scripts") not in sys.path:
    sys.path.insert(0, str(ROOT / "scripts"))

from verify_context_drift import verify_context_drift  # noqa: E402

_EMOJI_RE = re.compile(
    "["
    "\U0001F300-\U0001F9FF"
    "\U0001FA00-\U0001FAFF"
    "\U00002600-\U000027BF"
    "\U00002300-\U000023FF"
    "]+",
    flags=re.UNICODE,
)
_HREF_RE = re.compile(r'href="(/[^"#?]*)(?:[?#][^"]*)?"')


def _assert_no_emojis(html: str, label: str) -> None:
    hits = _EMOJI_RE.findall(html)
    assert not hits, f"Unicode emojis found on {label}: {hits}"


def test_landing_story_paths_single_primary_cta_and_literal_skill_output() -> None:
    client = TestClient(app)
    res = client.get("/")
    assert res.status_code == 200
    html = res.text

    _assert_no_emojis(html, "/")

    # Hero has exactly 1 primary CTA ("Probar sin cuenta") + 2 secondary links; no primary CTA in header
    hero_match = re.search(r'<section id="top" class="cf-hero-split"[^>]*>(.*?)</section>', html, flags=re.DOTALL)
    assert hero_match, "Hero section (.cf-hero-split) missing on /"
    hero_html = hero_match.group(1)
    hero_primary = re.findall(r'class="[^"]*\bcf-btn-primary\b[^"]*"', hero_html)
    assert len(hero_primary) == 1, f"Expected exactly 1 primary CTA in hero, found {len(hero_primary)}"
    assert "Probar sin cuenta" in hero_html
    assert "Instalar paquete Python" in hero_html
    assert "Ver cómo se conecta" in hero_html
    header_match = re.search(r'<header[^>]*>(.*?)</header>', html, flags=re.DOTALL)
    assert header_match and "cf-btn-primary" not in header_match.group(1), "Navbar must not compete with hero primary CTA"

    # Core story, 4 paths, CSS cycle, literal skill outputs and governance/zero lock-in
    html_lower = html.lower()
    for expected in (
        "el conocimiento de tus proyectos",
        "documentar",
        "preguntar",
        "conectar",
        "gobernar",
        "cf-cycle-flow",
        "check --dry-run",
        "bootstrap --plan",
        "measured_llm=0",
        "auto-generated",
        "solo lectura",
        "sin bloqueo",
        ".zip",
    ):
        assert expected in html_lower, f"Expected '{expected}' missing from landing /"


def test_all_product_docs_pages_render_without_emojis_and_match_live_mcp_and_skill() -> None:
    client = TestClient(app)

    idx_res = client.get("/docs")
    assert idx_res.status_code == 200
    _assert_no_emojis(idx_res.text, "/docs")

    # Preserve existing app routes (no collision with /docs/{section}/{slug})
    for legacy_route in ("/docs/browser", "/docs/integration-guide"):
        r = client.get(legacy_route)
        assert r.status_code == 200, f"Existing route {legacy_route} returned {r.status_code}"

    # Verify every catalog page returns 200 and has zero emojis
    rendered: dict[str, str] = {}
    for page in PAGES:
        path = f"/docs/{page.section}/{page.slug}"
        r = client.get(path)
        assert r.status_code == 200, f"Doc page {path} returned {r.status_code}"
        _assert_no_emojis(r.text, path)
        rendered[path] = r.text

    # MCP reference page matches live server.py tools
    mcp_html = rendered["/docs/referencia/herramientas-mcp"]
    for meta in mcp_server.list_tools_metadata():
        assert meta["name"] in mcp_html, f"Live MCP tool {meta['name']} missing from /docs/referencia/herramientas-mcp"
    assert "Solo lectura" in mcp_html
    assert "Solo publicados" in mcp_html

    # Skill guide matches live cli.py subcommands
    cli_src = (ROOT / ".opencode" / "skills" / "contextforge-knowledge" / "scripts" / "cli.py").read_text(encoding="utf-8")
    live_modes = re.findall(r'sub\.add_parser\(\s*"([a-z-]+)"', cli_src)
    assert len(live_modes) == 6
    skill_html = rendered["/docs/guias/documentar-con-la-skill"]
    for mode in live_modes:
        assert mode in skill_html, f"Live skill mode {mode} missing from /docs/guias/documentar-con-la-skill"

    # Integration guide includes verified Antigravity & STDIO status and explicit unverified labels
    ig_html = client.get("/docs/integration-guide").text
    assert "Antigravity (verificado en agy 1.5.25)" in ig_html
    assert "STDIO (verificado en Windows + agy 1.5.25)" in ig_html
    assert "Claude Code (no verificado)" in ig_html
    assert "Cursor (no verificado)" in ig_html
    assert "/docs/guias/documentar-con-la-skill" in ig_html

    # MCP guide carries identical honest verification status
    mcp_guide_html = rendered["/docs/guias/conectar-mcp-ide"]
    assert "verificado en agy 1.5.25" in mcp_guide_html
    assert "no verificado" in mcp_guide_html

    # Governance precision: skill does not delete/publish, secret scan is heuristic (not absolute guarantee)
    landing_html = client.get("/").text.lower()
    assert "la skill no borra ni publica" in landing_html
    assert "heurístic" in landing_html
    assert "scripts/capture_literal_skill_outputs.py" in landing_html
    assert "la skill no borra ni publica" in skill_html.lower()
    assert "heurístic" in skill_html.lower()


def test_internal_links_on_landing_and_docs_do_not_404() -> None:
    client = TestClient(app)
    pages_to_scan = ["/", "/docs"] + [f"/docs/{p.section}/{p.slug}" for p in PAGES]
    checked: dict[str, int] = {}

    for src_path in pages_to_scan:
        html = client.get(src_path).text
        for href in set(_HREF_RE.findall(html)):
            if href.startswith("/static/") or href.startswith("/api/v1/"):
                continue
            if href not in checked:
                resp = client.get(href, follow_redirects=False)
                checked[href] = resp.status_code
            status = checked[href]
            assert status in (200, 301, 302, 307), f"Broken internal link '{href}' on {src_path} -> HTTP {status}"


def test_context_and_docs_anti_drift_passes() -> None:
    errors = verify_context_drift()
    assert errors == [], f"Drift violations detected: {errors}"
