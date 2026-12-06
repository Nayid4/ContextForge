// Interactive Integration Guide Alpine App (OpenAI Gateway, MCP by Client, Public-Only Widget, Webhooks HMAC & Live Test)
function integrationDocsApp() {
  const boot = window.__CF_INT_BOOT__ || {};
  const projects = boot.projects || [{ slug: boot.activeProject || 'default', name: boot.activeProject || 'default' }];
  const agents = boot.agents || [];
  const params = new URLSearchParams(window.location.search || '');
  const qProject = (params.get('project') || '').trim();
  const qAgent = (params.get('agent') || '').trim();
  const initialProject = (qProject && projects.some(p => p.slug === qProject) ? qProject : null) || boot.activeProject || (projects[0] && projects[0].slug) || 'default';
  const initialProjAgents = agents.filter(a => a.project_slug === initialProject);
  const initialAgent = (qAgent && initialProjAgents.some(a => a.slug === qAgent) ? qAgent : null) || (initialProjAgents[0] && initialProjAgents[0].slug) || 'assistant';

  return {
    hubStep: 1,
    activeSection: 'openai',
    selectedChannel: 'openai',
    openaiLang: 'python',
    mcpClient: 'antigravity',
    restLang: 'curl',
    authMode: boot.authMode || 'local',
    projects,
    agents,
    selectedProject: initialProject,
    selectedAgent: initialAgent,
    baseUrl: boot.baseUrl || window.location.origin,
    testingConnection: false,
    liveTestResult: null,
    currentUserRole: null,
    canIssueKeys: false,
    diagnosticKey: '',

    init() {
      fetch('/api/v1/auth/me')
        .then(r => (r.ok ? r.json() : null))
        .then(d => {
          this.currentUserRole = d && d.role ? d.role : null;
          this.canIssueKeys = this.currentUserRole === 'Admin';
        })
        .catch(() => {
          this.currentUserRole = null;
          this.canIssueKeys = false;
        });
    },

    chooseChannel(channel) {
      this.selectedChannel = channel;
      if (channel === 'widget') this.switchSection('widget');
      else if (channel === 'mcp') this.switchSection('mcp');
      else if (channel === 'openai') this.switchSection('openai');
      else if (channel === 'python' || channel === 'ide_rules') this.switchSection('api');
      this.hubStep = 3;
    },

    credentialMeta() {
      if (this.selectedChannel === 'widget') {
        return {
          kind: 'Clave pública (cf_pub_*)',
          desc: 'Va en el navegador, es de solo lectura, está limitada por origen (allowed_origins) y solo funciona con agentes public.',
          needsKey: true,
        };
      }
      if (this.selectedChannel === 'python' || this.selectedChannel === 'ide_rules') {
        return {
          kind: 'Sin clave para uso en memoria o exportación local',
          desc: 'El paquete Python contextforge y las reglas para IDE (/bundles) funcionan directamente sin emitir claves de servidor.',
          needsKey: false,
        };
      }
      return {
        kind: 'Clave privada de servidor (cf_live_*)',
        desc: 'Solo para servidores, bots o tu cliente MCP local. Nunca la incrustes en código de navegador.',
        needsKey: this.authMode === 'enterprise_rbac',
      };
    },

    copyKeyRequest() {
      const meta = this.credentialMeta();
      const text = `Solicitud de clave ${meta.kind} para ContextForge\n- Proyecto: ${this.selectedProject}\n- Agente: ${this.selectedProject}/${this.selectedAgent}\n- Canal: ${this.selectedChannel}\n- Alcance mínimo sugerido: 1 agente y cuota diaria controlada.`;
      if (typeof this.copyCode === 'function') this.copyCode(text, 'Solicitud de clave');
    },

    diagnosticHints() {
      return [
        {
          id: 'origin',
          symptom: 'El widget no aparece o da error de origen',
          cause: 'El dominio anfitrión no está en allowed_origins de la clave cf_pub_*.',
          actionLabel: 'Revisar claves en Ajustes',
          actionHref: '/settings',
        },
        {
          id: '401',
          symptom: 'La API responde HTTP 401',
          cause: 'La clave está mal copiada, falta el encabezado Authorization / X-API-Key o fue revocada.',
          actionLabel: 'Emitir clave nueva (Admin)',
          actionHref: '/settings',
        },
        {
          id: 'private_agent',
          symptom: 'El agente no aparece en /v1/models',
          cause: 'El agente tiene visibility=private o no está incluido en allowed_agents de tu clave.',
          actionLabel: 'Revisar visibilidad en Agentes',
          actionHref: '/agents',
        },
        {
          id: 'quota',
          symptom: 'HTTP 429: cuota diaria agotada',
          cause: 'Se alcanzó daily_quota_requests del agente o de la clave.',
          actionLabel: 'Ajustar cuota en Agentes',
          actionHref: '/agents',
        },
        {
          id: 'sovereign',
          symptom: 'Bloqueo en proyecto Solo IA local',
          cause: 'El proyecto tiene sovereign_only activo pero el agente usa un motor con egreso a la nube.',
          actionLabel: 'Cambiar motor del agente',
          actionHref: '/agents',
        },
        {
          id: 'mcp',
          symptom: 'El servidor MCP no conecta en enterprise_rbac',
          cause: 'Falta X-API-Key en la configuración SSE/STDIO. Recuerda que MCP expone 3 herramientas: search_project_context, get_document_full y list_project_structure.',
          actionLabel: 'Ver referencia MCP',
          actionHref: '/docs/referencia/herramientas-mcp',
        },
      ];
    },

    projectAgents() {
      return this.agents.filter(a => a.project_slug === this.selectedProject);
    },
    publicProjectAgents() {
      return this.projectAgents().filter(a => a.visibility === 'public');
    },
    selectedAgentObj() {
      return this.projectAgents().find(a => a.slug === this.selectedAgent) || null;
    },
    isSelectedAgentPublic() {
      const a = this.selectedAgentObj();
      return Boolean(a && a.visibility === 'public');
    },
    syncAgentForProject() {
      const list = this.projectAgents();
      this.selectedAgent = list.length ? list[0].slug : 'assistant';
    },

    switchSection(sec) {
      this.activeSection = sec;
      if (sec === 'arch' && window.renderMermaidDiagrams) {
        this.$nextTick(() => {
          setTimeout(() => {
            const host = document.getElementById('cf-arch-diagram-panel');
            if (host) window.renderMermaidDiagrams(host);
          }, 80);
        });
      }
    },

    async testLiveConnection() {
      this.testingConnection = true;
      this.liveTestResult = null;
      const t0 = performance.now();
      try {
        const [hRes, mRes] = await Promise.all([
          fetch('/health/ready'),
          fetch('/v1/models'),
        ]);
        const ms = Math.round(performance.now() - t0);
        if (hRes.ok && mRes.ok) {
          const mData = await mRes.json();
          const count = Array.isArray(mData.data) ? mData.data.length : 0;
          this.liveTestResult = { ok: true, latencyMs: ms, message: `Conexión verificada con ${this.baseUrl}: servicio saludable y ${count} agente(s) accesibles en /v1/models.` };
        } else if (mRes.status === 401 || mRes.status === 403) {
          this.diagnosticKey = '401';
          this.liveTestResult = { ok: true, latencyMs: ms, message: `Servidor saludable en ${this.baseUrl} (modo ${this.authMode}: /v1/models exige Bearer JWT o X-API-Key).` };
        } else if (mRes.status === 429) {
          this.diagnosticKey = 'quota';
          this.liveTestResult = { ok: false, latencyMs: ms, message: `Cuota diaria o límite de tasa alcanzado (HTTP 429). Revisa el diagnóstico abajo.` };
        } else {
          this.liveTestResult = { ok: false, latencyMs: ms, message: `El servidor respondió HTTP ${hRes.status} / ${mRes.status}.` };
        }
      } catch {
        this.liveTestResult = { ok: false, latencyMs: 0, message: `No se pudo conectar con ${this.baseUrl}.` };
      } finally {
        this.testingConnection = false;
      }
    },

    getOpenAiSnippet() {
      const modelId = `${this.selectedProject}/${this.selectedAgent}`;
      if (this.openaiLang === 'node') {
        return `import OpenAI from "openai";\n\nconst client = new OpenAI({\n  baseURL: "${this.baseUrl}/v1",\n  apiKey: process.env.CONTEXTFORGE_API_KEY || "cf_live_tu_clave",\n});\n\nconst stream = await client.chat.completions.create({\n  model: "${modelId}",\n  stream: true,\n  messages: [{ role: "user", content: "¿Cuáles son las reglas clave de este proyecto?" }],\n});\nfor await (const chunk of stream) {\n  process.stdout.write(chunk.choices[0]?.delta?.content || "");\n}`;
      }
      if (this.openaiLang === 'curl') {
        return `curl -N -X POST ${this.baseUrl}/v1/chat/completions \\\n  -H "Content-Type: application/json" \\\n  -H "Authorization: Bearer cf_live_tu_clave" \\\n  -d '{"model":"${modelId}","stream":true,"messages":[{"role":"user","content":"¿Cuáles son las reglas clave de este proyecto?"}]}'`;
      }
      return `from openai import OpenAI\n\nclient = OpenAI(\n    base_url="${this.baseUrl}/v1",\n    api_key="cf_live_tu_clave",\n)\nresp = client.chat.completions.create(\n    model="${modelId}",\n    messages=[{"role": "user", "content": "¿Cuáles son las reglas clave de este proyecto?"}],\n)\nprint(resp.choices[0].message.content)`;
    },

    getMcpSnippet() {
      const needsKey = this.authMode === 'enterprise_rbac';
      if (this.mcpClient === 'claude_desktop') {
        return `# Verificado en Windows + agy 1.5.25 (transporte STDIO portable)\nagy mcp add --type stdio --env AUTH_MODE=local contextforge-${this.selectedProject} python run_mcp.py\n\n# Formato JSON generico STDIO (Claude Desktop / clientes compatibles):\n{\n  "mcpServers": {\n    "contextforge-${this.selectedProject}": {\n      "command": "python",\n      "args": ["run_mcp.py"],\n      "env": {\n        "CONTEXTFORGE_PROJECT": "${this.selectedProject}"${needsKey ? ',\n        "CONTEXTFORGE_API_KEY": "cf_live_tu_clave"' : ''}\n      }\n    }\n  }\n}`;
      }
      if (this.mcpClient === 'claude_cli') {
        return `claude mcp add --transport sse contextforge-${this.selectedProject} ${this.baseUrl}/mcp/sse --header "X-API-Key: cf_live_tu_clave"`;
      }
      if (this.mcpClient === 'antigravity') {
        const hdr = needsKey ? ' --header "X-API-Key: cf_live_tu_clave"' : '';
        return `# Verificado en agy 1.5.25 (transporte Streamable HTTP /mcp/)\nagy mcp add --type http${hdr} contextforge-${this.selectedProject} ${this.baseUrl}/mcp/\nagy mcp list`;
      }
      return `{\n  "mcpServers": {\n    "contextforge-${this.selectedProject}": {\n      "url": "${this.baseUrl}/mcp/sse",\n      "headers": {\n        "X-API-Key": "cf_live_tu_clave"\n      }\n    }\n  }\n}`;
    },

    getWidgetSnippet() {
      return `<script\n  src="${this.baseUrl}/static/js/contextforge-chat-widget.js"\n  data-project="${this.selectedProject}"\n  data-agent="${this.selectedAgent}"\n  data-endpoint="${this.baseUrl}"\n  data-publishable-key="cf_pub_REEMPLAZAR"\n  data-show-citation-titles="false"\n  data-title="Asistente ${this.selectedProject}"\n  defer></script>`;
    },

    getWebhookVerifySnippet() {
      return `import hashlib, hmac, time\n\ndef verify_contextforge_webhook(raw_body: bytes, timestamp: str, signature: str, secret: str) -> bool:\n    # 1. Ventana anti-replay (5 minutos)\n    if abs(time.time() - int(timestamp)) > 300:\n        return False\n    # 2. Verificar HMAC-SHA256 sobre "{timestamp}.{raw_body}"\n    expected = "sha256=" + hmac.new(\n        secret.encode("utf-8"),\n        f"{timestamp}.".encode("utf-8") + raw_body,\n        hashlib.sha256,\n    ).hexdigest()\n    return hmac.compare_digest(expected, signature)`;
    },

    getRestSnippet() {
      if (this.restLang === 'python') {
        return `import httpx\n\nr = httpx.post(\n    "${this.baseUrl}/api/v1/projects/${this.selectedProject}/agents/${this.selectedAgent}/chat",\n    headers={"X-API-Key": "cf_live_tu_clave"},\n    json={"question": "Resume la arquitectura del proyecto"},\n)\nprint(r.json()["answer"])`;
      }
      if (this.restLang === 'js') {
        return `const res = await fetch("${this.baseUrl}/api/v1/projects/${this.selectedProject}/agents/${this.selectedAgent}/chat", {\n  method: "POST",\n  headers: { "Content-Type": "application/json", "X-API-Key": "cf_live_tu_clave" },\n  body: JSON.stringify({ question: "Resume la arquitectura del proyecto" }),\n});\nconsole.log((await res.json()).answer);`;
      }
      return `curl -X POST ${this.baseUrl}/api/v1/projects/${this.selectedProject}/agents/${this.selectedAgent}/chat \\\n  -H "Content-Type: application/json" \\\n  -H "X-API-Key: cf_live_tu_clave" \\\n  -d '{"question": "Resume la arquitectura del proyecto"}'`;
    },

    testWidgetInPage() {
      if (!this.isSelectedAgentPublic()) return;
      const openConfigured = () => {
        window.ContextForgeChat.configure({
          project: this.selectedProject,
          agent: this.selectedAgent,
          endpoint: this.baseUrl,
          title: `Asistente ${this.selectedProject}`,
        });
        window.ContextForgeChat.open();
      };
      if (!window.ContextForgeChat) {
        const s = document.createElement('script');
        s.src = `${this.baseUrl}/static/js/contextforge-chat-widget.js?v=11`;
        s.onload = () => setTimeout(openConfigured, 120);
        document.body.appendChild(s);
      } else {
        openConfigured();
      }
    },

    copyCode(code, label) {
      if (window.cfCopyText) { window.cfCopyText(code, label); return; }
      if (navigator.clipboard && code) {
        navigator.clipboard.writeText(code).then(() => window.$toast?.success?.(`${label || 'Fragmento'} copiado.`, 'Copiado'));
      }
    },
  };
}
