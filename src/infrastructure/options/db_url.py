"""Database URL resolution & normalization for Vercel Postgres / Neon / Supabase (pure functions, no I/O)."""

from __future__ import annotations

import os
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

# Priority: explicit DATABASE_URL, then the pooled URL injected by Vercel Postgres / Neon / Supabase integrations.
POOLED_URL_ENV_VARS: tuple[str, ...] = ("DATABASE_URL", "POSTGRES_URL", "POSTGRES_PRISMA_URL", "SUPABASE_DB_URL")
DIRECT_URL_ENV_VARS: tuple[str, ...] = ("DATABASE_URL_UNPOOLED", "POSTGRES_URL_NON_POOLING")

# libpq-only query params that asyncpg rejects.
_DROPPED_PARAMS = {"channel_binding", "pgbouncer", "supa", "connect_timeout", "options"}


def first_env(names: tuple[str, ...], env: dict[str, str] | None = None) -> str:
    source = env if env is not None else os.environ
    for name in names:
        value = (source.get(name) or "").strip()
        if value:
            return value
    return ""


def normalize_async_database_url(url: str) -> str:
    """Converts postgres://, postgresql:// and sslmode=... into the SQLAlchemy asyncpg dialect.

    SQLite/other already-async URLs are returned unchanged.
    """
    raw = url.strip()
    if not raw:
        return raw
    scheme, sep, rest = raw.partition("://")
    if not sep:
        return raw
    scheme_l = scheme.lower()
    if scheme_l in {"postgres", "postgresql", "postgresql+psycopg2", "postgresql+psycopg"}:
        scheme_l = "postgresql+asyncpg"
    if not scheme_l.startswith("postgresql+asyncpg"):
        return f"{scheme}://{rest}"

    parts = urlsplit(f"{scheme_l}://{rest}")
    query: list[tuple[str, str]] = []
    for key, value in parse_qsl(parts.query, keep_blank_values=True):
        if key == "sslmode":
            if value in {"require", "verify-ca", "verify-full", "prefer"}:
                query.append(("ssl", "require"))
            continue
        if key in _DROPPED_PARAMS:
            continue
        query.append((key, value))
    return urlunsplit((parts.scheme, parts.netloc, parts.path, urlencode(query), parts.fragment))


def is_postgres_url(url: str) -> bool:
    return url.lower().startswith("postgresql")


def redact_database_url(url: str) -> str:
    """Hides the password for logs/diagnostics."""
    parts = urlsplit(url)
    if parts.password:
        netloc = parts.netloc.replace(f":{parts.password}@", ":***@")
        return urlunsplit((parts.scheme, netloc, parts.path, parts.query, parts.fragment))
    return url
