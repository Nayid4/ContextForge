"""Regression tests for light/dark theme fidelity, teleported comboboxes, and multi-provider Settings & RAG."""

from __future__ import annotations

import os
from pathlib import Path
from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parents[2]
WEB_ROOT = ROOT / "src" / "presentation" / "web"


def _make_client(tmp_path: Path) -> TestClient:
    os.environ["DATABASE_URL"] = f"sqlite+aiosqlite:///{(tmp_path / 'ui_fixes.db').as_posix()}"
    os.environ["AUTH_MODE"] = "local"
    from infrastructure.di import reset_container
    from main import app

    reset_container()
    return TestClient(app)


def test_light_dark_theme_tokens_and_dual_highlightjs() -> None:
    tokens = (WEB_ROOT / "shared" / "assets" / "css" / "tokens.css").read_text(encoding="utf-8")
    assert "--code-surface: #f4f4f5;" in tokens
    assert "--code-header-bg:" in tokens
    assert ':root.dark:not([data-theme="light"])' in tokens
    assert "--surface-base: #fafafa;" in tokens
    assert "--surface-base: #09090b;" in tokens
    assert "--primary-bg: #18181b;" in tokens
    assert "--primary-bg: #fafafa;" in tokens
    assert "--brand-accent: #059669;" in tokens
    assert "--brand-accent: #10b981;" in tokens
    assert "#4f46e5" not in tokens and "#6366f1" not in tokens

    base_html = (WEB_ROOT / "layouts" / "base.html").read_text(encoding="utf-8")
    assert 'id="cf-hljs-light"' in base_html
    assert 'id="cf-hljs-dark"' in base_html
    assert "/static/js/theme.js?v=6" in base_html
    assert "/static/js/modules/base_toast_theme.js?v=6" in base_html
    assert "base: 'var(--surface-base)'" in base_html
    assert "h-12 border-b" in base_html
    assert "Ctrl K" in base_html
    assert "#4f46e5" not in base_html and "#6366f1" not in base_html

    sidebar_html = (WEB_ROOT / "layouts" / "partials" / "sidebar_nav.html").read_text(encoding="utf-8")
    assert "w-[228px]" in sidebar_html
    assert "h-8 flex items-center" in sidebar_html
    assert "w-1.5 h-1.5 rounded-full" in sidebar_html
    assert "indigo-" not in sidebar_html

    theme_js = (WEB_ROOT / "shared" / "assets" / "js" / "theme.js").read_text(encoding="utf-8")
    assert "syncHighlightStylesheets" in theme_js
    assert "window.renderMermaidDiagrams(document, true)" in theme_js


def test_no_hardcoded_dark_only_code_blocks_in_light_mode() -> None:
    targets = [
        WEB_ROOT / "features" / "agents" / "views" / "agents_studio.html",
        WEB_ROOT / "features" / "integrations" / "views" / "integration_guide.html",
        WEB_ROOT / "features" / "integrations" / "components" / "integration_rest_snippets.html",
        WEB_ROOT / "features" / "integrations" / "components" / "integration_widget_section.html",
        WEB_ROOT / "features" / "integrations" / "components" / "mcp_guide_section.html",
        WEB_ROOT / "features" / "documents" / "components" / "version_history_modal.html",
        WEB_ROOT / "features" / "editor" / "components" / "editor_blocks_canvas.html",
    ]
    for path in targets:
        text = path.read_text(encoding="utf-8")
        for line in text.splitlines():
            if "<pre" in line or "<textarea" in line:
                assert "bg-slate-950" not in line or "dark:bg-slate-950" in line, f"Dark-only block in {path.name}: {line}"
                assert "bg-slate-900" not in line or "dark:bg-slate-900" in line, f"Dark-only block in {path.name}: {line}"


def test_comboboxes_teleport_to_body_and_no_stacking_context_traps() -> None:
    main_css = (WEB_ROOT / "shared" / "assets" / "css" / "main.css").read_text(encoding="utf-8")
    assert "transform: none;" in main_css
    assert "ease-out both" not in main_css

    combo_js = (WEB_ROOT / "shared" / "assets" / "js" / "modules" / "searchable_combobox.js").read_text(encoding="utf-8")
    assert "window.cfFloatingPanelPos" in combo_js

    teleported_templates = [
        WEB_ROOT / "features" / "projects" / "components" / "navbar_project_selector.html",
        WEB_ROOT / "features" / "documents" / "views" / "docs_browser.html",
        WEB_ROOT / "features" / "context_bundler" / "views" / "bundler.html",
        WEB_ROOT / "features" / "settings" / "components" / "connection_panel.html",
        WEB_ROOT / "features" / "editor" / "components" / "editor_metadata_card.html",
        WEB_ROOT / "features" / "editor" / "components" / "editor_wysiwyg_canvas.html",
    ]
    for tpl in teleported_templates:
        html = tpl.read_text(encoding="utf-8")
        assert 'x-teleport="body"' in html, f"Missing body teleport in {tpl.name}"
        assert "fixed z-[9999]" in html, f"Missing static fixed z-[9999] class in {tpl.name}"
        assert "panelStyle" not in html and "modelComboStyle" not in html and "modulePanelStyle" not in html, (
            f"String :style breaks Alpine x-show display:none in {tpl.name}"
        )

    docs_browser = (WEB_ROOT / "features" / "documents" / "views" / "docs_browser.html").read_text(encoding="utf-8")
    assert "backdrop-blur" not in docs_browser


def test_settings_and_embeddings_are_multi_provider(tmp_path: Path) -> None:
    with _make_client(tmp_path) as client:
        resp = client.get("/settings")
        assert resp.status_code == 200
        html = resp.text
        assert "Modelos disponibles para" in html
        assert "Modelos detectados en Ollama Local" not in html
        assert "URL de Ollama Local" not in html
        assert "Endpoint de Embeddings / Inferencia HTTP" in html
        assert "Motor de generación RAG activo" in html
        assert "OpenAI Embeddings" in html
        assert "Google Gemini Embeddings" in html
        assert "LM Studio Local" in html
        assert "Soberano 4-gram" in html
        assert "text-embedding-004" in html
        assert "text-embedding-3-small" in html


def test_auth_and_home_pages_render_native_svg_icons(tmp_path: Path) -> None:
    with _make_client(tmp_path) as client:
        for route in ("/login", "/app"):
            resp = client.get(route)
            assert resp.status_code == 200
            assert "<svg" in resp.text
            assert "fa-solid" not in resp.text or route == "/app"
        home_html = (WEB_ROOT / "features" / "home" / "views" / "home.html").read_text(encoding="utf-8")
        assert "fa-solid" not in home_html
        login_html = (WEB_ROOT / "features" / "auth" / "views" / "login.html").read_text(encoding="utf-8")
        assert "font-awesome" not in login_html
