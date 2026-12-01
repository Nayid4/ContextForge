"""Pure domain serializer for Context Bundles across Markdown, CursorRules, JSON, and XML."""

from __future__ import annotations

import json
from typing import Sequence
import xml.sax.saxutils as saxutils

from domain.bundles.bundle_candidate_doc_vo import BundleCandidateDocVO
from domain.bundles.bundle_export_format import BundleExportFormat


def serialize_bundle(
    *,
    name: str,
    project_slug: str,
    fmt: BundleExportFormat,
    docs: Sequence[BundleCandidateDocVO],
    est_tokens: int,
    max_tokens: int,
    include_toc: bool = True,
    include_guidelines: bool = True,
) -> str:
    if fmt == BundleExportFormat.JSON:
        return json.dumps(
            {
                "bundle_name": name,
                "project_slug": project_slug,
                "estimated_tokens": est_tokens,
                "max_tokens": max_tokens,
                "documents": [
                    {
                        "path": d.path,
                        "title": d.title,
                        "module": d.module_name,
                        "version": d.version_number,
                        "sha256": d.content_hash,
                        "content": d.content_markdown,
                    }
                    for d in docs
                ],
            },
            ensure_ascii=False,
            indent=2,
        )
    if fmt == BundleExportFormat.XML:
        lines = [
            '<?xml version="1.0" encoding="UTF-8"?>',
            f'<bundle name="{saxutils.escape(name)}" project="{saxutils.escape(project_slug)}" max_tokens="{max_tokens}">',
        ]
        for d in docs:
            lines.append(
                f'  <document path="{saxutils.escape(d.path)}" title="{saxutils.escape(d.title)}" version="{d.version_number}" sha256="{d.content_hash}">'
            )
            lines.append(f"    {saxutils.escape(d.content_markdown)}")
            lines.append("  </document>")
        lines.append("</bundle>")
        return "\n".join(lines)

    header_prefix = "# Cursor Rules & Architecture Context" if fmt == BundleExportFormat.CURSORRULES else "# Context Bundle"
    parts = [
        f"{header_prefix}: {name}",
        f"> Proyecto: `{project_slug}` | Documentos: `{len(docs)}` | Presupuesto: `{est_tokens}/{max_tokens}` tokens",
        "",
    ]
    if include_guidelines:
        parts.extend(
            [
                "## Directivas de Verificación",
                "- Respeta estrictamente las reglas de negocio y contratos documentados en este bundle.",
                "- Cita la ruta del documento fuente (`[ruta.md]`) al justificar decisiones técnicas.",
                "",
            ]
        )
    if include_toc and docs:
        parts.append("## Tabla de Contenidos")
        for idx, d in enumerate(docs, start=1):
            parts.append(f"{idx}. `{d.path}` — {d.title} (v{d.version_number})")
        parts.append("")
    for d in docs:
        parts.append(f"---\n## [{d.path}] {d.title} (v{d.version_number})\n\n{d.content_markdown.strip()}\n")
    return "\n".join(parts)
