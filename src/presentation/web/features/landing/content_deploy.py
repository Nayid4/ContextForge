"""Deployment guide data: environment variables for Vercel (kept in sync with .env.example)."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class EnvVar:
    name: str
    required: bool
    source: str  # "manual" | "auto"
    description: str


ENV_VARS: tuple[EnvVar, ...] = (
    EnvVar("JWT_SECRET_KEY", True, "manual", "Firma de tokens JWT. En producción de Vercel la app no arranca con el valor de desarrollo."),
    EnvVar("MASTER_VAULT_KEY", True, "manual", "Cifra con AES-256-GCM las API keys guardadas en base de datos (≥ 32 caracteres)."),
    EnvVar("DATABASE_URL", True, "auto", "PostgreSQL con pooler (Neon / Vercel Postgres / Supabase). Acepta postgres:// y sslmode=require."),
    EnvVar("BLOB_READ_WRITE_TOKEN", True, "auto", "Activa el adaptador Vercel Blob para adjuntos y bundles (el disco de Vercel es efímero)."),
    EnvVar("AI_PROVIDER", False, "manual", "ollama | openai | gemini | anthropic | openrouter | deepseek | extractive_fallback. Se autodetecta por API key."),
    EnvVar("ANTHROPIC_API_KEY / OPENAI_API_KEY / GEMINI_API_KEY", False, "manual", "Solo servidor; la interfaz nunca recibe la clave (se muestra enmascarada)."),
    EnvVar("<PROVEEDOR>_MODEL / <PROVEEDOR>_BASE_URL", False, "manual", "Modelo y endpoint por proveedor, p. ej. OPENAI_MODEL=gpt-4o-mini."),
    EnvVar("APP_URL", False, "auto", "URL pública. Si falta se usa VERCEL_PROJECT_PRODUCTION_URL / VERCEL_URL."),
    EnvVar("CONTEXTFORGE_BOOTSTRAP_ADMIN_PASSWORD", False, "manual", "Contraseña inicial del Admin. Si falta se genera una aleatoria y se escribe en los logs."),
)
