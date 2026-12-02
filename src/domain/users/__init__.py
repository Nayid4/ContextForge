"""Users & RBAC Identity Bounded Context (with compatibility re-exports for settings & security)."""

from __future__ import annotations

from domain.security import CliSecurityPolicy, DlpRedactionStrategy
from domain.settings import (
    ILlmConfigRepositoryPort,
    ISettingsRepositoryPort,
    LlmProviderConfigEntity,
    SystemSettingsEntity,
)
from domain.users.api_key_entity import ApiKeyEntity
from domain.users.api_key_repository_port import IApiKeyRepositoryPort
from domain.users.auth_principal import AuthPrincipal
from domain.users.permission_action import ROLE_PERMISSIONS, PermissionAction
from domain.users.user_entity import UserEntity
from domain.users.user_repository_port import IUserRepositoryPort
from domain.users.user_role import UserRole

__all__ = [
    "ApiKeyEntity",
    "AuthPrincipal",
    "CliSecurityPolicy",
    "DlpRedactionStrategy",
    "IApiKeyRepositoryPort",
    "ILlmConfigRepositoryPort",
    "ISettingsRepositoryPort",
    "IUserRepositoryPort",
    "LlmProviderConfigEntity",
    "PermissionAction",
    "ROLE_PERMISSIONS",
    "SystemSettingsEntity",
    "UserEntity",
    "UserRole",
]
