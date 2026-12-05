/* ContextForge Product Docs Portal — Ctrl+K grouped search, mobile drawer, copy code & helpfulness vote. */
(function () {
  function esc(s) {
    return String(s || "").replace(/[&<>"]/g, function (c) {
      return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c];
    });
  }

  document.addEventListener("DOMContentLoaded", function () {
    /* Mobile tree drawer */
    var toggle = document.getElementById("docs-nav-toggle");
    var scrim = document.getElementById("docs-scrim");
    function setDrawer(open) {
      document.body.classList.toggle("docs-nav-open", open);
      if (toggle) toggle.setAttribute("aria-expanded", String(open));
    }
    if (toggle) toggle.addEventListener("click", function () { setDrawer(!document.body.classList.contains("docs-nav-open")); });
    if (scrim) scrim.addEventListener("click", function () { setDrawer(false); });

    /* Copy buttons on code blocks */
    document.querySelectorAll("[data-docs-copy]").forEach(function (btn) {
      btn.addEventListener("click", function () {
        var pre = btn.closest(".cf-p-codewrap") && btn.closest(".cf-p-codewrap").querySelector("pre");
        if (!pre || !navigator.clipboard) return;
        navigator.clipboard.writeText(pre.textContent || "").then(function () {
          var prev = btn.textContent;
          btn.textContent = "Copiado";
          setTimeout(function () { btn.textContent = prev; }, 1400);
        });
      });
    });

    /* Helpfulness vote */
    var voteWrap = document.querySelector("[data-docs-vote]");
    if (voteWrap) {
      var pageKey = "cf_docs_vote_" + voteWrap.dataset.docsVote;
      var statusEl = voteWrap.querySelector("[data-vote-status]");
      var saved = null;
      try { saved = localStorage.getItem(pageKey); } catch (e) {}
      if (saved && statusEl) statusEl.textContent = "Gracias por tu opinión (" + saved + ").";
      voteWrap.querySelectorAll("button[data-vote]").forEach(function (btn) {
        btn.addEventListener("click", function () {
          var v = btn.dataset.vote;
          try { localStorage.setItem(pageKey, v); } catch (e) {}
          if (statusEl) statusEl.textContent = v === "si" ? "Gracias, nos alegra que te sirviera." : "Gracias, tomamos nota para mejorar esta página.";
        });
      });
    }

    /* Ctrl+K search modal */
    var modal = document.getElementById("docs-search-modal");
    var openBtn = document.getElementById("docs-search-open");
    var input = document.getElementById("docs-search-input");
    var results = document.getElementById("docs-search-results");
    var timer = null;

    function renderGroups(groups) {
      if (!results) return;
      if (!groups || !groups.length) {
        results.innerHTML = '<p style="margin:0;color:var(--text-secondary);font-size:.88rem">Sin resultados para esa búsqueda. Prueba con "MCP", "OpenAI", "widget" o "Python".</p>';
        return;
      }
      results.innerHTML = groups.map(function (g) {
        var items = g.items.map(function (it) {
          return '<a class="cf-p-res-item" href="' + esc(it.href) + '"><strong>' + esc(it.title) + "</strong><span>" + esc(it.summary) + "</span></a>";
        }).join("");
        return '<div class="cf-p-res-group"><h3>' + esc(g.label) + "</h3>" + items + "</div>";
      }).join("");
    }

    function runSearch(q) {
      fetch("/ui/docs/search?q=" + encodeURIComponent(q || ""))
        .then(function (r) { return r.ok ? r.json() : { groups: [] }; })
        .then(function (d) { renderGroups(d.groups || []); })
        .catch(function () { renderGroups([]); });
    }

    function openModal() {
      if (!modal) return;
      modal.hidden = false;
      if (input) { input.focus(); input.select(); }
      runSearch(input ? input.value : "");
    }
    function closeModal() {
      if (modal) modal.hidden = true;
    }

    if (openBtn) openBtn.addEventListener("click", openModal);
    if (modal) {
      modal.addEventListener("click", function (ev) { if (ev.target === modal) closeModal(); });
    }
    if (input) {
      input.addEventListener("input", function () {
        clearTimeout(timer);
        timer = setTimeout(function () { runSearch(input.value); }, 140);
      });
    }
    document.addEventListener("keydown", function (ev) {
      if ((ev.ctrlKey || ev.metaKey) && ev.key.toLowerCase() === "k") {
        ev.preventDefault();
        if (modal && modal.hidden) openModal(); else closeModal();
      } else if (ev.key === "Escape") {
        closeModal();
        setDrawer(false);
      }
    });
  });
})();
