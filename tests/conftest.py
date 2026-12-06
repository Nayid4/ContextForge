from __future__ import annotations
import os
from pathlib import Path
from typing import Iterator
import pytest

@pytest.fixture(scope="session", autouse=True)
def configure_test_env(tmp_path_factory: pytest.TempPathFactory) -> Iterator[None]:
    import asyncio
    base = tmp_path_factory.mktemp("cf_v2_runtime")
    db_file = (base / "database" / "test_contextforge.db").as_posix()
    chroma_dir = (base / "database" / "chroma").as_posix()
    storage_dir = (base / "storage").as_posix()
    docs_dir = (base / "docs").as_posix()

    os.environ["APP_ENV"] = "qa"
    os.environ["AUTH_MODE"] = "local"
    os.environ["DATABASE_URL"] = f"sqlite+aiosqlite:///{db_file}"
    os.environ["CHROMA_PERSIST_DIR"] = chroma_dir
    os.environ["LOCAL_STORAGE_PATH"] = storage_dir
    os.environ["DOCS_ROOT_PATH"] = docs_dir
    os.environ["AUTO_SEED_DATA"] = "true"
    os.environ["ALLOW_PUBLIC_CLI_AGENTS"] = "false"
    os.environ.setdefault("RATE_LIMIT_READ_PER_MINUTE", "2000")
    os.environ.setdefault("RATE_LIMIT_WRITE_PER_MINUTE", "2000")

    from domain.documents import DocumentAggregate, EditorialStatus
    from infrastructure.di import get_container, reset_container

    reset_container()

    async def _seed_db_only_fixture_doc() -> None:
        c = get_container()
        await c.initialize_runtime()
        if await c.doc_repo.get_by_path("arch_retries.md", project_slug="default") is None:
            res = DocumentAggregate.create(
                project_slug="default",
                path="arch_retries.md",
                title="Política de Reintentos",
                content_markdown="# Política de Reintentos\n\nEn webhooks aplicamos backoff exponencial hasta 5 intentos antes de DLQ con código ERR_WEBHOOK_504.",
                module_name="architecture",
                status=EditorialStatus.PUBLISHED,
            )
            if not res.is_error:
                agg, ver = res.value
                saved = await c.doc_repo.save(agg, ver)
                await c.index_document_callback(saved)

    asyncio.run(_seed_db_only_fixture_doc())
    yield
