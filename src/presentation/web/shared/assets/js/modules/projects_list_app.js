/**
 * Projects List & Project Members Management Alpine component (BR-23).
 */
window.projectsListApp = function projectsListApp() {
  return {
    modalOpen: false,
    membersModalOpen: false,
    membersProjectSlug: '',
    membersList: [],
    teamUsers: [],
    membersLoading: false,
    membersError: '',
    membersForbidden: false,
    memberUserId: '',
    memberRole: 'Curator',
    memberSaving: false,
    newName: '',
    newSlug: '',
    slugEdited: false,
    webhookProjectSlug: '',
    projectWebhooks: [],
    webhooksLoading: false,
    newWebhookUrl: '',
    newWebhookSecret: '',

    init() {
      const boot = window.__CF_PROJECTS_BOOT__ || {};
      this.webhookProjectSlug = boot.activeProject || 'default';
      this.loadProjectWebhooks();
    },

    async loadProjectWebhooks() {
      if (!this.webhookProjectSlug) return;
      this.webhooksLoading = true;
      try {
        const res = await fetch(`/api/v1/projects/${encodeURIComponent(this.webhookProjectSlug)}/webhooks`);
        if (res.ok) {
          const data = await res.json();
          this.projectWebhooks = data.items || [];
        } else {
          this.projectWebhooks = [];
        }
      } catch {
        this.projectWebhooks = [];
      } finally {
        this.webhooksLoading = false;
      }
    },

    async createProjectWebhook() {
      const url = (this.newWebhookUrl || '').trim();
      if (!url) {
        window.$toast?.warning?.('Ingresa una URL https:// pública para el webhook.', 'Webhooks');
        return;
      }
      try {
        const res = await fetch(`/api/v1/projects/${encodeURIComponent(this.webhookProjectSlug)}/webhooks`, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({
            url,
            secret: (this.newWebhookSecret || '').trim() || undefined,
            events: ['document.published', 'knowledge_gap.opened'],
          }),
        });
        const data = await res.json().catch(() => ({}));
        if (!res.ok) {
          window.$toast?.error?.(data.detail || 'No se pudo registrar el webhook HTTPS.', 'Webhooks');
          return;
        }
        this.newWebhookUrl = '';
        this.newWebhookSecret = '';
        window.$toast?.success?.('Webhook HTTPS registrado.', 'Webhooks');
        await this.loadProjectWebhooks();
      } catch {
        window.$toast?.error?.('Error de red al registrar el webhook.', 'Webhooks');
      }
    },

    async deleteProjectWebhook(webhookId) {
      const res = await fetch(`/api/v1/projects/${encodeURIComponent(this.webhookProjectSlug)}/webhooks/${encodeURIComponent(webhookId)}`, {
        method: 'DELETE',
      });
      if (res.ok) {
        window.$toast?.info?.('Webhook eliminado.', 'Webhooks');
        await this.loadProjectWebhooks();
      } else {
        window.$toast?.error?.('No se pudo eliminar el webhook.', 'Webhooks');
      }
    },

    computeSlug(val) {
      return (val || '')
        .toLowerCase()
        .normalize('NFD')
        .replace(/[\u0300-\u036f]/g, '')
        .replace(/[^a-z0-9]+/g, '-')
        .replace(/^-+|-+$/g, '')
        .slice(0, 48);
    },

    async openMembersModal(slug) {
      this.membersProjectSlug = slug;
      this.membersModalOpen = true;
      this.membersLoading = true;
      this.membersError = '';
      this.membersForbidden = false;
      try {
        const [mRes, uRes] = await Promise.all([
          fetch(`/api/v1/projects/${encodeURIComponent(slug)}/members`),
          fetch('/api/v1/auth/users'),
        ]);
        if (mRes.status === 403 || mRes.status === 401) {
          this.membersForbidden = true;
          return;
        }
        const mData = await mRes.json();
        this.membersList = mData.items || [];
        if (uRes.ok) {
          const uData = await uRes.json();
          this.teamUsers = uData.items || [];
          if (!this.memberUserId && this.teamUsers.length > 0) {
            this.memberUserId = this.teamUsers[0].user_id;
          }
        }
      } catch {
        this.membersError = 'No se pudieron cargar los miembros del proyecto.';
      } finally {
        this.membersLoading = false;
      }
    },

    async addOrUpdateMember() {
      if (!this.memberUserId) return;
      this.memberSaving = true;
      this.membersError = '';
      try {
        const res = await fetch(`/api/v1/projects/${encodeURIComponent(this.membersProjectSlug)}/members`, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ user_id: this.memberUserId, role: this.memberRole }),
        });
        const data = await res.json().catch(() => ({}));
        if (!res.ok) {
          this.membersError = (window.cfRenderProblemError ? window.cfRenderProblemError(data, res.status).message : data.detail) || 'No tienes permiso para modificar miembros.';
          return;
        }
        window.$toast?.success?.('Rol de miembro actualizado.', 'Miembros');
        await this.openMembersModal(this.membersProjectSlug);
      } finally {
        this.memberSaving = false;
      }
    },

    async removeMember(userId) {
      this.membersError = '';
      const res = await fetch(`/api/v1/projects/${encodeURIComponent(this.membersProjectSlug)}/members/${encodeURIComponent(userId)}`, {
        method: 'DELETE',
      });
      const data = await res.json().catch(() => ({}));
      if (!res.ok) {
        this.membersError = (window.cfRenderProblemError ? window.cfRenderProblemError(data, res.status).message : data.detail) || 'No se pudo quitar el miembro.';
        return;
      }
      window.$toast?.info?.('Miembro retirado del proyecto.', 'Miembros');
      await this.openMembersModal(this.membersProjectSlug);
    },
  };
};
