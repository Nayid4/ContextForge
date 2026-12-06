"""Tests for DB-only Markdown persistence (no disk .md writes) and .md / .zip export endpoints & UI."""

from __future__ import annotations

import io
from pathlib import Path
import zipfile

import pytest
from httpx import ASGITransport, AsyncClient

from infrastructure.di import get_container
from main import app


@pytest.mark.asyncio
async def test_documents_and_projects_persist_strictly_in_db_and_export_cleanly(tmp_path: Path) -> None:
    c = get_container()
    await c.initialize_runtime()

    nonexistent_dir = tmp_path / "never_created_docs_dir"
    assert not nonexistent_dir.exists()

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        # 1. Creating a project MUST NOT create folders on disk
        p_res = await client.post(
            "/api/v1/projects",
            json={"name": "DB Only Project", "slug": "db-only-proj", "path": str(nonexistent_dir)},
        )
        assert p_res.status_code == 201
        assert not nonexistent_dir.exists(), "Project creation must not write folders to disk"

        # 2. Creating a document stores Markdown strictly in DB (no .md file written to disk)
        md_v1 = "# Reglas de Liquidación\n\nToda liquidación requiere aprobación doble."
        c_res = await client.post(
            "/api/v1/documents",
            json={
                "project_slug": "db-only-proj",
                "path": "domain/liquidacion.md",
                "title": "Reglas de Liquidación",
                "module_name": "domain",
                "content_markdown": md_v1,
                "status": "published",
            },
        )
        assert c_res.status_code == 201
        assert not nonexistent_dir.exists(), "Document creation must not create .md files on disk"

        # 3. Updating a document persists new version in DB without touching disk
        md_v2 = md_v1 + "\n\n## Excepciones\nMontos menores a 100 USD son automáticos."
        u_res = await client.put(
            "/api/v1/documents",
            json={
                "project_slug": "db-only-proj",
                "path": "domain/liquidacion.md",
                "title": "Reglas de Liquidación",
                "module_name": "domain",
                "content_markdown": md_v2,
            },
        )
        assert u_res.status_code == 200
        assert not nonexistent_dir.exists(), "Document update must not write .md files to disk"

        # 4. Single document export (.md) returns exact DB Markdown (both query & clean path routes)
        exp_doc = await client.get("/api/v1/documents/export", params={"path": "domain/liquidacion.md", "project": "db-only-proj"})
        assert exp_doc.status_code == 200
        assert "text/markdown" in exp_doc.headers["content-type"]
        assert "liquidacion.md" in exp_doc.headers["content-disposition"]
        assert exp_doc.text == md_v2

        exp_doc_path = await client.get("/api/v1/documents/export/db-only-proj/domain/liquidacion.md")
        assert exp_doc_path.status_code == 200
        assert exp_doc_path.text == md_v2

        # 5. Full project Markdown ZIP export contains exact stored documents
        exp_zip = await client.get("/api/v1/projects/db-only-proj/export-markdown")
        assert exp_zip.status_code == 200
        assert exp_zip.headers["content-type"] == "application/zip"
        with zipfile.ZipFile(io.BytesIO(exp_zip.content), "r") as zf:
            names = zf.namelist()
            assert "domain/liquidacion.md" in names
            assert zf.read("domain/liquidacion.md").decode("utf-8") == md_v2

        # 6. UI views expose export options cleanly
        detail_ui = await client.get("/docs/view/domain/liquidacion.md", params={"project": "db-only-proj"})
        assert detail_ui.status_code == 200
        assert "Exportar .md" in detail_ui.text

        browser_ui = await client.get("/docs/browser", params={"project": "db-only-proj"})
        assert browser_ui.status_code == 200
        assert "Exportar .zip" in browser_ui.text

        projects_ui = await client.get("/projects")
        assert projects_ui.status_code == 200
        assert "Exportar Markdown (.zip)" in projects_ui.text
        assert "Carpeta: ./docs/" not in projects_ui.text

        # 7. Even calling save(..., write_to_disk=True) or /docs/reindex or export-agent-rules MUST NOT touch disk for .md
        agg = await c.doc_repo.get_by_path("domain/liquidacion.md", project_slug="db-only-proj")
        assert agg is not None
        await c.doc_repo.save(agg, None, write_to_disk=True)  # type: ignore[call-arg]
        assert not nonexistent_dir.exists(), "SqlDocumentRepository.save must never write .md files even with write_to_disk=True"

        reidx = await client.post("/docs/reindex", params={"project": "db-only-proj"})
        assert reidx.status_code == 200
        assert "Indice BD actualizado" in reidx.text
        assert not nonexistent_dir.exists(), "/docs/reindex must reindex strictly from DB without touching disk"

        rules_exp = await client.post(
            "/api/v1/bundles/export-agent-rules",
            json={"project_slug": "db-only-proj", "targets": ["AGENTS.md"], "write_to_project_root": True},
        )
        assert rules_exp.status_code == 200
        assert rules_exp.json()["files"][0]["written_path"] == ""
        assert "Reglas de Liquidación" in rules_exp.json()["files"][0]["content"]

        # 8. Retired disk sync endpoints MUST return 410 Gone (RFC 7807)
        sync_gone = await client.post("/api/v1/projects/db-only-proj/sync")
        assert sync_gone.status_code == 410
        assert sync_gone.json()["code"] == "disk_sync_retired"

        resolve_gone = await client.post(
            "/api/v1/documents/sync-resolve",
            json={"project_slug": "db-only-proj", "path": "domain/liquidacion.md", "strategy": "keep_db_and_write_disk"},
        )
        assert resolve_gone.status_code == 410
        assert resolve_gone.json()["code"] == "disk_sync_retired"

        # 9. Deleting document removes it from DB cleanly with no disk errors
        d_res = await client.delete("/api/v1/documents", params={"path": "domain/liquidacion.md", "project": "db-only-proj"})
        assert d_res.status_code == 200
