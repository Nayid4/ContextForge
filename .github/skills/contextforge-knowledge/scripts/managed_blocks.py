"""Managed auto-generated block parser, surgical patcher, and Markdown normalizer for idempotent writes."""

from __future__ import annotations

from dataclasses import dataclass
import hashlib
import re

_BLOCK_RE = re.compile(
    r"(<!--\s*cf:auto:start\s+id=([A-Za-z0-9_.\-]+)\s*-->)\r?\n?(.*?)\r?\n?(<!--\s*cf:auto:end\s*-->)",
    re.DOTALL,
)


@dataclass(frozen=True)
class ManagedBlock:
    block_id: str
    content: str
    start_idx: int
    end_idx: int


def normalize_markdown(text: str) -> str:
    """Normalizes line endings and trailing whitespace so cosmetic diffs never create new document versions."""
    lines = [line.rstrip() for line in text.replace("\r\n", "\n").replace("\r", "\n").split("\n")]
    return "\n".join(lines).strip() + "\n"


def normalized_hash(text: str) -> str:
    return hashlib.sha256(normalize_markdown(text).encode("utf-8")).hexdigest()


def render_block(block_id: str, body: str) -> str:
    clean_body = body.replace("\r\n", "\n").strip()
    return f"<!-- cf:auto:start id={block_id} -->\n{clean_body}\n<!-- cf:auto:end -->"


def extract_blocks(markdown: str) -> dict[str, ManagedBlock]:
    """Extracts all managed blocks keyed by block_id."""
    found: dict[str, ManagedBlock] = {}
    for m in _BLOCK_RE.finditer(markdown):
        found[m.group(2)] = ManagedBlock(
            block_id=m.group(2),
            content=m.group(3).strip(),
            start_idx=m.start(),
            end_idx=m.end(),
        )
    return found


def patch_managed_blocks(existing_markdown: str, updates: dict[str, str]) -> tuple[str, list[str], bool]:
    """Surgically replaces ONLY the targeted managed blocks while leaving all human text outside markers untouched.

    Returns (new_markdown, touched_block_ids, changed).
    """
    if not updates:
        return existing_markdown, [], False

    touched: list[str] = []
    replaced_ids: set[str] = set()

    def _replace(m: re.Match[str]) -> str:
        bid = m.group(2)
        if bid not in updates:
            return m.group(0)
        replaced_ids.add(bid)
        old_inner = normalize_markdown(m.group(3))
        new_inner = normalize_markdown(updates[bid])
        if old_inner != new_inner:
            touched.append(bid)
        return render_block(bid, updates[bid])

    patched = _BLOCK_RE.sub(_replace, existing_markdown)

    # Append any new managed block IDs that did not yet exist in the document
    missing_ids = [bid for bid in updates if bid not in replaced_ids]
    if missing_ids:
        parts = [patched.rstrip()] if patched.strip() else []
        for bid in missing_ids:
            parts.append(render_block(bid, updates[bid]))
            touched.append(bid)
        patched = "\n\n".join(parts) + "\n"

    changed = normalized_hash(existing_markdown) != normalized_hash(patched)
    return patched, touched, changed
