"""Deterministic zero-dependency fallback LLM provider (SRP)."""

from __future__ import annotations

from contextforge._internal.constants import DEFAULT_EXTRACTIVE_MAX_LINES
from contextforge.contracts import ILLMProvider


class ExtractiveFallbackLLMProvider(ILLMProvider):
    """Deterministic local synthesizer used when no external LLM backend is injected.

    Guarantees that ``ContextForge.ask()`` works out of the box without API keys
    or external model servers while preserving exact source attribution.
    """

    @property
    def provider_name(self) -> str:
        return "extractive-local"

    def generate(self, prompt: str, *, system_prompt: str | None = None) -> str:
        lines = [line.strip() for line in prompt.splitlines() if line.strip()]
        context_lines = [line for line in lines if line.startswith("[") or not line.startswith("Question:")]
        excerpt = "\n".join(context_lines[:DEFAULT_EXTRACTIVE_MAX_LINES]).strip()
        if not excerpt:
            return "No relevant knowledge fragments were found to answer this question."
        return f"Grounded synthesis from indexed knowledge base:\n{excerpt}"
