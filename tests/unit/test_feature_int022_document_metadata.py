"""Tests for Feature INT-022: non-versioned document metadata JSON, PATCH /documents/metadata, and Alembic/SQLite migrations."""

from __future__ import annotations

import os
from pathlib import Path
import sqlite3
import subprocess
import sys

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import text
from sqlalchemy.ext.asyncio import create_async_engine

from domain.users import UserEntity, UserRole
from infrastructure.di import get_container
from infrastructure.persistence.migrations import run_migrations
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


@pytest.mark.asyncio
async def test_document_metadata_lifecycle_validation_patch_and_exports() -> None:
    c = get_container()
    await c.initialize_runtime()
    prev_auth_mode = c.settings.env.auth_mode
    object.__setattr__(c.settings.env, "auth_mode", "enterprise_rbac")
    try:
        admin_hdr = {"Authorization": f"Bearer {_make_jwt(c, user_id='adm-022', email='adm022@t.local', full_name='Adm 022', role=UserRole.ADMIN)}"}
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            await client.post("/api/v1/projects", headers=admin_hdr, json={"name": "Meta A", "slug": "meta-a"})
            await client.post("/api/v1/projects", headers=admin_hdr, json={"name": "Meta B", "slug": "meta-b"})

            # Curator API key scoped strictly to meta-a
            k_res = await client.post(
                "/api/v1/auth/api-keys",
                headers=admin_hdr,
                json={"name": "Meta Key A", "role_scope": "Curator", "allowed_projects": ["meta-a"]},
            )
            assert k_res.status_code == 201
            key_a = {"X-API-Key": k_res.json()["api_key"]}

            # 1. Create WITHOUT metadata -> metadata is None (backwards compatible)
            c_plain = await client.post(
                "/api/v1/documents",
                headers=key_a,
                json={
                    "project_slug": "meta-a",
                    "path": "domain/manual.md",
                    "title": "Manual Doc",
                    "module_name": "domain",
                    "content_markdown": "# Manual\nTexto escrito a mano.",
                    "status": "published",
                },
            )
            assert c_plain.status_code == 201
            assert c_plain.json()["metadata"] is None

            # 2. Reject unknown metadata keys (422)
            bad_keys = await client.post(
                "/api/v1/documents",
                headers=key_a,
                json={
                    "project_slug": "meta-a",
                    "path": "domain/bad_meta.md",
                    "title": "Bad Meta",
                    "content_markdown": "# Bad",
                    "metadata": {"source_hash": "abc", "arbitrary_secret": "nope"},
                },
            )
            assert bad_keys.status_code == 422

            # 3. Reject oversized metadata (> 8 KB) (422)
            big_meta = await client.post(
                "/api/v1/documents",
                headers=key_a,
                json={
                    "project_slug": "meta-a",
                    "path": "domain/big_meta.md",
                    "title": "Big Meta",
                    "content_markdown": "# Big",
                    "metadata": {"source_paths": ["x" * 9000]},
                },
            )
            assert big_meta.status_code == 422

            # 4. Create WITH valid provenance metadata
            prov_v1 = {
                "source_hash": "a1b2c3d4e5f6",
                "source_commit": "deadbeef1234",
                "source_paths": ["src/domain/billing.py"],
                "skill_version": "1.0.0",
                "generated_by": "contextforge-knowledge",
            }
            c_auto = await client.post(
                "/api/v1/documents",
                headers=key_a,
                json={
                    "project_slug": "meta-a",
                    "path": "domain/billing.md",
                    "title": "Billing Module",
                    "module_name": "domain",
                    "content_markdown": "# Billing\nRegla de facturación verificada.",
                    "tags": ["auto-generated", "source:billing"],
                    "status": "published",
                    "metadata": prov_v1,
                },
            )
            assert c_auto.status_code == 201
            etag_v1 = c_auto.json()["etag"]
            assert c_auto.json()["metadata"] == prov_v1

            # 5. Returned in detail AND both list endpoints
            det = await client.get("/api/v1/documents/detail", headers=key_a, params={"project": "meta-a", "path": "domain/billing.md"})
            assert det.status_code == 200
            hash_v1 = det.json()["content_hash"]
            assert det.json()["metadata"] == prov_v1

            l1 = await client.get("/api/v1/documents", headers=key_a, params={"project": "meta-a"})
            assert l1.status_code == 200
            by_path_1 = {i["path"]: i for i in l1.json()["items"]}
            assert by_path_1["domain/billing.md"]["metadata"] == prov_v1
            assert by_path_1["domain/manual.md"]["metadata"] is None

            l2 = await client.get("/api/v1/projects/meta-a/documents", headers=key_a)
            assert l2.status_code == 200
            by_path_2 = {i["path"]: i for i in l2.json()["items"]}
            assert by_path_2["domain/billing.md"]["metadata"] == prov_v1

            # 6. Excluded from .md export, included in JSON project export
            exp_md = await client.get("/api/v1/documents/export/meta-a/domain/billing.md", headers=key_a)
            assert exp_md.status_code == 200
            assert "deadbeef1234" not in exp_md.text
            assert exp_md.text == "# Billing\nRegla de facturación verificada."

            exp_json = await client.get("/api/v1/projects/meta-a/export", headers=key_a)
            assert exp_json.status_code == 200
            exported_docs = {d["path"]: d for d in exp_json.json()["documents"]}
            assert exported_docs["domain/billing.md"]["metadata"] == prov_v1

            # 7. Excluded from RAG search (searching unique metadata hash returns 0 matches)
            rag = await client.get("/api/v1/rag/search", headers=key_a, params={"project": "meta-a", "q": "deadbeef1234"})
            assert rag.status_code == 200
            assert all("deadbeef1234" not in h.get("text", "") for h in rag.json()["results"])

            # 8. PATCH /api/v1/documents/metadata updates metadata WITHOUT bumping version/etag/hash or creating version row
            prov_v2 = {
                "source_hash": "ff00aa11bb22",
                "source_commit": "cafebabe9999",
                "source_paths": ["src/domain/billing.py"],
                "skill_version": "1.0.1",
                "generated_by": "contextforge-knowledge",
            }
            patch_res = await client.patch(
                "/api/v1/documents/metadata",
                headers=key_a,
                json={"project_slug": "meta-a", "path": "domain/billing.md", "metadata": prov_v2},
            )
            assert patch_res.status_code == 200
            assert patch_res.json()["version"] == 1
            assert patch_res.json()["etag"] == etag_v1
            assert patch_res.json()["content_hash"] == hash_v1
            assert patch_res.json()["metadata"] == prov_v2

            vers = await client.get("/api/v1/documents/versions", headers=key_a, params={"project": "meta-a", "path": "domain/billing.md"})
            assert vers.status_code == 200
            assert len(vers.json()["versions"]) == 1

            # 9. PATCH /documents/metadata enforces project scope (key_a denied on meta-b -> 403)
            denied_patch = await client.patch(
                "/api/v1/documents/metadata",
                headers=key_a,
                json={"project_slug": "meta-b", "path": "domain/billing.md", "metadata": prov_v2},
            )
            assert denied_patch.status_code == 403

            # 10. draft-revision preserves existing metadata if omitted, and updates it if passed
            dr_res = await client.post(
                "/api/v1/documents/draft-revision",
                headers={**key_a, "If-Match": etag_v1},
                json={
                    "project_slug": "meta-a",
                    "path": "domain/billing.md",
                    "title": "Billing Module",
                    "content_markdown": "# Billing\nNueva versión borrador.",
                },
            )
            assert dr_res.status_code == 200
            assert dr_res.json()["metadata"] == prov_v2
    finally:
        object.__setattr__(c.settings.env, "auth_mode", prev_auth_mode)


@pytest.mark.asyncio
async def test_metadata_json_migration_on_both_sqlite_incremental_and_alembic(tmp_path: Path) -> None:
    # A. SQLite incremental migration (legacy books table without metadata_json)
    inc_db = tmp_path / "legacy_incremental.db"
    with sqlite3.connect(inc_db) as raw:
        raw.execute(
            """
            CREATE TABLE books (
                id VARCHAR(180) PRIMARY KEY,
                library_slug VARCHAR(50) NOT NULL DEFAULT 'default',
                module_name VARCHAR(100) NOT NULL DEFAULT 'general',
                slug VARCHAR(120) NOT NULL,
                title VARCHAR(200) NOT NULL,
                path VARCHAR(300) NOT NULL,
                author VARCHAR(100) NOT NULL DEFAULT 'system',
                tags_csv VARCHAR(500) NOT NULL DEFAULT '',
                summary TEXT NOT NULL DEFAULT '',
                content_markdown TEXT NOT NULL DEFAULT '',
                status VARCHAR(20) NOT NULL DEFAULT 'published',
                is_locked BOOLEAN NOT NULL DEFAULT 0,
                current_version INTEGER NOT NULL DEFAULT 1,
                content_hash VARCHAR(64) NOT NULL DEFAULT '',
                created_at DATETIME,
                updated_at DATETIME
            );
            """
        )
        raw.commit()

    eng = create_async_engine(f"sqlite+aiosqlite:///{inc_db.as_posix()}")
    try:
        await run_migrations(eng)
        async with eng.connect() as conn:
            cols = {row[1] for row in (await conn.execute(text("PRAGMA table_info(books);"))).fetchall()}
            assert "metadata_json" in cols
    finally:
        await eng.dispose()

    # B. Alembic revision 20261205_0005 upgrade -> downgrade -> upgrade
    alembic_db = tmp_path / "alembic_meta.db"
    with sqlite3.connect(alembic_db) as raw:
        raw.execute("CREATE TABLE books (id VARCHAR(180) PRIMARY KEY, library_slug VARCHAR(50));")
        raw.execute("CREATE TABLE knowledge_gaps (gap_id VARCHAR(64) PRIMARY KEY);")
        raw.execute("CREATE TABLE api_keys (key_id VARCHAR(64) PRIMARY KEY);")
        raw.execute("CREATE TABLE agents (agent_id VARCHAR(64) PRIMARY KEY);")
        raw.execute("CREATE TABLE chat_sessions (session_id VARCHAR(64) PRIMARY KEY);")
        raw.execute("CREATE TABLE chat_messages (message_id VARCHAR(64) PRIMARY KEY);")
        raw.execute("CREATE TABLE document_comments (id VARCHAR(64) PRIMARY KEY);")
        raw.execute("CREATE TABLE users (user_id VARCHAR(64) PRIMARY KEY);")
        raw.execute("CREATE TABLE llm_configurations (provider VARCHAR(64) PRIMARY KEY);")
        raw.execute("CREATE TABLE webhooks (webhook_id VARCHAR(64) PRIMARY KEY);")
        raw.commit()

    import importlib.util
    import types
    import sqlalchemy as sa

    if importlib.util.find_spec("alembic") is not None:
        env = {**os.environ, "DATABASE_URL": f"sqlite+aiosqlite:///{alembic_db.as_posix()}", "PYTHONPATH": str(Path.cwd() / "src")}
        up1 = subprocess.run([sys.executable, "-m", "alembic", "upgrade", "head"], capture_output=True, text=True, env=env, check=False)
        assert up1.returncode == 0, f"alembic upgrade head failed: {up1.stderr}\n{up1.stdout}"
        with sqlite3.connect(alembic_db) as raw:
            assert "metadata_json" in {r[1] for r in raw.execute("PRAGMA table_info(books);").fetchall()}

        down = subprocess.run([sys.executable, "-m", "alembic", "downgrade", "20261128_0004"], capture_output=True, text=True, env=env, check=False)
        assert down.returncode == 0, f"alembic downgrade failed: {down.stderr}\n{down.stdout}"
        with sqlite3.connect(alembic_db) as raw:
            assert "metadata_json" not in {r[1] for r in raw.execute("PRAGMA table_info(books);").fetchall()}

        up2 = subprocess.run([sys.executable, "-m", "alembic", "upgrade", "head"], capture_output=True, text=True, env=env, check=False)
        assert up2.returncode == 0, f"alembic re-upgrade failed: {up2.stderr}\n{up2.stdout}"
        with sqlite3.connect(alembic_db) as raw:
            assert "metadata_json" in {r[1] for r in raw.execute("PRAGMA table_info(books);").fetchall()}
    else:
        # Execute the exact 20261205_0005 Alembic migration module against a real SQLAlchemy SQLite connection
        sync_eng = sa.create_engine(f"sqlite:///{alembic_db.as_posix()}")
        try:
            with sync_eng.begin() as conn:
                fake_op = types.SimpleNamespace(
                    get_bind=lambda: conn,
                    add_column=lambda tbl, col: conn.execute(
                        sa.text(f"ALTER TABLE {tbl} ADD COLUMN {col.name} TEXT {'NULL' if col.nullable else 'NOT NULL'}")
                    ),
                    drop_column=lambda tbl, col_name: conn.execute(sa.text(f"ALTER TABLE {tbl} DROP COLUMN {col_name}")),
                )
                fake_alembic = types.ModuleType("alembic")
                fake_alembic.op = fake_op  # type: ignore[attr-defined]
                prev_alembic = sys.modules.get("alembic")
                sys.modules["alembic"] = fake_alembic
                try:
                    mig_path = Path.cwd() / "migrations" / "versions" / "20261205_0005_document_metadata.py"
                    spec = importlib.util.spec_from_file_location("mig_0005", mig_path)
                    assert spec and spec.loader
                    mod = importlib.util.module_from_spec(spec)
                    spec.loader.exec_module(mod)
                    assert mod.revision == "20261205_0005"
                    assert mod.down_revision == "20261128_0004"
                    mod.upgrade()
                    assert "metadata_json" in {c["name"] for c in sa.inspect(conn).get_columns("books")}
                    mod.upgrade()  # idempotent
                    mod.downgrade()
                    assert "metadata_json" not in {c["name"] for c in sa.inspect(conn).get_columns("books")}
                    mod.upgrade()
                    assert "metadata_json" in {c["name"] for c in sa.inspect(conn).get_columns("books")}
                finally:
                    if prev_alembic is None:
                        sys.modules.pop("alembic", None)
                    else:
                        sys.modules["alembic"] = prev_alembic
        finally:
            sync_eng.dispose()


@pytest.mark.asyncio
async def test_books_query_fails_without_metadata_json_and_postgres_startup_migration_adds_column(tmp_path: Path) -> None:
    """Point 1: confirms ORM select(BookORM) breaks without metadata_json, startup/CLI migration fixes SQLite & PostgreSQL."""
    from sqlalchemy import select
    from sqlalchemy.exc import OperationalError
    from infrastructure.persistence.models import BookORM

    # 1. Pre-INT-022 books table (missing metadata_json) MUST fail select(BookORM) before migration
    legacy_db = tmp_path / "pre_int022.db"
    with sqlite3.connect(legacy_db) as raw:
        raw.execute(
            """
            CREATE TABLE books (
                id VARCHAR(180) PRIMARY KEY,
                library_slug VARCHAR(50) NOT NULL DEFAULT 'default',
                module_name VARCHAR(100) NOT NULL DEFAULT 'general',
                slug VARCHAR(120) NOT NULL,
                title VARCHAR(200) NOT NULL,
                path VARCHAR(300) NOT NULL,
                author VARCHAR(100) NOT NULL DEFAULT 'system',
                tags_csv VARCHAR(500) NOT NULL DEFAULT '',
                summary TEXT NOT NULL DEFAULT '',
                content_markdown TEXT NOT NULL DEFAULT '',
                status VARCHAR(20) NOT NULL DEFAULT 'published',
                is_locked BOOLEAN NOT NULL DEFAULT 0,
                current_version INTEGER NOT NULL DEFAULT 1,
                published_version INTEGER NULL,
                content_hash VARCHAR(64) NOT NULL DEFAULT '',
                last_synced_hash VARCHAR(64) NOT NULL DEFAULT '',
                sync_status VARCHAR(24) NOT NULL DEFAULT 'synced',
                steward_user_id VARCHAR(64) NOT NULL DEFAULT '',
                review_interval_days INTEGER NOT NULL DEFAULT 90,
                last_reviewed_at DATETIME NULL,
                created_at DATETIME,
                updated_at DATETIME
            );
            """
        )
        raw.execute(
            "INSERT INTO books (id, library_slug, module_name, slug, title, path) VALUES ('b1', 'default', 'general', 'intro', 'Intro', 'intro.md');"
        )
        raw.commit()

    eng = create_async_engine(f"sqlite+aiosqlite:///{legacy_db.as_posix()}")
    try:
        async with eng.connect() as conn:
            with pytest.raises(OperationalError, match="metadata_json"):
                await conn.execute(select(BookORM))
    finally:
        await eng.dispose()

    # 2. Running standalone migration CLI (python -m infrastructure.persistence.migrations) fixes schema without alembic installed
    env = {
        **os.environ,
        "DATABASE_URL": f"sqlite+aiosqlite:///{legacy_db.as_posix()}",
        "PYTHONPATH": f"{Path.cwd() / 'src'}{os.pathsep}{Path.cwd() / 'src' / 'shared'}",
    }
    cli_run = subprocess.run(
        [sys.executable, "-m", "infrastructure.persistence.migrations"],
        capture_output=True,
        text=True,
        env=env,
        check=False,
    )
    assert cli_run.returncode == 0, f"CLI migration failed: {cli_run.stderr}\n{cli_run.stdout}"
    assert "OK: migrations applied" in cli_run.stdout

    eng2 = create_async_engine(f"sqlite+aiosqlite:///{legacy_db.as_posix()}")
    try:
        async with eng2.connect() as conn:
            rows = (await conn.execute(select(BookORM))).all()
            assert len(rows) == 1
            assert rows[0].metadata_json is None
    finally:
        await eng2.dispose()

    # 3. Verify PostgreSQL branch of run_migrations emits idempotent ADD COLUMN IF NOT EXISTS with PG types
    executed_sql: list[str] = []

    class _FakePgConn:
        async def run_sync(self, _fn: object) -> None:
            return None

        async def execute(self, stmt: object) -> None:
            executed_sql.append(str(stmt))

    class _FakeBegin:
        async def __aenter__(self) -> _FakePgConn:
            return _FakePgConn()

        async def __aexit__(self, *args: object) -> None:
            return None

    class _FakePgEngine:
        dialect = type("D", (), {"name": "postgresql"})()

        def begin(self) -> _FakeBegin:
            return _FakeBegin()

    await run_migrations(_FakePgEngine())  # type: ignore[arg-type]
    assert any("ALTER TABLE books ADD COLUMN IF NOT EXISTS metadata_json TEXT NULL;" == s for s in executed_sql), executed_sql
    assert any("TIMESTAMPTZ" in s for s in executed_sql)
    assert any("BOOLEAN NOT NULL DEFAULT FALSE" in s for s in executed_sql)
    assert not any("DATETIME" in s or "BOOLEAN NOT NULL DEFAULT 0" in s for s in executed_sql if s.startswith("ALTER TABLE"))
