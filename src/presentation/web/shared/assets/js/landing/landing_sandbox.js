/* Live sandbox: runs the real `contextforge` component server-side and renders results;
 * supports CFSkeleton (150ms/300ms cross-fade), CFTrustSeal, one-click examples, and Python/curl copy-as-code.
 */
(function () {
  var API = "/api/v1/playground/run";
  var form, out, codeEl, runBtn, skelCtrl;
  var state = { operation: "ask", mode: "hybrid", ranking: "rrf", export_format: "markdown", snippetLang: "python" };
  var LIMITS = { top_k: [1, 10], max_tokens: [50, 4000] };

  function el(id) { return document.getElementById(id); }
  function esc(s) { return String(s).replace(/[&<>"]/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]; }); }
  function pyStr(s) { return JSON.stringify(s); }

  function read() {
    var topkEl = el("sb-topk");
    var tokEl = el("sb-tokens");
    return {
      operation: state.operation,
      query: el("sb-query").value.trim(),
      top_k: topkEl ? parseInt(topkEl.value, 10) : 3,
      mode: state.mode,
      ranking: state.ranking,
      max_tokens: tokEl ? parseInt(tokEl.value, 10) : 600,
      export_format: state.export_format,
    };
  }

  function validate(v) {
    var errs = {};
    if (v.query.length < 2) errs["sb-query"] = "Escribe al menos 2 caracteres.";
    if (v.query.length > 300) errs["sb-query"] = "Máximo 300 caracteres.";
    if (!(v.top_k >= LIMITS.top_k[0] && v.top_k <= LIMITS.top_k[1])) errs["sb-topk"] = "Entre 1 y 10.";
    if (!(v.max_tokens >= LIMITS.max_tokens[0] && v.max_tokens <= LIMITS.max_tokens[1])) errs["sb-tokens"] = "Entre 50 y 4000.";
    return errs;
  }

  function showErrors(errs) {
    ["sb-query", "sb-topk", "sb-tokens"].forEach(function (id) {
      var input = el(id), msg = el(id + "-err"), bad = Boolean(errs[id]);
      if (input) input.setAttribute("aria-invalid", String(bad));
      if (msg) msg.textContent = errs[id] || "";
    });
    return Object.keys(errs).length === 0;
  }

  function snippetPython(v) {
    var head = "from contextforge import ContextForge\n\nengine = ContextForge()\nengine.ingest(documents)   # tu lista de KnowledgeDocument\n\n";
    if (v.operation === "search")
      return head + "hits = engine.search(\n    " + pyStr(v.query) + ",\n    top_k=" + v.top_k + ",\n    mode=" + pyStr(v.mode) + ",\n    ranking=" + pyStr(v.ranking) + ",\n)";
    if (v.operation === "ask")
      return head + "rag = engine.ask(\n    " + pyStr(v.query) + ",\n    top_k=" + v.top_k + ",\n    mode=" + pyStr(v.mode) + ",\n    ranking=" + pyStr(v.ranking) + ",\n)\nprint(rag.answer, rag.citations)";
    return head + "bundle = engine.compile_bundle(\n    \"Sandbox Bundle\",\n    query=" + pyStr(v.query) + ",\n    max_tokens=" + v.max_tokens + ",\n    export_format=" + pyStr(v.export_format) + ",\n)";
  }

  function snippetCurl(v) {
    var origin = window.location.origin || "http://127.0.0.1:8000";
    return (
      "curl -s -X POST " + origin + API + " \\\n" +
      "  -H 'Content-Type: application/json' \\\n" +
      "  -d '" + JSON.stringify(v) + "'"
    );
  }

  function refreshSnippet() {
    if (!codeEl) return;
    var v = read();
    codeEl.textContent = state.snippetLang === "curl" ? snippetCurl(v) : snippetPython(v);
    codeEl.dataset.lang = state.snippetLang === "curl" ? "bash" : "python";
    delete codeEl.dataset.highlighted;
    if (window.CFHighlight) window.CFHighlight.one(codeEl);
  }

  function syncVisibility() {
    document.querySelectorAll("[data-for]").forEach(function (f) {
      f.hidden = f.dataset.for.split(" ").indexOf(state.operation) === -1;
    });
  }

  function buildResultHtml(res) {
    var meta = '<div class="meta">' + esc(res.operation) + " · " + res.elapsed_ms + " ms</div>";
    if (!res.ok) {
      return meta + '<div class="cf-alert" role="alert">' + esc(res.error || "Error desconocido") + "</div>";
    }
    var d = res.data, html = meta;
    if (res.operation === "search") {
      html += d.hits.length ? d.hits.map(function (h) {
        return '<div class="cf-hit"><b>' + esc(h.title) + "</b> <code>" + esc(h.doc_id) + "</code><p>" + esc(h.text) + "</p></div>";
      }).join("") : "<p>Sin resultados para esa consulta.</p>";
    } else if (res.operation === "ask") {
      html += "<pre>" + esc(d.answer) + "</pre>";
      if (window.CFTrustSeal) {
        html += window.CFTrustSeal.render({
          citations: d.citations || [],
          grounded: Boolean(d.grounded),
          processingLabel: "Sandbox local en memoria",
          answerText: d.answer || "",
        });
      }
    } else {
      html += "<p><b>" + d.estimated_tokens + "</b> / " + d.max_tokens + " tokens · incluidos: " + d.included.map(esc).join(", ") + " · omitidos: " + (d.omitted.length ? d.omitted.map(esc).join(", ") : "ninguno") + "</p><pre>" + esc(d.content) + "</pre>";
    }
    return "<div>" + html + "</div>";
  }

  function run(ev) {
    if (ev) ev.preventDefault();
    var v = read();
    if (!showErrors(validate(v))) { out.dataset.state = "idle"; return; }
    runBtn.disabled = true;
    out.dataset.state = "loading";
    if (skelCtrl) skelCtrl.start();
    fetch(API, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(v) })
      .then(function (r) {
        if (!r.ok) throw new Error(r.status === 429 ? "Demasiadas peticiones. Espera unos segundos." : "El servidor respondió " + r.status);
        return r.json();
      })
      .then(function (res) {
        var html = buildResultHtml(res);
        if (skelCtrl) skelCtrl.resolve(function (c) { c.innerHTML = html; });
        else out.innerHTML = html;
      })
      .catch(function (e) {
        var errHtml = '<div class="cf-alert" role="alert">' + esc(e.message) + "</div>";
        if (skelCtrl) skelCtrl.resolve(function (c) { c.innerHTML = errHtml; });
        else out.innerHTML = errHtml;
      })
      .finally(function () {
        runBtn.disabled = false;
        out.dataset.state = "done";
      });
  }

  function bindSegments() {
    document.querySelectorAll("[data-seg]").forEach(function (group) {
      var activeBtn = group.querySelector('button[aria-pressed="true"]');
      if (activeBtn && activeBtn.dataset.value) {
        state[group.dataset.seg] = activeBtn.dataset.value;
      }
      group.querySelectorAll("button").forEach(function (b) {
        b.addEventListener("click", function () {
          state[group.dataset.seg] = b.dataset.value;
          group.querySelectorAll("button").forEach(function (x) { x.setAttribute("aria-pressed", String(x === b)); });
          syncVisibility();
          refreshSnippet();
        });
      });
    });

    /* One-click example chips */
    document.querySelectorAll("[data-sb-example]").forEach(function (chip) {
      chip.addEventListener("click", function () {
        var qInput = el("sb-query");
        if (qInput) qInput.value = chip.dataset.sbExample || "";
        if (chip.dataset.sbOp) {
          state.operation = chip.dataset.sbOp;
          var opGroup = document.querySelector('[data-seg="operation"]');
          if (opGroup) {
            opGroup.querySelectorAll("button").forEach(function (b) {
              b.setAttribute("aria-pressed", String(b.dataset.value === state.operation));
            });
          }
        }
        syncVisibility();
        refreshSnippet();
        run();
      });
    });
  }

  document.addEventListener("DOMContentLoaded", function () {
    form = el("sandbox-form"); if (!form) return;
    out = el("sb-result"); codeEl = el("sb-code"); runBtn = el("sb-run");
    if (window.CFSkeleton && out) {
      skelCtrl = window.CFSkeleton.createController(out, { preset: "sandbox", delayMs: 150, minDurationMs: 300 });
    }
    form.addEventListener("submit", run);
    form.addEventListener("input", function () { showErrors({}); refreshSnippet(); });
    bindSegments();
    syncVisibility();
    refreshSnippet();
  });
})();
