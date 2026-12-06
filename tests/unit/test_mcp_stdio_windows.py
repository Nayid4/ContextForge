"""End-to-end portable STDIO tests for run_mcp.py (Windows, Linux and macOS)."""

from __future__ import annotations

import json
import os
from pathlib import Path
import subprocess
import sys

import pytest

from domain.documents import DocumentAggregate, EditorialStatus
from infrastructure.config import AppSettings
from infrastructure.di import DependencyContainer
from infrastructure.options import AiOptions, DatabaseOptions, EnvironmentOptions, StorageOptions

ROOT = Path(__file__).resolve().parents[2]


@pytest.mark.asyncio
async def test_run_mcp_stdio_handles_initialize_tools_list_and_published_only_calls(tmp_path: Path) -> None:
    db_file = tmp_path / "stdio_mcp_test.db"
    db_url = f"sqlite+aiosqlite:///{db_file.as_posix()}"

    # Seed an isolated SQLite DB with 1 published doc and 1 draft doc (BR-04: draft must stay hidden)
    settings = AppSettings(
        env=EnvironmentOptions(auth_mode="local", auto_seed_data=False),
        db=DatabaseOptions(database_url=db_url),
        ai=AiOptions(),
        storage=StorageOptions(),
    )
    c = DependencyContainer(settings=settings)
    await c.initialize_runtime()
    try:
        pub = DocumentAggregate(
            id="doc-pub-1",
            project_slug="default",
            module_name="webhooks",
            slug="webhooks",
            title="Política de webhooks",
            path="capabilities/webhooks.md",
            author="Curador",
            tags=("auto-generated", "source:webhooks"),
            summary="Política de reintentos",
            content_markdown="# Webhooks\nLos webhooks reintentan hasta 3 veces con firma HMAC-SHA256.",
            status=EditorialStatus.PUBLISHED,
            published_version=1,
        )
        draft = DocumentAggregate(
            id="doc-draft-1",
            project_slug="default",
            module_name="internal",
            slug="secret-draft",
            title="Borrador interno",
            path="capabilities/secret-draft.md",
            author="Curador",
            tags=("draft",),
            summary="Borrador",
            content_markdown="# Borrador\nNo debe aparecer en MCP.",
            status=EditorialStatus.DRAFT,
        )
        await c.doc_repo.save(pub)
        await c.doc_repo.save(draft)
    finally:
        await c.shutdown()

    requests = [
        {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {"protocolVersion": "2024-11-05"}},
        {"jsonrpc": "2.0", "method": "notifications/initialized", "params": {}},
        {"jsonrpc": "2.0", "id": 2, "method": "tools/list", "params": {}},
        {
            "jsonrpc": "2.0",
            "id": 3,
            "method": "tools/call",
            "params": {"name": "list_project_structure", "arguments": {"project_slug": "default"}},
        },
        {
            "jsonrpc": "2.0",
            "id": 4,
            "method": "tools/call",
            "params": {"name": "search_project_context", "arguments": {"query": "HMAC-SHA256", "project_slug": "default", "top_k": 3}},
        },
        {
            "jsonrpc": "2.0",
            "id": 5,
            "method": "tools/call",
            "params": {"name": "get_document_full", "arguments": {"doc_path": "capabilities/webhooks.md", "project_slug": "default"}},
        },
        {
            "jsonrpc": "2.0",
            "id": 6,
            "method": "tools/call",
            "params": {"name": "get_document_full", "arguments": {"doc_path": "capabilities/secret-draft.md", "project_slug": "default"}},
        },
    ]
    stdin_payload = "\n".join(json.dumps(r, ensure_ascii=False) for r in requests) + "\n"

    env = {
        **os.environ,
        "AUTH_MODE": "local",
        "AUTO_SEED_DATA": "false",
        "DATABASE_URL": db_url,
        "AI_PROVIDER": "extractive_fallback",
        "PYTHONUTF8": "1",
    }
    proc = subprocess.run(
        [sys.executable, str(ROOT / "run_mcp.py")],
        input=stdin_payload,
        capture_output=True,
        text=True,
        encoding="utf-8",
        env=env,
        timeout=20,
    )
    assert proc.returncode == 0, f"run_mcp.py failed (rc={proc.returncode}): stderr={proc.stderr}"

    # stdout MUST contain strictly pure JSON-RPC frames (no log leakage)
    lines = [line for line in proc.stdout.splitlines() if line.strip()]
    assert len(lines) == 6, f"Expected 6 JSON-RPC responses (notification produces none), got {len(lines)}: {lines}"
    responses = {msg["id"]: msg for msg in (json.loads(line) for line in lines)}

    assert responses[1]["result"]["serverInfo"]["name"] == "ContextForge-Knowledge-Hub"
    tool_names = [t["name"] for t in responses[2]["result"]["tools"]]
    assert tool_names == ["search_project_context", "get_document_full", "list_project_structure"]

    struct_text = responses[3]["result"]["content"][0]["text"]
    assert "capabilities/webhooks.md" in struct_text
    assert "secret-draft.md" not in struct_text

    search_text = responses[4]["result"]["content"][0]["text"]
    assert "capabilities/webhooks.md" in search_text

    full_pub_text = responses[5]["result"]["content"][0]["text"]
    assert "HMAC-SHA256" in full_pub_text
    assert "status: published" in full_pub_text

    full_draft_text = responses[6]["result"]["content"][0]["text"]
    assert "no encontrado" in full_draft_text.lower()
