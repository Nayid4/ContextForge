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
    /* Persistent environment selector (Local / Docker / Vercel) updating snippet URLs safely */
    var ENV_URLS = {
      local: "http://127.0.0.1:8000",
      docker: "http://localhost:8000",
      vercel: "https://tu-instancia.vercel.app",
    };
    var envSelect = document.getElementById("docs-env-select");
    function applyEnv(envKey) {
      var base = ENV_URLS[envKey] || ENV_URLS.local;
      document.querySelectorAll("pre[data-code-raw]").forEach(function (pre) {
        var raw = pre.getAttribute("data-code-raw") || "";
        var updated = raw
          .replace(/http:\/\/127\.0\.0\.1:8000/g, base)
          .replace(/https:\/\/tu-instancia/g, base);
        var codeEl = pre.querySelector("code");
        if (codeEl) codeEl.textContent = updated;
      });
    }
    if (envSelect) {
      var savedEnv = "local";
      try { savedEnv = localStorage.getItem("cf_docs_env") || "local"; } catch (e) {}
      envSelect.value = ENV_URLS[savedEnv] ? savedEnv : "local";
      applyEnv(envSelect.value);
      envSelect.addEventListener("change", function () {
        try { localStorage.setItem("cf_docs_env", envSelect.value); } catch (e) {}
        applyEnv(envSelect.value);
      });
    }

    /* Executable "Probar" buttons against stateless sandbox */
    document.querySelectorAll("[data-docs-try-query]").forEach(function (btn) {
      btn.addEventListener("click", function () {
        var wrap = btn.closest(".cf-p-codewrap");
        var outBox = wrap && wrap.querySelector(".cf-p-try-out");
        if (!outBox) return;
        outBox.hidden = false;
        btn.disabled = true;
        var skel = window.CFSkeleton
          ? window.CFSkeleton.createController(outBox, { preset: "sandbox", delayMs: 150, minDurationMs: 300 })
          : null;
        if (skel) skel.start();
        fetch("/api/v1/playground/run", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            operation: btn.dataset.docsTryOp || "ask",
            query: btn.dataset.docsTryQuery || "reintentos webhook",
            top_k: 3,
            mode: "hybrid",
            ranking: "rrf",
          }),
        })
          .then(function (r) { return r.json(); })
          .then(function (res) {
            var d = res.data || {};
            var seal = window.CFTrustSeal
              ? window.CFTrustSeal.render({
                  citations: d.citations || [],
                  grounded: Boolean(d.grounded),
                  processingLabel: "Sandbox en memoria",
                  answerText: d.answer || "",
                })
              : "";
            var html = "<div><div style='font-size:.76rem;color:var(--text-muted);margin-bottom:.35rem'>Resultado en vivo · " + esc(res.elapsed_ms || 0) + " ms</div><div style='white-space:pre-wrap'>" + esc(d.answer || res.error || "Ejecutado") + "</div>" + seal + "</div>";
            if (skel) skel.resolve(function (c) { c.innerHTML = html; });
            else outBox.innerHTML = html;
          })
          .catch(function (err) {
            var errHtml = "<p style='margin:0;color:var(--danger)'>No se pudo ejecutar la prueba: " + esc(err.message) + "</p>";
            if (skel) skel.resolve(function (c) { c.innerHTML = errHtml; });
            else outBox.innerHTML = errHtml;
          })
          .finally(function () { btn.disabled = false; });
      });
    });

    /* Ask Docs Side Drawer ("Pregúntale a la documentación") */
    var askDrawer = document.getElementById("docs-ask-drawer");
    var askOpenBtn = document.getElementById("docs-ask-open");
    var askCloseBtn = document.getElementById("docs-ask-close");
    var askForm = document.getElementById("docs-ask-form");
    var askInput = document.getElementById("docs-ask-input");
    var askOutput = document.getElementById("docs-ask-output");

    function openAskDrawer() {
      if (!askDrawer) return;
      askDrawer.hidden = false;
      if (askInput) askInput.focus();
    }
    function closeAskDrawer() {
      if (!askDrawer) return;
      askDrawer.hidden = true;
      if (askOpenBtn) askOpenBtn.focus();
    }
    if (askOpenBtn) askOpenBtn.addEventListener("click", openAskDrawer);
    document.querySelectorAll("[data-open-ask-docs]").forEach(function (b) {
      b.addEventListener("click", openAskDrawer);
    });
    if (askCloseBtn) askCloseBtn.addEventListener("click", closeAskDrawer);

    if (askForm && askInput && askOutput) {
      askForm.addEventListener("submit", function (ev) {
        ev.preventDefault();
        var q = askInput.value.trim();
        if (q.length < 2) return;
        var skel = window.CFSkeleton
          ? window.CFSkeleton.createController(askOutput, { preset: "chat", delayMs: 150, minDurationMs: 300 })
          : null;
        if (skel) skel.start();
        fetch("/ui/docs/ask", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ question: q }),
        })
          .then(function (r) { return r.json(); })
          .then(function (d) {
            var links = (d.citations || [])
              .map(function (c) {
                return '<a class="cf-p-btn" style="font-size:.78rem;padding:.3rem .65rem" href="' + esc(c.href) + '">' + esc(c.title) + "</a>";
              })
              .join("");
            var seal = window.CFTrustSeal
              ? window.CFTrustSeal.render({
                  citations: d.citations || [],
                  grounded: Boolean(d.grounded),
                  processingLabel: d.processing_label || "Documentación oficial en memoria",
                  answerText: d.answer || "",
                })
              : "";
            var html =
              "<div><div style='font-weight:700;margin-bottom:.4rem'>Respuesta</div>" +
              "<div style='white-space:pre-wrap;font-size:.9rem;color:var(--text-primary)'>" + esc(d.answer || "Sin respuesta") + "</div>" +
              (links ? "<div style='display:flex;flex-wrap:wrap;gap:.4rem;margin-top:.75rem'>" + links + "</div>" : "") +
              seal +
              "</div>";
            if (skel) skel.resolve(function (c) { c.innerHTML = html; });
            else askOutput.innerHTML = html;
          })
          .catch(function (err) {
            var errHtml = "<p style='color:var(--danger)'>Error al consultar la documentación: " + esc(err.message) + "</p>";
            if (skel) skel.resolve(function (c) { c.innerHTML = errHtml; });
            else askOutput.innerHTML = errHtml;
          });
      });
    }

    document.addEventListener("keydown", function (ev) {
      if ((ev.ctrlKey || ev.metaKey) && ev.key.toLowerCase() === "k") {
        ev.preventDefault();
        if (modal && modal.hidden) openModal(); else closeModal();
      } else if (ev.key === "Escape") {
        closeModal();
        setDrawer(false);
        if (askDrawer && !askDrawer.hidden) closeAskDrawer();
      }
    });
  });
})();
