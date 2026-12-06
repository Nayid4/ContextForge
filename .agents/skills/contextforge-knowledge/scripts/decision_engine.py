"""Explicit 6-row state decision engine, max_open_drafts cap, 409 recovery, and approver summary."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any
import urllib.parse

from __init__ import SKILL_NAME, SKILL_VERSION
from changes import ModuleChangeState
from client import ContextForgeApiError, ContextForgeClient
from managed_blocks import normalized_hash, patch_managed_blocks, render_block
from secrets_scanner import scan_and_redact


@dataclass(frozen=True)
class SyncActionResult:
    doc_path: str
    action: str  # create | update_draft | draft_revision | update_published | patch_metadata | report_manual | skip_max_drafts | skip_conflict | skip_no_change | dry_run
    status_after: str
    touched_blocks: tuple[str, ...]
    reason: str
    review_url: str


def build_provenance_metadata(state: ModuleChangeState, *, skill_version: str = SKILL_VERSION) -> dict[str, Any]:
    return {
        "source_hash": state.source_hash,
        "source_commit": state.head_commit,
        "source_paths": list(state.source_files[:40]),
        "skill_version": skill_version,
        "generated_by": SKILL_NAME,
    }


def _review_url(base_url: str, project_slug: str, doc_path: str) -> str:
    return f"{base_url.rstrip('/')}/docs/view/{doc_path}?project={urllib.parse.quote(project_slug, safe='')}"


def decide_action(
    state: ModuleChangeState,
    *,
    content_changed: bool,
    open_drafts_count: int,
    max_open_drafts: int,
    propose_manual_revision: bool = False,
) -> str:
    """Implements the exact 6-row decision table for document synchronization.

    Row 1: missing -> create (subject to max_open_drafts when creating non-published)
    Row 2: exists, without 'auto-generated' -> report_manual (or draft_revision only if propose_manual_revision)
    Row 3: exists, draft/in_review, with 'auto-generated' -> update_draft (If-Match) or patch_metadata if unchanged
    Row 4: exists, published, narrative -> draft_revision (subject to max_open_drafts) or patch_metadata if unchanged
    Row 5: exists, published, deterministic & deterministic_auto_publish=True -> update_published or patch_metadata if unchanged
    Row 6: any existing auto-generated with no normalized content change -> patch_metadata
    """
    if not state.remote_exists:
        will_publish = state.kind == "deterministic" and state.deterministic_auto_publish
        if not will_publish and open_drafts_count >= max_open_drafts:
            return "skip_max_drafts"
        return "create"

    is_auto = "auto-generated" in state.remote_tags
    if not is_auto:
        if propose_manual_revision:
            if open_drafts_count >= max_open_drafts:
                return "skip_max_drafts"
            return "draft_revision_manual"
        return "report_manual"

    if not content_changed:
        return "patch_metadata"

    if state.remote_status in ("draft", "in_review"):
        return "update_draft"

    if state.remote_status == "published":
        if state.kind == "deterministic" and state.deterministic_auto_publish:
            return "update_published"
        if open_drafts_count >= max_open_drafts:
            return "skip_max_drafts"
        return "draft_revision"

    return "patch_metadata"


def apply_module_sync(
    client: ContextForgeClient,
    state: ModuleChangeState,
    *,
    block_updates: dict[str, str],
    open_drafts_count: int,
    max_open_drafts: int = 10,
    dry_run: bool = False,
    propose_manual_revision: bool = False,
    skill_version: str = SKILL_VERSION,
) -> tuple[SyncActionResult, int]:
    """Applies one module sync obeying the 6-row decision table, managed blocks, secret redaction, and 409 handling."""
    # Redact secrets from every block BEFORE any network write
    safe_blocks: dict[str, str] = {}
    for bid, body in block_updates.items():
        redacted, _ = scan_and_redact(body)
        safe_blocks[bid] = redacted

    provenance = build_provenance_metadata(state, skill_version=skill_version)
    url = _review_url(client.base_url, client.project_slug, state.doc_path)
    base_tags = ["auto-generated", f"source:{state.name}"]

    # Row 1: Document does not exist yet
    if not state.remote_exists:
        action = decide_action(state, content_changed=True, open_drafts_count=open_drafts_count, max_open_drafts=max_open_drafts)
        if action == "skip_max_drafts":
            return (
                SyncActionResult(
                    doc_path=state.doc_path,
                    action="skip_max_drafts",
                    status_after="",
                    touched_blocks=(),
                    reason=f"Tope max_open_drafts ({max_open_drafts}) alcanzado; no se creo borrador nuevo.",
                    review_url=url,
                ),
                open_drafts_count,
            )
        target_status = "published" if (state.kind == "deterministic" and state.deterministic_auto_publish) else "in_review"
        initial_md = f"# {state.title}\n\n" + "\n\n".join(render_block(bid, body) for bid, body in safe_blocks.items()) + "\n"
        if dry_run:
            return (
                SyncActionResult(
                    doc_path=state.doc_path,
                    action="dry_run",
                    status_after=target_status,
                    touched_blocks=tuple(safe_blocks.keys()),
                    reason=f"Crearia documento ({target_status}) con {len(safe_blocks)} bloque(s).",
                    review_url=url,
                ),
                open_drafts_count + (0 if target_status == "published" else 1),
            )
        client.create_document(
            path=state.doc_path,
            title=state.title,
            content_markdown=initial_md,
            module_name=state.module_name,
            tags=base_tags,
            status=target_status,
            metadata=provenance,
            summary=f"Documentacion generada por {SKILL_NAME} v{skill_version}",
        )
        new_drafts = open_drafts_count + (0 if target_status == "published" else 1)
        return (
            SyncActionResult(
                doc_path=state.doc_path,
                action="create",
                status_after=target_status,
                touched_blocks=tuple(safe_blocks.keys()),
                reason=f"Documento nuevo creado en estado {target_status}.",
                review_url=url,
            ),
            new_drafts,
        )

    # Fetch detail ONLY for affected existing document (token/bandwidth saving rule 8)
    detail = client.get_document_detail(state.doc_path)
    existing_md = str(detail.get("content_markdown") or "")
    etag = str(detail.get("etag") or state.remote_etag)
    existing_tags = list(detail.get("tags") or state.remote_tags)

    patched_md, touched, content_changed = patch_managed_blocks(existing_md, safe_blocks)
    if not content_changed and normalized_hash(existing_md) == normalized_hash(patched_md):
        content_changed = False

    action = decide_action(
        state,
        content_changed=content_changed,
        open_drafts_count=open_drafts_count,
        max_open_drafts=max_open_drafts,
        propose_manual_revision=propose_manual_revision,
    )

    if action == "report_manual":
        if not dry_run:
            client.report_knowledge_gap(
                f"Posible desfase en documento manual '{state.doc_path}' tras cambios en modulo '{state.name}' ({state.head_commit})."
            )
        return (
            SyncActionResult(
                doc_path=state.doc_path,
                action="report_manual",
                status_after=state.remote_status,
                touched_blocks=(),
                reason="Documento manual sin etiqueta auto-generated: nunca sobrescrito; reportado como knowledge gap.",
                review_url=url,
            ),
            open_drafts_count,
        )

    if action == "skip_max_drafts":
        return (
            SyncActionResult(
                doc_path=state.doc_path,
                action="skip_max_drafts",
                status_after=state.remote_status,
                touched_blocks=(),
                reason=f"Tope max_open_drafts ({max_open_drafts}) alcanzado; se omitio creacion de draft-revision.",
                review_url=url,
            ),
            open_drafts_count,
        )

    if dry_run:
        return (
            SyncActionResult(
                doc_path=state.doc_path,
                action="dry_run",
                status_after=state.remote_status,
                touched_blocks=tuple(touched),
                reason=f"Ejecutaria '{action}' sobre bloques {list(touched) or ['ninguno']}.",
                review_url=url,
            ),
            open_drafts_count,
        )

    if action == "patch_metadata":
        client.patch_metadata(path=state.doc_path, metadata=provenance)
        return (
            SyncActionResult(
                doc_path=state.doc_path,
                action="patch_metadata",
                status_after=state.remote_status,
                touched_blocks=(),
                reason="Sin cambio de contenido normalizado: se actualizo solo metadata (0 versiones nuevas, 0 reindexado).",
                review_url=url,
            ),
            open_drafts_count,
        )

    # Preserve existing tags + ensure stable auto tags when auto-generated
    merged_tags = sorted(set(existing_tags) | (set(base_tags) if "auto-generated" in existing_tags else set()))

    def _execute_write(curr_etag: str, curr_md: str) -> tuple[str, int]:
        if action in ("update_draft", "update_published"):
            res = client.update_document(
                path=state.doc_path,
                title=str(detail.get("title") or state.title),
                content_markdown=curr_md,
                module_name=str(detail.get("module_name") or state.module_name),
                tags=merged_tags,
                etag=curr_etag,
                metadata=provenance,
            )
            return str(res.get("status") or state.remote_status), open_drafts_count
        # draft_revision or draft_revision_manual
        res = client.create_draft_revision(
            path=state.doc_path,
            title=str(detail.get("title") or state.title),
            content_markdown=curr_md,
            etag=curr_etag,
            tags=merged_tags if action == "draft_revision" else None,
            metadata=provenance if action == "draft_revision" else None,
        )
        return str(res.get("status") or "draft"), open_drafts_count + 1

    try:
        st_after, new_drafts = _execute_write(etag, patched_md)
        return (
            SyncActionResult(
                doc_path=state.doc_path,
                action=action,
                status_after=st_after,
                touched_blocks=tuple(touched),
                reason=f"Bloques actualizados: {', '.join(touched) or 'contenido'}.",
                review_url=url,
            ),
            new_drafts,
        )
    except ContextForgeApiError as exc:
        if exc.status_code != 409:
            raise
        # BR-03 409 concurrent_modification: re-read once, re-patch managed blocks cleanly, or skip & report (never force)
        fresh = client.get_document_detail(state.doc_path)
        fresh_md = str(fresh.get("content_markdown") or "")
        fresh_etag = str(fresh.get("etag") or "")
        if not fresh_etag or fresh_etag == etag:
            return (
                SyncActionResult(
                    doc_path=state.doc_path,
                    action="skip_conflict",
                    status_after=str(fresh.get("status") or state.remote_status),
                    touched_blocks=(),
                    reason="Conflicto 409 concurrent_modification: omitido sin forzar escritura.",
                    review_url=url,
                ),
                open_drafts_count,
            )
        repatched_md, retouched, rechanged = patch_managed_blocks(fresh_md, safe_blocks)
        if not rechanged:
            client.patch_metadata(path=state.doc_path, metadata=provenance)
            return (
                SyncActionResult(
                    doc_path=state.doc_path,
                    action="patch_metadata",
                    status_after=str(fresh.get("status") or state.remote_status),
                    touched_blocks=(),
                    reason="Tras relectura por 409 el contenido ya coincide; actualizado solo metadata.",
                    review_url=url,
                ),
                open_drafts_count,
            )
        try:
            st_after, new_drafts = _execute_write(fresh_etag, repatched_md)
            return (
                SyncActionResult(
                    doc_path=state.doc_path,
                    action=action,
                    status_after=st_after,
                    touched_blocks=tuple(retouched),
                    reason=f"Fusionado tras 409 concurrent_modification (bloques: {', '.join(retouched)}).",
                    review_url=url,
                ),
                new_drafts,
            )
        except ContextForgeApiError as exc2:
            if exc2.status_code == 409:
                return (
                    SyncActionResult(
                        doc_path=state.doc_path,
                        action="skip_conflict",
                        status_after=str(fresh.get("status") or state.remote_status),
                        touched_blocks=(),
                        reason="Segundo conflicto 409 concurrent_modification: documento omitido sin forzar.",
                        review_url=url,
                    ),
                    open_drafts_count,
                )
            raise


def format_approver_summary(results: list[SyncActionResult], *, open_drafts: int, max_open_drafts: int) -> str:
    """Produces a concise end-of-run summary for human reviewers/approvers."""
    lines = ["## Resumen para Aprobacion", f"- Borradores abiertos: {open_drafts} / {max_open_drafts}"]
    if not results:
        lines.append("- Sin acciones realizadas (0 documentos escritos).")
        return "\n".join(lines)
    for r in results:
        lines.append(f"- `{r.doc_path}` | accion: `{r.action}` | estado: `{r.status_after or 'n/a'}` | {r.reason} | {r.review_url}")
    return "\n".join(lines)
