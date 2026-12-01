/* Tiny dependency-free syntax highlighter for python / bash / json / xml blocks: <pre><code data-lang="python">. */
(function () {
  var PY_KW = "from import as def class return if else elif for in while with try except raise assert not and or is None True False lambda yield pass print";
  var kw = new Set(PY_KW.split(" "));
  function esc(s) { return s.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;"); }
  function span(cls, s) { return '<span class="tk-' + cls + '">' + esc(s) + "</span>"; }

  function python(src) {
    var re = /(#[^\n]*)|("""[\s\S]*?"""|'''[\s\S]*?'''|[fbr]?"(?:\\.|[^"\\\n])*"|[fbr]?'(?:\\.|[^'\\\n])*')|(\b\d[\d_.]*\b)|([A-Za-z_][A-Za-z_0-9]*)(?=\()|([A-Za-z_][A-Za-z_0-9]*)/g;
    var out = "", last = 0, m;
    while ((m = re.exec(src))) {
      out += esc(src.slice(last, m.index));
      if (m[1]) out += span("cm", m[1]);
      else if (m[2]) out += span("str", m[2]);
      else if (m[3]) out += span("num", m[3]);
      else if (m[4]) out += kw.has(m[4]) ? span("kw", m[4]) : span("fn", m[4]);
      else out += kw.has(m[5]) ? span("kw", m[5]) : esc(m[5]);
      last = re.lastIndex;
    }
    return out + esc(src.slice(last));
  }
  function bash(src) {
    return src.split("\n").map(function (line) {
      if (/^\s*#/.test(line)) return span("cm", line);
      return esc(line).replace(/^(\s*)([A-Za-z0-9_.\-]+)/, '$1<span class="tk-fn">$2</span>')
        .replace(/(\s)(--?[A-Za-z][\w-]*)/g, '$1<span class="tk-kw">$2</span>');
    }).join("\n");
  }
  function json(src) {
    return esc(src).replace(/(&quot;|")((?:\\.|[^"\\])*)"(\s*:)?/g, function (all, q, body, colon) {
      return colon ? '<span class="tk-fn">"' + body + '"</span>' + colon : '<span class="tk-str">"' + body + '"</span>';
    }).replace(/\b(true|false|null)\b/g, '<span class="tk-kw">$1</span>').replace(/\b(-?\d+(?:\.\d+)?)\b/g, '<span class="tk-num">$1</span>');
  }
  function xml(src) { return esc(src).replace(/(&lt;\/?)([\w:-]+)/g, '$1<span class="tk-kw">$2</span>').replace(/([\w-]+)=(".*?")/g, '<span class="tk-fn">$1</span>=<span class="tk-str">$2</span>'); }

  var LANGS = { python: python, py: python, bash: bash, sh: bash, json: json, xml: xml };
  function highlight(code) {
    var fn = LANGS[(code.dataset.lang || "").toLowerCase()];
    if (!fn || code.dataset.highlighted) return;
    code.innerHTML = fn(code.textContent);
    code.dataset.highlighted = "1";
  }
  window.CFHighlight = { run: function (root) { (root || document).querySelectorAll("code[data-lang]").forEach(highlight); }, one: highlight };
  document.addEventListener("DOMContentLoaded", function () { window.CFHighlight.run(); });
})();
