"""TDD tests for Bugfix 3b: draft-revision If-Match/expected_version (BR-03) and tags preservation, plus PUT contract verification."""

from __future__ import annotations

import pytest
from httpx import ASGITransport, AsyncClient

from infrastructure.di import get_container
from main import app


@pytest.mark.asyncio
async def test_draft_revision_enforces_if_match_and_preserves_or_updates_tags() -> None:
    c = get_container()
    await c.initialize_runtime()

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        p = await client.post("/api/v1/projects", json={"name": "Draft Rev 3B", "slug": "proj-rev-3b"})
        assert p.status_code == 201

        created = await client.post(
            "/api/v1/documents",
            json={
                "project_slug": "proj-rev-3b",
                "path": "domain/rules.md",
                "title": "Reglas 3B",
                "module_name": "domain",
                "content_markdown": "# Reglas v1\nContenido inicial.",
                "tags": ["auto-generated", "source:domain"],
                "status": "published",
            },
        )
        assert created.status_code == 201
        etag_v1 = created.json()["etag"]
        assert etag_v1.startswith('W/"v1-')

        # 1. Wrong If-Match MUST return 409 Conflict with code concurrent_modification (BR-03)
        conflict_hdr = await client.post(
            "/api/v1/documents/draft-revision",
            headers={"If-Match": 'W/"v99-deadbeef0000"'},
            json={
                "project_slug": "proj-rev-3b",
                "path": "domain/rules.md",
                "title": "Reglas 3B",
                "content_markdown": "# Reglas conflict",
            },
        )
        assert conflict_hdr.status_code == 409
        assert conflict_hdr.json().get("code") == "concurrent_modification"

        # 2. Wrong expected_version MUST also return 409 concurrent_modification
        conflict_body = await client.post(
            "/api/v1/documents/draft-revision",
            json={
                "project_slug": "proj-rev-3b",
                "path": "domain/rules.md",
                "title": "Reglas 3B",
                "content_markdown": "# Reglas conflict body",
                "expected_version": 99,
            },
        )
        assert conflict_body.status_code == 409
        assert conflict_body.json().get("code") == "concurrent_modification"

        # 3. Valid If-Match WITHOUT tags field MUST preserve existing tags
        ok_preserve = await client.post(
            "/api/v1/documents/draft-revision",
            headers={"If-Match": etag_v1},
            json={
                "project_slug": "proj-rev-3b",
                "path": "domain/rules.md",
                "title": "Reglas 3B",
                "content_markdown": "# Reglas v2\nBorrador seguro.",
            },
        )
        assert ok_preserve.status_code == 200
        assert ok_preserve.json()["status"] == "draft"
        assert ok_preserve.json()["current_version"] == 2
        assert ok_preserve.json()["published_version"] == 1

        det_v2 = await client.get("/api/v1/documents/detail", params={"project": "proj-rev-3b", "path": "domain/rules.md"})
        assert det_v2.status_code == 200
        assert det_v2.json()["tags"] == ["auto-generated", "source:domain"]

        # 4. Explicit tags in draft-revision updates them cleanly
        etag_v2 = ok_preserve.json()["etag"]
        ok_tags = await client.post(
            "/api/v1/documents/draft-revision",
            headers={"If-Match": etag_v2},
            json={
                "project_slug": "proj-rev-3b",
                "path": "domain/rules.md",
                "title": "Reglas 3B",
                "content_markdown": "# Reglas v3\nCon etiqueta stale.",
                "tags": ["auto-generated", "source:domain", "stale"],
            },
        )
        assert ok_tags.status_code == 200
        det_v3 = await client.get("/api/v1/documents/detail", params={"project": "proj-rev-3b", "path": "domain/rules.md"})
        assert det_v3.json()["tags"] == ["auto-generated", "source:domain", "stale"]


@pytest.mark.asyncio
async def test_put_contract_documented_behavior_tags_clear_and_published_republish() -> None:
    """Confirms 3d contract without altering it: PUT without tags clears tags, and PUT on published republishes."""
    c = get_container()
    await c.initialize_runtime()

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        await client.post("/api/v1/projects", json={"name": "PUT Contract 3D", "slug": "proj-put-3d"})
        cr = await client.post(
            "/api/v1/documents",
            json={
                "project_slug": "proj-put-3d",
                "path": "domain/put_contract.md",
                "title": "PUT Contract",
                "module_name": "domain",
                "content_markdown": "# v1",
                "tags": ["auto-generated", "source:domain"],
                "status": "published",
            },
        )
        assert cr.status_code == 201

        # PUT omitting tags clears them and keeps status=published (republishing directly)
        upd = await client.put(
            "/api/v1/documents",
            headers={"If-Match": cr.json()["etag"]},
            json={
                "project_slug": "proj-put-3d",
                "path": "domain/put_contract.md",
                "title": "PUT Contract",
                "module_name": "domain",
                "content_markdown": "# v2",
            },
        )
        assert upd.status_code == 200
        assert upd.json()["status"] == "published"
        assert upd.json()["version"] == 2
        det = await client.get("/api/v1/documents/detail", params={"project": "proj-put-3d", "path": "domain/put_contract.md"})
        assert det.json()["tags"] == []
        assert det.json()["published_version"] == 2
