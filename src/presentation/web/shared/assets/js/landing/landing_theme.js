/* Compatibility shim: theme logic is unified in /static/js/theme.js. */
(function () {
  if (!window.CFTheme) {
    var script = document.createElement("script");
    script.src = "/static/js/theme.js";
    document.head.appendChild(script);
  }
})();
