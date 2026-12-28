// Conmutador de capas del experimento de puntuación. Sin dependencias.
(function () {
  "use strict";

  var demo = document.getElementById("demo");
  if (!demo) {
    return;
  }
  var visible = document.getElementById("visible-text");
  var modern = document.getElementById("modern-text");
  var buttons = demo.querySelectorAll("button[data-view]");

  function apply(view) {
    visible.hidden = view === "modern";
    modern.hidden = view === "visible";
    buttons.forEach(function (button) {
      button.setAttribute(
        "aria-pressed",
        button.getAttribute("data-view") === view ? "true" : "false"
      );
    });
  }

  buttons.forEach(function (button) {
    button.addEventListener("click", function () {
      apply(button.getAttribute("data-view"));
    });
  });
})();
