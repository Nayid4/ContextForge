"""Vercel Blob adapter implementing IFileStorageService (Adapter pattern; official `vercel` SDK, lazy-imported).

`storage_key` is the blob *pathname* (``<prefix>/<category>/<project>/<sha10>_<name>``): stable, DB-friendly (<= 300 chars)
and independent of the store host. Authentication uses BLOB_READ_WRITE_TOKEN, injected by the Vercel Blob integration.
"""

from __future__ import annotations

import hashlib
import os
from pathlib import Path
from typing import Any

from domain.ports import IFileStorageService, StoredFileDescriptor


class VercelBlobStorageService(IFileStorageService):
    def __init__(self, *, token: str, access: str = "private", prefix: str = "contextforge", sdk: Any | None = None) -> None:
        if not token:
            raise ValueError("BLOB_READ_WRITE_TOKEN es obligatorio para STORAGE_PROVIDER=vercel_blob.")
        os.environ.setdefault("BLOB_READ_WRITE_TOKEN", token)  # the SDK reads the token from the environment
        self._access = access
        self._prefix = prefix.strip("/")
        self._sdk = sdk

    def _blob(self) -> Any:
        if self._sdk is None:
            try:
                import vercel.blob as blob_sdk  # lazy: keeps local/dev installs lightweight
            except ImportError as exc:  # pragma: no cover - depends on the deployment image
                raise RuntimeError("Instala el SDK oficial: pip install vercel") from exc
            self._sdk = blob_sdk
        return self._sdk

    def _pathname(self, category: str, project_slug: str, sha: str, file_name: str) -> str:
        safe_name = Path(file_name).name
        return f"{self._prefix}/{category}/{project_slug}/{sha[:10]}_{safe_name}"

    def _assert_in_prefix(self, storage_key: str) -> None:
        key = storage_key.strip()
        if ".." in key.split("/") or key.startswith("/") or not key.startswith(f"{self._prefix}/"):
            raise PermissionError("Storage key outside the configured Blob prefix")

    async def save_bytes(self, *, category: str, project_slug: str, file_name: str, content: bytes, mime_type: str) -> StoredFileDescriptor:
        sha = hashlib.sha256(content).hexdigest()
        pathname = self._pathname(category, project_slug, sha, file_name)
        await self._blob().put_blob(
            pathname, content, access=self._access, content_type=mime_type, add_random_suffix=False, allow_overwrite=True
        )
        return StoredFileDescriptor(
            storage_key=pathname, file_name=Path(file_name).name, mime_type=mime_type, size_bytes=len(content), sha256_checksum=sha
        )

    async def read_bytes(self, storage_key: str) -> bytes:
        self._assert_in_prefix(storage_key)
        try:
            result = await self._blob().get_blob(storage_key, access=self._access)
        except Exception as exc:  # noqa: BLE001 - SDK raises BlobNotFoundError and transport errors
            if exc.__class__.__name__ == "BlobNotFoundError":
                raise FileNotFoundError(storage_key) from exc
            raise
        return bytes(result.body)

    async def delete(self, storage_key: str) -> bool:
        self._assert_in_prefix(storage_key)
        try:
            await self._blob().delete_blob(storage_key)
            return True
        except Exception as exc:  # noqa: BLE001
            if exc.__class__.__name__ == "BlobNotFoundError":
                return False
            raise
