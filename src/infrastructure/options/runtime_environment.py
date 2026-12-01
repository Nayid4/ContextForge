"""Runtime environment detection (local vs. Vercel serverless) — single source of truth (SRP)."""

from __future__ import annotations

from dataclasses import dataclass
import os
from pathlib import Path

_TRUTHY = {"1", "true", "yes", "on"}

VERCEL_TMP_ROOT = "/tmp/contextforge"


def env_flag(name: str, default: bool = False) -> bool:
    raw = os.getenv(name)
    if raw is None or not raw.strip():
        return default
    return raw.strip().lower() in _TRUTHY


@dataclass(frozen=True)
class RuntimeEnvironment:
    """Describes where the process runs. Serverless filesystems are read-only except /tmp (ephemeral)."""

    is_vercel: bool
    is_serverless: bool
    vercel_env: str  # production | preview | development | ""

    @classmethod
    def detect(cls) -> RuntimeEnvironment:
        on_vercel = env_flag("VERCEL")
        serverless = on_vercel or env_flag("SERVERLESS") or bool(os.getenv("AWS_LAMBDA_FUNCTION_NAME"))
        return cls(is_vercel=on_vercel, is_serverless=serverless, vercel_env=os.getenv("VERCEL_ENV", "").lower())

    @property
    def is_production(self) -> bool:
        return self.vercel_env == "production" or os.getenv("APP_ENV", "").lower() in {"prod", "production"}

    def writable_path(self, local_default: str, tmp_name: str) -> str:
        """Returns the local default in dev, or a /tmp location when the code bundle is read-only."""
        if not self.is_serverless:
            return local_default
        return str(Path(VERCEL_TMP_ROOT) / tmp_name)


def public_app_url() -> str:
    """Public base URL: APP_URL (explicit) > VERCEL_PROJECT_PRODUCTION_URL > VERCEL_URL > localhost."""
    explicit = os.getenv("APP_URL", "").strip().rstrip("/")
    if explicit:
        return explicit
    for var in ("VERCEL_PROJECT_PRODUCTION_URL", "VERCEL_URL"):
        host = os.getenv(var, "").strip().rstrip("/")
        if host:
            return host if host.startswith("http") else f"https://{host}"
    return f"http://127.0.0.1:{os.getenv('CONTEXTFORGE_PORT', '8000')}"


# Defaults baked into the code for local development only. They must never protect a public deployment.
INSECURE_DEFAULT_SECRETS: dict[str, str] = {
    "JWT_SECRET_KEY": "contextforge-dev-secret-key-256bit-minimum-length-2026",
    "MASTER_VAULT_KEY": "contextforge-master-vault-key-32b!",
}


def apply_serverless_safe_defaults() -> None:
    """Secure-by-default configuration for public serverless deployments (explicit env vars always win).

    Without this, AUTH_MODE=local would grant anonymous Admin to anyone who knows the public Vercel URL.
    """
    runtime = RuntimeEnvironment.detect()
    if not runtime.is_serverless:
        return
    os.environ.setdefault("AUTH_MODE", "enterprise_rbac")
    os.environ.setdefault("APP_ENV", "prod" if runtime.is_production else "qa")
    os.environ.setdefault("CORS_ALLOWED_ORIGINS", public_app_url())
    os.environ.setdefault("CONTEXTFORGE_STRICT_BIND_CHECK", "false")  # no bind host in serverless


def insecure_secrets_in_use() -> list[str]:
    """Names of secrets still using the development defaults (or unset, which falls back to them)."""
    return [
        name
        for name, default in INSECURE_DEFAULT_SECRETS.items()
        if os.getenv(name, default).strip() in {default, "", "change-this-256-bit-secret-in-production-contextforge-2026"}
        or os.getenv(name, default).startswith("change-this")
    ]
