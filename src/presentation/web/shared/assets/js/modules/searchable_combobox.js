// Reusable Floating Panel Positioner & Searchable Combobox for AlpineJS (Teleport-safe, never trapped behind cards/headers)
window.cfFloatingPanelStyle = function(triggerEl, opts) {
  if (!triggerEl || typeof triggerEl.getBoundingClientRect !== 'function') {
    return 'position:fixed;z-index:9999;';
  }
  const o = opts || {};
  const rect = triggerEl.getBoundingClientRect();
  const vw = window.innerWidth || document.documentElement.clientWidth || 1280;
  const vh = window.innerHeight || document.documentElement.clientHeight || 800;
  const minWidth = Number(o.minWidth || 220);
  const maxWidth = Number(o.maxWidth || Math.min(420, vw - 16));
  const width = Math.min(maxWidth, Math.max(rect.width, minWidth));
  const estHeight = Number(o.estHeight || 260);
  const gap = 6;

  let left = o.align === 'right' ? rect.right - width : rect.left;
  left = Math.max(8, Math.min(left, vw - width - 8));

  const spaceBelow = vh - rect.bottom - gap;
  const spaceAbove = rect.top - gap;
  let posStyle = '';
  if (spaceBelow < Math.min(estHeight, 220) && spaceAbove > spaceBelow) {
    const bottom = Math.max(8, vh - rect.top + gap);
    posStyle = `bottom:${Math.round(bottom)}px;max-height:${Math.max(160, Math.round(spaceAbove - 12))}px;`;
  } else {
    const top = Math.max(8, rect.bottom + gap);
    posStyle = `top:${Math.round(top)}px;max-height:${Math.max(160, Math.round(spaceBelow - 12))}px;`;
  }

  return `position:fixed;z-index:9999;left:${Math.round(left)}px;width:${Math.round(width)}px;${posStyle}`;
};

window.cfComboboxApp = function() {
  return {
    open: false,
    search: '',
    selected: '',
    mode: 'form',
    urlTemplate: '',
    options: [],
    panelStyle: 'position:fixed;z-index:9999;',
    align: 'left',
    minWidth: 230,
    _boundReposition: null,

    init() {
      const cfgScript = this.$el.querySelector('script[data-cf-combo-config]');
      if (cfgScript) {
        try {
          const cfg = JSON.parse(cfgScript.textContent || '{}');
          this.selected = String(cfg.selected ?? '');
          this.mode = cfg.mode || 'form';
          this.urlTemplate = cfg.urlTemplate || '';
          this.options = Array.isArray(cfg.options) ? cfg.options : [];
          if (cfg.align) this.align = cfg.align;
          if (cfg.minWidth) this.minWidth = Number(cfg.minWidth);
        } catch (err) {
          console.warn('cfComboboxApp config parse error:', err);
        }
      }
      this._boundReposition = () => {
        if (this.open) this.updatePosition();
      };
      window.addEventListener('resize', this._boundReposition, { passive: true });
      window.addEventListener('scroll', this._boundReposition, true);
    },

    destroy() {
      if (this._boundReposition) {
        window.removeEventListener('resize', this._boundReposition);
        window.removeEventListener('scroll', this._boundReposition, true);
      }
    },

    get triggerEl() {
      return this.$refs.comboTrigger || this.$el.querySelector('button');
    },

    updatePosition() {
      this.panelStyle = window.cfFloatingPanelStyle(this.triggerEl, {
        align: this.align,
        minWidth: this.minWidth,
        estHeight: 260,
      });
    },

    get activeLabel() {
      const found = this.options.find((o) => String(o.value) === String(this.selected));
      return found ? found.label : (this.selected || 'Seleccionar...');
    },

    get filteredOptions() {
      const q = (this.search || '').trim().toLowerCase();
      if (!q) return this.options;
      return this.options.filter(
        (o) =>
          String(o.label || '').toLowerCase().includes(q) ||
          String(o.value || '').toLowerCase().includes(q)
      );
    },

    toggle() {
      this.open = !this.open;
      if (this.open) {
        this.updatePosition();
        this.$nextTick(() => {
          this.updatePosition();
          if (this.$refs.comboSearch) this.$refs.comboSearch.focus();
        });
      }
    },

    closeIfOutside(evt) {
      if (!this.open) return;
      const trg = this.triggerEl;
      if (trg && evt && evt.target && trg.contains(evt.target)) return;
      this.open = false;
    },

    pick(value) {
      this.selected = String(value);
      this.open = false;
      this.search = '';

      if (this.mode === 'form' && this.$refs.comboForm && this.$refs.valueInput) {
        this.$refs.valueInput.value = this.selected;
        this.$refs.comboForm.submit();
        return;
      }

      if (this.mode === 'navigate' && this.urlTemplate) {
        let target = this.urlTemplate.replace('{value}', encodeURIComponent(this.selected));
        if (target.includes('{search}')) {
          const sVal = document.getElementById('search-input')?.value || '';
          target = target.replace('{search}', encodeURIComponent(sVal));
        }
        if (target.includes('{per_page}')) {
          const ppVal = document.getElementById('per-page-input')?.value || '9';
          target = target.replace('{per_page}', encodeURIComponent(ppVal));
        }
        window.location.href = target;
      }
    },
  };
};
