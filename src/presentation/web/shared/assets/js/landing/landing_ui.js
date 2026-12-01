/* Docs UI behaviors: mobile nav, scrollspy TOC, copy-to-clipboard with visual confirmation, install tabs, toast. */
(function () {
  var toastTimer = null;
  function toast(message) {
    var el = document.getElementById("cf-toast");
    if (!el) return;
    el.querySelector("[data-toast-text]").textContent = message;
    el.classList.add("show");
    clearTimeout(toastTimer);
    toastTimer = setTimeout(function () { el.classList.remove("show"); }, 2200);
  }
  window.CFToast = toast;

  function fallbackCopy(text) {
    var ta = document.createElement("textarea");
    ta.value = text; ta.setAttribute("readonly", ""); ta.style.position = "fixed"; ta.style.opacity = "0";
    document.body.appendChild(ta); ta.select();
    var ok = false;
    try { ok = document.execCommand("copy"); } catch (e) { ok = false; }
    document.body.removeChild(ta);
    return ok;
  }
  function copyText(text) {
    if (navigator.clipboard && window.isSecureContext) return navigator.clipboard.writeText(text).then(function () { return true; }, function () { return fallbackCopy(text); });
    return Promise.resolve(fallbackCopy(text));
  }
  function bindCopy() {
    document.addEventListener("click", function (ev) {
      var btn = ev.target.closest("[data-copy]");
      if (!btn) return;
      var source = document.querySelector(btn.dataset.copy);
      if (!source) return;
      copyText(source.textContent.trim()).then(function (ok) {
        var label = btn.querySelector("[data-copy-label]");
        if (ok) {
          btn.classList.add("done");
          if (label) label.textContent = "¡Copiado!";
          toast("Copiado al portapapeles");
          setTimeout(function () { btn.classList.remove("done"); if (label) label.textContent = "Copiar"; }, 1800);
        } else toast("No se pudo copiar. Selecciona el texto y usa Ctrl/Cmd+C.");
      });
    });
  }
  function bindTabs() {
    document.querySelectorAll("[data-tabs]").forEach(function (group) {
      var tabs = group.querySelectorAll("[role=tab]");
      tabs.forEach(function (tab) {
        tab.addEventListener("click", function () {
          tabs.forEach(function (t) { t.setAttribute("aria-selected", String(t === tab)); });
          document.querySelectorAll("[data-tabpanel-group='" + group.dataset.tabs + "']").forEach(function (p) { p.hidden = p.id !== tab.getAttribute("aria-controls"); });
        });
      });
    });
  }
  function bindNav() {
    var btn = document.getElementById("nav-toggle");
    function set(open) { document.body.classList.toggle("nav-open", open); if (btn) btn.setAttribute("aria-expanded", String(open)); }
    if (btn) btn.addEventListener("click", function () { set(!document.body.classList.contains("nav-open")); });
    var scrim = document.getElementById("nav-scrim");
    if (scrim) scrim.addEventListener("click", function () { set(false); });
    document.querySelectorAll(".cf-toc a").forEach(function (a) { a.addEventListener("click", function () { set(false); }); });
    document.addEventListener("keydown", function (e) { if (e.key === "Escape") set(false); });
  }
  function bindScrollSpy() {
    var links = Array.prototype.slice.call(document.querySelectorAll(".cf-toc a[href^='#']"));
    var byId = {};
    links.forEach(function (a) { byId[a.getAttribute("href").slice(1)] = a; });
    var targets = Object.keys(byId).map(function (id) { return document.getElementById(id); }).filter(Boolean);
    if (!("IntersectionObserver" in window) || !targets.length) return;
    var current = null;
    var io = new IntersectionObserver(function (entries) {
      entries.forEach(function (en) { if (en.isIntersecting) current = en.target.id; });
      if (!current) return;
      links.forEach(function (a) { a.removeAttribute("aria-current"); });
      var active = byId[current];
      if (active) {
        active.setAttribute("aria-current", "true");
        var parent = active.closest("ul") && active.closest("ul").closest("li") && active.closest("ul").closest("li").querySelector(":scope > a");
        if (parent && parent !== active) parent.setAttribute("aria-current", "true");
      }
    }, { rootMargin: "-80px 0px -65% 0px", threshold: 0 });
    targets.forEach(function (t) { io.observe(t); });
  }
  document.addEventListener("DOMContentLoaded", function () { bindCopy(); bindTabs(); bindNav(); bindScrollSpy(); });
})();
