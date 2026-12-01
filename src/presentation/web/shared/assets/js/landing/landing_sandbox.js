/* Live sandbox: runs the real `contextforge` component server-side and renders results; mirrors the call as Python. */
(function () {
  var API = "/api/v1/playground/run";
  var form, out, codeEl, runBtn, state = { operation: "search", mode: "hybrid", ranking: "rrf", export_format: "markdown" };
  var LIMITS = { top_k: [1, 10], max_tokens: [50, 4000] };

  function el(id) { return document.getElementById(id); }
  function esc(s) { return String(s).replace(/[&<>"]/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]; }); }
  function pyStr(s) { return JSON.stringify(s); }

  function read() {
    return {
      operation: state.operation, query: el("sb-query").value.trim(), top_k: parseInt(el("sb-topk").value, 10),
      mode: state.mode, ranking: state.ranking, max_tokens: parseInt(el("sb-tokens").value, 10), export_format: state.export_format,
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
      input.setAttribute("aria-invalid", String(bad));
      if (msg) msg.textContent = errs[id] || "";
    });
    return Object.keys(errs).length === 0;
  }

  function snippet(v) {
    var head = "from contextforge import ContextForge\n\nengine = ContextForge()\nengine.ingest(documents)   # tu lista de KnowledgeDocument\n\n";
    if (v.operation === "search")
      return head + "hits = engine.search(\n    " + pyStr(v.query) + ",\n    top_k=" + v.top_k + ",\n    mode=" + pyStr(v.mode) + ",\n    ranking=" + pyStr(v.ranking) + ",\n)";
    if (v.operation === "ask")
      return head + "rag = engine.ask(\n    " + pyStr(v.query) + ",\n    top_k=" + v.top_k + ",\n    mode=" + pyStr(v.mode) + ",\n    ranking=" + pyStr(v.ranking) + ",\n)\nprint(rag.answer, rag.citations)";
    return head + "bundle = engine.compile_bundle(\n    \"Sandbox Bundle\",\n    query=" + pyStr(v.query) + ",\n    max_tokens=" + v.max_tokens + ",\n    export_format=" + pyStr(v.export_format) + ",\n)";
  }
  function refreshSnippet() {
    codeEl.textContent = snippet(read()); delete codeEl.dataset.highlighted; window.CFHighlight.one(codeEl);
  }
  function syncVisibility() {
    document.querySelectorAll("[data-for]").forEach(function (f) { f.hidden = f.dataset.for.split(" ").indexOf(state.operation) === -1; });
  }

  function renderResult(res) {
    var meta = '<div class="meta">' + esc(res.operation) + " · " + res.elapsed_ms + " ms</div>";
    if (!res.ok) { out.innerHTML = meta + '<div class="cf-alert" role="alert">' + esc(res.error || "Error desconocido") + "</div>"; return; }
    var d = res.data, html = meta;
    if (res.operation === "search") {
      html += d.hits.length ? d.hits.map(function (h) {
        return '<div class="cf-hit"><span class="score">' + h.score + "</span><b>" + esc(h.title) + "</b> <code>" + esc(h.doc_id) + "</code><p>" + esc(h.text) + "</p></div>";
      }).join("") : "<p>Sin resultados para esa consulta.</p>";
    } else if (res.operation === "ask") {
      html += "<pre>" + esc(d.answer) + "</pre><p style='margin-top:.8rem'><b>Citas</b> (" + d.citations.length + ") · grounded=" + d.grounded + " · " + esc(d.provider) + "</p>" +
        d.citations.map(function (c) { return '<div class="cf-hit"><span class="score">' + c.score + "</span><b>" + esc(c.title) + "</b> <code>" + esc(c.doc_id) + "</code></div>"; }).join("");
    } else {
      html += "<p><b>" + d.estimated_tokens + "</b> / " + d.max_tokens + " tokens · incluidos: " + d.included.map(esc).join(", ") + " · omitidos: " + (d.omitted.length ? d.omitted.map(esc).join(", ") : "ninguno") + "</p><pre>" + esc(d.content) + "</pre>";
    }
    out.innerHTML = html;
  }

  function run(ev) {
    ev.preventDefault();
    var v = read();
    if (!showErrors(validate(v))) { out.dataset.state = "idle"; return; }
    runBtn.disabled = true; out.dataset.state = "loading"; out.innerHTML = "";
    fetch(API, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(v) })
      .then(function (r) { if (!r.ok) throw new Error(r.status === 429 ? "Demasiadas peticiones. Espera unos segundos." : "El servidor respondió " + r.status); return r.json(); })
      .then(renderResult)
      .catch(function (e) { out.innerHTML = '<div class="cf-alert" role="alert">' + esc(e.message) + "</div>"; })
      .finally(function () { runBtn.disabled = false; out.dataset.state = "done"; });
  }

  function bindSegments() {
    document.querySelectorAll("[data-seg]").forEach(function (group) {
      group.querySelectorAll("button").forEach(function (b) {
        b.addEventListener("click", function () {
          state[group.dataset.seg] = b.dataset.value;
          group.querySelectorAll("button").forEach(function (x) { x.setAttribute("aria-pressed", String(x === b)); });
          syncVisibility(); refreshSnippet();
        });
      });
    });
  }
  document.addEventListener("DOMContentLoaded", function () {
    form = el("sandbox-form"); if (!form) return;
    out = el("sb-result"); codeEl = el("sb-code"); runBtn = el("sb-run");
    form.addEventListener("submit", run);
    form.addEventListener("input", function () { showErrors({}); refreshSnippet(); });
    bindSegments(); syncVisibility(); refreshSnippet();
  });
})();
