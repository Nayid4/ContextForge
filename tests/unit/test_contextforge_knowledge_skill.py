"""Comprehensive pytest suite for contextforge-knowledge skill (changes, decision table, blocks, 409, secrets, manual docs, stack registry)."""

from __future__ import annotations

from pathlib import Path
import sys
from typing import Any

import pytest

_SKILL_SCRIPTS = Path(__file__).resolve().parents[2] / ".opencode" / "skills" / "contextforge-knowledge" / "scripts"
if str(_SKILL_SCRIPTS) not in sys.path:
    sys.path.insert(0, str(_SKILL_SCRIPTS))

from changes import ModuleChangeState, analyze_modules, compute_source_hash  # noqa: E402
from client import ContextForgeApiError, ContextForgeClient  # noqa: E402
from decision_engine import apply_module_sync, decide_action, format_approver_summary  # noqa: E402
from managed_blocks import extract_blocks, normalized_hash, patch_managed_blocks, render_block  # noqa: E402
from secrets_scanner import contains_secrets, scan_and_redact  # noqa: E402
from skeletons import extract_skeletons_for_files, list_uncovered_stacks  # noqa: E402
from stack_detector import detect_stack, dump_simple_yaml, parse_simple_yaml  # noqa: E402


class _FakeClient:
    """In-memory test double mimicking ContextForgeClient without touching disk or network."""

    def __init__(self, docs: dict[str, dict[str, Any]] | None = None, *, fail_409_times: int = 0) -> None:
        self.base_url = "http://test"
        self.project_slug = "sandbox-proj"
        self.docs: dict[str, dict[str, Any]] = dict(docs or {})
        self.calls: list[tuple[str, dict[str, Any]]] = []
        self.gaps_reported: list[str] = []
        self._fail_409_remaining = fail_409_times

    def get_document_detail(self, path: str) -> dict[str, Any]:
        return dict(self.docs[path])

    def create_document(self, **kwargs: Any) -> dict[str, Any]:
        self.calls.append(("create_document", kwargs))
        path = kwargs["path"]
        self.docs[path] = {
            "path": path,
            "title": kwargs["title"],
            "module_name": kwargs["module_name"],
            "content_markdown": kwargs["content_markdown"],
            "tags": list(kwargs["tags"]),
            "status": kwargs["status"],
            "etag": 'W/"v1-aaaaaaaaaaaa"',
            "current_version": 1,
            "metadata": kwargs.get("metadata"),
        }
        return {"status": kwargs["status"], "etag": 'W/"v1-aaaaaaaaaaaa"'}

    def update_document(self, **kwargs: Any) -> dict[str, Any]:
        self.calls.append(("update_document", kwargs))
        if self._fail_409_remaining > 0:
            self._fail_409_remaining -= 1
            # Simulate concurrent external edit bumping version/etag
            cur = self.docs[kwargs["path"]]
            cur["current_version"] = int(cur.get("current_version", 1)) + 1
            cur["etag"] = f'W/"v{cur["current_version"]}-concurrent99"'
            raise ContextForgeApiError(409, "concurrent_modification", "ETag mismatch")
        path = kwargs["path"]
        cur = self.docs[path]
        cur["content_markdown"] = kwargs["content_markdown"]
        cur["tags"] = list(kwargs["tags"])
        cur["metadata"] = kwargs.get("metadata")
        cur["current_version"] = int(cur.get("current_version", 1)) + 1
        cur["etag"] = f'W/"v{cur["current_version"]}-bbbbbbbbbbbb"'
        return {"status": cur["status"], "etag": cur["etag"]}

    def create_draft_revision(self, **kwargs: Any) -> dict[str, Any]:
        self.calls.append(("create_draft_revision", kwargs))
        if self._fail_409_remaining > 0:
            self._fail_409_remaining -= 1
            cur = self.docs[kwargs["path"]]
            cur["current_version"] = int(cur.get("current_version", 1)) + 1
            cur["etag"] = f'W/"v{cur["current_version"]}-concurrent99"'
            raise ContextForgeApiError(409, "concurrent_modification", "ETag mismatch")
        path = kwargs["path"]
        cur = self.docs[path]
        cur["content_markdown"] = kwargs["content_markdown"]
        cur["status"] = "draft"
        if kwargs.get("tags") is not None:
            cur["tags"] = list(kwargs["tags"])
        if kwargs.get("metadata") is not None:
            cur["metadata"] = kwargs["metadata"]
        cur["current_version"] = int(cur.get("current_version", 1)) + 1
        cur["etag"] = f'W/"v{cur["current_version"]}-cccccccccccc"'
        return {"status": "draft", "etag": cur["etag"]}

    def patch_metadata(self, **kwargs: Any) -> dict[str, Any]:
        self.calls.append(("patch_metadata", kwargs))
        self.docs[kwargs["path"]]["metadata"] = kwargs["metadata"]
        return {"updated": True}

    def report_knowledge_gap(self, question: str, *, agent_slug: str = "contextforge-knowledge") -> dict[str, Any]:
        self.calls.append(("report_knowledge_gap", {"question": question, "agent_slug": agent_slug}))
        self.gaps_reported.append(question)
        return {"gap_id": "g1"}


def _make_state(
    *,
    remote_exists: bool,
    remote_status: str = "",
    remote_tags: tuple[str, ...] = ("auto-generated", "source:billing"),
    kind: str = "narrative",
    deterministic_auto_publish: bool = False,
) -> ModuleChangeState:
    return ModuleChangeState(
        name="billing",
        doc_path="modules/billing.md",
        title="Modulo Billing",
        module_name="billing",
        kind=kind,
        deterministic_auto_publish=deterministic_auto_publish,
        source_files=("src/billing/service.py",),
        source_hash="1111222233334444",
        head_commit="abc123456789",
        remote_exists=remote_exists,
        remote_status=remote_status,
        remote_etag='W/"v1-aaaaaaaaaaaa"' if remote_exists else "",
        remote_version=1 if remote_exists else 0,
        remote_content_hash="aaaa",
        remote_tags=remote_tags,
        remote_source_hash="oldhash",
        remote_source_commit="oldsha",
        remote_skill_version="1.0.0",
        needs_update=True,
        skill_version_drift=False,
        reason="source_hash_changed",
        estimated_tokens=300,
        priority_score=10,
    )


def test_client_contract_exposes_no_delete_and_no_publish_methods() -> None:
    """Requirement 5: skill client MUST NOT have any delete or direct publish method."""
    methods = [m for m in dir(ContextForgeClient) if not m.startswith("_")]
    assert not any("delete" in m.lower() for m in methods), f"Forbidden delete method found: {methods}"
    assert not any("publish" in m.lower() or "transition" in m.lower() for m in methods), f"Forbidden publish method found: {methods}"


def test_source_hash_change_detection_and_skill_version_decoupling(tmp_path: Path) -> None:
    """Rule 1 & 2: source_hash tracks ONLY mapped sources; changing skill_version NEVER marks docs outdated (and no stale tag)."""
    src = tmp_path / "src" / "billing"
    src.mkdir(parents=True)
    f_py = src / "service.py"
    f_py.write_text("class BillingService:\n    pass\n", encoding="utf-8")

    h1 = compute_source_hash(tmp_path, ["src/billing/service.py"])
    map_cfg = {
        "ignore_globs": ["**/*.lock"],
        "modules": [
            {
                "name": "billing",
                "doc_path": "modules/billing.md",
                "title": "Billing",
                "module_name": "billing",
                "kind": "narrative",
                "deterministic_auto_publish": False,
                "sources": ["src/billing/**/*"],
            }
        ],
    }
    remote = {
        "modules/billing.md": {
            "path": "modules/billing.md",
            "status": "published",
            "etag": 'W/"v1-1234567890ab"',
            "current_version": 1,
            "content_hash": "abc",
            "tags": ["auto-generated", "source:billing"],
            "metadata": {"source_hash": h1, "source_commit": "abc123", "skill_version": "1.0.0"},
        }
    }

    # Changing skill_version from 1.0.0 -> 2.0.0 with SAME source_hash MUST NOT trigger needs_update
    states_v2 = analyze_modules(tmp_path, map_cfg, remote, current_skill_version="2.0.0", force_skill_upgrade=False)
    assert len(states_v2) == 1
    assert states_v2[0].needs_update is False
    assert states_v2[0].skill_version_drift is True
    assert "info_skill_version_diff" in states_v2[0].reason

    # Explicit --force-skill-upgrade DOES trigger update
    states_forced = analyze_modules(tmp_path, map_cfg, remote, current_skill_version="2.0.0", force_skill_upgrade=True)
    assert states_forced[0].needs_update is True
    assert states_forced[0].reason == "forced_skill_upgrade"

    # Modifying source file changes source_hash -> triggers update
    f_py.write_text("class BillingService:\n    def charge(self): return 1\n", encoding="utf-8")
    states_changed = analyze_modules(tmp_path, map_cfg, remote, current_skill_version="1.0.0")
    assert states_changed[0].needs_update is True
    assert states_changed[0].source_hash != h1


def test_managed_blocks_preserve_human_text_and_guarantee_idempotency() -> None:
    human_header = "# Billing\n\nNota escrita por el equipo de negocio: nunca cobrar en festivos.\n\n"
    human_footer = "\n\n## Decisiones manuales\nMantener SLA < 200ms.\n"
    initial = human_header + render_block("inventory", "- Clase A\n") + "\n\n" + render_block("rules", "- BR-01\n") + human_footer

    # Patch ONLY 'inventory' -> 'rules' and all human prose MUST stay intact
    patched, touched, changed = patch_managed_blocks(initial, {"inventory": "- Clase A\n- Clase B"})
    assert changed is True
    assert touched == ["inventory"]
    assert "Nota escrita por el equipo de negocio" in patched
    assert "Mantener SLA < 200ms." in patched
    blocks = extract_blocks(patched)
    assert blocks["rules"].content == "- BR-01"
    assert "Clase B" in blocks["inventory"].content

    # Re-applying exact same content (even with CRLF / trailing spaces) -> idempotent (changed=False)
    patched2, touched2, changed2 = patch_managed_blocks(patched, {"inventory": "- Clase A  \r\n- Clase B  "})
    assert changed2 is False
    assert touched2 == []
    assert normalized_hash(patched) == normalized_hash(patched2)


def test_six_row_state_decision_table_and_max_open_drafts_cap() -> None:
    """Explicit test for EVERY row in the 6-row state decision table + max_open_drafts cap."""
    # Row 1a: missing deterministic auto_publish -> create published
    st_r1_det = _make_state(remote_exists=False, kind="deterministic", deterministic_auto_publish=True)
    assert decide_action(st_r1_det, content_changed=True, open_drafts_count=10, max_open_drafts=10) == "create"
    c1 = _FakeClient()
    res1, drafts1 = apply_module_sync(c1, st_r1_det, block_updates={"inventory": "A"}, open_drafts_count=0, max_open_drafts=10)
    assert res1.action == "create" and res1.status_after == "published" and drafts1 == 0

    # Row 1b: missing narrative respects max_open_drafts
    st_r1_nar = _make_state(remote_exists=False, kind="narrative")
    assert decide_action(st_r1_nar, content_changed=True, open_drafts_count=10, max_open_drafts=10) == "skip_max_drafts"
    res1b, drafts1b = apply_module_sync(c1, st_r1_nar, block_updates={"inventory": "B"}, open_drafts_count=10, max_open_drafts=10)
    assert res1b.action == "skip_max_drafts" and drafts1b == 10

    # Row 2: exists WITHOUT 'auto-generated' -> NEVER overwrite, report gap only
    st_r2 = _make_state(remote_exists=True, remote_status="published", remote_tags=("manual-team",))
    c2 = _FakeClient({"modules/billing.md": {"path": "modules/billing.md", "title": "Manual", "module_name": "billing", "content_markdown": "# Manual\nHumano.", "tags": ["manual-team"], "status": "published", "etag": 'W/"v1-111111111111"', "current_version": 1}})
    res2, _ = apply_module_sync(c2, st_r2, block_updates={"inventory": "Overwrite attempt"}, open_drafts_count=0)
    assert res2.action == "report_manual"
    assert c2.docs["modules/billing.md"]["content_markdown"] == "# Manual\nHumano."
    assert len(c2.gaps_reported) == 1
    assert not any(call[0] in ("update_document", "create_draft_revision") for call in c2.calls)

    # Row 3: exists in draft/in_review WITH 'auto-generated' -> update same draft with If-Match (no new draft)
    st_r3 = _make_state(remote_exists=True, remote_status="in_review")
    c3 = _FakeClient({"modules/billing.md": {"path": "modules/billing.md", "title": "Billing", "module_name": "billing", "content_markdown": "# Billing\n\n" + render_block("inventory", "Old"), "tags": ["auto-generated", "source:billing"], "status": "in_review", "etag": 'W/"v1-111111111111"', "current_version": 1}})
    res3, drafts3 = apply_module_sync(c3, st_r3, block_updates={"inventory": "New"}, open_drafts_count=3, max_open_drafts=10)
    assert res3.action == "update_draft" and drafts3 == 3
    assert any(call[0] == "update_document" and call[1]["etag"] == 'W/"v1-111111111111"' for call in c3.calls)

    # Row 4: exists in published, narrative -> draft-revision with If-Match
    st_r4 = _make_state(remote_exists=True, remote_status="published", kind="narrative")
    c4 = _FakeClient({"modules/billing.md": {"path": "modules/billing.md", "title": "Billing", "module_name": "billing", "content_markdown": "# Billing\n\n" + render_block("inventory", "Old"), "tags": ["auto-generated", "source:billing"], "status": "published", "etag": 'W/"v1-111111111111"', "current_version": 1}})
    res4, drafts4 = apply_module_sync(c4, st_r4, block_updates={"inventory": "Updated"}, open_drafts_count=2, max_open_drafts=10)
    assert res4.action == "draft_revision" and res4.status_after == "draft" and drafts4 == 3
    assert any(call[0] == "create_draft_revision" for call in c4.calls)

    # Row 5: exists in published, deterministic & deterministic_auto_publish=True -> update_published ONLY if content changed
    st_r5 = _make_state(remote_exists=True, remote_status="published", kind="deterministic", deterministic_auto_publish=True)
    c5 = _FakeClient({"modules/billing.md": {"path": "modules/billing.md", "title": "Billing", "module_name": "billing", "content_markdown": "# Billing\n\n" + render_block("inventory", "Old"), "tags": ["auto-generated", "source:billing"], "status": "published", "etag": 'W/"v1-111111111111"', "current_version": 1}})
    res5, _ = apply_module_sync(c5, st_r5, block_updates={"inventory": "Changed Det"}, open_drafts_count=0)
    assert res5.action == "update_published"
    assert any(call[0] == "update_document" for call in c5.calls)

    # Row 6: any existing auto-generated with NO normalized content change -> PATCH /documents/metadata only!
    c6 = _FakeClient({"modules/billing.md": {"path": "modules/billing.md", "title": "Billing", "module_name": "billing", "content_markdown": "# Billing\n\n" + render_block("inventory", "Same"), "tags": ["auto-generated", "source:billing"], "status": "published", "etag": 'W/"v1-111111111111"', "current_version": 1}})
    res6, _ = apply_module_sync(c6, st_r4, block_updates={"inventory": "Same  \r\n"}, open_drafts_count=0)
    assert res6.action == "patch_metadata"
    assert [call[0] for call in c6.calls] == ["patch_metadata"]

    summary = format_approver_summary([res4, res6], open_drafts=3, max_open_drafts=10)
    assert "Borradores abiertos: 3 / 10" in summary
    assert "/docs/view/modules/billing.md?project=sandbox-proj" in summary


def test_409_concurrent_modification_merges_once_and_skips_on_second_conflict() -> None:
    st = _make_state(remote_exists=True, remote_status="in_review")
    doc_seed = {
        "modules/billing.md": {
            "path": "modules/billing.md",
            "title": "Billing",
            "module_name": "billing",
            "content_markdown": "# Billing\n\nHuman note.\n\n" + render_block("inventory", "Old"),
            "tags": ["auto-generated", "source:billing"],
            "status": "in_review",
            "etag": 'W/"v1-111111111111"',
            "current_version": 1,
        }
    }
    # Single 409 -> re-reads fresh ETag and merges cleanly
    c_once = _FakeClient(doc_seed, fail_409_times=1)
    res_ok, _ = apply_module_sync(c_once, st, block_updates={"inventory": "Merged"}, open_drafts_count=1)
    assert res_ok.action == "update_draft"
    assert "409" in res_ok.reason
    assert len([x for x in c_once.calls if x[0] == "update_document"]) == 2

    # Persistent 409 -> skips cleanly without forcing
    doc_seed2 = {k: dict(v) for k, v in doc_seed.items()}
    c_twice = _FakeClient(doc_seed2, fail_409_times=3)
    res_skip, _ = apply_module_sync(c_twice, st, block_updates={"inventory": "Conflict"}, open_drafts_count=1)
    assert res_skip.action == "skip_conflict"


def test_secrets_scanner_redacts_real_credentials_and_preserves_placeholders() -> None:
    sample = "\n".join(
        [
            "CONTEXTFORGE_API_KEY=cf_live_SuperSecretToken1234567890",
            "OPENAI_API_KEY=sk-proj-abcdefghijklmnopqrstuvwxyz1234",
            "DATABASE_URL=postgresql://admin:MyS3cr3tPass@db.internal:5432/prod",
            "JWT=eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiIxMjM0NTY3ODkwIn0.SflKxwRJSMeKKF2QT4fwpMeJf36POk6yJV_adQssw5c",
            "SAFE_PLACEHOLDER=your_api_key",
        ]
    )
    assert contains_secrets(sample) is True
    redacted, findings = scan_and_redact(sample)
    assert len(findings) >= 4
    assert "SuperSecretToken1234567890" not in redacted
    assert "MyS3cr3tPass" not in redacted
    assert "abcdefghijklmnopqrstuvwxyz1234" not in redacted
    assert "SAFE_PLACEHOLDER=your_api_key" in redacted
    assert "[REDACTED:" in redacted


def test_stack_detector_and_orm_registry_cover_all_required_stacks_and_report_uncovered(tmp_path: Path) -> None:
    # Synthetic multi-stack repo covering Django, EF Core, JPA, Prisma, TypeORM, Laravel, OpenAPI & Rust (uncovered)
    (tmp_path / "requirements.txt").write_text("django==5.0\nsqlalchemy==2.0\nalembic==1.13\n", encoding="utf-8")
    (tmp_path / "package.json").write_text('{"dependencies":{"@nestjs/core":"10","prisma":"5","typeorm":"0.3"}}', encoding="utf-8")
    (tmp_path / "App.csproj").write_text("<Project><PackageReference Include='Microsoft.EntityFrameworkCore'/></Project>", encoding="utf-8")
    (tmp_path / "pom.xml").write_text("<project><dependency>spring-boot-starter-data-jpa</dependency></project>", encoding="utf-8")
    (tmp_path / "composer.json").write_text('{"require":{"laravel/framework":"^11.0"}}', encoding="utf-8")
    (tmp_path / "Cargo.toml").write_text("[package]\nname='demo'\n", encoding="utf-8")
    (tmp_path / "openapi.json").write_text('{"openapi":"3.1.0","paths":{"/ping":{"get":{}}}}', encoding="utf-8")
    (tmp_path / "main.rs").write_text("fn main() {}\n", encoding="utf-8")

    stack = detect_stack(tmp_path)
    for expected_orm in ("sqlalchemy", "alembic", "django-orm", "ef-core", "jpa", "prisma", "typeorm", "laravel-eloquent"):
        assert expected_orm in stack.orms_and_migrations, f"Missing ORM {expected_orm} in {stack.orms_and_migrations}"
    assert "openapi.json" in stack.openapi_specs

    uncovered = list_uncovered_stacks(stack)
    assert "language:rust" in uncovered

    _, unc_exts = extract_skeletons_for_files(tmp_path, ["main.rs"])
    assert ".rs" in unc_exts

    # YAML round-trip with stdlib-only parser/dumper
    cfg = {"project_slug": "demo", "max_open_drafts": 10, "stack": stack.to_dict(), "modules": [{"name": "core", "sources": ["src/**/*"]}]}
    reloaded = parse_simple_yaml(dump_simple_yaml(cfg))
    assert reloaded["project_slug"] == "demo"
    assert reloaded["max_open_drafts"] == 10
    assert reloaded["stack"]["orms_and_migrations"] == list(stack.orms_and_migrations)


def test_capability_granularity_and_max_files_per_doc_splitting(tmp_path: Path) -> None:
    """Point 3: map.yaml groups by business capability across layers and splits cleanly when > max_files_per_doc."""
    from stack_detector import build_default_map

    # Create 'orders' capability spanning domain + application + web features with 7 files total
    for rel in (
        "src/domain/orders/order.py",
        "src/domain/orders/policy.py",
        "src/domain/orders/events.py",
        "src/application/orders/create.py",
        "src/application/orders/cancel.py",
        "src/presentation/web/features/orders/routes.py",
        "src/presentation/api/v1/orders_router.py",
    ):
        p = tmp_path / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text("class X: pass\n", encoding="utf-8")

    stack = detect_stack(tmp_path)
    cfg_merged = build_default_map(tmp_path, stack, "demo", max_files_per_doc=10)
    orders_docs = [m for m in cfg_merged["modules"] if m["module_name"] == "orders"]
    assert len(orders_docs) == 1
    assert orders_docs[0]["doc_path"] == "capabilities/orders.md"
    assert "src/domain/orders/**/*" in orders_docs[0]["sources"]
    assert "src/application/orders/**/*" in orders_docs[0]["sources"]
    assert "src/presentation/api/v1/orders_router.py" in orders_docs[0]["sources"]

    # With max_files_per_doc=5, 7 files MUST split into 2 bounded capability parts
    cfg_split = build_default_map(tmp_path, stack, "demo", max_files_per_doc=5)
    split_docs = [m for m in cfg_split["modules"] if m["module_name"] == "orders"]
    assert len(split_docs) == 2
    assert all(len(m["sources"]) <= 5 for m in split_docs)


def test_sync_one_line_diff_estimate_is_far_smaller_than_full_bootstrap_estimate(tmp_path: Path) -> None:
    """Point 1: 1-line edit in sync uses bounded git diff tokens, NOT full module skeleton."""
    import subprocess
    from changes import estimate_module_tokens, get_head_commit

    subprocess.run(["git", "init"], cwd=str(tmp_path), check=True, capture_output=True)
    subprocess.run(["git", "config", "user.email", "t@t.local"], cwd=str(tmp_path), check=True)
    subprocess.run(["git", "config", "user.name", "T"], cwd=str(tmp_path), check=True)

    src_dir = tmp_path / "src" / "domain" / "billing"
    src_dir.mkdir(parents=True)
    rels: list[str] = []
    for i in range(10):
        f = src_dir / f"entity_{i}.py"
        body = "\n".join([f"class BillingEntity{i}_{j}:\n    def process_{j}(self, amount, currency, tax): return amount\n" for j in range(12)])
        f.write_text(body, encoding="utf-8")
        rels.append(f.relative_to(tmp_path).as_posix())

    subprocess.run(["git", "add", "."], cwd=str(tmp_path), check=True)
    subprocess.run(["git", "commit", "-m", "init"], cwd=str(tmp_path), check=True, capture_output=True)
    base_sha = get_head_commit(tmp_path)

    boot_tb = estimate_module_tokens(tmp_path, rels, "narrative", remote_exists=False)
    assert boot_tb.mode == "bootstrap_skeleton"
    assert boot_tb.skeleton_tokens > 400

    # Make a 1-line edit in 1 file
    f0 = src_dir / "entity_0.py"
    f0.write_text(f0.read_text(encoding="utf-8") + "\n# BR-BILL-99: 1-line comment\n", encoding="utf-8")
    subprocess.run(["git", "add", "."], cwd=str(tmp_path), check=True)
    subprocess.run(["git", "commit", "-m", "one line"], cwd=str(tmp_path), check=True, capture_output=True)

    sync_tb = estimate_module_tokens(
        tmp_path,
        rels,
        "narrative",
        remote_exists=True,
        remote_source_commit=base_sha,
        remote_word_count=120,
    )
    assert sync_tb.mode == "sync_diff"
    assert sync_tb.skeleton_tokens == 0
    assert sync_tb.diff_tokens > 0
    assert sync_tb.estimated_total < boot_tb.estimated_total
    assert sync_tb.measured_llm_tokens == 0


def test_triple_skill_mirrors_are_byte_for_byte_identical() -> None:
    """Point 6: .opencode, .agents, and .github copies of contextforge-knowledge MUST be 100% identical."""
    root = Path(__file__).resolve().parents[2]
    dirs = [
        root / ".opencode" / "skills" / "contextforge-knowledge",
        root / ".agents" / "skills" / "contextforge-knowledge",
        root / ".github" / "skills" / "contextforge-knowledge",
    ]
    snapshots: list[dict[str, bytes]] = []
    for d in dirs:
        assert d.is_dir(), f"Missing skill mirror directory: {d}"
        snap = {
            p.relative_to(d).as_posix(): p.read_bytes().replace(b"\r\n", b"\n")
            for p in sorted(d.rglob("*"))
            if p.is_file() and "__pycache__" not in p.parts
        }
        assert "SKILL.md" in snap
        assert "scripts/cli.py" in snap
        snapshots.append(snap)

    assert snapshots[0].keys() == snapshots[1].keys() == snapshots[2].keys(), "Mirror file trees diverged!"
    for rel in snapshots[0]:
        assert snapshots[0][rel] == snapshots[1][rel], f".opencode vs .agents diverged on {rel}"
        assert snapshots[0][rel] == snapshots[2][rel], f".opencode vs .github diverged on {rel}"


def test_client_write_pacer_default_and_retry_after_handling(monkeypatch: pytest.MonkeyPatch) -> None:
    """Point 4: ContextForgeClient defaults to 20 writes/min, paces bursts on write #21, and honors Retry-After on 429."""
    import io
    import urllib.error
    from client import ClientConfig, ContextForgeClient

    sleeps: list[float] = []
    clock = [100.0]

    def _fake_sleep(secs: float) -> None:
        sleeps.append(round(secs, 4))
        clock[0] += secs

    monkeypatch.setattr("client.time.sleep", _fake_sleep)
    monkeypatch.setattr("client.time.monotonic", lambda: clock[0])

    # Default rate is 20 writes/min: first 20 pass without sleep, 21st sleeps until 60s window opens
    cfg_default = ClientConfig(base_url="http://127.0.0.1:8000", project_slug="demo", api_key="cf_live_test")
    assert cfg_default.max_writes_per_minute == 20
    c_default = ContextForgeClient(cfg_default)
    for _ in range(20):
        c_default._pace_write()
    assert sleeps == []
    c_default._pace_write()
    assert sleeps == [60.0]
    assert c_default.pace_waits == [60.0]

    # Retry-After on HTTP 429 is respected without crashing
    sleeps.clear()
    cfg_retry = ClientConfig(base_url="http://127.0.0.1:8000", project_slug="demo", api_key="cf_live_test", max_writes_per_minute=0)
    c_retry = ContextForgeClient(cfg_retry)
    calls = {"n": 0}

    class _OkResp:
        status = 200

        def read(self) -> bytes:
            return b'{"ok": true}'

        def __enter__(self) -> "_OkResp":
            return self

        def __exit__(self, *args: object) -> None:
            return None

    def _fake_open(req: object, timeout: float = 20.0) -> _OkResp:
        calls["n"] += 1
        if calls["n"] == 1:
            hdrs = {"Retry-After": "4"}
            raise urllib.error.HTTPError("http://127.0.0.1:8000/api/v1/documents", 429, "Too Many Requests", hdrs, io.BytesIO(b'{"detail":"rate_limit"}'))  # type: ignore[arg-type]
        return _OkResp()

    monkeypatch.setattr(c_retry._opener, "open", _fake_open)
    out = c_retry._request_json("POST", "/api/v1/documents", body={"project": "p", "path": "a.md", "title": "A", "content": "x"})
    assert out == {"ok": True}
    assert calls["n"] == 2
    assert c_retry.retry_after_waits == [4]
    assert sleeps == [4.0]

