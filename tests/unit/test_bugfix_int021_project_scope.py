"""TDD tests for Bugfix 3c: project-scoped RBAC guard (path/query/JSON/form), fail-closed & /api/v1 route contract."""

from __future__ import annotations

import inspect
import pytest
from fastapi.routing import APIRoute
from httpx import ASGITransport, AsyncClient

from domain.users import UserEntity, UserRole
from infrastructure.di import get_container
from main import app


# Routes under /api/v1 that are genuinely global/auth/infra/public-widget (not reading/writing a tenant project's data)
GLOBAL_OR_EXEMPT_API_V1_ROUTES: set[tuple[str, str]] = {
    ("GET", "/api/v1/agents/templates"),
    ("GET", "/api/v1/audit-logs"),
    ("GET", "/api/v1/audit-logs/verify"),
    ("DELETE", "/api/v1/audit-logs/{log_id}"),
    ("PUT", "/api/v1/audit-logs/{log_id}"),
    ("GET", "/api/v1/auth/api-keys"),
    ("POST", "/api/v1/auth/api-keys"),
    ("DELETE", "/api/v1/auth/api-keys/{key_id}"),
    ("POST", "/api/v1/auth/change-password"),
    ("POST", "/api/v1/auth/login"),
    ("POST", "/api/v1/auth/logout"),
    ("GET", "/api/v1/auth/me"),
    ("GET", "/api/v1/auth/users"),
    ("POST", "/api/v1/auth/users"),
    ("POST", "/api/v1/books/compile-blocks"),
    ("POST", "/api/v1/books/parse-markdown"),
    ("GET", "/api/v1/integrations/postman-collection"),
    ("POST", "/api/v1/playground/run"),
    ("GET", "/api/v1/projects"),  # filters by principal.allowed_projects internally
    ("POST", "/api/v1/projects"),  # creates a new project (global MANAGE_PROJECTS)
    ("POST", "/api/v1/projects/import"),  # creates/imports a project (global MANAGE_PROJECTS)
    ("GET", "/api/v1/settings"),
    ("POST", "/api/v1/settings"),
    ("PUT", "/api/v1/settings"),
    ("POST", "/api/v1/settings/database/test"),
    ("GET", "/api/v1/settings/discover-cli"),
    ("GET", "/api/v1/settings/embeddings/status"),
    ("GET", "/api/v1/settings/llm-providers"),
    ("POST", "/api/v1/settings/llm-providers"),
    ("POST", "/api/v1/settings/llm"),
    ("POST", "/api/v1/settings/llm/activate"),
    ("GET", "/api/v1/settings/llm/discover-cli"),
    ("POST", "/api/v1/settings/llm/models"),
    ("POST", "/api/v1/settings/llm/test"),
    ("POST", "/api/v1/settings/storage/test"),
    ("POST", "/api/v1/widget/session"),  # validates publishable key + allowed_projects + origin explicitly
}


def _walk_api_v1_routes() -> list[tuple[str, str, APIRoute]]:
    found: list[tuple[str, str, APIRoute]] = []

    def _walk(routes: list[object], prefix: str = "") -> None:
        for r in routes:
            if isinstance(r, APIRoute):
                full_path = prefix + r.path
                if full_path.startswith("/api/v1"):
                    for m in sorted(r.methods - {"HEAD", "OPTIONS"}):
                        found.append((m, full_path, r))
            elif hasattr(r, "original_router") and hasattr(r, "include_context"):
                sub_prefix = getattr(r.include_context, "prefix", "") or ""
                _walk(r.original_router.routes, prefix + sub_prefix)
            elif hasattr(r, "routes"):
                sub_prefix = getattr(r, "path", "") or ""
                _walk(r.routes, prefix + sub_prefix)

    _walk(app.routes)
    return found


def _extract_guard_config(route: APIRoute) -> list[dict[str, object]]:
    guards: list[dict[str, object]] = []
    for dep in route.dependant.dependencies:
        fn = dep.call
        if fn and getattr(fn, "__name__", "") == "_guard" and fn.__closure__:
            freevars = fn.__code__.co_freevars
            guards.append({k: c.cell_contents for k, c in zip(freevars, fn.__closure__)})
    return guards


def _make_jwt(c, *, user_id: str, email: str, full_name: str, role: UserRole) -> str:
    user = UserEntity(
        user_id=user_id,
        email=email,
        full_name=full_name,
        password_hash="test-hash",
        role=role,
        is_active=True,
    )
    return str(c.jwt_service.issue_token_pair(user)["access_token"])


def test_contract_every_project_scoped_api_v1_route_enforces_project_scope() -> None:
    """Contract test: fails if ANY /api/v1 route touching project data lacks project_param or resource project enforcement."""
    routes = _walk_api_v1_routes()
    assert len(routes) >= 100, "Expected to inspect all /api/v1 routes"

    violations: list[str] = []
    for method, full_path, route in routes:
        if (method, full_path) in GLOBAL_OR_EXEMPT_API_V1_ROUTES:
            continue
        guards = _extract_guard_config(route)
        has_project_param = any(bool(g.get("project_param")) for g in guards)
        src = inspect.getsource(route.endpoint)
        has_resource_enforcement = "enforce_project_permission" in src
        if not (has_project_param or has_resource_enforcement):
            violations.append(f"{method:6s} {full_path} (guards={guards})")

    assert not violations, "Project-scoped /api/v1 routes missing project scope validation:\n" + "\n".join(violations)


@pytest.mark.asyncio
async def test_api_key_scoped_to_project_a_cannot_touch_project_b_and_fails_closed() -> None:
    c = get_container()
    await c.initialize_runtime()
    prev_auth_mode = c.settings.env.auth_mode
    object.__setattr__(c.settings.env, "auth_mode", "enterprise_rbac")
    try:
        admin_hdr = {"Authorization": f"Bearer {_make_jwt(c, user_id='adm-3c', email='adm3c@t.local', full_name='Adm', role=UserRole.ADMIN)}"}
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            for slug, name in (("scope-a", "Scope A"), ("scope-b", "Scope B")):
                await client.post("/api/v1/projects", headers=admin_hdr, json={"name": name, "slug": slug})
                await client.post(
                    "/api/v1/documents",
                    headers=admin_hdr,
                    json={
                        "project_slug": slug,
                        "path": "domain/base.md",
                        "title": f"Base {slug}",
                        "module_name": "domain",
                        "content_markdown": f"# Base {slug}\nContenido inicial.",
                        "status": "published",
                    },
                )

            # Issue Curator cf_live_* key scoped strictly to scope-a
            k_res = await client.post(
                "/api/v1/auth/api-keys",
                headers=admin_hdr,
                json={"name": "Curator A Only", "role_scope": "Curator", "allowed_projects": ["scope-a"]},
            )
            assert k_res.status_code == 201
            key_a_hdr = {"X-API-Key": k_res.json()["api_key"]}

            # Allowed on scope-a
            ok_create = await client.post(
                "/api/v1/documents",
                headers=key_a_hdr,
                json={
                    "project_slug": "scope-a",
                    "path": "domain/by_key.md",
                    "title": "By Key A",
                    "module_name": "domain",
                    "content_markdown": "# By Key A",
                    "status": "draft",
                },
            )
            assert ok_create.status_code == 201

            ok_state = await client.patch(
                "/api/v1/documents/state",
                headers=key_a_hdr,
                json={"project_slug": "scope-a", "path": "domain/by_key.md", "target_status": "in_review"},
            )
            assert ok_state.status_code == 200

            ok_attach = await client.post(
                "/api/v1/documents/attachments",
                headers=key_a_hdr,
                data={"book_path": "domain/by_key.md", "project_slug": "scope-a"},
                files={"file": ("note.txt", b"hello attachment", "text/plain")},
            )
            assert ok_attach.status_code == 201

            # Denied (403) on scope-b across JSON body, multipart form, query, and path routes
            denied_calls = [
                ("POST /documents", await client.post("/api/v1/documents", headers=key_a_hdr, json={"project_slug": "scope-b", "path": "domain/x.md", "title": "X", "content_markdown": "# X"})),
                ("PUT /documents", await client.put("/api/v1/documents", headers=key_a_hdr, json={"project_slug": "scope-b", "path": "domain/base.md", "title": "X", "content_markdown": "# X"})),
                ("PATCH /documents/state", await client.patch("/api/v1/documents/state", headers=key_a_hdr, json={"project_slug": "scope-b", "path": "domain/base.md", "target_status": "draft"})),
                ("POST /documents/draft-revision", await client.post("/api/v1/documents/draft-revision", headers=key_a_hdr, json={"project_slug": "scope-b", "path": "domain/base.md", "title": "X", "content_markdown": "# X"})),
                ("POST /documents/rollback", await client.post("/api/v1/documents/rollback", headers=key_a_hdr, json={"project_slug": "scope-b", "path": "domain/base.md", "target_version": 1, "reason": "test"})),
                ("POST /documents/attachments", await client.post("/api/v1/documents/attachments", headers=key_a_hdr, data={"book_path": "domain/base.md", "project_slug": "scope-b"}, files={"file": ("a.txt", b"hi", "text/plain")})),
                ("POST /books/save", await client.post("/api/v1/books/save", headers=key_a_hdr, json={"title": "Hijack", "module": "domain", "library_id": "scope-b", "raw_markdown": "# Hijack"})),
                ("POST /books/upload-attachment", await client.post("/api/v1/books/upload-attachment", headers=key_a_hdr, data={"library_id": "scope-b", "book_id": "base"}, files={"file": ("a.txt", b"hi", "text/plain")})),
                ("POST /bundles/compile", await client.post("/api/v1/bundles/compile", headers=key_a_hdr, json={"name": "B", "project_slug": "scope-b"})),
                ("POST /bundles/export-agent-rules", await client.post("/api/v1/bundles/export-agent-rules", headers=key_a_hdr, json={"project_slug": "scope-b", "targets": ["CLAUDE.md"]})),
                ("POST /rag/ask", await client.post("/api/v1/rag/ask", headers=key_a_hdr, json={"project_slug": "scope-b", "question": "hola"})),
                ("POST /rag/scoped", await client.post("/api/v1/rag/scoped", headers=key_a_hdr, json={"project_slug": "scope-b", "question": "hola", "document_title": "T", "document_path": "domain/base.md", "content_markdown": "hi"})),
                ("POST /chat/project", await client.post("/api/v1/chat/project", headers=key_a_hdr, json={"project_slug": "scope-b", "question": "hola"})),
                ("GET /analytics/system", await client.get("/api/v1/analytics/system", headers=key_a_hdr, params={"project": "scope-b"})),
                ("GET /rag/jobs", await client.get("/api/v1/rag/jobs", headers=key_a_hdr, params={"project": "scope-b"})),
                ("POST /settings/embeddings/reindex?project=scope-b", await client.post("/api/v1/settings/embeddings/reindex", headers=key_a_hdr, params={"project": "scope-b"})),
                ("POST /settings/embeddings/reindex (omitted project)", await client.post("/api/v1/settings/embeddings/reindex", headers=key_a_hdr)),
                ("POST /projects/scope-b/taxonomy", await client.post("/api/v1/projects/scope-b/taxonomy", headers=key_a_hdr, json={"kind": "module", "name": "evil"})),
                ("POST /projects/scope-b/sync", await client.post("/api/v1/projects/scope-b/sync", headers=key_a_hdr)),
                ("GET /projects/scope-b/export-markdown", await client.get("/api/v1/projects/scope-b/export-markdown", headers=key_a_hdr)),
            ]
            for label, resp in denied_calls:
                assert resp.status_code == 403, f"Expected 403 for {label}, got {resp.status_code}: {resp.text}"

            # Fail-closed on invalid / undetermined project_slug: NEVER falls back to global role
            bad_json = await client.post(
                "/api/v1/documents",
                headers={**key_a_hdr, "Content-Type": "application/json"},
                content=b"{not-valid-json",
            )
            assert bad_json.status_code in (403, 422)

            empty_proj = await client.post(
                "/api/v1/documents",
                headers=key_a_hdr,
                json={"project_slug": "", "path": "domain/x.md", "title": "X", "content_markdown": "# X"},
            )
            assert empty_proj.status_code == 403
            assert empty_proj.json().get("code") == "project_scope_undetermined"

            oversized = await client.post(
                "/api/v1/documents",
                headers={**key_a_hdr, "Content-Type": "application/json", "Content-Length": "99999999"},
                content=b"{}",
            )
            assert oversized.status_code == 403
            assert oversized.json().get("code") == "project_scope_undetermined"
    finally:
        object.__setattr__(c.settings.env, "auth_mode", prev_auth_mode)


@pytest.mark.asyncio
async def test_member_role_overrides_global_role_both_promotion_and_demotion() -> None:
    """BR-12: Consumer promoted to Curator in X can write on X; Curator demoted to Consumer in Y cannot write on Y."""
    c = get_container()
    await c.initialize_runtime()
    prev_auth_mode = c.settings.env.auth_mode
    object.__setattr__(c.settings.env, "auth_mode", "enterprise_rbac")
    try:
        admin_hdr = {"Authorization": f"Bearer {_make_jwt(c, user_id='adm-mbr', email='admmbr@t.local', full_name='Adm', role=UserRole.ADMIN)}"}
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            for slug in ("proj-x-mbr", "proj-y-mbr"):
                await client.post("/api/v1/projects", headers=admin_hdr, json={"name": slug, "slug": slug})

            # Create 2 real users: global Consumer (promoted in X) and global Curator (demoted in Y)
            u_cons = await client.post(
                "/api/v1/auth/users",
                headers=admin_hdr,
                json={"email": "cons_x@t.local", "full_name": "Consumer X", "password": "StrongPassword123!", "role": "Consumer"},
            )
            assert u_cons.status_code == 201
            u_cons_id = u_cons.json()["user_id"]

            u_cur = await client.post(
                "/api/v1/auth/users",
                headers=admin_hdr,
                json={"email": "cur_y@t.local", "full_name": "Curator Y", "password": "StrongPassword123!", "role": "Curator"},
            )
            assert u_cur.status_code == 201
            u_cur_id = u_cur.json()["user_id"]

            # Assign member roles: Consumer -> Curator in X; Curator -> Consumer in Y
            m1 = await client.post("/api/v1/projects/proj-x-mbr/members", headers=admin_hdr, json={"user_id": u_cons_id, "role": "Curator"})
            assert m1.status_code in (200, 201)
            m2 = await client.post("/api/v1/projects/proj-y-mbr/members", headers=admin_hdr, json={"user_id": u_cur_id, "role": "Consumer"})
            assert m2.status_code in (200, 201)

            cons_hdr = {"Authorization": f"Bearer {_make_jwt(c, user_id=u_cons_id, email='cons_x@t.local', full_name='Consumer X', role=UserRole.CONSUMER)}"}
            cur_hdr = {"Authorization": f"Bearer {_make_jwt(c, user_id=u_cur_id, email='cur_y@t.local', full_name='Curator Y', role=UserRole.CURATOR)}"}

            # 1. Global Consumer with Curator membership on X CAN write, transition state, and draft-revision on X
            c_x = await client.post(
                "/api/v1/documents",
                headers=cons_hdr,
                json={"project_slug": "proj-x-mbr", "path": "domain/x.md", "title": "Doc X", "content_markdown": "# X", "status": "published"},
            )
            assert c_x.status_code == 201, c_x.text

            s_x = await client.patch(
                "/api/v1/documents/state",
                headers=cons_hdr,
                json={"project_slug": "proj-x-mbr", "path": "domain/x.md", "target_status": "in_review"},
            )
            assert s_x.status_code == 200, s_x.text

            b_x = await client.post(
                "/api/v1/books/save",
                headers=cons_hdr,
                json={"title": "Book X", "module": "domain", "library_id": "proj-x-mbr", "raw_markdown": "# Book X"},
            )
            assert b_x.status_code == 200, b_x.text

            # Same user CANNOT write on Y -> 403
            c_y_denied = await client.post(
                "/api/v1/documents",
                headers=cons_hdr,
                json={"project_slug": "proj-y-mbr", "path": "domain/y.md", "title": "Doc Y", "content_markdown": "# Y"},
            )
            assert c_y_denied.status_code == 403

            # 2. Global Curator demoted to Consumer in Y CANNOT write on Y -> 403 (even on PUT/state/books/save)
            await client.post(
                "/api/v1/documents",
                headers=admin_hdr,
                json={"project_slug": "proj-y-mbr", "path": "domain/y_pub.md", "title": "Y Pub", "content_markdown": "# Y", "status": "published"},
            )
            for label, resp in (
                ("POST /documents", await client.post("/api/v1/documents", headers=cur_hdr, json={"project_slug": "proj-y-mbr", "path": "domain/y2.md", "title": "Y2", "content_markdown": "# Y2"})),
                ("PUT /documents", await client.put("/api/v1/documents", headers=cur_hdr, json={"project_slug": "proj-y-mbr", "path": "domain/y_pub.md", "title": "Y Pub", "content_markdown": "# Y edit"})),
                ("PATCH /documents/state", await client.patch("/api/v1/documents/state", headers=cur_hdr, json={"project_slug": "proj-y-mbr", "path": "domain/y_pub.md", "target_status": "draft"})),
                ("POST /documents/draft-revision", await client.post("/api/v1/documents/draft-revision", headers=cur_hdr, json={"project_slug": "proj-y-mbr", "path": "domain/y_pub.md", "title": "Y Pub", "content_markdown": "# Y draft"})),
                ("POST /books/save", await client.post("/api/v1/books/save", headers=cur_hdr, json={"title": "Book Y", "module": "domain", "library_id": "proj-y-mbr", "raw_markdown": "# Y"})),
            ):
                assert resp.status_code == 403, f"Demoted Curator should get 403 on {label}, got {resp.status_code}"

            # Same global Curator CAN still write on X (no demotion there)
            c_cur_x = await client.post(
                "/api/v1/documents",
                headers=cur_hdr,
                json={"project_slug": "proj-x-mbr", "path": "domain/cur_x.md", "title": "Cur X", "content_markdown": "# Cur X", "status": "draft"},
            )
            assert c_cur_x.status_code == 201

            # Fail-closed on undetermined / non-string project_slug for non-Admin JWT user
            bad_jwt_proj = await client.post(
                "/api/v1/documents",
                headers=cur_hdr,
                json={"project_slug": "", "path": "domain/x.md", "title": "X", "content_markdown": "# X"},
            )
            assert bad_jwt_proj.status_code == 403
            assert bad_jwt_proj.json().get("code") == "project_scope_undetermined"

            bad_jwt_json = await client.post(
                "/api/v1/documents",
                headers={**cur_hdr, "Content-Type": "application/json"},
                content=b"not json",
            )
            assert bad_jwt_json.status_code in (403, 422)
    finally:
        object.__setattr__(c.settings.env, "auth_mode", prev_auth_mode)
