(function () {
  "use strict";

  var state = {
    pages: [],
    current: null,
    currentIndex: -1,
    zoom: 1,
    fit: true,
    showDiplomatic: false,
    showTechnical: false,
    showManuscript: false,
    selectedFragment: null,
  };

  var el = function (id) { return document.getElementById(id); };

  function api(url) {
    return fetch(url).then(function (res) {
      if (!res.ok) { throw new Error("HTTP " + res.status); }
      return res.json();
    });
  }

  function textNode(tag, className, text) {
    var node = document.createElement(tag);
    if (className) { node.className = className; }
    if (text !== undefined && text !== null) { node.textContent = text; }
    return node;
  }

  function renderSidebar() {
    var list = el("page-list");
    list.textContent = "";
    var groups = {};
    state.pages.forEach(function (page) {
      if (!groups[page.source_id]) { groups[page.source_id] = []; }
      groups[page.source_id].push(page);
    });
    Object.keys(groups).forEach(function (source) {
      var group = textNode("div", "source-group");
      group.appendChild(textNode("h2", null, source + " (" + groups[source].length + ")"));
      groups[source].forEach(function (page) {
        var btn = document.createElement("button");
        btn.type = "button";
        btn.className = "page-button" + (state.current && state.current.source_id === page.source_id && state.current.pdf_page === page.pdf_page ? " active" : "");
        btn.dataset.source = page.source_id;
        btn.dataset.page = String(page.pdf_page);
        btn.appendChild(textNode("span", "page-num", source + " · PDF " + page.pdf_page + (page.printed_page ? " · p. " + page.printed_page : "")));
        if (page.has_marginalia || page.has_footnotes) {
          btn.appendChild(textNode("span", "page-tag page-tag--notes", "notas"));
        }
        btn.addEventListener("click", function () {
          selectPage(page.source_id, page.pdf_page);
        });
        group.appendChild(btn);
      });
      list.appendChild(group);
    });
  }

  function updateActiveButton() {
    document.querySelectorAll(".page-button").forEach(function (btn) {
      var active = state.current && btn.dataset.source === state.current.source_id && Number(btn.dataset.page) === state.current.pdf_page;
      btn.classList.toggle("active", Boolean(active));
    });
  }

  function applyZoom() {
    var img = el("page-image");
    var label = el("zoom-label");
    if (!img.src) { return; }
    if (state.fit) {
      img.classList.add("fit");
      label.textContent = "Ajustar";
    } else {
      img.classList.remove("fit");
      var baseWidth = Math.max(300, Math.round(img.parentElement.clientWidth - 26));
      img.style.width = Math.round(baseWidth * state.zoom) + "px";
      label.textContent = Math.round(state.zoom * 100) + "%";
    }
  }

  function renderNotes(page) {
    var container = el("notes-view");
    container.textContent = "";
    if (page.marginalia && page.marginalia.length) {
      var box = textNode("div", "notes-box");
      box.appendChild(textNode("h4", null, "Notas al margen (" + page.marginalia.length + ")"));
      var ul = document.createElement("ul");
      page.marginalia.forEach(function (item) {
        var li = document.createElement("li");
        var side = { left: "izquierda", right: "derecha", top: "arriba", bottom: "abajo", interlinear: "interlineal", other: "otro" }[item.side] || item.side || "—";
        li.appendChild(document.createTextNode("Margen " + side + " "));
        if (item.anchor) { li.appendChild(textNode("span", "anchor", "junto a: " + item.anchor)); }
        li.appendChild(textNode("div", "note-text", item.text || ""));
        ul.appendChild(li);
      });
      box.appendChild(ul);
      container.appendChild(box);
    }
    if (page.footnotes && page.footnotes.length) {
      var fbox = textNode("div", "notes-box");
      fbox.appendChild(textNode("h4", null, "Notas a pie de página (" + page.footnotes.length + ")"));
      var ful = document.createElement("ul");
      page.footnotes.forEach(function (item) {
        var li = document.createElement("li");
        li.appendChild(textNode("strong", null, item.label || "—"));
        li.appendChild(textNode("div", "note-text", item.text || ""));
        ful.appendChild(li);
      });
      fbox.appendChild(ful);
      container.appendChild(fbox);
    }
  }

  function renderFragments(page) {
    var container = el("fragment-view");
    container.textContent = "";
    if (!page.fragments || !page.fragments.length) {
      container.appendChild(textNode("p", "muted", "Esta página no tiene texto para mostrar."));
      return;
    }
    page.fragments.forEach(function (fragment) {
      var card = textNode("article", "fragment" + (state.selectedFragment === fragment.fragment_id ? " active" : ""));
      card.tabIndex = 0;
      card.appendChild(textNode("span", "fragment-label", "Fragmento provisional " + fragment.ordinal + " · " + fragment.fragment_id));
      card.appendChild(textNode("div", "fragment-text", fragment.text));
      function select() {
        state.selectedFragment = state.selectedFragment === fragment.fragment_id ? null : fragment.fragment_id;
        renderFragments(page);
        if (state.selectedFragment) {
          var all = container.querySelectorAll(".fragment-text");
          var index = page.fragments.findIndex(function (f) { return f.fragment_id === state.selectedFragment; });
          if (all[index]) { all[index].scrollIntoView({ block: "nearest", behavior: "smooth" }); }
        }
      }
      card.addEventListener("click", select);
      card.addEventListener("keydown", function (ev) {
        if (ev.key === "Enter" || ev.key === " ") { ev.preventDefault(); select(); }
      });
      container.appendChild(card);
    });
  }

  function renderPage(page) {
    state.current = page;
    state.selectedFragment = null;
    el("empty-state").hidden = true;
    el("page-view").hidden = false;
    el("page-title").textContent = page.source_id + " · PDF " + page.pdf_page + (page.printed_page ? " · página impresa " + page.printed_page : "");
    el("page-meta").textContent = "Fragmentos provisionales: " + page.fragments.length + " · estado mecánico: " + (page.status || "—");
    updateActiveButton();

    var img = el("page-image");
    var missing = el("image-missing");
    if (page.image_url) {
      img.hidden = false;
      missing.hidden = true;
      img.onload = function () { state.fit = true; applyZoom(); };
      img.src = page.image_url + "?v=" + Date.now();
      img.alt = "Página PDF " + page.pdf_page + " de " + page.source_id;
    } else {
      img.hidden = true;
      missing.hidden = false;
    }

    renderFragments(page);
    el("full-view").textContent = "";
    var pre = textNode("pre", "full-text", page.reading_text || "");
    el("full-view").appendChild(pre);
    renderNotes(page);

    var dip = el("diplomatic-view");
    dip.textContent = "";
    dip.appendChild(textNode("pre", "diplomatic-text", page.diplomatic_text || ""));
    dip.hidden = !state.showDiplomatic;
    el("btn-diplomatic").setAttribute("aria-pressed", String(state.showDiplomatic));

    var tech = el("technical-panel");
    tech.textContent = "";
    tech.hidden = !state.showTechnical;
    if (state.showTechnical) {
      tech.appendChild(textNode("p", null, "Origen: " + page.run_id + " · artefacto: " + page.artifact_path));
      tech.appendChild(textNode("p", null, "Líneas: " + page.lines_count + " · signos de puntuación: " + page.punctuation_signs + " · avisos automáticos: " + page.warnings.length));
      if (page.warnings.length) {
        var ul = document.createElement("ul");
        page.warnings.forEach(function (w) { ul.appendChild(textNode("li", null, w)); });
        tech.appendChild(ul);
      }
    }
    el("btn-technical").setAttribute("aria-pressed", String(state.showTechnical));

    el("manuscript-note").textContent = page.manuscript_note || "";
    var grid = el("compare-grid");
    var mpanel = el("manuscript-panel");
    mpanel.hidden = !page.manuscript_available && !state.showManuscript;
    grid.classList.toggle("has-manuscript", state.showManuscript);
    el("btn-manuscript").setAttribute("aria-pressed", String(state.showManuscript));
    if (!state.showManuscript) { mpanel.hidden = true; } else { mpanel.hidden = false; }
  }

  function selectPage(source, pdfPage) {
    var idx = state.pages.findIndex(function (p) { return p.source_id === source && p.pdf_page === Number(pdfPage); });
    if (idx < 0) { return; }
    state.currentIndex = idx;
    api("/api/page/" + encodeURIComponent(source) + "/" + Number(pdfPage))
      .then(renderPage)
      .catch(function (err) { console.error(err); });
  }

  function setTab(tab) {
    var fragments = tab === "fragments";
    el("tab-fragments").classList.toggle("active", fragments);
    el("tab-full").classList.toggle("active", !fragments);
    el("fragment-view").hidden = !fragments;
    el("full-view").hidden = fragments;
  }

  function bindControls() {
    el("tab-fragments").addEventListener("click", function () { setTab("fragments"); });
    el("tab-full").addEventListener("click", function () { setTab("full"); });
    el("btn-manuscript").addEventListener("click", function () {
      state.showManuscript = !state.showManuscript;
      if (state.current) { renderPage(state.current); }
    });
    el("btn-diplomatic").addEventListener("click", function () {
      state.showDiplomatic = !state.showDiplomatic;
      if (state.current) { renderPage(state.current); }
    });
    el("btn-technical").addEventListener("click", function () {
      state.showTechnical = !state.showTechnical;
      if (state.current) { renderPage(state.current); }
    });
    el("zoom-in").addEventListener("click", function () {
      state.fit = false; state.zoom = Math.min(4, state.zoom + 0.25); applyZoom();
    });
    el("zoom-out").addEventListener("click", function () {
      state.fit = false; state.zoom = Math.max(0.5, state.zoom - 0.25); applyZoom();
    });
    el("zoom-fit").addEventListener("click", function () {
      state.fit = true; applyZoom();
    });
    document.addEventListener("keydown", function (ev) {
      if (ev.target && ["INPUT", "TEXTAREA", "SELECT"].indexOf(ev.target.tagName) >= 0) { return; }
      if (ev.key === "ArrowRight" && state.currentIndex >= 0 && state.currentIndex < state.pages.length - 1) {
        var next = state.pages[state.currentIndex + 1];
        selectPage(next.source_id, next.pdf_page);
      } else if (ev.key === "ArrowLeft" && state.currentIndex > 0) {
        var prev = state.pages[state.currentIndex - 1];
        selectPage(prev.source_id, prev.pdf_page);
      }
    });
  }

  api("/api/pages").then(function (data) {
    state.pages = data.pages || [];
    renderSidebar();
    if (state.pages.length) {
      selectPage(state.pages[0].source_id, state.pages[0].pdf_page);
    }
  }).catch(function (err) {
    el("page-list").textContent = "No se pudieron cargar las páginas: " + err;
  });
  bindControls();
})();
