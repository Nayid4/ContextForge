/* ContextForge — Skeleton Loader Controller.
 * Rules: 150 ms delay before showing, >= 300 ms minimum duration once shown,
 * layout-matched presets using semantic tokens, smooth cross-fade, respects prefers-reduced-motion.
 */
(function () {
  var DEFAULT_DELAY_MS = 150;
  var DEFAULT_MIN_DURATION_MS = 300;
  var DEFAULT_SLOW_AFTER_MS = 3000;
  var CROSSFADE_MS = 160;

  function prefersReducedMotion() {
    try {
      return Boolean(window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches);
    } catch (e) {
      return false;
    }
  }

  function renderPreset(preset, count) {
    var n = Math.max(1, Number(count) || 3);
    if (preset === "sandbox" || preset === "chat") {
      return (
        '<div class="cf-skeleton-wrap" role="status" aria-live="polite" aria-label="Cargando resultado">' +
          '<div class="cf-skeleton-card">' +
            '<div class="cf-skeleton-box cf-skeleton-line" style="width:38%"></div>' +
            '<div class="cf-skeleton-box cf-skeleton-line" style="width:94%"></div>' +
            '<div class="cf-skeleton-box cf-skeleton-line" style="width:82%"></div>' +
            '<div class="cf-skeleton-box cf-skeleton-line" style="width:64%"></div>' +
          "</div>" +
          '<div class="cf-skeleton-slow" data-cf-skeleton-slow hidden>Esto está tardando más de lo normal...</div>' +
        "</div>"
      );
    }
    var items = [];
    for (var i = 0; i < n; i++) {
      items.push(
        '<div class="cf-skeleton-card">' +
          '<div class="cf-skeleton-box cf-skeleton-line" style="width:' + (42 + ((i * 13) % 28)) + '%"></div>' +
          '<div class="cf-skeleton-box cf-skeleton-line" style="width:88%"></div>' +
        "</div>"
      );
    }
    return (
      '<div class="cf-skeleton-wrap" role="status" aria-live="polite" aria-label="Cargando contenido">' +
        items.join("") +
        '<div class="cf-skeleton-slow" data-cf-skeleton-slow hidden>Esto está tardando más de lo normal...</div>' +
      "</div>"
    );
  }

  function createController(container, options) {
    var opts = options || {};
    var delayMs = typeof opts.delayMs === "number" ? opts.delayMs : DEFAULT_DELAY_MS;
    var minDurationMs = typeof opts.minDurationMs === "number" ? opts.minDurationMs : DEFAULT_MIN_DURATION_MS;
    var slowAfterMs = typeof opts.slowAfterMs === "number" ? opts.slowAfterMs : DEFAULT_SLOW_AFTER_MS;
    var preset = opts.preset || "table";
    var rows = opts.rows || 3;

    var delayTimer = null;
    var slowTimer = null;
    var shownAt = 0;
    var active = false;

    function clearTimers() {
      if (delayTimer) { clearTimeout(delayTimer); delayTimer = null; }
      if (slowTimer) { clearTimeout(slowTimer); slowTimer = null; }
    }

    return {
      start: function () {
        clearTimers();
        active = true;
        shownAt = 0;
        delayTimer = setTimeout(function () {
          if (!active || !container) return;
          shownAt = Date.now();
          container.innerHTML = renderPreset(preset, rows);
          slowTimer = setTimeout(function () {
            if (!active || !container) return;
            var slowEl = container.querySelector("[data-cf-skeleton-slow]");
            if (slowEl) slowEl.hidden = false;
          }, slowAfterMs);
        }, delayMs);
      },

      resolve: function (renderContentFn) {
        active = false;
        clearTimers();
        var commit = function () {
          if (!container) return;
          var wrap = container.querySelector(".cf-skeleton-wrap");
          if (wrap && !prefersReducedMotion()) {
            wrap.classList.add("is-leaving");
            setTimeout(function () {
              renderContentFn(container);
              if (container.firstElementChild) container.firstElementChild.classList.add("cf-crossfade-in");
            }, CROSSFADE_MS);
          } else {
            renderContentFn(container);
          }
        };

        if (shownAt > 0) {
          var elapsed = Date.now() - shownAt;
          var remaining = Math.max(0, minDurationMs - elapsed);
          if (remaining > 0) {
            setTimeout(commit, remaining);
            return;
          }
        }
        commit();
      },
    };
  }

  window.CFSkeleton = {
    DELAY_MS: DEFAULT_DELAY_MS,
    MIN_DURATION_MS: DEFAULT_MIN_DURATION_MS,
    renderPreset: renderPreset,
    createController: createController,
  };

  /* Backwards-compatible helper */
  window.renderSkeletonRows = function (count) {
    return renderPreset("table", count || 3);
  };
})();
