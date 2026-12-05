"""Automated verification for UI/UX Phase 3 (executable /docs, Ask Docs, MCP descriptions, agent diff, SVG shell & visual audit script)."""

from __future__ import annotations

import re
from pathlib import Path

from fastapi.testclient import TestClient

from main import app
from presentation.mcp.server import get_document_full, list_project_structure, mcp_server, search_project_context

ROOT = Path(__file__).resolve().parents[2]


def test_phase3_executable_docs_aligned_with_landing_and_ask_docs() -> None:
    with TestClient(app) as client:
        landing = client.get("/")
        assert landing.status_code == 200
        assert "https://github.com/Nayid4/ContextForge" in landing.text

        page = client.get("/docs/empezar/quickstart-paquete-python")
        assert page.status_code == 200
        html = page.text
        assert 'id="docs-env-select"' not in html
        assert "Entorno de snippets" not in html
        assert "https://github.com/Nayid4/ContextForge" in html
        assert "https://github.com/Nayid4/ContextForge.git" in html
        assert 'id="docs-ask-drawer"' in html
        assert "Verificado en CI" in html
        assert "data-docs-try-query" in html
        assert "cf-p-footer" in html

        ask = client.post("/ui/docs/ask", json={"question": "¿Qué herramientas expone el servidor MCP?"})
        assert ask.status_code == 200
        data = ask.json()
        assert data["grounded"] is True
        assert any(c["href"] == "/docs/referencia/herramientas-mcp" for c in data["citations"])


def test_phase3_mcp_exposes_exact_three_tools_with_task_oriented_descriptions() -> None:
    tool_names = sorted(mcp_server._tools.keys())
    assert tool_names == ["get_document_full", "list_project_structure", "search_project_context"]
    assert "BM25 + vectorial" in (search_project_context.__doc__ or "")
    assert "doc_path" in (get_document_full.__doc__ or "")
    assert "get_document_full" in (list_project_structure.__doc__ or "")


def test_phase3_agent_visual_version_comparator_present() -> None:
    with TestClient(app) as client:
        resp = client.get("/agents")
        assert resp.status_code == 200
        assert "comparador visual de versiones" in resp.text.lower()
        assert "versionDiffRows()" in resp.text
        js = client.get("/static/js/modules/agents_studio_app.js")
        assert js.status_code == 200
        assert "compareFrom" in js.text and "versionDiffRows()" in js.text


def test_phase3_workspace_shell_and_icons_js_use_native_svgs() -> None:
    with TestClient(app) as client:
        js = client.get("/static/js/icons.js")
        assert js.status_code == 200
        assert "<svg " in js.text and "fa-solid" not in js.text

        sidebar_src = (ROOT / "src" / "presentation" / "web" / "layouts" / "partials" / "sidebar_nav.html").read_text(encoding="utf-8")
        assert "fa-solid" not in sidebar_src
        assert "icon(" in sidebar_src

        resp = client.get("/app")
        assert resp.status_code == 200
        assert 'data-theme-icon="light"' in resp.text and 'data-theme-icon="dark"' in resp.text


def test_phase3_visual_audit_script_exists_and_zero_emojis() -> None:
    script = ROOT / "scripts" / "capture_ui_visual_audit.py"
    assert script.exists()
    emoji_pat = re.compile(r"[\U0001F300-\U0001FAFF\u2600-\u27BF]")
    for path in (
        script,
        ROOT / "docs" / "propuesta-alineacion-ui-ux.md",
        ROOT / "src" / "presentation" / "mcp" / "server.py",
        ROOT / "src" / "presentation" / "web" / "shared" / "assets" / "js" / "icons.js",
        ROOT / "src" / "presentation" / "web" / "layouts" / "partials" / "sidebar_nav.html",
    ):
        assert not emoji_pat.search(path.read_text(encoding="utf-8")), f"Emoji found in {path}"
