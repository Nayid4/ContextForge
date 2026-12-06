"""Stdlib-only ContextForge HTTP + optional MCP read client.

Security & governance contract:
- Primary auth: cf_live_* API key (role Curator, scoped to 1 project) via X-API-Key.
- Fallback auth: JWT Bearer token (relogin once on 401 if bot email/password provided) or AUTH_MODE=local (no headers).
- Exponential backoff with Retry-After support on 429 and 5xx.
- STRICTLY NO delete method and NO direct publish method exposed on this client.
"""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass
import json
import os
import time
from typing import Any
import urllib.error
import urllib.parse
import urllib.request


class ContextForgeApiError(RuntimeError):
    def __init__(self, status_code: int, code: str, detail: str, retry_after: int | None = None) -> None:
        super().__init__(f"HTTP {status_code} ({code}): {detail}")
        self.status_code = status_code
        self.code = code
        self.detail = detail
        self.retry_after = retry_after


@dataclass(frozen=True)
class ClientConfig:
    base_url: str
    project_slug: str
    api_key: str = ""
    bearer_token: str = ""
    bot_email: str = ""
    bot_password: str = ""
    timeout_seconds: float = 20.0
    max_retries: int = 3
    max_writes_per_minute: int = 20

    @classmethod
    def from_env(cls, *, url: str | None = None, project: str | None = None, max_writes_per_minute: int | None = None) -> ClientConfig:
        env_pace = os.getenv("CONTEXTFORGE_MAX_WRITES_PER_MINUTE")
        pace = max_writes_per_minute if max_writes_per_minute is not None else (int(env_pace) if env_pace and env_pace.isdigit() else 20)
        return cls(
            base_url=(url or os.getenv("CONTEXTFORGE_URL") or "http://127.0.0.1:8000").rstrip("/"),
            project_slug=(project or os.getenv("CONTEXTFORGE_PROJECT_SLUG") or "default").strip(),
            api_key=(os.getenv("CONTEXTFORGE_API_KEY") or "").strip(),
            bearer_token=(os.getenv("CONTEXTFORGE_TOKEN") or "").strip(),
            bot_email=(os.getenv("CONTEXTFORGE_BOT_EMAIL") or "").strip(),
            bot_password=(os.getenv("CONTEXTFORGE_BOT_PASSWORD") or "").strip(),
            max_writes_per_minute=max(0, int(pace)),
        )


class ContextForgeClient:
    """Safe, stdlib-only ContextForge REST/MCP client without delete or direct publish operations."""

    def __init__(self, config: ClientConfig) -> None:
        self._cfg = config
        self._jwt_token = config.bearer_token
        self._relogged = False
        self._write_timestamps: deque[float] = deque()
        self.retry_after_waits: list[int] = []
        self.pace_waits: list[float] = []
        parsed = urllib.parse.urlparse(config.base_url)
        host = (parsed.hostname or "").lower()
        self._opener = (
            urllib.request.build_opener(urllib.request.ProxyHandler({}))
            if host in ("127.0.0.1", "localhost", "::1")
            else urllib.request.build_opener()
        )

    def _pace_write(self) -> None:
        """Enforces configurable client-side write pacing (default 20 writes/min) before hitting server 429."""
        limit = self._cfg.max_writes_per_minute
        if limit <= 0:
            return
        now = time.monotonic()
        while self._write_timestamps and (now - self._write_timestamps[0]) >= 60.0:
            self._write_timestamps.popleft()
        if len(self._write_timestamps) >= limit:
            sleep_sec = max(0.05, 60.0 - (now - self._write_timestamps[0]))
            self.pace_waits.append(round(sleep_sec, 3))
            time.sleep(sleep_sec)
            now = time.monotonic()
            while self._write_timestamps and (now - self._write_timestamps[0]) >= 60.0:
                self._write_timestamps.popleft()
        self._write_timestamps.append(time.monotonic())

    @property
    def project_slug(self) -> str:
        return self._cfg.project_slug

    @property
    def base_url(self) -> str:
        return self._cfg.base_url

    def _auth_headers(self) -> dict[str, str]:
        if self._cfg.api_key:
            return {"X-API-Key": self._cfg.api_key}
        if self._jwt_token:
            return {"Authorization": f"Bearer {self._jwt_token}"}
        return {}

    def _login_jwt(self) -> bool:
        if not (self._cfg.bot_email and self._cfg.bot_password):
            return False
        payload = json.dumps({"email": self._cfg.bot_email, "password": self._cfg.bot_password}).encode("utf-8")
        req = urllib.request.Request(
            f"{self._cfg.base_url}/api/v1/auth/login",
            data=payload,
            method="POST",
            headers={"Content-Type": "application/json", "Accept": "application/json"},
        )
        try:
            with self._opener.open(req, timeout=self._cfg.timeout_seconds) as resp:
                data = json.loads(resp.read().decode("utf-8"))
                tok = str(data.get("access_token") or "")
                if tok:
                    self._jwt_token = tok
                    return True
        except Exception:
            return False
        return False

    def _request_json(
        self,
        method: str,
        path: str,
        *,
        params: dict[str, Any] | None = None,
        body: dict[str, Any] | None = None,
        extra_headers: dict[str, str] | None = None,
    ) -> dict[str, Any]:
        if not self._cfg.api_key and not self._jwt_token and self._cfg.bot_email and self._cfg.bot_password:
            self._login_jwt()

        query = ""
        if params:
            clean = {k: v for k, v in params.items() if v is not None}
            if clean:
                query = "?" + urllib.parse.urlencode(clean)
        url = f"{self._cfg.base_url}{path}{query}"
        raw_body = json.dumps(body, ensure_ascii=False).encode("utf-8") if body is not None else None

        attempt = 0
        while True:
            headers = {"Accept": "application/json", **self._auth_headers()}
            if raw_body is not None:
                headers["Content-Type"] = "application/json"
            if extra_headers:
                headers.update(extra_headers)

            req = urllib.request.Request(url, data=raw_body, method=method, headers=headers)
            try:
                with self._opener.open(req, timeout=self._cfg.timeout_seconds) as resp:
                    text = resp.read().decode("utf-8")
                    return json.loads(text) if text.strip() else {}
            except urllib.error.HTTPError as exc:
                raw_err = exc.read().decode("utf-8", errors="replace")
                try:
                    err_json = json.loads(raw_err)
                except json.JSONDecodeError:
                    err_json = {}
                code = str(err_json.get("code") or f"http_{exc.code}")
                detail = str(err_json.get("detail") or raw_err or exc.reason)
                retry_after_hdr = exc.headers.get("Retry-After") if exc.headers else None
                retry_after = int(retry_after_hdr) if retry_after_hdr and retry_after_hdr.isdigit() else None

                # 401 -> relogin once if JWT credentials exist
                if exc.code == 401 and not self._cfg.api_key and not self._relogged and self._login_jwt():
                    self._relogged = True
                    continue

                # 403 -> enrich with role guidance
                if exc.code == 403:
                    hint = "Verifica que la credencial tenga rol Curator/Owner/Admin y permiso sobre el proyecto."
                    raise ContextForgeApiError(403, code, f"{detail} | {hint}") from exc

                # 429 or 5xx -> bounded exponential backoff honoring Retry-After
                if (exc.code == 429 or 500 <= exc.code < 600) and attempt < self._cfg.max_retries:
                    wait = min(retry_after if retry_after is not None else (2**attempt), 65)
                    if exc.code == 429:
                        self.retry_after_waits.append(wait)
                    time.sleep(wait)
                    attempt += 1
                    continue

                raise ContextForgeApiError(exc.code, code, detail, retry_after=retry_after) from exc

    # --- Read operations (REST Curator view, includes drafts & metadata) ---

    def list_documents(self, *, status: str | None = None, module: str | None = None) -> list[dict[str, Any]]:
        items: list[dict[str, Any]] = []
        page = 1
        while True:
            data = self._request_json(
                "GET",
                "/api/v1/documents",
                params={"project": self._cfg.project_slug, "status": status, "module": module, "page": page, "page_size": 100},
            )
            items.extend(data.get("items") or [])
            if not data.get("has_next"):
                break
            page += 1
        return items

    def get_document_detail(self, path: str) -> dict[str, Any]:
        return self._request_json(
            "GET",
            "/api/v1/documents/detail",
            params={"project": self._cfg.project_slug, "path": path},
        )

    def search_rag(self, query: str, *, top_k: int = 5, module: str | None = None, include_drafts: bool = False) -> list[dict[str, Any]]:
        data = self._request_json(
            "GET",
            "/api/v1/rag/search",
            params={
                "project": self._cfg.project_slug,
                "q": query,
                "top_k": top_k,
                "module": module,
                "include_drafts": "true" if include_drafts else "false",
            },
        )
        return list(data.get("results") or [])

    def list_knowledge_gaps(self, *, status: str = "open") -> list[dict[str, Any]]:
        data = self._request_json(
            "GET",
            f"/api/v1/projects/{urllib.parse.quote(self._cfg.project_slug, safe='')}/knowledge-gaps",
            params={"status": status},
        )
        return list(data.get("items") or [])

    def report_knowledge_gap(self, question: str, *, agent_slug: str = "contextforge-knowledge") -> dict[str, Any]:
        return self._request_json(
            "POST",
            f"/api/v1/projects/{urllib.parse.quote(self._cfg.project_slug, safe='')}/knowledge-gaps/report",
            body={"agent_slug": agent_slug, "question": question},
        )

    # --- Optional MCP read channel for `query` mode (published docs), with automatic REST fallback ---

    def mcp_call_tool(self, tool_name: str, arguments: dict[str, Any]) -> str | None:
        try:
            payload = {
                "jsonrpc": "2.0",
                "id": 1,
                "method": "tools/call",
                "params": {"name": tool_name, "arguments": arguments},
            }
            resp = self._request_json("POST", "/mcp/", body=payload)
            result = resp.get("result") or {}
            if result.get("isError"):
                return None
            content = result.get("content") or []
            if content and isinstance(content[0], dict):
                return str(content[0].get("text") or "")
        except Exception:
            return None
        return None

    # --- Safe write operations (NO delete, NO direct publish transition) ---

    def create_document(
        self,
        *,
        path: str,
        title: str,
        content_markdown: str,
        module_name: str,
        tags: list[str],
        status: str,
        metadata: dict[str, Any] | None = None,
        summary: str = "",
    ) -> dict[str, Any]:
        self._pace_write()
        return self._request_json(
            "POST",
            "/api/v1/documents",
            body={
                "project_slug": self._cfg.project_slug,
                "path": path,
                "title": title,
                "content_markdown": content_markdown,
                "module_name": module_name,
                "tags": list(tags),
                "status": status,
                "summary": summary,
                "metadata": metadata,
            },
        )

    def update_document(
        self,
        *,
        path: str,
        title: str,
        content_markdown: str,
        module_name: str,
        tags: list[str],
        etag: str,
        metadata: dict[str, Any] | None = None,
        change_summary: str = "Sincronizacion incremental contextforge-knowledge",
    ) -> dict[str, Any]:
        self._pace_write()
        return self._request_json(
            "PUT",
            "/api/v1/documents",
            body={
                "project_slug": self._cfg.project_slug,
                "path": path,
                "title": title,
                "content_markdown": content_markdown,
                "module_name": module_name,
                "tags": list(tags),
                "metadata": metadata,
                "change_summary": change_summary,
            },
            extra_headers={"If-Match": etag},
        )

    def create_draft_revision(
        self,
        *,
        path: str,
        title: str,
        content_markdown: str,
        etag: str,
        tags: list[str] | None = None,
        metadata: dict[str, Any] | None = None,
        change_summary: str = "Propuesta incremental contextforge-knowledge",
    ) -> dict[str, Any]:
        self._pace_write()
        body: dict[str, Any] = {
            "project_slug": self._cfg.project_slug,
            "path": path,
            "title": title,
            "content_markdown": content_markdown,
            "metadata": metadata,
            "change_summary": change_summary,
        }
        if tags is not None:
            body["tags"] = list(tags)
        return self._request_json(
            "POST",
            "/api/v1/documents/draft-revision",
            body=body,
            extra_headers={"If-Match": etag},
        )

    def patch_metadata(self, *, path: str, metadata: dict[str, Any] | None) -> dict[str, Any]:
        self._pace_write()
        return self._request_json(
            "PATCH",
            "/api/v1/documents/metadata",
            body={"project_slug": self._cfg.project_slug, "path": path, "metadata": metadata},
        )
