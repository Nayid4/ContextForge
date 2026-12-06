"""TDD + Contract tests for Feature INT-023: per-API-key write rate limiting (429 + Retry-After) without affecting reads."""

from __future__ import annotations

import pytest
from fastapi.routing import APIRoute
from httpx import ASGITransport, AsyncClient

from domain.users import PermissionAction, UserEntity, UserRole
from infrastructure.di import get_container
from main import app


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


def test_contract_every_api_v1_document_write_route_uses_write_rate_limited_guard() -> None:
    """Contract test: verifies env option exists and all write/publish routes go through require_permission with rate-limited actions."""
    from presentation.api.dependencies.auth_guards import WRITE_RATE_LIMITED_ACTIONS

    c = get_container()
    assert hasattr(c.settings.env, "rate_limit_write_per_minute")
    assert c.settings.env.rate_limit_write_per_minute > 0
    assert PermissionAction.WRITE_DOCUMENT in WRITE_RATE_LIMITED_ACTIONS
    assert PermissionAction.PUBLISH_EDITORIAL in WRITE_RATE_LIMITED_ACTIONS
    assert PermissionAction.READ_KNOWLEDGE not in WRITE_RATE_LIMITED_ACTIONS
    assert PermissionAction.SEARCH_AND_ASK not in WRITE_RATE_LIMITED_ACTIONS

    write_routes_checked = 0
    for method, full_path, route in _walk_api_v1_routes():
        if method not in ("POST", "PUT", "PATCH", "DELETE"):
            continue
        if not (full_path.startswith("/api/v1/documents") or full_path.startswith("/api/v1/books/save")):
            continue
        actions = []
        for dep in route.dependant.dependencies:
            fn = dep.call
            if fn and getattr(fn, "__name__", "") == "_guard" and fn.__closure__:
                mapping = {k: cell.cell_contents for k, cell in zip(fn.__code__.co_freevars, fn.__closure__)}
                if "action" in mapping:
                    actions.append(mapping["action"])
        assert any(a in WRITE_RATE_LIMITED_ACTIONS for a in actions), f"{method} {full_path} not covered by write rate limit"
        write_routes_checked += 1

    assert write_routes_checked >= 9


@pytest.mark.asyncio
async def test_api_key_write_rate_limit_returns_429_with_retry_after_without_blocking_reads() -> None:
    c = get_container()
    await c.initialize_runtime()
    prev_auth_mode = c.settings.env.auth_mode
    prev_write_limit = getattr(c.settings.env, "rate_limit_write_per_minute", 30)
    object.__setattr__(c.settings.env, "auth_mode", "enterprise_rbac")
    object.__setattr__(c.settings.env, "rate_limit_write_per_minute", 2)
    try:
        admin_hdr = {"Authorization": f"Bearer {_make_jwt(c, user_id='adm-023', email='adm023@t.local', full_name='Adm 023', role=UserRole.ADMIN)}"}
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            await client.post("/api/v1/projects", headers=admin_hdr, json={"name": "RL 023", "slug": "rl-023"})

            k_res = await client.post(
                "/api/v1/auth/api-keys",
                headers=admin_hdr,
                json={
                    "name": "Curator RL Key",
                    "role_scope": "Curator",
                    "allowed_projects": ["rl-023"],
                    "daily_quota_requests": 100,
                },
            )
            assert k_res.status_code == 201
            key_hdr = {"X-API-Key": k_res.json()["api_key"]}

            # 1st write -> 201
            w1 = await client.post(
                "/api/v1/documents",
                headers=key_hdr,
                json={
                    "project_slug": "rl-023",
                    "path": "domain/doc1.md",
                    "title": "Doc 1",
                    "content_markdown": "# Doc 1",
                    "status": "published",
                },
            )
            assert w1.status_code == 201

            # 2nd write -> 200 (PATCH /metadata counts as a write)
            w2 = await client.patch(
                "/api/v1/documents/metadata",
                headers=key_hdr,
                json={"project_slug": "rl-023", "path": "domain/doc1.md", "metadata": {"source_hash": "abc123"}},
            )
            assert w2.status_code == 200

            # 3rd write -> 429 Too Many Requests with Retry-After header!
            w3 = await client.post(
                "/api/v1/documents",
                headers=key_hdr,
                json={
                    "project_slug": "rl-023",
                    "path": "domain/doc2.md",
                    "title": "Doc 2",
                    "content_markdown": "# Doc 2",
                    "status": "draft",
                },
            )
            assert w3.status_code == 429, f"Expected 429, got {w3.status_code}: {w3.text}"
            assert "retry-after" in w3.headers, f"Missing Retry-After header: {dict(w3.headers)}"
            assert int(w3.headers["retry-after"]) >= 1

            # Reads with the EXACT SAME API key MUST still succeed (200 OK)!
            r1 = await client.get("/api/v1/documents", headers=key_hdr, params={"project": "rl-023"})
            assert r1.status_code == 200
            r2 = await client.get("/api/v1/documents/detail", headers=key_hdr, params={"project": "rl-023", "path": "domain/doc1.md"})
            assert r2.status_code == 200
            r3 = await client.get("/api/v1/rag/search", headers=key_hdr, params={"project": "rl-023", "q": "Doc 1"})
            assert r3.status_code == 200
    finally:
        object.__setattr__(c.settings.env, "auth_mode", prev_auth_mode)
        if hasattr(c.settings.env, "rate_limit_write_per_minute"):
            object.__setattr__(c.settings.env, "rate_limit_write_per_minute", prev_write_limit)
