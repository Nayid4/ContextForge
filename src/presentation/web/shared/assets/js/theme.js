/* ContextForge — Unified Theme Controller (landing, workspace, auth).
 * Loaded synchronously in <head> to prevent FOUC.
 * Storage precedence: contextforge_theme -> cf-docs-theme -> prefers-color-scheme.
 * Maintains both data-theme="light|dark" and .dark/.light class on <html>.
 */
(function () {
  var PRIMARY_KEY = "contextforge_theme";
  var LEGACY_KEY = "cf-docs-theme";

  function safeGet(key) {
    try {
      var val = window.localStorage.getItem(key);
      return val === "dark" || val === "light" ? val : null;
    } catch (e) {
      return null;
    }
  }

  function safeSet(theme) {
    try {
      window.localStorage.setItem(PRIMARY_KEY, theme);
      window.localStorage.setItem(LEGACY_KEY, theme);
    } catch (e) {
      /* storage may be blocked in restricted contexts */
    }
  }

  function systemPreference() {
    try {
      return window.matchMedia && window.matchMedia("(prefers-color-scheme: dark)").matches
        ? "dark"
        : "light";
    } catch (e) {
      return "light";
    }
  }

  function resolveInitialTheme() {
    return safeGet(PRIMARY_KEY) || safeGet(LEGACY_KEY) || systemPreference();
  }

  function syncControls(theme) {
    var isDark = theme === "dark";

    /* Landing toggle button (#theme-toggle with [data-theme-icon]) */
    var landingBtn = document.getElementById("theme-toggle");
    if (landingBtn) {
      landingBtn.setAttribute("aria-pressed", String(isDark));
      landingBtn.setAttribute("aria-label", isDark ? "Cambiar a tema claro" : "Cambiar a tema oscuro");
      landingBtn.querySelectorAll("[data-theme-icon]").forEach(function (el) {
        el.hidden = el.dataset.themeIcon !== theme;
      });
    }

    /* Workspace toggle button (#btn-theme-toggle with [data-theme-icon] or legacy #theme-toggle-icon) */
    var wsBtn = document.getElementById("btn-theme-toggle");
    if (wsBtn) {
      wsBtn.setAttribute("aria-pressed", String(isDark));
      wsBtn.setAttribute("aria-label", isDark ? "Cambiar a tema claro" : "Cambiar a tema oscuro");
      wsBtn.querySelectorAll("[data-theme-icon]").forEach(function (el) {
        el.hidden = el.dataset.themeIcon !== theme;
      });
    }
    var wsIcon = document.getElementById("theme-toggle-icon");
    if (wsIcon) {
      wsIcon.className = isDark
        ? "fa-solid fa-sun text-xs text-amber-400"
        : "fa-solid fa-moon text-xs";
    }
  }

  function syncHighlightStylesheets(isDark) {
    var lightSheet = document.getElementById("cf-hljs-light");
    var darkSheet = document.getElementById("cf-hljs-dark");
    if (lightSheet) lightSheet.disabled = isDark;
    if (darkSheet) darkSheet.disabled = !isDark;
  }

  function applyTheme(theme) {
    var normalized = theme === "dark" ? "dark" : "light";
    var isDark = normalized === "dark";
    var root = document.documentElement;
    root.setAttribute("data-theme", normalized);
    root.classList.toggle("dark", isDark);
    root.classList.toggle("light", !isDark);
    syncHighlightStylesheets(isDark);
    syncControls(normalized);
    return normalized;
  }

  function getTheme() {
    return document.documentElement.getAttribute("data-theme") === "dark" ? "dark" : "light";
  }

  function setTheme(theme) {
    var normalized = applyTheme(theme);
    safeSet(normalized);
    if (typeof window.renderMermaidDiagrams === "function") {
      window.renderMermaidDiagrams(document, true);
    }
    try {
      window.dispatchEvent(new CustomEvent("cf:themechange", { detail: { theme: normalized } }));
    } catch (e) {
      /* ignore */
    }
    return normalized;
  }

  function toggleTheme() {
    return setTheme(getTheme() === "dark" ? "light" : "dark");
  }

  window.CFTheme = {
    get: getTheme,
    set: setTheme,
    toggle: toggleTheme,
    apply: applyTheme,
  };
  window.toggleTheme = toggleTheme;

  /* Apply immediately before first paint */
  applyTheme(resolveInitialTheme());

  document.addEventListener("DOMContentLoaded", function () {
    var current = getTheme();
    syncHighlightStylesheets(current === "dark");
    syncControls(current);
    var landingBtn = document.getElementById("theme-toggle");
    if (landingBtn && !landingBtn.dataset.cfThemeBound) {
      landingBtn.dataset.cfThemeBound = "1";
      landingBtn.addEventListener("click", function () {
        toggleTheme();
      });
    }
  });

  /* Keep multiple tabs in sync */
  window.addEventListener("storage", function (ev) {
    if (ev.key === PRIMARY_KEY || ev.key === LEGACY_KEY) {
      if (ev.newValue === "dark" || ev.newValue === "light") {
        applyTheme(ev.newValue);
      }
    }
  });
})();
