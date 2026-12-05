// Embeddable Zero-Dependency Floating RAG Chat Widget
// Supports: Publishable Key -> Ephemeral JWT, prefers-color-scheme + data-theme,
// Q5 anonymized citation labels by default (data-show-citation-titles="true" opt-in),
// WCAG 2.2 AA (>= 44px controls, Escape focus return, aria-live), skeleton bubble, Retry & Feedback.
(function () {
  if (window.ContextForgeChat) return;
  const scriptEl = document.currentScript;
  let currentProject = (scriptEl && scriptEl.getAttribute('data-project')) || 'default';
  let currentAgent = (scriptEl && scriptEl.getAttribute('data-agent')) || '';
  let endpoint = ((scriptEl && scriptEl.getAttribute('data-endpoint')) || window.location.origin).replace(/\/$/, '');
  let title = (scriptEl && scriptEl.getAttribute('data-title')) || 'Asistente ContextForge';
  let primaryColor = (scriptEl && scriptEl.getAttribute('data-color')) || '#4f46e5';
  let publishableKey = (scriptEl && scriptEl.getAttribute('data-publishable-key')) || '';
  let welcomeText = (scriptEl && scriptEl.getAttribute('data-welcome')) || 'Hola. Pregunta sobre los documentos publicados de este proyecto.';
  let showCitationTitles = (scriptEl && scriptEl.getAttribute('data-show-citation-titles')) === 'true';
  let forcedTheme = (scriptEl && scriptEl.getAttribute('data-theme')) || '';
  let contactUrl = (scriptEl && scriptEl.getAttribute('data-contact-url')) || '';
  let suggestedQuestions = [];
  let ephemeralToken = '';

  function escapeHtml(s) {
    return String(s || '').replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
  }

  function resolveWidgetTheme() {
    if (forcedTheme === 'light' || forcedTheme === 'dark') return forcedTheme;
    try {
      return window.matchMedia && window.matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light';
    } catch (_) {
      return 'light';
    }
  }

  function renderSimpleMarkdown(md) {
    if (window.renderMarkdown) return window.renderMarkdown(md);
    return escapeHtml(md)
      .replace(/```([\s\S]*?)```/g, '<pre class="cfw-pre">$1</pre>')
      .replace(/`([^`]+)`/g, '<code class="cfw-code">$1</code>')
      .replace(/\*\*([^*]+)\*\*/g, '<strong>$1</strong>')
      .replace(/\n/g, '<br>');
  }

  async function ensureSessionToken() {
    if (!publishableKey || publishableKey.includes('REEMPLAZAR') || ephemeralToken) return ephemeralToken;
    const r = await fetch(`${endpoint}/api/v1/widget/session`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        publishable_key: publishableKey,
        project_slug: currentProject,
        agent_slug: currentAgent || 'assistant',
      }),
    });
    if (!r.ok) {
      const err = await r.json().catch(() => ({}));
      throw new Error(err.detail || `Error de sesión widget (${r.status})`);
    }
    const data = await r.json();
    ephemeralToken = data.session_token || '';
    return ephemeralToken;
  }

  if (!document.getElementById('cf-embed-widget-styles')) {
    const style = document.createElement('style');
    style.id = 'cf-embed-widget-styles';
    style.textContent = `
      #cf-embed-widget-root { position:fixed; bottom:20px; right:20px; z-index:9999; font-family:Inter,system-ui,-apple-system,sans-serif; --cfw-bg:#ffffff; --cfw-soft:#f1f5f9; --cfw-border:#e2e8f0; --cfw-fg:#0f172a; --cfw-muted:#475569; --cfw-accent:#4f46e5; --cfw-code-bg:#f1f5f9; --cfw-code-fg:#0f172a; }
      #cf-embed-widget-root[data-cfw-theme="dark"] { --cfw-bg:#11131a; --cfw-soft:#161922; --cfw-border:#232738; --cfw-fg:#f1f5f9; --cfw-muted:#94a3b8; --cfw-code-bg:#0b0e17; --cfw-code-fg:#e2e8f0; }
      #cf-w-panel { display:none; width:370px; max-width:92vw; height:500px; background:var(--cfw-bg); color:var(--cfw-fg); border:1px solid var(--cfw-border); border-radius:16px; box-shadow:0 20px 50px rgba(0,0,0,.32); flex-direction:column; overflow:hidden; margin-bottom:12px; }
      #cf-w-head { padding:10px 14px; background:var(--cfw-soft); border-bottom:1px solid var(--cfw-border); display:flex; justify-content:space-between; align-items:center; gap:8px; }
      #cf-w-close { min-width:44px; min-height:44px; display:inline-grid; place-items:center; background:transparent; border:1px solid transparent; border-radius:10px; color:var(--cfw-muted); cursor:pointer; font-size:16px; }
      #cf-w-close:hover, #cf-w-close:focus-visible { border-color:var(--cfw-border); color:var(--cfw-fg); outline:2px solid var(--cfw-accent); outline-offset:1px; }
      #cf-w-msgs { flex:1; overflow-y:auto; padding:12px; font-size:13px; line-height:1.5; display:flex; flex-direction:column; gap:8px; }
      .cfw-bubble { padding:9px 11px; border-radius:12px; background:var(--cfw-soft); border:1px solid var(--cfw-border); color:var(--cfw-fg); }
      .cfw-bubble--user { background:var(--cfw-accent); border-color:var(--cfw-accent); color:#ffffff; margin-left:28px; }
      .cfw-skel { display:grid; gap:6px; }
      .cfw-skel-line { height:10px; border-radius:6px; background:var(--cfw-border); animation:cfwPulse 1.2s ease-in-out infinite; }
      @keyframes cfwPulse { 0%,100% { opacity:.9; } 50% { opacity:.4; } }
      @media (prefers-reduced-motion: reduce) { .cfw-skel-line { animation:none; } }
      .cfw-pre { background:var(--cfw-code-bg); color:var(--cfw-code-fg); border:1px solid var(--cfw-border); padding:8px; border-radius:8px; overflow:auto; font-family:monospace; font-size:11px; margin:6px 0; }
      .cfw-code { background:rgba(99,102,241,.16); padding:1px 4px; border-radius:4px; font-family:monospace; font-size:11px; }
      .cfw-seal { margin-top:8px; padding-top:6px; border-top:1px solid var(--cfw-border); font-size:11px; color:var(--cfw-muted); }
      .cfw-actions { margin-top:6px; display:flex; flex-wrap:wrap; gap:6px; }
      .cfw-mini-btn { background:var(--cfw-bg); color:var(--cfw-fg); border:1px solid var(--cfw-border); border-radius:8px; padding:4px 9px; font-size:11px; font-weight:600; cursor:pointer; }
      .cfw-mini-btn:focus-visible { outline:2px solid var(--cfw-accent); outline-offset:1px; }
      #cf-w-form { padding:10px; border-top:1px solid var(--cfw-border); display:flex; gap:8px; background:var(--cfw-soft); }
      #cf-w-input { flex:1; background:var(--cfw-bg); border:1px solid var(--cfw-border); color:var(--cfw-fg); padding:9px 11px; border-radius:10px; font-size:13px; }
      #cf-w-input:focus-visible { outline:2px solid var(--cfw-accent); outline-offset:1px; }
      #cf-w-send { min-height:44px; background:var(--cfw-accent); color:#ffffff; border:none; padding:0 14px; border-radius:10px; font-size:12px; font-weight:600; cursor:pointer; }
      #cf-w-fab { min-width:44px; min-height:44px; background:var(--cfw-accent); color:#ffffff; border:none; padding:12px 18px; border-radius:999px; font-weight:700; font-size:13px; box-shadow:0 10px 25px rgba(79,70,229,.38); cursor:pointer; }
      #cf-w-fab:focus-visible { outline:2px solid var(--cfw-fg); outline-offset:2px; }
    `;
    document.head.appendChild(style);
  }

  const root = document.createElement('div');
  root.id = 'cf-embed-widget-root';
  root.setAttribute('data-cfw-theme', resolveWidgetTheme());
  root.style.setProperty('--cfw-accent', primaryColor);
  root.innerHTML = `
    <div id="cf-w-panel" role="dialog" aria-modal="false" aria-label="Chat del agente">
      <div id="cf-w-head">
        <div style="display:flex;flex-direction:column;min-width:0;">
          <span id="cf-w-title" style="font-weight:700;font-size:13px;">${escapeHtml(title)}</span>
          <span id="cf-w-proj" style="font-size:10px;color:var(--cfw-muted);font-family:monospace;">${escapeHtml(currentAgent ? `${currentProject}/${currentAgent}` : `proyecto: ${currentProject}`)}</span>
        </div>
        <button id="cf-w-close" type="button" aria-label="Cerrar chat">&times;</button>
      </div>
      <div id="cf-w-msgs" aria-live="polite" aria-atomic="false">
        <div id="cf-w-welcome" class="cfw-bubble">${escapeHtml(welcomeText)}</div>
      </div>
      <form id="cf-w-form">
        <label for="cf-w-input" style="position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0,0,0,0);">Pregunta sobre la documentación</label>
        <input id="cf-w-input" placeholder="Escribe tu pregunta..." autocomplete="off">
        <button id="cf-w-send" type="submit">Enviar</button>
      </form>
    </div>
    <button id="cf-w-fab" type="button" aria-expanded="false" aria-controls="cf-w-panel">${escapeHtml(title)}</button>
  `;
  document.body.appendChild(root);

  const panel = root.querySelector('#cf-w-panel');
  const msgs = root.querySelector('#cf-w-msgs');
  const input = root.querySelector('#cf-w-input');
  const sendBtn = root.querySelector('#cf-w-send');
  const fabBtn = root.querySelector('#cf-w-fab');
  const titleEl = root.querySelector('#cf-w-title');
  const projBadge = root.querySelector('#cf-w-proj');

  function openPanel() {
    panel.style.display = 'flex';
    fabBtn.setAttribute('aria-expanded', 'true');
    input.focus();
  }

  function closePanel() {
    panel.style.display = 'none';
    fabBtn.setAttribute('aria-expanded', 'false');
    fabBtn.focus();
  }

  fabBtn.addEventListener('click', () => (panel.style.display === 'flex' ? closePanel() : openPanel()));
  root.querySelector('#cf-w-close').addEventListener('click', closePanel);
  document.addEventListener('keydown', (ev) => {
    if (ev.key === 'Escape' && panel.style.display === 'flex') {
      closePanel();
    }
  });

  async function sendWidgetFeedback(question, answer, vote, btn) {
    try {
      const headers = { 'Content-Type': 'application/json' };
      const tok = await ensureSessionToken();
      if (tok) headers['Authorization'] = `Bearer ${tok}`;
      await fetch(`${endpoint}/api/v1/projects/${encodeURIComponent(currentProject)}/feedback`, {
        method: 'POST',
        headers,
        body: JSON.stringify({ agent_slug: currentAgent, question, answer_excerpt: (answer || '').slice(0, 300), vote }),
      });
      if (btn) btn.textContent = vote === 'up' ? 'Guardado' : 'Registrado';
    } catch (_) {}
  }

  function renderCitationsSummary(citations) {
    if (!Array.isArray(citations) || citations.length === 0) {
      const contactLink = contactUrl
        ? ` · <a href="${escapeHtml(contactUrl)}" target="_blank" rel="noopener" style="color:var(--cfw-accent);font-weight:600;">Contactar al equipo</a>`
        : '';
      return `<div class="cfw-seal">Sin respaldo documental suficiente${contactLink}</div>`;
    }
    const uniquePaths = [...new Set(citations.map((c) => c.path || c.title || 'documento'))];
    const labels = showCitationTitles
      ? uniquePaths.map((p) => escapeHtml(p))
      : uniquePaths.map((_, idx) => `Fuente ${idx + 1}`);
    return `<div class="cfw-seal"><strong>${uniquePaths.length} cita${uniquePaths.length === 1 ? '' : 's'} verificada${uniquePaths.length === 1 ? '' : 's'}</strong> · ${labels.join(', ')}</div>`;
  }

  async function submitQuestion(q) {
    if (!q) return;
    input.disabled = true;
    sendBtn.disabled = true;

    msgs.insertAdjacentHTML('beforeend', `<div class="cfw-bubble cfw-bubble--user">${escapeHtml(q)}</div>`);
    const loadId = 'cf-w-load-' + Date.now();
    msgs.insertAdjacentHTML(
      'beforeend',
      `<div id="${loadId}" class="cfw-bubble" role="status" aria-label="Generando respuesta"><div class="cfw-skel"><div class="cfw-skel-line" style="width:72%"></div><div class="cfw-skel-line" style="width:94%"></div><div class="cfw-skel-line" style="width:58%"></div></div></div>`
    );
    msgs.scrollTop = msgs.scrollHeight;

    try {
      const headers = { 'Content-Type': 'application/json' };
      const tok = await ensureSessionToken();
      if (tok) headers['Authorization'] = `Bearer ${tok}`;
      const targetUrl = currentAgent
        ? `${endpoint}/api/v1/projects/${encodeURIComponent(currentProject)}/agents/${encodeURIComponent(currentAgent)}/chat`
        : `${endpoint}/api/v1/chat/project`;
      const payload = currentAgent ? { question: q } : { project_slug: currentProject, question: q };
      const r = await fetch(targetUrl, { method: 'POST', headers, body: JSON.stringify(payload) });
      const data = await r.json().catch(() => ({}));
      const box = document.getElementById(loadId);
      if (box) {
        if (!r.ok) {
          box.innerHTML = `<div style="color:#e11d48;font-weight:600;">${escapeHtml(data.detail || `Error HTTP ${r.status}`)}</div><div class="cfw-actions"><button type="button" class="cfw-mini-btn cfw-retry">Reintentar</button></div>`;
          box.querySelector('.cfw-retry')?.addEventListener('click', () => submitQuestion(q));
        } else {
          const seal = renderCitationsSummary(data.citations || []);
          const fbBar = `<div class="cfw-actions"><button type="button" class="cfw-mini-btn cf-w-up">Útil</button><button type="button" class="cfw-mini-btn cf-w-down">No útil</button></div>`;
          box.innerHTML = `<div class="chat-markdown">${renderSimpleMarkdown(data.answer || 'No encontré esto en la documentación publicada de este proyecto.')}</div>${seal}${fbBar}`;
          box.querySelector('.cf-w-up')?.addEventListener('click', (ev) => sendWidgetFeedback(q, data.answer, 'up', ev.currentTarget));
          box.querySelector('.cf-w-down')?.addEventListener('click', (ev) => sendWidgetFeedback(q, data.answer, 'down', ev.currentTarget));
        }
      }
    } catch (err) {
      const box = document.getElementById(loadId);
      if (box) {
        box.innerHTML = `<div style="color:#e11d48;font-weight:600;">No pudimos conectar (${escapeHtml(err.message)}).</div><div class="cfw-actions"><button type="button" class="cfw-mini-btn cfw-retry">Reintentar</button></div>`;
        box.querySelector('.cfw-retry')?.addEventListener('click', () => submitQuestion(q));
      }
    } finally {
      input.disabled = false;
      sendBtn.disabled = false;
      input.focus();
      msgs.scrollTop = msgs.scrollHeight;
    }
  }

  root.querySelector('#cf-w-form').addEventListener('submit', async (e) => {
    e.preventDefault();
    const q = input.value.trim();
    if (!q) return;
    input.value = '';
    await submitQuestion(q);
  });

  window.ContextForgeChat = {
    open: openPanel,
    close: closePanel,
    configure: (opts = {}) => {
      if (opts.project !== undefined) currentProject = opts.project || 'default';
      if (opts.agent !== undefined) currentAgent = opts.agent || '';
      if (opts.endpoint) endpoint = String(opts.endpoint).replace(/\/$/, '');
      if (opts.title) {
        title = opts.title;
        if (titleEl) titleEl.textContent = title;
        if (fabBtn) fabBtn.textContent = title;
      }
      if (opts.primaryColor) {
        primaryColor = opts.primaryColor;
        root.style.setProperty('--cfw-accent', primaryColor);
      }
      if (opts.theme !== undefined) {
        forcedTheme = opts.theme || '';
        root.setAttribute('data-cfw-theme', resolveWidgetTheme());
      }
      if (opts.showCitationTitles !== undefined) {
        showCitationTitles = Boolean(opts.showCitationTitles);
      }
      if (opts.contactUrl !== undefined) {
        contactUrl = String(opts.contactUrl || '');
      }
      if (opts.publishableKey !== undefined) {
        publishableKey = opts.publishableKey || '';
      }
      if (opts.welcomeMessage) {
        welcomeText = opts.welcomeMessage;
      }
      if (Array.isArray(opts.suggestedQuestions)) {
        suggestedQuestions = opts.suggestedQuestions;
      }
      ephemeralToken = '';
      if (projBadge) projBadge.textContent = currentAgent ? `${currentProject}/${currentAgent}` : `proyecto: ${currentProject}`;
      const chipsHtml = suggestedQuestions.length > 0
        ? `<div class="cfw-actions" style="margin-top:8px;">` +
          suggestedQuestions.slice(0, 3).map((sq) => `<button type="button" class="cfw-mini-btn cf-w-suggest">${escapeHtml(sq)}</button>`).join('') +
          `</div>`
        : '';
      msgs.innerHTML = `<div class="cfw-bubble">${escapeHtml(welcomeText)}${chipsHtml}</div>`;
      msgs.querySelectorAll('.cf-w-suggest').forEach((btn) => {
        btn.addEventListener('click', () => {
          submitQuestion(btn.textContent || '');
        });
      });
    },
    setProject: (slug, agentSlug = '') => {
      window.ContextForgeChat.configure({ project: slug, agent: agentSlug });
    },
  };
})();
