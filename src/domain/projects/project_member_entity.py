"""Project-scoped RBAC Membership entity (project_members table, BR-09 / BR-10)."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone

from domain.users.user_role import UserRole


@dataclass(frozen=True)
class ProjectMemberEntity:
    member_id: str
    project_slug: str
    user_id: str
    role: str
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))

    @property
    def parsed_role(self) -> UserRole:
        res = UserRole.parse(self.role)
        return res.value if not res.is_error else UserRole.CONSUMER

    def has_role(self, role: UserRole) -> bool:
        return self.parsed_role == role

    def can_manage_project(self) -> bool:
        return self.parsed_role in (UserRole.ADMIN, UserRole.OWNER)
