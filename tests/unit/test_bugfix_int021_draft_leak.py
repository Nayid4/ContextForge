"""TDD tests for Bugfix 3a: prevent draft/in_review document leaks to principals without WRITE_DOCUMENT (BR-05)."""

from __future__ import annotations

import io
import zipfile

import pytest
from httpx import ASGITransport, AsyncClient

from domain.users import UserEntity, UserRole
from infrastructure.di import get_container
from main import app


def _make_jwt(c, *, user_id: str, email: str, full_name: str, role: UserRole) -> str:
    user = UserEntity(
        user_id=user_id,
        email=email,
        full_name=full_name,
        password_hash="not-used-in-jwt",
        role=role,
        is_active=True,
    )
    return str(c.jwt_service.issue_token_pair(user)["access_token"])


@pytest.mark.asyncio
async def test_draft_and_in_review_documents_never_leak_to_consumer_or_agent_client() -> None:
    c = get_container()
    await c.initialize_runtime()
    prev_auth_mode = c.settings.env.auth_mode
    object.__setattr__(c.settings.env, "auth_mode", "enterprise_rbac")
    try:
        admin_tok = _make_jwt(c, user_id="admin-3a", email="admin3a@test.local", full_name="Admin 3A", role=UserRole.ADMIN)
        consumer_tok = _make_jwt(c, user_id="consumer-3a", email="consumer3a@test.local", full_name="Consumer 3A", role=UserRole.CONSUMER)
        admin_hdr = {"Authorization": f"Bearer {admin_tok}"}
        consumer_hdr = {"Authorization": f"Bearer {consumer_tok}"}

        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            # Create isolated project
            p = await client.post(
                "/api/v1/projects",
                headers=admin_hdr,
                json={"name": "Draft Leak Test", "slug": "proj-draft-3a"},
            )
            assert p.status_code == 201

            # Issue AgentClient cf_live_* key scoped to proj-draft-3a
            k = await client.post(
                "/api/v1/auth/api-keys",
                headers=admin_hdr,
                json={
                    "name": "Agent Key 3A",
                    "role_scope": "AgentClient",
                    "allowed_projects": ["proj-draft-3a"],
                },
            )
            assert k.status_code == 201
            agent_hdr = {"X-API-Key": k.json()["api_key"]}

            # Create 1 published, 1 draft, 1 in_review document
            pub = await client.post(
                "/api/v1/documents",
                headers=admin_hdr,
                json={
                    "project_slug": "proj-draft-3a",
                    "path": "domain/pub.md",
                    "title": "Public Doc 3A",
                    "module_name": "domain",
                    "content_markdown": "# Public Doc\nVisible for everyone.",
                    "status": "published",
                },
            )
            assert pub.status_code == 201

            drf = await client.post(
                "/api/v1/documents",
                headers=admin_hdr,
                json={
                    "project_slug": "proj-draft-3a",
                    "path": "domain/secret_draft.md",
                    "title": "Secret Draft 3A",
                    "module_name": "domain",
                    "content_markdown": "# Secret Draft\nCONFIDENTIAL_DRAFT_TOKEN_3A",
                    "status": "draft",
                },
            )
            assert drf.status_code == 201

            rev = await client.post(
                "/api/v1/documents",
                headers=admin_hdr,
                json={
                    "project_slug": "proj-draft-3a",
                    "path": "domain/review_doc.md",
                    "title": "In Review Doc 3A",
                    "module_name": "domain",
                    "content_markdown": "# Review Doc\nCONFIDENTIAL_REVIEW_TOKEN_3A",
                    "status": "in_review",
                },
            )
            assert rev.status_code == 201

            # Curator/Admin MUST see all 3
            admin_list = await client.get("/api/v1/documents", headers=admin_hdr, params={"project": "proj-draft-3a"})
            assert admin_list.status_code == 200
            assert {i["path"] for i in admin_list.json()["items"]} == {
                "domain/pub.md",
                "domain/secret_draft.md",
                "domain/review_doc.md",
            }

            # Consumer AND AgentClient MUST see ONLY published across EVERY read endpoint
            for label, hdr in (("Consumer", consumer_hdr), ("AgentClient", agent_hdr)):
                # 1. GET /api/v1/documents (no filter)
                r_list = await client.get("/api/v1/documents", headers=hdr, params={"project": "proj-draft-3a"})
                assert r_list.status_code == 200, label
                assert {i["path"] for i in r_list.json()["items"]} == {"domain/pub.md"}, f"{label} saw drafts in /documents"

                # 2. GET /api/v1/documents?status=draft must return 0 items (never drafts)
                r_list_d = await client.get(
                    "/api/v1/documents",
                    headers=hdr,
                    params={"project": "proj-draft-3a", "status": "draft"},
                )
                assert r_list_d.status_code == 200, label
                assert r_list_d.json()["items"] == [], f"{label} saw drafts when filtering status=draft"

                # 3. GET /api/v1/projects/{slug}/documents
                r_plist = await client.get("/api/v1/projects/proj-draft-3a/documents", headers=hdr)
                assert r_plist.status_code == 200, label
                assert {i["path"] for i in r_plist.json()["items"]} == {"domain/pub.md"}, f"{label} saw drafts in /projects/{{slug}}/documents"

                # 4. GET /api/v1/documents/detail on draft & in_review -> 403
                for hidden_path in ("domain/secret_draft.md", "domain/review_doc.md"):
                    r_det = await client.get(
                        "/api/v1/documents/detail",
                        headers=hdr,
                        params={"project": "proj-draft-3a", "path": hidden_path},
                    )
                    assert r_det.status_code == 403, f"{label} read {hidden_path} detail: {r_det.status_code}"

                    # 5. GET /api/v1/documents/versions & /diff on draft -> 403
                    r_ver = await client.get(
                        "/api/v1/documents/versions",
                        headers=hdr,
                        params={"project": "proj-draft-3a", "path": hidden_path},
                    )
                    assert r_ver.status_code == 403, f"{label} read {hidden_path} versions"

                    r_dif = await client.get(
                        "/api/v1/documents/diff",
                        headers=hdr,
                        params={"project": "proj-draft-3a", "path": hidden_path, "from_version": 1, "to_version": 1},
                    )
                    assert r_dif.status_code == 403, f"{label} read {hidden_path} diff"

                    # 6. Export single .md (both query & path) -> 403
                    r_exp1 = await client.get(
                        "/api/v1/documents/export",
                        headers=hdr,
                        params={"project": "proj-draft-3a", "path": hidden_path},
                    )
                    assert r_exp1.status_code == 403, f"{label} exported {hidden_path} via query"

                    r_exp2 = await client.get(f"/api/v1/documents/export/proj-draft-3a/{hidden_path}", headers=hdr)
                    assert r_exp2.status_code == 403, f"{label} exported {hidden_path} via path"

                # 7. Export ZIP must contain ONLY published
                r_zip = await client.get("/api/v1/projects/proj-draft-3a/export-markdown", headers=hdr)
                assert r_zip.status_code == 200
                with zipfile.ZipFile(io.BytesIO(r_zip.content), "r") as zf:
                    assert zf.namelist() == ["domain/pub.md"], f"{label} zip leaked drafts: {zf.namelist()}"

                # 8. RAG search with include_drafts=true must NEVER return drafts
                r_rag = await client.get(
                    "/api/v1/rag/search",
                    headers=hdr,
                    params={"project": "proj-draft-3a", "q": "CONFIDENTIAL_DRAFT_TOKEN_3A", "include_drafts": "true"},
                )
                assert r_rag.status_code == 200
                assert all(h["path"] != "domain/secret_draft.md" for h in r_rag.json()["results"])

                # 9. Published doc detail & export MUST still work (200)
                r_pub_det = await client.get(
                    "/api/v1/documents/detail",
                    headers=hdr,
                    params={"project": "proj-draft-3a", "path": "domain/pub.md"},
                )
                assert r_pub_det.status_code == 200
    finally:
        object.__setattr__(c.settings.env, "auth_mode", prev_auth_mode)


@pytest.mark.asyncio
async def test_agent_with_draft_and_in_review_statuses_works_for_authorized_principal_after_int021() -> None:
    """Point 2d: BR-05 exception — internal/private agents with draft/in_review allowed_statuses keep working after INT-021."""
    c = get_container()
    await c.initialize_runtime()
    prev_auth_mode = c.settings.env.auth_mode
    object.__setattr__(c.settings.env, "auth_mode", "enterprise_rbac")
    try:
        admin_hdr = {"Authorization": f"Bearer {_make_jwt(c, user_id='adm-ag2d', email='adm2d@test.local', full_name='Admin 2D', role=UserRole.ADMIN)}"}
        curator_hdr = {"Authorization": f"Bearer {_make_jwt(c, user_id='cur-ag2d', email='cur2d@test.local', full_name='Curator 2D', role=UserRole.CURATOR)}"}
        consumer_hdr = {"Authorization": f"Bearer {_make_jwt(c, user_id='con-ag2d', email='con2d@test.local', full_name='Consumer 2D', role=UserRole.CONSUMER)}"}

        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            slug = "proj-agent-2d"
            p = await client.post("/api/v1/projects", headers=admin_hdr, json={"name": "Agent BR05 Test", "slug": slug})
            assert p.status_code == 201

            # Create 1 draft and 1 in_review doc and ensure both are indexed into FTS5 + VectorStore
            for path, title, status, token in (
                ("specs/draft_spec.md", "Draft Spec 2D", "draft", "UNIQUE_ALPHA_DRAFT_PROTOCOL_2D"),
                ("specs/review_spec.md", "Review Spec 2D", "in_review", "UNIQUE_BETA_REVIEW_PROTOCOL_2D"),
            ):
                r_doc = await client.post(
                    "/api/v1/documents",
                    headers=admin_hdr,
                    json={
                        "project_slug": slug,
                        "path": path,
                        "title": title,
                        "module_name": "specs",
                        "content_markdown": f"# {title}\nRegla interna verificada: {token} controla el ciclo de aprobacion.",
                        "status": status,
                    },
                )
                assert r_doc.status_code == 201
                agg = await c.doc_repo.get_by_path(path, project_slug=slug)
                assert agg is not None
                # Upsert chunks directly into FTS5 + VectorStore to verify BR-05 retrieval gate in AgentChatExecutor
                # (Note: IndexDocumentIncrementalCommandHandler removes non-published docs per BR-04).
                chunks = c.chunker(agg)
                await c.lexical_index.upsert_document_chunks(agg.id, slug, chunks)
                await c.vector_store.upsert_document_chunks(agg.id, slug, chunks)

            # Create 1 internal agent (draft + in_review) and 1 private agent (draft)
            r_int = await client.post(
                f"/api/v1/projects/{slug}/agents",
                headers=admin_hdr,
                json={
                    "slug": "internal-reviewer",
                    "name": "Internal Reviewer",
                    "visibility": "internal",
                    "allowed_statuses": ["published", "draft", "in_review"],
                    "min_grounding_score": 0.01,
                },
            )
            assert r_int.status_code == 201

            r_priv = await client.post(
                f"/api/v1/projects/{slug}/agents",
                headers=admin_hdr,
                json={
                    "slug": "private-curator",
                    "name": "Private Curator",
                    "visibility": "private",
                    "allowed_statuses": ["published", "draft"],
                    "min_grounding_score": 0.01,
                },
            )
            assert r_priv.status_code == 201

            # Authorized Curator invoking BOTH internal & private agents retrieves draft/in_review evidence
            chat_cur_int = await client.post(
                f"/api/v1/projects/{slug}/agents/internal-reviewer/chat",
                headers=curator_hdr,
                json={"question": "Que controla UNIQUE_BETA_REVIEW_PROTOCOL_2D?"},
            )
            assert chat_cur_int.status_code == 200
            body_int = chat_cur_int.json()
            assert body_int["grounded"] is True
            assert any(cit["path"] == "specs/review_spec.md" for cit in body_int["citations"]), body_int

            chat_cur_priv = await client.post(
                f"/api/v1/projects/{slug}/agents/private-curator/chat",
                headers=curator_hdr,
                json={"question": "Que controla UNIQUE_ALPHA_DRAFT_PROTOCOL_2D?"},
            )
            assert chat_cur_priv.status_code == 200
            body_priv = chat_cur_priv.json()
            assert body_priv["grounded"] is True
            assert any(cit["path"] == "specs/draft_spec.md" for cit in body_priv["citations"]), body_priv

            # Consumer CAN invoke internal agent (BR-05 exception), CANNOT invoke private agent, CANNOT read draft directly
            chat_con_int = await client.post(
                f"/api/v1/projects/{slug}/agents/internal-reviewer/chat",
                headers=consumer_hdr,
                json={"question": "Que controla UNIQUE_ALPHA_DRAFT_PROTOCOL_2D?"},
            )
            assert chat_con_int.status_code == 200
            assert chat_con_int.json()["grounded"] is True
            assert any(cit["path"] == "specs/draft_spec.md" for cit in chat_con_int.json()["citations"])

            chat_con_priv = await client.post(
                f"/api/v1/projects/{slug}/agents/private-curator/chat",
                headers=consumer_hdr,
                json={"question": "Que controla UNIQUE_ALPHA_DRAFT_PROTOCOL_2D?"},
            )
            assert chat_con_priv.status_code == 403

            direct_draft = await client.get(
                "/api/v1/documents/detail",
                headers=consumer_hdr,
                params={"project": slug, "path": "specs/draft_spec.md"},
            )
            assert direct_draft.status_code == 403

            # Even with draft chunks present in FTS5/VectorStore, Consumer direct RAG search MUST NOT see them
            direct_rag = await client.get(
                "/api/v1/rag/search",
                headers=consumer_hdr,
                params={"project": slug, "q": "UNIQUE_ALPHA_DRAFT_PROTOCOL_2D", "include_drafts": "true"},
            )
            assert direct_rag.status_code == 200
            assert direct_rag.json()["results"] == []
    finally:
        object.__setattr__(c.settings.env, "auth_mode", prev_auth_mode)
        c.rate_limiter._buckets.clear()
