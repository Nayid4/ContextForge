from __future__ import annotations
from dataclasses import dataclass
import os

from infrastructure.options.runtime_environment import RuntimeEnvironment


def _resolve_provider(runtime: RuntimeEnvironment, blob_token: str) -> str:
    explicit = os.getenv("STORAGE_PROVIDER", "").strip().lower()
    if explicit:
        return explicit
    # Auto-detect: the Vercel Blob integration injects BLOB_READ_WRITE_TOKEN into the project.
    if blob_token:
        return "vercel_blob"
    return "local"


@dataclass(frozen=True)
class StorageOptions:
    storage_provider: str = "local"  # local | vercel_blob | aws_s3 | azure_blob | gcs
    local_storage_path: str = "./data/storage"
    max_attachment_size_mb: int = 25
    cloud_bucket_name: str = ""
    blob_read_write_token: str = ""  # secret: server-side only, never rendered in templates
    blob_access: str = "private"  # private | public (Vercel Blob store access mode)
    blob_prefix: str = "contextforge"
    serverless: bool = False

    @classmethod
    def from_env(cls) -> StorageOptions:
        runtime = RuntimeEnvironment.detect()
        token = os.getenv("BLOB_READ_WRITE_TOKEN", "").strip()
        access = os.getenv("BLOB_ACCESS", "private").strip().lower()
        return cls(
            storage_provider=_resolve_provider(runtime, token),
            local_storage_path=os.getenv("LOCAL_STORAGE_PATH") or runtime.writable_path("./data/storage", "storage"),
            max_attachment_size_mb=int(os.getenv("MAX_ATTACHMENT_SIZE_MB", "25")),
            cloud_bucket_name=os.getenv("CLOUD_BUCKET_NAME", ""),
            blob_read_write_token=token,
            blob_access=access if access in {"private", "public"} else "private",
            blob_prefix=os.getenv("BLOB_PREFIX", "contextforge").strip("/ ") or "contextforge",
            serverless=runtime.is_serverless,
        )
