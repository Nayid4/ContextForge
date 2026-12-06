"""CLI entrypoint for contextforge-knowledge skill (check, bootstrap, sync, query, update-doc, close-gaps)."""

from __future__ import annotations

import argparse
from pathlib import Path
import sys
from typing import Any

# Allow running directly via `python scripts/cli.py ...` without installing as a package
_SCRIPTS_DIR = Path(__file__).resolve().parent
if str(_SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(_SCRIPTS_DIR))

from __init__ import SKILL_VERSION
from changes import TokenBreakdown, analyze_modules, approx_tokens, get_bounded_git_diff, load_cache, save_cache
from client import ClientConfig, ContextForgeClient
from decision_engine import SyncActionResult, apply_module_sync, format_approver_summary
from skeletons import list_uncovered_stacks, render_deterministic_module_block
from stack_detector import load_or_init_map


def _count_open_drafts(remote_docs: list[dict[str, Any]]) -> int:
    return sum(1 for d in remote_docs if str(d.get("status", "")) in ("draft", "in_review"))


def _cmd_check(args: argparse.Namespace, repo: Path, client: ContextForgeClient) -> int:
    map_cfg, stack = load_or_init_map(repo, client.project_slug, refresh_stack=args.refresh_stack, write_if_missing=False)
    remote_docs = client.list_documents()
    by_path = {str(d["path"]): d for d in remote_docs}
    states = analyze_modules(repo, map_cfg, by_path, current_skill_version=SKILL_VERSION)

    affected = [s for s in states if s.needs_update]
    info_skill = [s for s in states if not s.needs_update and s.skill_version_drift]
    uncovered = list_uncovered_stacks(stack)
    open_drafts = _count_open_drafts(remote_docs)
    max_drafts = int(map_cfg.get("max_open_drafts", 10))
    est_total = sum(s.estimated_tokens for s in affected)

    print(f"# ContextForge Check ({client.project_slug}) — 0 LLM tokens")
    print(f"- Stack detectado: langs={list(stack.languages)}, frameworks={list(stack.frameworks)}, orms={list(stack.orms_and_migrations)}")
    print(f"- Borradores abiertos: {open_drafts}/{max_drafts}")
    print(f"- Modulos evaluados: {len(states)} | Afectados/faltantes: {len(affected)} | Informativos (skill_version): {len(info_skill)}")
    print(f"- Tokens estimados para sincronizar: {est_total}")
    if uncovered:
        print(f"- Stacks sin extractor dedicado: {', '.join(uncovered)}")
    for s in states:
        marker = "AFFECTED" if s.needs_update else ("INFO_SKILL" if s.skill_version_drift else "OK")
        print(f"  [{marker}] {s.doc_path} ({s.name}) -> {s.reason} | hash={s.source_hash} | {s.token_breakdown.format_short()}")
    return 0


def _cmd_bootstrap(args: argparse.Namespace, repo: Path, client: ContextForgeClient) -> int:
    map_cfg, stack = load_or_init_map(
        repo,
        client.project_slug,
        refresh_stack=args.refresh_stack,
        write_if_missing=not args.dry_run and not args.plan,
    )
    remote_docs = client.list_documents()
    open_gaps = client.list_knowledge_gaps(status="open")
    by_path = {str(d["path"]): d for d in remote_docs}
    states = analyze_modules(repo, map_cfg, by_path, current_skill_version=SKILL_VERSION, open_gaps=open_gaps)
    missing = [s for s in states if not s.remote_exists]
    if args.module:
        missing = [s for s in missing if s.name == args.module or s.module_name == args.module]

    uncovered = list_uncovered_stacks(stack)
    est_total = sum(s.estimated_tokens for s in missing)

    if args.plan or args.dry_run:
        print(f"# ContextForge Bootstrap Plan ({client.project_slug})")
        print(f"- Stack: langs={list(stack.languages)} | frameworks={list(stack.frameworks)} | orms={list(stack.orms_and_migrations)} | tests={list(stack.test_locations)}")
        print(f"- Technical-audit seed: {stack.technical_audit_seed or 'ninguno (deteccion por manifiestos)'}")
        print(f"- Documentos faltantes: {len(missing)} | Tokens estimados: {est_total} | Presupuesto (--max-tokens): {args.max_tokens}")
        if uncovered:
            print(f"- Stacks sin extractor: {', '.join(uncovered)}")
        for s in missing:
            print(
                f"  - [{s.kind}] {s.doc_path} (modulo={s.name}, prioridad={s.priority_score}, "
                f"archivos={len(s.source_files)}, {s.token_breakdown.format_short()})"
            )
        return 0

    open_drafts = _count_open_drafts(remote_docs)
    max_drafts = int(map_cfg.get("max_open_drafts", 10))
    budget_left = int(args.max_tokens)
    results: list[SyncActionResult] = []
    uncovered_found: set[str] = set(uncovered)
    measured_llm_total = 0
    narrative_override = Path(args.narrative_file).read_text(encoding="utf-8") if getattr(args, "narrative_file", None) else ""

    for s in missing:
        if s.estimated_tokens > budget_left and s.estimated_tokens > 0:
            results.append(
                SyncActionResult(
                    doc_path=s.doc_path,
                    action="skip_budget",
                    status_after="",
                    touched_blocks=(),
                    reason=f"Omitido por presupuesto --max-tokens (estimado ~{s.estimated_tokens}, disponible {budget_left}).",
                    review_url=f"{client.base_url}/docs/view/{s.doc_path}?project={client.project_slug}",
                )
            )
            continue
        mod_cfg = next((m for m in map_cfg.get("modules", []) if m.get("name") == s.name), {"name": s.name})
        det_block, unc = render_deterministic_module_block(repo, mod_cfg, list(s.source_files), stack)
        uncovered_found.update(unc)
        blocks: dict[str, str] = {"inventory": det_block}
        doc_measured = 0
        if narrative_override:
            blocks["narrative"] = narrative_override
            doc_measured = s.token_breakdown.skeleton_tokens + approx_tokens(narrative_override)
            measured_llm_total += doc_measured
        res, open_drafts = apply_module_sync(
            client,
            s,
            block_updates=blocks,
            open_drafts_count=open_drafts,
            max_open_drafts=max_drafts,
            dry_run=False,
            skill_version=SKILL_VERSION,
        )
        budget_left = max(0, budget_left - s.estimated_tokens)
        print(
            f"  [DOC] {s.doc_path} | estimado: diff={s.token_breakdown.diff_tokens}, skel={s.token_breakdown.skeleton_tokens}, "
            f"doc={s.token_breakdown.existing_doc_tokens}, out={s.token_breakdown.output_tokens} (total={s.estimated_tokens}) "
            f"| medido_llm={doc_measured} ({'agente' if doc_measured else 'solo determinista'})"
        )
        results.append(res)

    print(
        f"# ContextForge Bootstrap ejecutado ({client.project_slug}) — "
        f"tokens estimados: {int(args.max_tokens) - budget_left} | tokens LLM medidos: {measured_llm_total}"
    )
    if uncovered_found:
        print(f"- Extensiones/stacks sin extractor: {', '.join(sorted(uncovered_found))}")
    print(format_approver_summary(results, open_drafts=open_drafts, max_open_drafts=max_drafts))
    return 0


def _cmd_sync(args: argparse.Namespace, repo: Path, client: ContextForgeClient) -> int:
    map_cfg, stack = load_or_init_map(repo, client.project_slug, refresh_stack=args.refresh_stack, write_if_missing=False)
    remote_docs = client.list_documents()
    by_path = {str(d["path"]): d for d in remote_docs}
    states = analyze_modules(
        repo,
        map_cfg,
        by_path,
        current_skill_version=SKILL_VERSION,
        force_skill_upgrade=bool(args.force_skill_upgrade),
    )
    if args.module:
        states = [s for s in states if s.name == args.module or s.module_name == args.module]

    targets = [s for s in states if s.needs_update]
    open_drafts = _count_open_drafts(remote_docs)
    max_drafts = int(map_cfg.get("max_open_drafts", 10))
    budget_left = int(args.max_tokens)
    results: list[SyncActionResult] = []
    cache = load_cache(repo)
    est_total = 0
    measured_llm_total = 0
    narrative_override = Path(args.narrative_file).read_text(encoding="utf-8") if getattr(args, "narrative_file", None) else ""

    for s in targets:
        if s.estimated_tokens > budget_left and s.estimated_tokens > 0:
            results.append(
                SyncActionResult(
                    doc_path=s.doc_path,
                    action="skip_budget",
                    status_after=s.remote_status,
                    touched_blocks=(),
                    reason=f"Fuera de presupuesto --max-tokens (estimado {s.estimated_tokens} > {budget_left}).",
                    review_url=f"{client.base_url}/docs/view/{s.doc_path}?project={client.project_slug}",
                )
            )
            continue

        mod_cfg = next((m for m in map_cfg.get("modules", []) if m.get("name") == s.name), {"name": s.name})
        det_block, _ = render_deterministic_module_block(repo, mod_cfg, list(s.source_files), stack)
        diff_txt, used_diff = get_bounded_git_diff(repo, s.remote_source_commit, list(s.source_files))
        if used_diff and diff_txt:
            det_block += f"\n\n#### Ultimo Cambio Acotado (`{s.remote_source_commit}..{s.head_commit}`)\n- Archivos modificados en diff acotado verificados."

        blocks: dict[str, str] = {"inventory": det_block}
        doc_measured = 0
        if narrative_override:
            blocks["narrative"] = narrative_override
            doc_measured = approx_tokens(diff_txt) + s.token_breakdown.existing_doc_tokens + approx_tokens(narrative_override)

        res, open_drafts = apply_module_sync(
            client,
            s,
            block_updates=blocks,
            open_drafts_count=open_drafts,
            max_open_drafts=max_drafts,
            dry_run=bool(args.dry_run),
            propose_manual_revision=bool(args.propose_manual_revision),
            skill_version=SKILL_VERSION,
        )
        est_total += s.estimated_tokens
        measured_llm_total += doc_measured
        budget_left = max(0, budget_left - s.estimated_tokens)
        print(
            f"  [DOC] {s.doc_path} ({s.token_breakdown.mode}) | estimado: diff={s.token_breakdown.diff_tokens}, "
            f"skel={s.token_breakdown.skeleton_tokens}, doc={s.token_breakdown.existing_doc_tokens}, "
            f"out={s.token_breakdown.output_tokens} (total={s.estimated_tokens}) "
            f"| medido_llm={doc_measured} ({'agente' if doc_measured else '0 tokens LLM — determinista'})"
        )
        cache[s.doc_path] = {"source_hash": s.source_hash, "skill_version": SKILL_VERSION, "action": res.action}
        results.append(res)

    if not args.dry_run:
        save_cache(repo, cache)

    writes = sum(1 for r in results if r.action in ("create", "update_draft", "draft_revision", "update_published"))
    print(f"# ContextForge Sync ({client.project_slug}) — dry_run={bool(args.dry_run)}")
    print(
        f"- Modulos con cambios de fuente: {len(targets)} | Documentos escritos: {writes} "
        f"| Tokens estimados: {est_total} | Tokens LLM medidos: {measured_llm_total}"
    )
    print(format_approver_summary(results, open_drafts=open_drafts, max_open_drafts=max_drafts))
    return 0


def _cmd_query(args: argparse.Namespace, _repo: Path, client: ContextForgeClient) -> int:
    q = str(args.question or "").strip()
    print(f"# ContextForge Query L0->L2 ({client.project_slug}): {q}")
    # L0: Structure via MCP first, fallback REST
    l0 = client.mcp_call_tool("list_project_structure", {"project_slug": client.project_slug})
    if l0:
        print("## L0 (MCP list_project_structure)")
        print(l0[:1500])
    else:
        docs = client.list_documents(status="published")
        print(f"## L0 (REST fallback — {len(docs)} documentos publicados)")
        for d in docs[:30]:
            print(f"- `{d['path']}` — {d['title']} ([{d['module_name']}] v{d['current_version']})")

    if not q:
        return 0

    # L2: Hybrid search via MCP first, fallback REST
    l2 = client.mcp_call_tool("search_project_context", {"query": q, "project_slug": client.project_slug, "top_k": 5})
    if l2:
        print("\n## L2 (MCP search_project_context)")
        print(l2[:2500])
    else:
        hits = client.search_rag(q, top_k=5, include_drafts=False)
        print(f"\n## L2 (REST /api/v1/rag/search — {len(hits)} resultados)")
        for h in hits:
            headers = " > ".join(h.get("headers") or []) or h.get("title", "")
            print(f"- [{h.get('path')} §{headers}] (score={h.get('score', 0):.3f}): {str(h.get('text', ''))[:260]}")
    return 0


def _cmd_update_doc(args: argparse.Namespace, repo: Path, client: ContextForgeClient) -> int:
    map_cfg, stack = load_or_init_map(repo, client.project_slug, refresh_stack=args.refresh_stack, write_if_missing=False)
    remote_docs = client.list_documents()
    by_path = {str(d["path"]): d for d in remote_docs}
    states = analyze_modules(repo, map_cfg, by_path, current_skill_version=SKILL_VERSION, force_skill_upgrade=True)
    target = next((s for s in states if s.doc_path == args.path), None)
    if target is None:
        print(f"Error: '{args.path}' no esta mapeado en .contextforge/map.yaml.")
        return 1
    mod_cfg = next((m for m in map_cfg.get("modules", []) if m.get("name") == target.name), {"name": target.name})
    det_block, _ = render_deterministic_module_block(repo, mod_cfg, list(target.source_files), stack)
    res, open_drafts = apply_module_sync(
        client,
        target,
        block_updates={"inventory": det_block},
        open_drafts_count=_count_open_drafts(remote_docs),
        max_open_drafts=int(map_cfg.get("max_open_drafts", 10)),
        dry_run=bool(args.dry_run),
        propose_manual_revision=bool(args.propose_manual_revision),
        skill_version=SKILL_VERSION,
    )
    print(format_approver_summary([res], open_drafts=open_drafts, max_open_drafts=int(map_cfg.get("max_open_drafts", 10))))
    return 0


def _cmd_close_gaps(args: argparse.Namespace, repo: Path, client: ContextForgeClient) -> int:
    gaps = client.list_knowledge_gaps(status="open")
    print(f"# ContextForge Close-Gaps ({client.project_slug}) — {len(gaps)} vacios abiertos (por recurrencia)")
    for g in gaps[: int(args.limit)]:
        print(f"- [{g.get('occurrences', 1)}x] ({g.get('suggested_module', 'general')}) {g.get('question')}")
    return 0


def build_parser() -> argparse.ArgumentParser:
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--repo", default=".", help="Ruta del repositorio fuente")
    common.add_argument("--url", default=None, help="URL de ContextForge (override CONTEXTFORGE_URL)")
    common.add_argument("--project", default=None, help="Slug de proyecto (override CONTEXTFORGE_PROJECT_SLUG)")
    common.add_argument("--dry-run", action="store_true", help="Muestra plan y tokens estimados sin escribir")
    common.add_argument("--max-tokens", type=int, default=8000, help="Presupuesto maximo de tokens")
    common.add_argument("--max-writes-per-min", type=int, default=None, help="Ritmo maximo de escrituras/min del cliente (default 20)")
    common.add_argument("--narrative-file", default=None, help="Archivo temporal con bloque narrativo redactado por agente")
    common.add_argument("--refresh-stack", action="store_true", help="Redetecta el stack en .contextforge/map.yaml")

    p = argparse.ArgumentParser(
        prog="contextforge-knowledge",
        description="Sincronizacion incremental de conocimiento hacia ContextForge (BD-only).",
    )
    sub = p.add_subparsers(dest="command", required=True)

    sub.add_parser("check", parents=[common], help="0 tokens: reporta documentos afectados/faltantes para CI y PR")

    p_boot = sub.add_parser("bootstrap", parents=[common], help="Auditoria AS-IS y generacion inicial por modulo")
    p_boot.add_argument("--plan", action="store_true", help="Lista faltantes, stack y costo estimado sin escribir")
    p_boot.add_argument("--module", default=None, help="Limitar a un solo modulo")

    p_sync = sub.add_parser("sync", parents=[common], help="Sincronizacion incremental solo de modulos con cambios de fuente")
    p_sync.add_argument("--module", default=None, help="Limitar a un solo modulo")
    p_sync.add_argument("--force-skill-upgrade", action="store_true", help="Regenera tambien docs con distinta skill_version")
    p_sync.add_argument("--propose-manual-revision", action="store_true", help="Propone draft-revision en docs manuales desfasados")

    p_query = sub.add_parser("query", parents=[common], help="Consulta jerarquica L0 -> L1 -> L2")
    p_query.add_argument("question", nargs="?", default="", help="Pregunta o tema a buscar")

    p_upd = sub.add_parser("update-doc", parents=[common], help="Actualizacion dirigida de un documento por ruta")
    p_upd.add_argument("--path", required=True, help="Ruta logica del documento en ContextForge")
    p_upd.add_argument("--propose-manual-revision", action="store_true")

    p_gaps = sub.add_parser("close-gaps", parents=[common], help="Lista y prioriza knowledge gaps abiertos contra el codigo")
    p_gaps.add_argument("--limit", type=int, default=10)
    return p


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    repo = Path(args.repo).resolve()
    client = ContextForgeClient(ClientConfig.from_env(url=args.url, project=args.project, max_writes_per_minute=args.max_writes_per_min))
    dispatch = {
        "check": _cmd_check,
        "bootstrap": _cmd_bootstrap,
        "sync": _cmd_sync,
        "query": _cmd_query,
        "update-doc": _cmd_update_doc,
        "close-gaps": _cmd_close_gaps,
    }
    return dispatch[args.command](args, repo, client)


if __name__ == "__main__":
    raise SystemExit(main())
