"""Factory (Strategy selector) choosing the active IFileStorageService adapter from StorageOptions."""

from __future__ import annotations

import logging

from domain.ports import IFileStorageService
from infrastructure.integrations.storage.local_file_storage import LocalFileStorageService
from infrastructure.options import StorageOptions

logger = logging.getLogger("contextforge.storage")


class FileStorageFactory:
    @staticmethod
    def create(options: StorageOptions) -> IFileStorageService:
        provider = options.storage_provider
        if provider in {"vercel_blob", "blob"}:
            from infrastructure.integrations.storage.vercel_blob_storage import VercelBlobStorageService

            return VercelBlobStorageService(token=options.blob_read_write_token, access=options.blob_access, prefix=options.blob_prefix)
        if provider not in {"local", "local_fs"}:
            logger.warning("STORAGE_PROVIDER='%s' no tiene adaptador; se usa almacenamiento local.", provider)
        if options.serverless:
            logger.warning("Almacenamiento local en entorno serverless: los archivos son EFÍMEROS. Configura Vercel Blob (BLOB_READ_WRITE_TOKEN).")
        return LocalFileStorageService(base_dir=options.local_storage_path)
