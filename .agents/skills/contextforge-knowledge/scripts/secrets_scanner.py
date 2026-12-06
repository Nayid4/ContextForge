"""Secret & credential scanner/redactor applied before sending any text to an LLM or ContextForge."""

from __future__ import annotations

from dataclasses import dataclass
import re


@dataclass(frozen=True)
class SecretFinding:
    kind: str
    line_number: int
    preview: str


_SECRET_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("PEM_PRIVATE_KEY", re.compile(r"-----BEGIN [A-Z0-9 ]*PRIVATE KEY-----[\s\S]*?-----END [A-Z0-9 ]*PRIVATE KEY-----")),
    ("CONTEXTFORGE_KEY", re.compile(r"\bcf_(?:live|pub)_[A-Za-z0-9_\-]{12,}\b")),
    ("OPENAI_KEY", re.compile(r"\bsk-(?:proj-|live-|test-)?[A-Za-z0-9_\-]{20,}\b")),
    ("GITHUB_TOKEN", re.compile(r"\b(?:ghp|gho|ghu|ghs|ghr)_[A-Za-z0-9]{20,}\b")),
    ("AWS_ACCESS_KEY", re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
    ("GOOGLE_API_KEY", re.compile(r"\bAIza[0-9A-Za-z_\-]{25,}\b")),
    ("JWT_TOKEN", re.compile(r"\beyJ[A-Za-z0-9_\-]{10,}\.eyJ[A-Za-z0-9_\-]{10,}\.[A-Za-z0-9_\-]{10,}\b")),
    (
        "CONNECTION_STRING",
        re.compile(r"\b(?:postgres(?:ql)?|mysql|mongodb(?:\+srv)?|redis|amqp|mssql)(?:\+[a-z0-9_]+)?://[^\s:@\"']+:[^\s@\"']+@[^\s\"']+"),
    ),
    (
        "ENV_SECRET_ASSIGNMENT",
        re.compile(
            r"(?im)^([ \t]*(?:export[ \t]+)?[A-Z0-9_]*(?:SECRET|PASSWORD|PASSWD|API_KEY|APIKEY|TOKEN|PRIVATE_KEY|ACCESS_KEY|CLIENT_SECRET)[A-Z0-9_]*[ \t]*=[ \t]*)([^\s#\"']+|\"[^\"\n]*\"|'[^'\n]*')"
        ),
    ),
    (
        "INLINE_SECRET_VALUE",
        re.compile(
            r"(?i)(\b(?:password|passwd|api_key|secret_key|access_token|client_secret|master_vault_key)\b\s*[:=]\s*['\"])([^'\"\n]{6,})(['\"])"
        ),
    ),
)

_SAFE_PLACEHOLDERS: frozenset[str] = frozenset(
    {
        "",
        "changeme",
        "change_me",
        "your_api_key",
        "your-api-key",
        "placeholder",
        "example",
        "none",
        "null",
        "false",
        "true",
        "<redacted>",
    }
)


def _is_placeholder(raw: str) -> bool:
    cleaned = raw.strip().strip("\"'").lower()
    return (
        cleaned in _SAFE_PLACEHOLDERS
        or cleaned.startswith("${")
        or cleaned.startswith("<")
        or cleaned.startswith("[redacted")
        or cleaned.startswith("your_")
        or cleaned.startswith("xxx")
    )


def scan_and_redact(text: str) -> tuple[str, list[SecretFinding]]:
    """Scans text for secrets/credentials and replaces them with deterministic [REDACTED:<KIND>] tokens."""
    if not text:
        return text, []

    findings: list[SecretFinding] = []
    redacted = text

    for kind, pattern in _SECRET_PATTERNS:
        if kind == "ENV_SECRET_ASSIGNMENT":
            def _sub_env(m: re.Match[str], _kind: str = kind) -> str:
                val = m.group(2)
                if _is_placeholder(val):
                    return m.group(0)
                line_no = redacted[: m.start()].count("\n") + 1
                findings.append(SecretFinding(kind=_kind, line_number=line_no, preview=m.group(1).strip()))
                return f"{m.group(1)}[REDACTED:{_kind}]"

            redacted = pattern.sub(_sub_env, redacted)
        elif kind == "INLINE_SECRET_VALUE":
            def _sub_inline(m: re.Match[str], _kind: str = kind) -> str:
                val = m.group(2)
                if _is_placeholder(val):
                    return m.group(0)
                line_no = redacted[: m.start()].count("\n") + 1
                findings.append(SecretFinding(kind=_kind, line_number=line_no, preview=m.group(1).strip()))
                return f"{m.group(1)}[REDACTED:{_kind}]{m.group(3)}"

            redacted = pattern.sub(_sub_inline, redacted)
        else:
            def _sub_plain(m: re.Match[str], _kind: str = kind) -> str:
                val = m.group(0)
                if _is_placeholder(val):
                    return val
                line_no = redacted[: m.start()].count("\n") + 1
                findings.append(SecretFinding(kind=_kind, line_number=line_no, preview=f"{val[:8]}..."))
                return f"[REDACTED:{_kind}]"

            redacted = pattern.sub(_sub_plain, redacted)

    return redacted, findings


def contains_secrets(text: str) -> bool:
    _, findings = scan_and_redact(text)
    return len(findings) > 0
