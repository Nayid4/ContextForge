"""Vercel cloud-native adaptation + docs landing: URL normalization, env-driven presets, Blob adapter, sandbox, routes."""

from __future__ import annotations

import pytest
from httpx import ASGITransport, AsyncClient

from domain.bundles import BundleCandidateDocVO, ContextBundleEntity
from infrastructure.integrations.storage.file_storage_factory import FileStorageFactory
from infrastructure.integrations.storage.vercel_blob_storage import VercelBlobStorageService
from infrastructure.options import AiOptions, StorageOptions
from infrastructure.options.ai_provider_resolver import resolve_seed_presets
from infrastructure.options.db_url import normalize_async_database_url, redact_database_url
from infrastructure.options.runtime_environment import RuntimeEnvironment
from infrastructure.persistence.database import build_server_engine_kwargs
from infrastructure.options import DatabaseOptions
from infrastructure.persistence.seed_data import SEED_LLM_PROVIDERS
from presentation.web.features.landing.playground_service import PlaygroundRequest, run_playground


def test_db_url_normalization_for_neon_and_supabase() -> None:
    url = normalize_async_database_url("postgres://u:p@ep-x-pooler.neon.tech/db?sslmode=require&channel_binding=require")
    assert url == "postgresql+asyncpg://u:p@ep-x-pooler.neon.tech/db?ssl=require"
    assert normalize_async_database_url("sqlite+aiosqlite:///./a.db") == "sqlite+aiosqlite:///./a.db"
    assert "secret" not in redact_database_url("postgresql+asyncpg://u:secret@h/db")


def test_serverless_engine_uses_nullpool_and_no_statement_cache() -> None:
    opts = DatabaseOptions(database_url="postgresql+asyncpg://u:p@h/db", serverless=True)
    kwargs = build_server_engine_kwargs(opts)
    assert kwargs["poolclass"].__name__ == "NullPool" and kwargs["connect_args"]["statement_cache_size"] == 0
    assert "pool_size" in build_server_engine_kwargs(DatabaseOptions(database_url="postgresql+asyncpg://u:p@h/db"))


def test_ai_provider_autodetection_on_serverless() -> None:
    vercel = RuntimeEnvironment(True, True, "production")

    def active(env: dict[str, str]) -> list[str]:
        return [p[0] for p in resolve_seed_presets(SEED_LLM_PROVIDERS, AiOptions(), vercel, env) if p[7]]

    assert active({}) == ["extractive_fallback"]
    assert active({"OPENAI_API_KEY": "k"}) == ["openai"]
    presets = resolve_seed_presets(SEED_LLM_PROVIDERS, AiOptions(), vercel, {"AI_PROVIDER": "openai", "OPENAI_MODEL": "gpt-x"})
    assert [p[4] for p in presets if p[0] == "openai"] == ["gpt-x"]


@pytest.mark.asyncio
async def test_vercel_blob_adapter_roundtrip_and_traversal_guard() -> None:
    class NotFound(Exception):
        pass

    NotFound.__name__ = "BlobNotFoundError"

    class FakeSdk:
        store: dict[str, bytes] = {}

        async def put_blob(self, path: str, body: bytes, **_: object) -> None:
            self.store[path] = bytes(body)

        async def get_blob(self, path: str, **_: object) -> object:
            if path not in self.store:
                raise NotFound()
            return type("R", (), {"body": self.store[path]})()

        async def delete_blob(self, path: str) -> None:
            self.store.pop(path)

    svc = VercelBlobStorageService(token="t", sdk=FakeSdk())
    d = await svc.save_bytes(category="attachments", project_slug="p", file_name="../x.txt", content=b"hi", mime_type="text/plain")
    assert d.storage_key.startswith("contextforge/attachments/p/") and ".." not in d.storage_key
    assert await svc.read_bytes(d.storage_key) == b"hi" and await svc.delete(d.storage_key) is True
    with pytest.raises(PermissionError):
        await svc.read_bytes("../../etc/passwd")
    with pytest.raises(FileNotFoundError):
        await svc.read_bytes(d.storage_key)
    assert isinstance(FileStorageFactory.create(StorageOptions(storage_provider="vercel_blob", blob_read_write_token="t")), VercelBlobStorageService)


def test_playground_operations_and_validation() -> None:
    assert run_playground(PlaygroundRequest(operation="search", query="backoff webhook")).data["hits"]
    ask = run_playground(PlaygroundRequest(operation="ask", query="reintentos webhook"))
    assert ask.ok and ask.data["citations"]
    bundle = run_playground(PlaygroundRequest(operation="bundle", query="deploy", max_tokens=400, export_format="xml"))
    assert bundle.data["estimated_tokens"] <= 400
    with pytest.raises(ValueError):
        PlaygroundRequest(operation="bundle", query="x", max_tokens=10)


def test_bundle_entity_respects_budget() -> None:
    docs = [BundleCandidateDocVO("d1", "a.md", "A", "m", 1, "h", "A" * 400), BundleCandidateDocVO("d2", "b.md", "B", "m", 1, "h", "B" * 400)]
    res = ContextBundleEntity.compile(project_slug="default", name="n", candidates=docs, max_tokens=160)
    assert not res.is_error and res.value.estimated_tokens <= 160 and res.value.omitted_paths == ("b.md",)


@pytest.mark.asyncio
async def test_landing_is_public_root_and_app_serves_workspace_home() -> None:
    from main import app

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        home = await client.get("/", headers={"accept": "text/html"})
        assert home.status_code == 200 and 'id="sandbox"' in home.text and 'id="caminos"' in home.text and 'href="/docs"' in home.text
        app_resp = await client.get("/app", follow_redirects=False)
        assert app_resp.status_code == 200 and "Primeros pasos en ContextForge" in app_resp.text
        api = await client.post("/api/v1/playground/run", json={"operation": "search", "query": "tokens jwt"})
        assert api.status_code == 200 and api.json()["ok"] is True
        bad = await client.post("/api/v1/playground/run", json={"operation": "bundle", "query": "x", "max_tokens": 5})
        assert bad.status_code == 422


def test_documented_snippets_execute() -> None:
    from presentation.web.features.landing import content_snippets as s

    ns: dict[str, object] = {}
    exec(s.QS_INGEST + "\n" + s.QS_SEARCH + "\n" + s.QS_ASK + "\n" + s.QS_BUNDLE, ns)  # noqa: S102 - docs must stay runnable
    exec(s.EXTEND, {})  # noqa: S102
