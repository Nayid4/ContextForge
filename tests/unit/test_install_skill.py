"""Unit tests for scripts/install_skill.py (copy skill, initial map.yaml, .gitignore & --dry-run)."""

from __future__ import annotations

from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT / "scripts") not in sys.path:
    sys.path.insert(0, str(ROOT / "scripts"))

from install_skill import GITIGNORE_ENTRY, install_skill  # noqa: E402


def test_install_skill_dry_run_touches_nothing(tmp_path: Path) -> None:
    actions = install_skill(tmp_path, platform="agents", project_slug="pagos-core", dry_run=True)
    assert [a.kind for a in actions] == ["COPY", "CREATE", "CREATE"]
    assert list(tmp_path.iterdir()) == []


def test_install_skill_copies_skill_creates_map_and_updates_gitignore(tmp_path: Path) -> None:
    gitignore = tmp_path / ".gitignore"
    gitignore.write_text(".venv/\n", encoding="utf-8")

    actions = install_skill(tmp_path, platform="agents", project_slug="pagos-core", dry_run=False)
    assert [a.kind for a in actions] == ["COPY", "CREATE", "APPEND"]

    cli_path = tmp_path / ".agents" / "skills" / "contextforge-knowledge" / "scripts" / "cli.py"
    assert cli_path.is_file()
    assert (tmp_path / ".agents" / "skills" / "contextforge-knowledge" / "SKILL.md").is_file()

    map_path = tmp_path / ".contextforge" / "map.yaml"
    map_text = map_path.read_text(encoding="utf-8")
    assert "project_slug: pagos-core" in map_text
    assert "max_open_drafts: 10" in map_text
    assert "max_files_per_doc: 40" in map_text

    gi_lines = gitignore.read_text(encoding="utf-8").splitlines()
    assert ".venv/" in gi_lines
    assert GITIGNORE_ENTRY in gi_lines

    # Copied CLI runs cleanly without any external dependencies
    proc = subprocess.run([sys.executable, str(cli_path), "--help"], capture_output=True, text=True, timeout=15)
    assert proc.returncode == 0
    assert "bootstrap" in proc.stdout

    # Idempotent second run preserves existing map.yaml and does not duplicate .gitignore entry
    map_path.write_text("custom: true\n", encoding="utf-8")
    second = install_skill(tmp_path, platform="agents", project_slug="other", dry_run=False)
    assert [a.kind for a in second] == ["SKIP", "SKIP", "SKIP"]
    assert map_path.read_text(encoding="utf-8") == "custom: true\n"
    assert gitignore.read_text(encoding="utf-8").splitlines().count(GITIGNORE_ENTRY) == 1


def test_install_skill_all_platforms(tmp_path: Path) -> None:
    actions = install_skill(tmp_path, platform="all", dry_run=False)
    assert sum(1 for a in actions if a.kind == "COPY") == 3
    for base in (".agents", ".opencode", ".github"):
        assert (tmp_path / base / "skills" / "contextforge-knowledge" / "SKILL.md").is_file()
