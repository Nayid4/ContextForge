"""Automated verification for UI/UX Phase 0 Hygiene (tokens, theme, 4-group sidebar, glossary, single CTA, links)."""

from __future__ import annotations

import re
from pathlib import Path

from fastapi.testclient import TestClient

from main import app

ROOT = Path(__file__).resolve().parents[2]
WEB_ROUTES = [
    "/",
    "/login",
    "/change-password",
    "/docs/browser",
    "/books/editor",
    "/chat",
    "/agents",
    "/bundles",
    "/knowledge-health",
    "/docs/integration-guide",
    "/projects",
    "/settings",
]


def test_unified_tokens_and_theme_loaded_across_surfaces() -> None:
    with TestClient(app) as client:
        for route in ("/", "/login", "/change-password", "/docs/browser", "/agents"):
            resp = client.get(route)
            assert resp.status_code == 200, f"Route {route} returned {resp.status_code}"
            assert "/static/css/tokens.css" in resp.text, f"Missing tokens.css on {route}"
            assert "/static/js/theme.js" in resp.text, f"Missing theme.js on {route}"

        theme_js = client.get("/static/js/theme.js")
        assert theme_js.status_code == 200
        assert "contextforge_theme" in theme_js.text
        assert "cf-docs-theme" in theme_js.text
        assert "prefers-color-scheme" in theme_js.text
        assert 'setAttribute("data-theme"' in theme_js.text
        assert 'classList.toggle("dark"' in theme_js.text


def test_sidebar_four_groups_glossary_egress_and_versions() -> None:
    with TestClient(app) as client:
        resp = client.get("/docs/browser")
        assert resp.status_code == 200
        html = resp.text
        for group in ("Preguntar", "Documentar", "Construir y conectar", "Gobernar"):
            assert group in html, f"Missing sidebar group: {group}"
        for label in ("Biblioteca", "Editor", "Salud", "Agentes", "Paquetes de contexto", "Conectar", "Proyecto y equipo", "Ajustes"):
            assert label in html, f"Missing glossary label: {label}"
        assert "Componente v1.0.0" in html
        assert "Plataforma v2.0.0" in html
        assert "/api/v1/settings/llm-providers" in html
        assert 'title="Ejecución 100% local"' not in html


def test_landing_has_single_primary_cta_above_fold() -> None:
    with TestClient(app) as client:
        resp = client.get("/")
        assert resp.status_code == 200
        html = resp.text
        # Topbar and sidebar links should be secondary (.cf-btn without cf-btn-primary)
        topbar = re.search(r"<header class=\"cf-topbar\">.*?</header>", html, re.DOTALL)
        assert topbar is not None
        assert "cf-btn-primary" not in topbar.group(0)
        hero = re.search(r"<section id=\"top\".*?</section>", html, re.DOTALL)
        assert hero is not None
        assert hero.group(0).count("cf-btn-primary") == 1
        assert "Probar sin cuenta" in hero.group(0)


def test_agents_ui_gates_publishable_key_button_for_non_admins() -> None:
    with TestClient(app) as client:
        resp = client.get("/agents")
        assert resp.status_code == 200
        assert ':disabled="!canIssueApiKeys"' in resp.text
        assert "Solo el rol <strong>Admin</strong> puede emitir claves publicables" in resp.text


def test_no_broken_internal_links_across_modified_views() -> None:
    with TestClient(app) as client:
        checked_targets: set[str] = set()
        for route in WEB_ROUTES:
            resp = client.get(route)
            assert resp.status_code == 200, f"Failed to render {route}: {resp.status_code}"
            hrefs = re.findall(r'href="(/[^"#?]*)"', resp.text)
            for href in hrefs:
                if "{{" in href or "}}" in href or "${" in href or href in checked_targets:
                    continue
                if href.startswith("/static/"):
                    target_resp = client.get(href)
                    assert target_resp.status_code == 200, f"Broken static link {href} on {route}"
                else:
                    target_resp = client.get(href, follow_redirects=True)
                    assert target_resp.status_code == 200, f"Broken internal link {href} on {route} -> {target_resp.status_code}"
                checked_targets.add(href)
        assert "/app" in checked_targets or client.get("/app", follow_redirects=False).status_code == 307


def test_zero_emojis_in_web_templates_and_primary_docs() -> None:
    emoji_pat = re.compile(r"[\U0001F300-\U0001FAFF\u2600-\u27BF]")
    targets = (
        list((ROOT / "src" / "presentation" / "web").rglob("*.html"))
        + list((ROOT / "src" / "presentation" / "web").rglob("*.js"))
        + list((ROOT / "src" / "presentation" / "web").rglob("*.css"))
        + [
            ROOT / "README.md",
            ROOT / "Context.md",
            ROOT / "docs" / "informe-ui-ux-flujos-y-negocio.md",
            ROOT / "docs" / "propuesta-alineacion-ui-ux.md",
        ]
    )
    for path in targets:
        if path.exists():
            content = path.read_text(encoding="utf-8", errors="ignore")
            assert not emoji_pat.search(content), f"Emoji found in {path}"
