"""Automated verification for UI/UX Phase 1 (redesigned landing, /docs by intent, /app role Home, skeletons & Trust Seal)."""

from __future__ import annotations

import re
from pathlib import Path

from fastapi.testclient import TestClient

from main import app
from presentation.web.features.product_docs.content import PAGES

ROOT = Path(__file__).resolve().parents[2]


def test_phase1_app_home_renders_role_block_and_onboarding() -> None:
    with TestClient(app) as client:
        resp = client.get("/app", follow_redirects=False)
        assert resp.status_code == 200
        html = resp.text
        assert "Primeros pasos en ContextForge" in html
        assert "Pregunta a tu proyecto" in html
        assert "Postura de seguridad" in html
        assert "Componente v1.0.0" in html
        assert "Plataforma v2.0.0" in html


def test_phase1_docs_portal_and_zero_collision_with_workspace_docs() -> None:
    with TestClient(app) as client:
        idx = client.get("/docs")
        assert idx.status_code == 200
        for grp in ("Empezar", "Guías", "Referencia", "Conceptos"):
            assert grp in idx.text

        for page in PAGES:
            r = client.get(f"/docs/{page.section}/{page.slug}")
            assert r.status_code == 200, f"Doc page failed: /docs/{page.section}/{page.slug}"
            assert "Lo que lograrás:" in r.text
            assert "Cómo saber que funcionó" in r.text
            assert "En esta página" in r.text

        # Search grouped by intent
        sr = client.get("/ui/docs/search?q=mcp")
        assert sr.status_code == 200
        payload = sr.json()
        assert len(payload["groups"]) >= 2

        # Workspace routes under /docs/* remain completely unaffected
        for ws_route in ("/docs/browser", "/docs/new", "/docs/integration-guide"):
            wr = client.get(ws_route)
            assert wr.status_code == 200, f"Workspace route broken: {ws_route}"


def test_phase1_landing_structure_single_cta_and_sandbox_above_integrations() -> None:
    with TestClient(app) as client:
        resp = client.get("/")
        assert resp.status_code == 200
        html = resp.text
        assert html.index('id="sandbox"') < html.index('id="integraciones"')
        assert 'id="caminos"' in html
        assert 'id="como-funciona"' in html
        for path_title in ("Documentar", "Preguntar", "Conectar", "Gobernar"):
            assert path_title in html
        assert "Copiar como código" in html
        assert "search_project_context" in html
        # No competing primary CTA in topbar
        topbar = re.search(r'<header class="cf-topbar">.*?</header>', html, re.DOTALL)
        assert topbar is not None and "cf-btn-primary" not in topbar.group(0)


def test_phase1_skeleton_and_trust_seal_assets_obey_timing_rules() -> None:
    with TestClient(app) as client:
        sk = client.get("/static/js/skeleton_loader.js")
        assert sk.status_code == 200
        assert "DEFAULT_DELAY_MS = 150" in sk.text
        assert "DEFAULT_MIN_DURATION_MS = 300" in sk.text
        assert "prefers-reduced-motion" in sk.text

        ts = client.get("/static/js/trust_seal.js")
        assert ts.status_code == 200
        assert "Cómo se verificó" in ts.text
        assert "cf-trust-seal--verified" in ts.text or "cf-trust-seal--" in ts.text


def test_phase1_no_broken_internal_links_and_zero_emojis() -> None:
    emoji_pat = re.compile(r"[\U0001F300-\U0001FAFF\u2600-\u27BF]")
    routes = ["/", "/app", "/docs"] + [f"/docs/{p.section}/{p.slug}" for p in PAGES]
    with TestClient(app) as client:
        checked: set[str] = set()
        for route in routes:
            resp = client.get(route)
            assert resp.status_code == 200, f"Route failed: {route}"
            assert not emoji_pat.search(resp.text), f"Emoji found in rendered HTML of {route}"
            for href in re.findall(r'href="(/[^"#?]*)"', resp.text):
                if "{{" in href or "}}" in href or "${" in href or href in checked:
                    continue
                target = client.get(href, follow_redirects=True)
                assert target.status_code == 200, f"Broken link {href} on {route} -> {target.status_code}"
                checked.add(href)
