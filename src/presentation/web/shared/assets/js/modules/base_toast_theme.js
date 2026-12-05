// Toast Notification Controller (Editorial Precision — theme toggling delegated to /static/js/theme.js)
(function() {
  if (!window.toggleTheme && window.CFTheme) {
    window.toggleTheme = window.CFTheme.toggle;
  }

  function showToast(type, message, title) {
    const box = document.getElementById('cf-toast-container');
    if (!box) return;
    const dotColor = {
      success: 'var(--success)',
      error: 'var(--danger)',
      warning: 'var(--warning)',
      info: 'var(--text-primary)',
    }[type] || 'var(--text-primary)';
    const el = document.createElement('div');
    el.className = 'pointer-events-auto rounded-lg border border-[var(--border-strong)] bg-[var(--surface-overlay)] text-[var(--text-primary)] px-3.5 py-2.5 shadow-lg flex items-start gap-2.5 text-xs cf-fade-in-up';
    el.innerHTML = `<span class="w-1.5 h-1.5 rounded-full mt-1.5 shrink-0" style="background:${dotColor}"></span><div class="min-w-0 flex-1">${title ? `<div class="font-medium text-[var(--text-primary)]">${title}</div>` : ''}<div class="text-[var(--text-secondary)]">${message}</div></div>`;
    box.appendChild(el);
    setTimeout(() => { el.remove(); }, 4200);
  }
  window.$toast = {
    success: (m, t) => showToast('success', m, t || 'Éxito'),
    error: (m, t) => showToast('error', m, t || 'Error'),
    warning: (m, t) => showToast('warning', m, t || 'Atención'),
    info: (m, t) => showToast('info', m, t || 'Información'),
  };
})();
