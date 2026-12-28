// Mejora progresiva del sitio: menú móvil, filtro de fuentes y sección actual.
// Sin dependencias externas; la página funciona igual sin JavaScript.
(function () {
  "use strict";

  var root = document.documentElement;
  root.classList.remove("no-js");
  root.classList.add("js");

  var nav = document.querySelector(".main-nav");
  var toggle = nav && nav.querySelector(".navbar-toggle");
  if (nav && toggle) {
    toggle.addEventListener("click", function () {
      var open = nav.classList.toggle("is-open");
      toggle.setAttribute("aria-expanded", open ? "true" : "false");
    });
    nav.querySelectorAll("#menu-principal a").forEach(function (link) {
      link.addEventListener("click", function () {
        if (window.matchMedia("(max-width: 767px)").matches) {
          nav.classList.remove("is-open");
          toggle.setAttribute("aria-expanded", "false");
        }
      });
    });
  }

  var input = document.getElementById("source-filter");
  var table = document.getElementById("sources-table");
  if (input && table) {
    var rows = Array.prototype.slice.call(
      table.querySelectorAll("tbody tr[data-usage]")
    );
    var buttons = Array.prototype.slice.call(
      document.querySelectorAll("[data-filter]")
    );
    var count = document.getElementById("source-count");
    var empty = document.getElementById("sources-empty");
    var currentUsage = "all";
    var total = rows.length;

    var applyFilter = function () {
      var query = input.value.trim().toLowerCase();
      var shown = 0;
      rows.forEach(function (row) {
        var matchesText =
          !query || row.textContent.toLowerCase().indexOf(query) !== -1;
        var matchesUsage =
          currentUsage === "all" ||
          row.getAttribute("data-usage") === currentUsage;
        var visible = matchesText && matchesUsage;
        row.hidden = !visible;
        if (visible) {
          shown += 1;
        }
      });
      if (count) {
        count.textContent = shown + " de " + total + " fuentes";
      }
      if (empty) {
        empty.hidden = shown !== 0;
      }
    };

    input.addEventListener("input", applyFilter);
    buttons.forEach(function (button) {
      button.addEventListener("click", function () {
        currentUsage = button.getAttribute("data-filter") || "all";
        buttons.forEach(function (other) {
          var active = other === button;
          other.classList.toggle("is-active", active);
          other.setAttribute("aria-pressed", active ? "true" : "false");
        });
        applyFilter();
      });
    });
    applyFilter();
  }

  var links = Array.prototype.slice.call(
    document.querySelectorAll('.main-nav a[href^="#"]')
  );
  if ("IntersectionObserver" in window && links.length) {
    var bySection = {};
    links.forEach(function (link) {
      var id = link.getAttribute("href").slice(1);
      if (id) {
        bySection[id] = link;
      }
    });
    var observer = new IntersectionObserver(
      function (entries) {
        entries.forEach(function (entry) {
          if (!entry.isIntersecting || !bySection[entry.target.id]) {
            return;
          }
          links.forEach(function (link) {
            link.classList.remove("is-current");
            link.removeAttribute("aria-current");
          });
          var current = bySection[entry.target.id];
          current.classList.add("is-current");
          current.setAttribute("aria-current", "location");
        });
      },
      { rootMargin: "-45% 0px -50% 0px" }
    );
    Object.keys(bySection).forEach(function (id) {
      var section = document.getElementById(id);
      if (section) {
        observer.observe(section);
      }
    });
  }
})();
