/* ContextForge — Shared Trust Seal ("Sello de confianza") component.
 * Three states: verified | partial | ungrounded.
 * Never displays raw numeric grounding scores as primary UI text.
 */
(function () {
  function esc(val) {
    return String(val == null ? "" : val).replace(/[&<>"]/g, function (c) {
      return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c];
    });
  }

  function render(opts) {
    var data = opts || {};
    var citations = Array.isArray(data.citations) ? data.citations : [];
    var answerText = String(data.answerText || "");
    var hasUnverifiedMarker = answerText.indexOf("[cita no verificada]") !== -1 || Number(data.unverifiedCount || 0) > 0;
    var grounded = data.grounded !== undefined ? Boolean(data.grounded) : citations.length > 0;
    var processingLabel = data.processingLabel || "IA en tu equipo";

    var state = "verified";
    var summaryText = "";
    var supportLabel = "Respaldo alto";

    if (!grounded || citations.length === 0) {
      state = "ungrounded";
      summaryText = "Sin respaldo suficiente en los documentos del proyecto";
      supportLabel = "Abstención controlada";
    } else if (hasUnverifiedMarker) {
      state = "partial";
      summaryText = citations.length + " cita" + (citations.length === 1 ? "" : "s") + " verificada" + (citations.length === 1 ? "" : "s") + " · respaldo parcial";
      supportLabel = "Respaldo parcial";
    } else {
      state = "verified";
      summaryText = citations.length + " cita" + (citations.length === 1 ? "" : "s") + " verificada" + (citations.length === 1 ? "" : "s");
      supportLabel = "Respaldo alto";
    }

    var latestReview = "";
    citations.forEach(function (c) {
      if (c && c.last_reviewed_at && (!latestReview || String(c.last_reviewed_at) > latestReview)) {
        latestReview = String(c.last_reviewed_at);
      }
    });

    var leadParts = [summaryText];
    if (latestReview) leadParts.push("revisada " + latestReview);
    leadParts.push(processingLabel);
    leadParts.push(supportLabel);

    var itemsHtml = citations.length
      ? '<ul class="cf-trust-seal__list">' +
        citations
          .map(function (c) {
            var label = c.title || c.pill || c.file_path || c.doc_id || "Documento";
            var path = c.file_path || c.doc_id || "";
            var rev = c.last_reviewed_at ? " · revisado " + esc(c.last_reviewed_at) : "";
            return "<li><strong>" + esc(label) + "</strong>" + (path && path !== label ? " <code>" + esc(path) + "</code>" : "") + rev + "</li>";
          })
          .join("") +
        "</ul>"
      : '<p style="margin:0">No se encontraron fragmentos verificables por encima del umbral configurado. Puedes reportar esta consulta como pregunta sin respuesta para que un curador la documente.</p>';

    return (
      '<details class="cf-trust-seal cf-trust-seal--' + state + '">' +
        "<summary>" +
          '<span class="cf-trust-seal__lead">' +
            '<span class="cf-trust-seal__dot" aria-hidden="true"></span>' +
            "<span>" + esc(leadParts.join(" · ")) + "</span>" +
          "</span>" +
          '<span class="cf-trust-seal__toggle">Cómo se verificó</span>' +
        "</summary>" +
        '<div class="cf-trust-seal__body">' +
          itemsHtml +
          '<div class="cf-trust-seal__meta">' +
            '<span class="cf-trust-pill">Procesamiento: ' + esc(processingLabel) + "</span>" +
            '<span class="cf-trust-pill">Nivel: ' + esc(supportLabel) + "</span>" +
          "</div>" +
        "</div>" +
      "</details>"
    );
  }

  window.CFTrustSeal = { render: render };
})();
