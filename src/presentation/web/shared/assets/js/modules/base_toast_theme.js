// Toast Notification Controller (theme toggling delegated to /static/js/theme.js)
(function() {
  if (!window.toggleTheme && window.CFTheme) {
    window.toggleTheme = window.CFTheme.toggle;
  }

  function showToast(type, message, title) {
    const box = document.getElementById('cf-toast-container');
    if (!box) return;
    const palette = {
      success: 'border-emerald-500/40 bg-[var(--surface-raised)] text-[var(--text-primary)]',
      error: 'border-rose-500/40 bg-[var(--surface-raised)] text-[var(--text-primary)]',
      warning: 'border-amber-500/40 bg-[var(--surface-raised)] text-[var(--text-primary)]',
      info: 'border-indigo-500/40 bg-[var(--surface-raised)] text-[var(--text-primary)]',
    };
    const icon = (window.CFIcons && window.CFIcons[type]) || '';
    const el = document.createElement('div');
    el.className = `pointer-events-auto rounded-xl border px-4 py-3 shadow-xl flex items-start gap-2.5 text-xs cf-fade-in-up ${palette[type] || palette.info}`;
    el.innerHTML = `<span class="mt-0.5">${icon}</span><div class="min-w-0 flex-1">${title ? `<div class="font-bold">${title}</div>` : ''}<div class="text-[var(--text-secondary)]">${message}</div></div>`;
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
