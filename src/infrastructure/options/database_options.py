from __future__ import annotations
from dataclasses import dataclass
import os

from infrastructure.options.runtime_environment import RuntimeEnvironment
from infrastructure.options.db_url import first_env, normalize_async_database_url, POOLED_URL_ENV_VARS

_LOCAL_SQLITE_URL = "sqlite+aiosqlite:///./data/database/contextforge.db"


@dataclass(frozen=True)
class DatabaseOptions:
    db_provider: str = "sqlite"  # sqlite | postgresql | supabase | sqlserver | mysql | mongodb | firebase
    database_url: str = _LOCAL_SQLITE_URL
    pool_size: int = 10
    busy_timeout_ms: int = 5000
    chroma_persist_dir: str = "./data/database/chroma"
    docs_root_path: str = "./docs"
    serverless: bool = False  # True on Vercel/Lambda: no client-side pool (the pooler/PgBouncer owns connections)

    @classmethod
    def from_env(cls) -> DatabaseOptions:
        runtime = RuntimeEnvironment.detect()
        url = first_env(POOLED_URL_ENV_VARS)
        if not url:
            url = _LOCAL_SQLITE_URL
            if runtime.is_serverless:  # read-only bundle: SQLite lives in the ephemeral /tmp (demo mode only)
                url = f"sqlite+aiosqlite:///{runtime.writable_path('', 'database/contextforge.db')}"
        url = normalize_async_database_url(url)
        provider = os.getenv("DB_PROVIDER", "").lower() or ("postgresql" if url.startswith("postgresql") else "sqlite")
        return cls(
            db_provider=provider,
            database_url=url,
            pool_size=int(os.getenv("DB_POOL_SIZE", "10")),
            busy_timeout_ms=int(os.getenv("DB_BUSY_TIMEOUT_MS", "5000")),
            chroma_persist_dir=os.getenv("CHROMA_PERSIST_DIR") or runtime.writable_path("./data/database/chroma", "database/index"),
            docs_root_path=os.getenv("DOCS_ROOT_PATH", "./docs"),
            serverless=runtime.is_serverless,
        )
