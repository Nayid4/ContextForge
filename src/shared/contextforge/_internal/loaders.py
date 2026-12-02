"""Filesystem Markdown document loader implementing :class:`IDocumentLoader` (SRP/DIP)."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from contextforge.contracts import IDocumentLoader
from contextforge.models import KnowledgeDocument


def _parse_frontmatter(raw: str) -> tuple[dict[str, Any], str]:
    """Extract simple YAML frontmatter key/value pairs without third-party dependencies."""
    if not raw.startswith("---"):
        return {}, raw
    parts = raw.split("---", 2)
    if len(parts) != 3:
        return {}, raw

    meta: dict[str, Any] = {}
    for line in parts[1].splitlines():
        if ":" not in line:
            continue
        key_raw, val_raw = line.split(":", 1)
        key = key_raw.strip().lower()
        val = val_raw.strip().strip('"').strip("'")
        if val.startswith("[") and val.endswith("]"):
            meta[key] = [item.strip().strip('"').strip("'") for item in val[1:-1].split(",") if item.strip()]
        else:
            meta[key] = val
    return meta, parts[2].strip()


def _extract_title(meta: dict[str, Any], body: str, fallback_stem: str) -> str:
    title = str(meta.get("title") or "").strip()
    if title:
        return title
    for line in body.splitlines():
        if line.startswith("# "):
            return line[2:].strip()
    return fallback_stem.replace("_", " ").replace("-", " ").title()


def parse_markdown_file(file_path: Path, root_dir: Path) -> KnowledgeDocument:
    """Parse a Markdown file with optional YAML frontmatter into a :class:`KnowledgeDocument`."""
    raw = file_path.read_text(encoding="utf-8", errors="replace")
    rel_id = file_path.relative_to(root_dir).as_posix()
    meta, body = _parse_frontmatter(raw)
    title = _extract_title(meta, body, file_path.stem)

    raw_tags = meta.get("tags", ())
    tags = tuple(str(t) for t in raw_tags) if isinstance(raw_tags, list) else ()
    collection = str(meta.get("collection") or meta.get("module") or "general").strip() or "general"

    return KnowledgeDocument(
        doc_id=rel_id,
        title=title,
        content=body,
        collection=collection,
        tags=tags,
        metadata=meta,
    )


class MarkdownDirectoryLoader(IDocumentLoader):
    """Default filesystem loader reading Markdown files recursively from a directory."""

    def load_directory(self, directory: Path, *, pattern: str = "*.md") -> list[KnowledgeDocument]:
        root = directory.resolve()
        if not root.exists() or not root.is_dir():
            raise FileNotFoundError(f"Knowledge directory not found: {root}")
        return [parse_markdown_file(path, root) for path in sorted(root.rglob(pattern)) if path.is_file()]
