"""Deterministic change detection, source_hash computation (decoupled from skill_version), git diff, and cache."""

from __future__ import annotations

from dataclasses import dataclass
import fnmatch
import hashlib
import json
from pathlib import Path
import subprocess
from typing import Any

from stack_detector import CACHE_RELATIVE_PATH

_ALWAYS_IGNORE_PARTS: frozenset[str] = frozenset({".git", ".venv", "venv", "node_modules", "__pycache__", ".mypy_cache", ".pytest_cache"})


@dataclass(frozen=True)
class ModuleChangeState:
    name: str
    doc_path: str
    title: str
    module_name: str
    kind: str
    deterministic_auto_publish: bool
    source_files: tuple[str, ...]
    source_hash: str
    head_commit: str
    remote_exists: bool
    remote_status: str
    remote_etag: str
    remote_version: int
    remote_content_hash: str
    remote_tags: tuple[str, ...]
    remote_source_hash: str
    remote_source_commit: str
    remote_skill_version: str
    needs_update: bool
    skill_version_drift: bool
    reason: str
    estimated_tokens: int
    priority_score: int


def _run_git(repo_root: Path, args: list[str]) -> tuple[int, str]:
    try:
        res = subprocess.run(
            ["git", *args],
            cwd=str(repo_root),
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            check=False,
        )
        return res.returncode, res.stdout.strip()
    except OSError:
        return 1, ""


def get_head_commit(repo_root: Path) -> str:
    rc, out = _run_git(repo_root, ["rev-parse", "--short=12", "HEAD"])
    return out if rc == 0 and out else "no-git"


def is_commit_reachable(repo_root: Path, commit_sha: str) -> bool:
    if not commit_sha or commit_sha == "no-git":
        return False
    rc, _ = _run_git(repo_root, ["merge-base", "--is-ancestor", commit_sha, "HEAD"])
    return rc == 0


def get_bounded_git_diff(repo_root: Path, base_commit: str, source_files: list[str], max_chars: int = 8000) -> tuple[str, bool]:
    """Returns (diff_text, used_git_diff). Falls back cleanly if base_commit is unreachable (rebase/squash/shallow)."""
    if not source_files or not is_commit_reachable(repo_root, base_commit):
        return "", False
    rc, out = _run_git(repo_root, ["diff", "-U3", f"{base_commit}..HEAD", "--", *source_files[:100]])
    if rc != 0:
        return "", False
    return out[:max_chars], True


def _matches_any(rel_posix: str, patterns: list[str]) -> bool:
    for pat in patterns:
        norm_pat = pat.replace("\\", "/")
        if fnmatch.fnmatch(rel_posix, norm_pat):
            return True
        if norm_pat.endswith("/**/*"):
            prefix = norm_pat[:-5].rstrip("/")
            if rel_posix == prefix or rel_posix.startswith(prefix + "/"):
                return True
    return False


def resolve_module_sources(repo_root: Path, source_globs: list[str], ignore_globs: list[str]) -> list[str]:
    """Resolves mapped module files deterministically, filtering noise (lockfiles, binaries, venv, etc.)."""
    matched: set[str] = set()
    for pat in source_globs:
        clean = pat.replace("\\", "/")
        # Direct file path fast path
        direct = repo_root / clean
        if direct.is_file():
            rel = direct.relative_to(repo_root).as_posix()
            if not _matches_any(rel, ignore_globs):
                matched.add(rel)
            continue
        for candidate in repo_root.glob(clean):
            if not candidate.is_file():
                continue
            rel_parts = candidate.relative_to(repo_root).parts
            if any(part in _ALWAYS_IGNORE_PARTS for part in rel_parts):
                continue
            rel = candidate.relative_to(repo_root).as_posix()
            if _matches_any(rel, ignore_globs):
                continue
            matched.add(rel)
    return sorted(matched)


def compute_source_hash(repo_root: Path, rel_paths: list[str]) -> str:
    """Computes deterministic SHA-256 over ONLY mapped source file contents (decoupled from skill_version)."""
    hasher = hashlib.sha256()
    for rel in sorted(rel_paths):
        full = repo_root / rel
        if not full.is_file():
            continue
        hasher.update(rel.encode("utf-8"))
        hasher.update(b"\x00")
        raw = full.read_bytes()
        # Normalize CRLF -> LF so Windows/Linux clones produce identical source_hash
        hasher.update(raw.replace(b"\r\n", b"\n"))
        hasher.update(b"\x00")
    return hasher.hexdigest()[:16]


def estimate_module_tokens(repo_root: Path, rel_paths: list[str], kind: str) -> int:
    """Estimates compact skeleton + prompt token budget (0 LLM tokens for pure deterministic modules)."""
    if kind == "deterministic":
        return 0
    total_chars = 0
    for rel in rel_paths[:80]:
        full = repo_root / rel
        if full.is_file():
            try:
                total_chars += min(full.stat().st_size, 12_000)
            except OSError:
                pass
    # Skeleton compression reduces raw input by ~75%
    skeleton_tokens = max(120, int((total_chars * 0.25) / 4))
    return min(skeleton_tokens, 6000)


def compute_priority_score(repo_root: Path, rel_paths: list[str], open_gaps: list[dict[str, Any]], module_name: str) -> int:
    """Prioritizes bootstrap/sync by git churn + file fan-in + recurring open knowledge gaps."""
    score = len(rel_paths) * 2
    if rel_paths:
        rc, out = _run_git(repo_root, ["log", "-n", "20", "--oneline", "--", *rel_paths[:30]])
        if rc == 0 and out:
            score += len(out.splitlines()) * 5
    for gap in open_gaps:
        suggested = str(gap.get("suggested_module", "")).lower()
        if suggested == module_name.lower():
            score += int(gap.get("occurrences", 1)) * 10
    return score


def load_cache(repo_root: Path) -> dict[str, Any]:
    p = repo_root / CACHE_RELATIVE_PATH
    if not p.is_file():
        return {}
    try:
        parsed = json.loads(p.read_text(encoding="utf-8"))
        return parsed if isinstance(parsed, dict) else {}
    except (OSError, json.JSONDecodeError):
        return {}


def save_cache(repo_root: Path, cache: dict[str, Any]) -> None:
    p = repo_root / CACHE_RELATIVE_PATH
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(cache, indent=2, sort_keys=True), encoding="utf-8")


def analyze_modules(
    repo_root: Path,
    map_cfg: dict[str, Any],
    remote_docs_by_path: dict[str, dict[str, Any]],
    *,
    current_skill_version: str,
    open_gaps: list[dict[str, Any]] | None = None,
    force_skill_upgrade: bool = False,
) -> list[ModuleChangeState]:
    """Computes 0-token change status for every mapped module comparing ONLY source_hash vs remote metadata."""
    ignore_globs = [str(g) for g in map_cfg.get("ignore_globs", [])]
    head = get_head_commit(repo_root)
    gaps = open_gaps or []
    results: list[ModuleChangeState] = []

    for m in map_cfg.get("modules", []):
        if not isinstance(m, dict):
            continue
        name = str(m.get("name", "unnamed"))
        doc_path = str(m.get("doc_path", f"modules/{name}.md")).lstrip("/").replace("\\", "/")
        title = str(m.get("title", name))
        module_name = str(m.get("module_name", name))
        kind = str(m.get("kind", "narrative"))
        det_pub = bool(m.get("deterministic_auto_publish", False))
        sources = resolve_module_sources(repo_root, [str(s) for s in m.get("sources", [])], ignore_globs)
        src_hash = compute_source_hash(repo_root, sources)
        est_tokens = estimate_module_tokens(repo_root, sources, kind)
        prio = compute_priority_score(repo_root, sources, gaps, module_name)

        rem = remote_docs_by_path.get(doc_path)
        if rem is None:
            results.append(
                ModuleChangeState(
                    name=name,
                    doc_path=doc_path,
                    title=title,
                    module_name=module_name,
                    kind=kind,
                    deterministic_auto_publish=det_pub,
                    source_files=tuple(sources),
                    source_hash=src_hash,
                    head_commit=head,
                    remote_exists=False,
                    remote_status="",
                    remote_etag="",
                    remote_version=0,
                    remote_content_hash="",
                    remote_tags=(),
                    remote_source_hash="",
                    remote_source_commit="",
                    remote_skill_version="",
                    needs_update=True,
                    skill_version_drift=False,
                    reason="missing_remote_doc",
                    estimated_tokens=est_tokens,
                    priority_score=prio,
                )
            )
            continue

        meta = rem.get("metadata") if isinstance(rem.get("metadata"), dict) else {}
        rem_src_hash = str(meta.get("source_hash", "") or "")
        rem_src_commit = str(meta.get("source_commit", "") or "")
        rem_skill_ver = str(meta.get("skill_version", "") or "")
        rem_tags = tuple(str(t) for t in (rem.get("tags") or ()))

        skill_drift = bool(rem_skill_ver and rem_skill_ver != current_skill_version)
        if "auto-generated" not in rem_tags:
            needs = False
            reason = "manual_document_protected"
        elif rem_src_hash != src_hash:
            needs = True
            reason = "source_hash_changed"
        elif force_skill_upgrade and skill_drift:
            needs = True
            reason = "forced_skill_upgrade"
        elif skill_drift:
            # Rule 1: skill_version change NEVER marks doc as outdated; informational only!
            needs = False
            reason = f"up_to_date_info_skill_version_diff({rem_skill_ver}->{current_skill_version})"
        else:
            needs = False
            reason = "up_to_date"

        results.append(
            ModuleChangeState(
                name=name,
                doc_path=doc_path,
                title=title,
                module_name=module_name,
                kind=kind,
                deterministic_auto_publish=det_pub,
                source_files=tuple(sources),
                source_hash=src_hash,
                head_commit=head,
                remote_exists=True,
                remote_status=str(rem.get("status", "")),
                remote_etag=str(rem.get("etag", "")),
                remote_version=int(rem.get("current_version", 0) or 0),
                remote_content_hash=str(rem.get("content_hash", "") or ""),
                remote_tags=rem_tags,
                remote_source_hash=rem_src_hash,
                remote_source_commit=rem_src_commit,
                remote_skill_version=rem_skill_ver,
                needs_update=needs,
                skill_version_drift=skill_drift,
                reason=reason,
                estimated_tokens=est_tokens if needs else 0,
                priority_score=prio,
            )
        )

    return sorted(results, key=lambda s: (-s.priority_score, s.doc_path))
