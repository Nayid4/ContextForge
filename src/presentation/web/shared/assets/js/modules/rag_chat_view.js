// Grounded RAG Chat SSE Stream Controller (Editorial Precision — Clean Thread, Mono Citations & Trust Seal)
(function() {
  const messagesContainer = document.getElementById('chat-messages');
  const promptInput = document.getElementById('prompt-input');
  const sendButton = document.getElementById('send-button');
  const stopButton = document.getElementById('stop-button');
  const welcomeHtml = document.getElementById('chat-welcome-block')?.outerHTML || '';

  let activeEventSource = null;
  let lastQuery = '';

  function scrollToBottom() {
    if (messagesContainer) messagesContainer.scrollTop = messagesContainer.scrollHeight;
  }

  function escapeHtml(text) {
    const div = document.createElement('div');
    div.innerText = text;
    return div.innerHTML;
  }

  function getActiveProjectSlug() {
    const match = document.cookie.match(/cf_active_project=([^;]+)/);
    return match ? decodeURIComponent(match[1]) : (window.__CF_CHAT_PROJECT__ || 'default');
  }

  function setStreamingState(isStreaming) {
    if (promptInput) promptInput.disabled = isStreaming;
    if (sendButton) {
      sendButton.disabled = isStreaming;
      sendButton.classList.toggle('hidden', isStreaming);
    }
    if (stopButton) {
      stopButton.classList.toggle('hidden', !isStreaming);
      stopButton.classList.toggle('inline-flex', isStreaming);
    }
  }

  function autoResizeInput() {
    if (!promptInput) return;
    promptInput.style.height = 'auto';
    promptInput.style.height = Math.min(promptInput.scrollHeight, 144) + 'px';
  }

  if (promptInput) {
    promptInput.addEventListener('input', autoResizeInput);
    promptInput.addEventListener('keydown', function(e) {
      if (e.key === 'Enter' && !e.shiftKey) {
        e.preventDefault();
        if (!sendButton.disabled && promptInput.value.trim()) window.handleSend(new Event('submit'));
      }
    });
  }

  function downloadChatAsMarkdown(queryTitle, content) {
    const match = content.match(/```(?:markdown|md)?\s*([\s\S]*?)```/);
    const clean = match ? match[1].trim() : content;
    const safeName = (queryTitle || 'respuesta').toLowerCase().replace(/[^a-z0-9_-]+/g, '_').substring(0, 40);
    const blob = new Blob([clean], { type: 'text/markdown;charset=utf-8;' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `${safeName}.md`;
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    URL.revokeObjectURL(url);
  }

  function openChatInEditor(content) {
    const match = content.match(/```(?:markdown|md)?\s*([\s\S]*?)```/);
    sessionStorage.setItem('cf_draft_markdown', match ? match[1].trim() : content);
    window.location.href = '/books/editor';
  }

  function copyChatResponse(content) {
    if (navigator.clipboard) {
      navigator.clipboard.writeText(content).then(() => window.$toast?.success?.('Respuesta copiada.', 'Listo'));
    }
  }

  window.stopChatStreaming = function() {
    if (activeEventSource) {
      activeEventSource.close();
      activeEventSource = null;
    }
    setStreamingState(false);
    window.$toast?.info?.('Generación detenida.', 'Preguntar');
    if (promptInput) promptInput.focus();
  };

  window.resetChatConversation = function() {
    if (activeEventSource) {
      activeEventSource.close();
      activeEventSource = null;
    }
    setStreamingState(false);
    if (messagesContainer) messagesContainer.innerHTML = welcomeHtml;
    if (promptInput) { promptInput.value = ''; autoResizeInput(); promptInput.focus(); }
  };

  window.askQuestion = function(q) {
    if (!promptInput) return;
    promptInput.value = q;
    autoResizeInput();
    window.handleSend(new Event('submit'));
  };

  window.handleSend = function(e) {
    if (e) e.preventDefault();
    const query = promptInput.value.trim();
    if (!query) return;
    lastQuery = query;

    const welcomeEl = document.getElementById('chat-welcome-block');
    if (welcomeEl) welcomeEl.classList.add('hidden');

    promptInput.value = '';
    autoResizeInput();
    setStreamingState(true);

    // Editorial user prompt (quiet hairline block, no heavy colored bubble)
    messagesContainer.insertAdjacentHTML('beforeend', `
      <div class="pt-2 border-t border-[var(--border)] first:border-t-0 first:pt-0 space-y-1">
        <div class="text-[10px] font-semibold uppercase tracking-wider text-[var(--text-muted)]">Pregunta</div>
        <div class="text-sm font-medium text-[var(--text-primary)] whitespace-pre-wrap leading-relaxed">${escapeHtml(query)}</div>
      </div>`);
    scrollToBottom();

    const assistantId = 'resp-' + Date.now();
    const citationsId = 'cit-' + Date.now();
    messagesContainer.insertAdjacentHTML('beforeend', `
      <div class="space-y-2.5">
        <div class="flex items-center gap-2 text-[11px] text-[var(--text-muted)]">
          <span class="cf-status-dot cf-status-dot--published"></span>
          <span class="font-medium text-[var(--text-secondary)]">ContextForge</span>
        </div>
        <div id="${citationsId}" class="flex flex-wrap items-center gap-1.5"></div>
        <div id="${assistantId}" class="text-sm text-[var(--text-primary)] leading-relaxed chat-markdown" aria-live="polite">
          <span class="inline-flex items-center gap-2 text-xs text-[var(--text-muted)]">
            <span class="w-1.5 h-1.5 rounded-full bg-[var(--brand-accent)] animate-pulse"></span>
            <span>Buscando en documentos y generando respuesta...</span>
          </span>
        </div>
        <div id="trust-${assistantId}"></div>
        <div id="actions-${assistantId}" class="hidden pt-1 flex flex-wrap items-center gap-1.5 text-xs"></div>
      </div>`);
    scrollToBottom();

    const assistantElem = document.getElementById(assistantId);
    const citationsElem = document.getElementById(citationsId);
    let fullText = '';
    let firstToken = true;

    const agentSelect = document.getElementById('chat-agent-select');
    const selectedAgent = agentSelect ? agentSelect.value.trim() : '';
    const agentParam = selectedAgent ? `&agent=${encodeURIComponent(selectedAgent)}` : '';
    const eventSource = new EventSource(`/chat/stream?q=${encodeURIComponent(query)}&project=${encodeURIComponent(getActiveProjectSlug())}${agentParam}`);
    activeEventSource = eventSource;

    let lastCitations = [];
    eventSource.addEventListener('citations', function(event) {
      try {
        const data = JSON.parse(event.data);
        if (data.citations && data.citations.length > 0) {
          lastCitations = data.citations;
          const grouped = new Map();
          data.citations.forEach(c => {
            const cleanPath = (c.file_path || '').replace(/^\.\//, '').replace(/^docs\//, '');
            if (!grouped.has(cleanPath)) {
              grouped.set(cleanPath, {
                cleanPath,
                pill: c.pill || cleanPath,
                headers: [],
                count: 0,
                last_reviewed_at: c.last_reviewed_at || '',
                freshness_status: c.freshness_status || 'fresh',
                steward_name: c.steward_name || '',
                steward_email: c.steward_email || '',
              });
            }
            const g = grouped.get(cleanPath);
            g.count += 1;
            if (c.header && !g.headers.includes(c.header)) g.headers.push(c.header);
          });
          let pills = '<span class="text-[10px] font-semibold uppercase tracking-wider text-[var(--text-muted)] mr-1">Fuentes</span>';
          let idx = 0;
          grouped.forEach(g => {
            idx += 1;
            const countBadge = g.count > 1 ? `<span class="text-[var(--text-muted)]">×${g.count}</span>` : '';
            const revDot = g.last_reviewed_at
              ? `<span class="cf-status-dot ${g.freshness_status === 'expired' ? 'cf-status-dot--review' : 'cf-status-dot--published'}" title="Revisado: ${g.last_reviewed_at}"></span>`
              : '';
            const tip = (g.headers.join(' | ') + (g.steward_name ? ` · Responsable: ${g.steward_name}` : '') || g.cleanPath).replace(/"/g, '&quot;');
            pills += `<a href="/docs/view/${g.cleanPath}" class="inline-flex items-center gap-1.5 px-2 py-0.5 rounded bg-[var(--brand-accent-soft)] border border-[var(--brand-accent-border)] text-[var(--brand-accent-text)] cf-mono-meta text-[11px] hover:underline transition" title="${tip}">${revDot}<span>[${idx}] ${g.pill}</span>${countBadge}</a>`;
          });
          citationsElem.innerHTML = pills;
        }
      } catch (err) { console.error('Error parsing citations', err); }
    });

    eventSource.addEventListener('token', function(event) {
      try {
        const data = JSON.parse(event.data);
        if (firstToken) { assistantElem.innerHTML = ''; firstToken = false; }
        fullText += data.content;
        assistantElem.innerHTML = window.renderMarkdown ? window.renderMarkdown(fullText) : escapeHtml(fullText);
        scrollToBottom();
      } catch (err) { console.error('Error parsing token', err); }
    });

    eventSource.addEventListener('done', function() {
      eventSource.close();
      activeEventSource = null;
      if (window.renderMarkdown) assistantElem.innerHTML = window.renderMarkdown(fullText);
      if (window.enhanceRenderedMarkdown) window.enhanceRenderedMarkdown(assistantElem);
      else if (window.hljs) assistantElem.querySelectorAll('pre code').forEach(b => hljs.highlightElement(b));
      const trustElem = document.getElementById(`trust-${assistantId}`);
      if (trustElem && window.CFTrustSeal) {
        const isCloud = document.body.textContent && document.body.textContent.includes('IA nube');
        trustElem.innerHTML = window.CFTrustSeal.render({
          citations: lastCitations,
          grounded: lastCitations.length > 0,
          processingLabel: isCloud ? 'IA en la nube' : 'IA en tu equipo',
          answerText: fullText,
        });
      }
      const actionsElem = document.getElementById(`actions-${assistantId}`);
      if (actionsElem) {
        actionsElem.classList.remove('hidden');
        actionsElem.innerHTML = `
          <button type="button" class="btn-cp-resp cf-btn-ghost h-7 px-2 text-[11px]">Copiar</button>
          <button type="button" class="btn-open-ed cf-btn-ghost h-7 px-2 text-[11px]">Abrir en Editor</button>
          <button type="button" class="btn-dl-md cf-btn-ghost h-7 px-2 text-[11px]">Descargar .md</button>
          <span class="text-[var(--border-strong)]" aria-hidden="true">|</span>
          <button type="button" class="btn-vote-up cf-btn-ghost h-7 px-2 text-[11px]" title="Respuesta útil">Útil</button>
          <button type="button" class="btn-vote-down cf-btn-ghost h-7 px-2 text-[11px]" title="Respuesta incompleta o incorrecta">No útil</button>
          <button type="button" class="btn-report-gap cf-btn-ghost h-7 px-2 text-[11px]" title="Registrar pregunta sin respuesta en Salud">Reportar vacío</button>
          <button type="button" class="btn-ask-steward cf-btn-ghost h-7 px-2 text-[11px]" title="Escalar esta duda al responsable del documento o del proyecto">Preguntar al responsable</button>`;
        const capturedQuery = query, capturedText = fullText;
        const proj = getActiveProjectSlug();
        const sendFeedback = async (vote) => {
          await fetch(`/api/v1/projects/${encodeURIComponent(proj)}/feedback`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ agent_slug: selectedAgent, question: capturedQuery, answer_excerpt: capturedText.slice(0, 300), vote }),
          });
          window.$toast?.success?.(vote === 'up' ? 'Gracias por tu valoración.' : 'Feedback registrado para mejorar la base de conocimiento.', 'Feedback');
        };
        actionsElem.querySelector('.btn-dl-md')?.addEventListener('click', () => downloadChatAsMarkdown(capturedQuery, capturedText));
        actionsElem.querySelector('.btn-open-ed')?.addEventListener('click', () => openChatInEditor(capturedText));
        actionsElem.querySelector('.btn-cp-resp')?.addEventListener('click', () => copyChatResponse(capturedText));
        actionsElem.querySelector('.btn-vote-up')?.addEventListener('click', () => sendFeedback('up'));
        actionsElem.querySelector('.btn-vote-down')?.addEventListener('click', () => sendFeedback('down'));
        actionsElem.querySelector('.btn-report-gap')?.addEventListener('click', async () => {
          await fetch(`/api/v1/projects/${encodeURIComponent(proj)}/knowledge-gaps/report`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ agent_slug: selectedAgent, question: capturedQuery }),
          });
          window.$toast?.info?.('Pregunta sin respuesta registrada en Salud.', 'Salud');
        });
        actionsElem.querySelector('.btn-ask-steward')?.addEventListener('click', async () => {
          const primaryCit = (lastCitations || []).find(c => c.steward_name || c.steward_email);
          await fetch(`/api/v1/projects/${encodeURIComponent(proj)}/knowledge-gaps/report`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ agent_slug: selectedAgent, question: `[Escalado a responsable] ${capturedQuery}` }),
          });
          if (primaryCit && primaryCit.steward_email) {
            window.$toast?.info?.(`Responsable: ${primaryCit.steward_name} (${primaryCit.steward_email}). Se registró en Vacíos para seguimiento.`, 'Preguntar al responsable');
          } else if (primaryCit && primaryCit.steward_name) {
            window.$toast?.info?.(`Responsable asignado: ${primaryCit.steward_name}. Se registró en Vacíos para seguimiento.`, 'Preguntar al responsable');
          } else {
            window.$toast?.info?.('Consulta escalada al Owner del proyecto en el panel de Salud y Vacíos.', 'Preguntar al responsable');
          }
        });
      }
      setStreamingState(false);
      promptInput.focus();
      scrollToBottom();
      if (window.renderMermaidDiagrams) window.renderMermaidDiagrams();
    });

    eventSource.onerror = function() {
      eventSource.close();
      activeEventSource = null;
      if (firstToken) {
        assistantElem.innerHTML = `
          <div class="space-y-2.5 text-xs">
            <p class="text-[var(--danger-text)] font-medium flex items-center gap-1.5">
              <span class="cf-status-dot cf-status-dot--danger"></span>
              <span>No se pudo conectar con el motor de IA configurado.</span>
            </p>
            <div class="flex flex-wrap items-center gap-2">
              <a href="/settings" class="cf-btn-primary">Ir a Ajustes</a>
              <button type="button" onclick="window.askQuestion(${JSON.stringify(lastQuery)})" class="cf-btn-secondary">Reintentar</button>
            </div>
          </div>`;
      }
      setStreamingState(false);
      scrollToBottom();
    };
  };
})();
