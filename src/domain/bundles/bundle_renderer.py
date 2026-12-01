"""Pure renderers turning selected documents into markdown / json / xml / cursorrules payloads (Strategy by format)."""

from __future__ import annotations

import json
from typing import Callable, Sequence
from xml.sax.saxutils import escape, quoteattr

from domain.bundles.bundle_candidate_doc_vo import BundleCandidateDocVO

SUPPORTED_EXPORT_FORMATS: tuple[str, ...] = ("markdown", "json", "xml", "cursorrules")


def _render_markdown(name: str, project_slug: str, docs: Sequence[BundleCandidateDocVO]) -> str:
    lines = [f"# {name}", f"> Proyecto: {project_slug} | Documentos: {len(docs)}", ""]
    for d in docs:
        lines += [f"## [{d.path}] {d.title} (v{d.version_number})", d.content_markdown.strip(), ""]
    return "\n".join(lines).rstrip() + "\n"


def _render_json(name: str, project_slug: str, docs: Sequence[BundleCandidateDocVO]) -> str:
    payload = {
        "name": name,
        "project_slug": project_slug,
        "documents": [
            {"path": d.path, "title": d.title, "module": d.module_name, "version": d.version_number, "content": d.content_markdown.strip()}
            for d in docs
        ],
    }
    return json.dumps(payload, ensure_ascii=False, indent=2)


def _render_xml(name: str, project_slug: str, docs: Sequence[BundleCandidateDocVO]) -> str:
    parts = [f"<bundle name={quoteattr(name)} project={quoteattr(project_slug)}>"]
    for d in docs:
        parts.append(
            f"<document path={quoteattr(d.path)} title={quoteattr(d.title)} version=\"{d.version_number}\">"
            f"{escape(d.content_markdown.strip())}</document>"
        )
    parts.append("</bundle>")
    return "\n".join(parts)


_RENDERERS: dict[str, Callable[[str, str, Sequence[BundleCandidateDocVO]], str]] = {
    "markdown": _render_markdown,
    "cursorrules": _render_markdown,
    "json": _render_json,
    "xml": _render_xml,
}


def render_bundle(export_format: str, name: str, project_slug: str, docs: Sequence[BundleCandidateDocVO]) -> str:
    return _RENDERERS[export_format](name, project_slug, docs)
