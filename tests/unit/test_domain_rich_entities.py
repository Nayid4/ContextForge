"""Unit tests for enriched domain entities and reorganized bounded contexts (settings, security, chat)."""

from __future__ import annotations

from domain.agents import AgentEntity
from domain.chat import KnowledgeGapEntity
from domain.collaboration import DiscussionThreadEntity
from domain.documents import AttachmentEntity
from domain.projects import ProjectEntity, ProjectMemberEntity, WebhookEntity
from domain.security import CliSecurityPolicy, DlpRedactionStrategy
from domain.settings import LlmProviderConfigEntity, SystemSettingsEntity
from domain.users import UserEntity, UserRole


def test_reorganized_domain_bounded_contexts_export_cleanly() -> None:
    assert LlmProviderConfigEntity is not None
    assert SystemSettingsEntity is not None
    assert CliSecurityPolicy is not None
    assert DlpRedactionStrategy is not None


def test_project_member_and_webhook_rich_behaviors() -> None:
    proj = ProjectEntity.create(name="Core API", slug="core-api", path="docs/core").value
    assert not proj.is_active
    proj.activate()
    assert proj.is_active
    assert proj.update_policy(max_quota_mb=5).is_error
    assert not proj.update_policy(sovereign_only=True, max_quota_mb=512).is_error
    assert proj.sovereign_only is True and proj.max_quota_mb == 512

    member = ProjectMemberEntity("m1", "core-api", "u1", "Owner")
    assert member.parsed_role == UserRole.OWNER
    assert member.has_role(UserRole.OWNER)
    assert member.can_manage_project()

    wh = WebhookEntity("w1", "core-api", "https://hooks.example.com", events=("document.published",), secret="s")
    assert wh.subscribes_to("document.published") is True
    assert wh.subscribes_to("document.deleted") is False
    assert wh.has_signing_secret is True


def test_agent_thread_attachment_user_and_gap_rich_behaviors() -> None:
    agent = AgentEntity.create(
        project_slug="core",
        name="Arquitecto",
        visibility="public",
        allowed_modules=("architecture",),
        allowed_tags=("adr",),
        allowed_statuses=("draft", "published"),
    )
    assert agent.is_public is True
    assert agent.allows_document(module_name="architecture", tags=("adr",), status="published") is True
    assert agent.allows_document(module_name="architecture", tags=("adr",), status="draft") is False
    assert agent.allows_document(module_name="sales", tags=("adr",), status="published") is False
    assert agent.bump_version() == 2

    thread, _ = DiscussionThreadEntity.create_with_comment(
        book_id="doc-1", project_slug="core", author_name="Ana", content="Revisar regla."
    ).value
    reply = thread.add_reply(author_name="Luis", content="Ajustada.").value
    assert len(thread.comments) == 2 and reply.thread_id == thread.id
    thread.resolve()
    assert thread.resolved is True
    thread.reopen()
    assert thread.resolved is False

    att = AttachmentEntity("a1", "doc-1", "core", "diagram.png", "k", "image/png", 2048, "abc", "text")
    assert att.is_image is True and att.has_extracted_text is True and att.size_kb == 2.0
    assert att.citation_path("arch/guide.md") == "arch/guide.md#diagram.png"

    user = UserEntity("u1", "admin@local", "Admin", "hash", UserRole.ADMIN, is_active=True, must_change_password=True)
    assert user.can_authenticate() is True and user.is_admin is True and user.requires_password_rotation is True

    gap = KnowledgeGapEntity("g1", "core", "arch", "¿Cómo desplegar?", "deploy", occurrences=4, status="open")
    assert gap.is_open is True and gap.is_resolved is False and gap.is_recurring(3) is True

    settings = SystemSettingsEntity()
    updated = settings.with_active_llm_model("gemini-2.5-flash")
    assert updated.active_llm_model == "gemini-2.5-flash" and settings.active_llm_model == "llama3.1:8b"
