"""Automated verification for UI/UX Phase 2 (Connect Hub, Agentes simple/advanced, Engine advisor, Project webhooks, Reader published_version & Widget Q5/a11y)."""

from __future__ import annotations

import re

from fastapi.testclient import TestClient

from main import app


def test_phase2_agentes_simple_advanced_and_workflow_bar() -> None:
    with TestClient(app) as client:
        resp = client.get("/agents")
        assert resp.status_code == 200
        html = resp.text
        assert "Modo simple" in html
        assert "Modo avanzado" in html
        assert 'x-show="advancedMode"' in html
        assert "Definir" in html and "Probar" in html and "Evaluar" in html and "Conectar" in html


def test_phase2_settings_advisor_and_projects_webhooks_separation() -> None:
    with TestClient(app) as client:
        st = client.get("/settings")
        assert st.status_code == 200
        assert "¿Qué te importa más al elegir un motor de IA?" in st.text
        assert "Privacidad total" in st.text
        assert "Sin costo ni API keys" in st.text
        assert "/projects#webhooks" in st.text

        pr = client.get("/projects")
        assert pr.status_code == 200
        assert 'id="webhooks"' in pr.text
        assert "Webhooks HTTPS y Portabilidad del Proyecto" in pr.text
        assert "Registrar webhook HTTPS" in pr.text
        assert "Exportar proyecto JSON" in pr.text
        assert '<option value="default">' in pr.text
        assert "<option value=\"\"> ()</option>" not in pr.text


def test_phase2_connect_hub_five_steps_and_guided_diagnostics() -> None:
    with TestClient(app) as client:
        resp = client.get("/docs/integration-guide")
        assert resp.status_code == 200
        html = resp.text
        for step in ("1. Agente", "2. Canal", "3. Credencial", "4. Probar", "5. Verificar"):
            assert step in html, f"Missing Connect Hub step: {step}"
        assert "Diagnóstico guiado de errores de integración" in html
        assert "Solicitar clave a tu administrador" in html

        js = client.get("/static/js/modules/integration_guide_1.js")
        assert js.status_code == 200
        assert "search_project_context" in js.text
        assert "allowed_origins" in js.text
        assert "daily_quota_requests" in js.text
        assert "sovereign_only" in js.text


def test_phase2_widget_respects_q5_default_and_accessibility_aa() -> None:
    with TestClient(app) as client:
        w = client.get("/static/js/contextforge-chat-widget.js")
        assert w.status_code == 200
        js = w.text
        assert "data-show-citation-titles" in js
        assert "Fuente ${idx + 1}" in js
        assert "prefers-color-scheme" in js
        assert "min-width:44px; min-height:44px;" in js
        assert "ev.key === 'Escape'" in js
        assert 'aria-live="polite"' in js
        assert "Reintentar" in js
        assert "Útil" in js and "No útil" in js


def test_phase2_no_broken_links_and_zero_emojis_on_modified_views() -> None:
    emoji_pat = re.compile(r"[\U0001F300-\U0001FAFF\u2600-\u27BF]")
    routes = ["/docs/browser", "/agents", "/settings", "/projects", "/docs/integration-guide"]
    with TestClient(app) as client:
        checked: set[str] = set()
        for route in routes:
            resp = client.get(route)
            assert resp.status_code == 200
            assert not emoji_pat.search(resp.text), f"Emoji found in {route}"
            for href in re.findall(r'href="(/[^"#?]*)"', resp.text):
                if "{{" in href or "}}" in href or "${" in href or href in checked:
                    continue
                target = client.get(href, follow_redirects=True)
                assert target.status_code == 200, f"Broken link {href} on {route} -> {target.status_code}"
                checked.add(href)
