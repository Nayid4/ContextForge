"""Env-driven AI provider presets (Strategy selection by configuration; secrets are read server-side only).

Pure function over the seed presets: applies <PROVIDER>_BASE_URL / <PROVIDER>_MODEL overrides and decides which
provider is active from AI_PROVIDER, or auto-detects it from the API keys present in the environment on serverless.
"""

from __future__ import annotations

import os
from typing import Mapping, Sequence

from infrastructure.options.ai_options import AiOptions
from infrastructure.options.runtime_environment import RuntimeEnvironment

Preset = tuple[str, str, str, str, str, str, str, bool]  # provider, engine_type, name, base_url, model, cli_cmd, cli_args, active

PROVIDER_KEY_VARS: dict[str, str] = {
    "anthropic": "ANTHROPIC_API_KEY",
    "openai": "OPENAI_API_KEY",
    "gemini": "GEMINI_API_KEY",
    "openrouter": "OPENROUTER_API_KEY",
    "deepseek": "DEEPSEEK_API_KEY",
}
FALLBACK_PROVIDER = "extractive_fallback"
_LOCAL_ENGINES = {"local_http", "local_cli"}


def detect_active_provider(ai: AiOptions, runtime: RuntimeEnvironment, env: Mapping[str, str]) -> str:
    explicit = (env.get("AI_PROVIDER") or "").strip().lower()
    if explicit:
        return explicit
    if runtime.is_serverless:
        for provider, key_var in PROVIDER_KEY_VARS.items():
            if (env.get(key_var) or "").strip():
                return provider
        return FALLBACK_PROVIDER  # no key, no localhost on serverless: deterministic extractive RAG still works
    return ai.ai_provider


def resolve_seed_presets(
    presets: Sequence[Preset],
    ai: AiOptions | None = None,
    runtime: RuntimeEnvironment | None = None,
    env: Mapping[str, str] | None = None,
) -> tuple[Preset, ...]:
    ai = ai or AiOptions.from_env()
    runtime = runtime or RuntimeEnvironment.detect()
    env = env if env is not None else os.environ
    active = detect_active_provider(ai, runtime, env)
    known = {p[0] for p in presets}
    if active not in known:
        active = FALLBACK_PROVIDER if runtime.is_serverless else "ollama"

    resolved: list[Preset] = []
    for prov, etype, name, url, model, cli_cmd, cli_args, _default_active in presets:
        prefix = prov.upper()
        if prov == "ollama":
            url, model = ai.ollama_base_url, ai.default_llm_model
        url = (env.get(f"{prefix}_BASE_URL") or url).strip()
        model = (env.get(f"{prefix}_MODEL") or model).strip()
        resolved.append((prov, etype, name, url, model, cli_cmd, cli_args, prov == active))
    return tuple(resolved)


def is_local_engine(engine_type: str) -> bool:
    return engine_type in _LOCAL_ENGINES
