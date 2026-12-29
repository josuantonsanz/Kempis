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
    book1Chapters: [],
    book1Chapter: null,
    book1Fragment: null,
    mskInfo: null,
    mskPage: 31,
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
    el("book1-view").hidden = true;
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

    applyMskAvailability(page);
    var grid = el("compare-grid");
    var mpanel = el("manuscript-panel");
    mpanel.hidden = !page.manuscript_available && !state.showManuscript;
    grid.classList.toggle("has-manuscript", state.showManuscript);
    el("btn-manuscript").setAttribute("aria-pressed", String(state.showManuscript));
    if (!state.showManuscript) { mpanel.hidden = true; } else { mpanel.hidden = false; }
  }

  function applyMskAvailability(page) {
    var info = state.mskInfo;
    var available = Boolean((info && info.available) || (page && page.manuscript_available));
    el("manuscript-note").textContent = (page && page.manuscript_note) || (info && info.note) || "";
    el("msk-viewer").hidden = !available;
    el("manuscript-placeholder").hidden = available;
    if (available && info) {
      el("msk-note").textContent = info.note || "";
      el("msk-page-input").max = String(info.page_count || 270);
      loadMskPage(state.mskPage);
    }
  }

  function loadMskPage(page) {
    var info = state.mskInfo;
    if (!info || !info.available) { return; }
    var total = Number(info.page_count || 270);
    var target = Math.max(1, Math.min(total, Number(page) || Number(info.default_pdf_page) || 31));
    state.mskPage = target;
    var img = el("msk-image");
    var missing = el("msk-missing");
    var label = el("msk-page-label");
    if (label) { label.textContent = "PDF " + target + " de " + total; }
    var input = el("msk-page-input");
    if (input) { input.value = String(target); }
    el("msk-prev").disabled = target <= 1;
    el("msk-next").disabled = target >= total;
    img.hidden = false;
    missing.hidden = true;
    img.onload = function () { img.hidden = false; missing.hidden = true; };
    img.onerror = function () { img.hidden = true; missing.hidden = false; };
    img.src = "/media/msk/" + target + "?v=" + Date.now();
    img.alt = "Facsímil del manuscrito MSK, PDF " + target;
    updateMskChapterNote(target);
  }

  function mskChapterLabel(chapter) {
    var title = chapter.title_hir || chapter.incipit_ref_pua || "";
    var bits = ["Cap. " + chapter.chapter + " · PDF " + chapter.pdf_page];
    if (chapter.approx_line) {
      bits.push("≈ línea " + chapter.approx_line);
    }
    if (chapter.approx_vertical_fraction !== null && chapter.approx_vertical_fraction !== undefined) {
      bits.push(Math.round(Number(chapter.approx_vertical_fraction) * 100) + "% de la altura");
    }
    bits.push("estado " + (chapter.status || "pending_review"));
    var detail = bits.join(" · ");
    if (title) { detail += " · " + title; }
    if (chapter.incipit_ref_pua) { detail += " — incipit ref.: " + chapter.incipit_ref_pua; }
    if (chapter.notes && chapter.notes.length) { detail += " · " + chapter.notes.join(" "); }
    return detail;
  }

  function updateMskChapterNote(page) {
    var info = state.mskInfo || {};
    var chapters = info.chapters || [];
    var matches = chapters.filter(function (ch) { return Number(ch.pdf_page) === Number(page); });
    var note = el("msk-chapter-note");
    var select = el("msk-chapter-select");
    if (matches.length) {
      note.textContent = matches.map(mskChapterLabel).join("  |  ");
      note.hidden = false;
    } else {
      note.textContent = "";
      note.hidden = true;
    }
    if (select) {
      if (matches.length === 1) {
        select.value = String(matches[0].chapter);
      } else {
        select.value = "";
      }
    }
  }

  function initMsk() {
    api("/api/msk").then(function (info) {
      state.mskInfo = info;
      if (info && info.available) {
        state.mskPage = Number(info.default_pdf_page) || 31;
      }
      var select = el("msk-chapter-select");
      if (select && info && info.available) {
        select.textContent = "";
        var placeholder = document.createElement("option");
        placeholder.value = "";
        placeholder.textContent = "Ir a capítulo…";
        select.appendChild(placeholder);
        (info.chapters || []).forEach(function (ch) {
          var option = document.createElement("option");
          option.value = String(ch.chapter);
          option.textContent = "Cap. " + ch.chapter + " · PDF " + ch.pdf_page +
            (ch.title_hir ? " · " + ch.title_hir : "") + " (pendiente de revisión)";
          select.appendChild(option);
        });
      }
      applyMskAvailability(state.current);
    }).catch(function (err) {
      state.mskInfo = { available: false, note: "MSK no disponible: " + err };
      applyMskAvailability(state.current);
    });
  }

  function selectPage(source, pdfPage) {
    var idx = state.pages.findIndex(function (p) { return p.source_id === source && p.pdf_page === Number(pdfPage); });
    state.currentIndex = idx;
    api("/api/page/" + encodeURIComponent(source) + "/" + Number(pdfPage))
      .then(renderPage)
      .catch(function (err) { console.error(err); });
  }

  function renderBook1Sidebar() {
    var list = el("fragment-list");
    list.textContent = "";
    var chapter = state.book1Chapter;
    if (!chapter || !chapter.matches || !chapter.matches.length) {
      list.appendChild(textNode("p", "muted", "No hay fragmentos estructurados del Libro I."));
      return;
    }
    chapter.matches.forEach(function (match) {
      var btn = document.createElement("button");
      btn.type = "button";
      btn.className = "fragment-link" + (state.book1Fragment && state.book1Fragment.passage_id === match.passage_id ? " active" : "");
      btn.appendChild(textNode("span", "page-num", match.passage_id + (match.section_marker ? " · " + match.section_marker : "")));
      btn.appendChild(textNode("span", "fragment-sim", match.pua_fragments.length + " v. PUA · " + Math.round((match.similarity || 0) * 100) + "%"));
      btn.addEventListener("click", function () { showBook1Fragment(match.passage_id); });
      list.appendChild(btn);
    });
  }

  function setBook1Image(imgId, missingId, urls, labelId, pages) {
    var img = el(imgId);
    var missing = el(missingId);
    el(labelId).textContent = "PDF " + (pages && pages.length ? pages.join(", ") : "—");
    if (urls && urls.length) {
      img.hidden = false;
      missing.hidden = true;
      img.src = urls[0] + "?v=" + Date.now();
    } else {
      img.hidden = true;
      missing.hidden = false;
    }
  }

  function showBook1Fragment(passageId) {
    var chapter = state.book1Chapter;
    if (!chapter) { return; }
    var match = chapter.matches.find(function (m) { return m.passage_id === passageId; });
    if (!match) { return; }
    state.book1Fragment = match;
    el("empty-state").hidden = true;
    el("page-view").hidden = true;
    el("book1-view").hidden = false;
    el("book1-title").textContent = "Cap. " + chapter.chapter + " · " + (chapter.hir_title || chapter.pua_title || "—") + " · " + match.passage_id;
    el("book1-meta").textContent =
      "HIR PDF " + (match.hir_pages.join(", ") || "—") +
      " · PUA PDF " + (match.pua_pages.join(", ") || "—") +
      " · " + match.pua_fragments.length + " versículo(s) PUA · similitud " +
      (match.similarity !== null && match.similarity !== undefined ? match.similarity : "—") +
      " · estado mecánico: " + chapter.status + " · revisión humana: no";
    setBook1Image("hir-image", "hir-image-missing", match.hir_image_urls, "hir-pages-label", match.hir_pages);
    setBook1Image("pua-image", "pua-image-missing", match.pua_image_urls, "pua-pages-label", match.pua_pages);

    var container = el("book1-text");
    container.textContent = "";
    var hirCard = textNode("article", "fragment active");
    hirCard.appendChild(textNode("span", "fragment-label", "HIR · " + match.passage_id + (match.section_marker ? " · sección " + match.section_marker : "")));
    hirCard.appendChild(textNode("div", "fragment-text", match.hir_text || ""));
    container.appendChild(hirCard);

    match.pua_fragments.forEach(function (frag) {
      var card = textNode("article", "fragment");
      var label = "PUA · versículo " + (frag.verse !== null && frag.verse !== undefined ? frag.verse : "—");
      if (frag.section_marker) { label += " · sección " + frag.section_marker; }
      label += " · PDF " + (frag.pages.length ? frag.pages.join(", ") : "—");
      card.appendChild(textNode("span", "fragment-label", label));
      card.appendChild(textNode("div", "fragment-text", frag.text || ""));
      container.appendChild(card);
    });

    if (chapter.hir_apparatus && chapter.hir_apparatus.length) {
      var det = document.createElement("details");
      det.className = "apparatus-box";
      det.appendChild(textNode("summary", null, "Aparato crítico HIR separado (" + chapter.hir_apparatus.length + ")"));
      chapter.hir_apparatus.forEach(function (block) {
        det.appendChild(textNode("pre", "apparatus-text", "PDF " + block.pdf_page + "\n" + (block.text || "")));
      });
      container.appendChild(det);
    }
    renderBook1Sidebar();
  }

  function loadBook1Chapter(number, showFirst) {
    return api("/api/book1/chapters/" + encodeURIComponent(number))
      .then(function (chapter) {
        state.book1Chapter = chapter;
        state.book1Fragment = null;
        renderBook1Sidebar();
        if (showFirst && chapter.matches && chapter.matches.length) {
          showBook1Fragment(chapter.matches[0].passage_id);
        }
      })
      .catch(function (err) { console.error(err); });
  }

  function initBook1() {
    api("/api/book1/chapters").then(function (data) {
      state.book1Chapters = data.chapters || [];
      var select = el("chapter-select");
      select.textContent = "";
      if (!state.book1Chapters.length) {
        var opt = document.createElement("option");
        opt.textContent = "Sin fragmentos estructurados";
        select.appendChild(opt);
        el("fragment-list").appendChild(textNode("p", "muted", "Ejecuta scripts/build_book1_fragments.py para generar la concordancia."));
        return;
      }
      state.book1Chapters.forEach(function (ch) {
        var option = document.createElement("option");
        option.value = String(ch.chapter);
        option.textContent = "Cap. " + ch.chapter + (ch.hir_title ? " · " + ch.hir_title : "") +
          " (" + ch.hir_fragment_count + " HIR / " + ch.pua_fragment_count + " PUA)";
        select.appendChild(option);
      });
      select.addEventListener("change", function () { loadBook1Chapter(Number(select.value), true); });
      loadBook1Chapter(Number(state.book1Chapters[0].chapter), false);
    }).catch(function (err) {
      el("fragment-list").appendChild(textNode("p", "muted", "Sin fragmentos disponibles: " + err));
    });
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
    el("open-hir-page").addEventListener("click", function () {
      if (state.book1Fragment && state.book1Fragment.hir_pages.length) {
        selectPage("HIR", state.book1Fragment.hir_pages[0]);
      }
    });
    el("open-pua-page").addEventListener("click", function () {
      if (state.book1Fragment && state.book1Fragment.pua_pages.length) {
        selectPage("PUA", state.book1Fragment.pua_pages[0]);
      }
    });
    el("msk-prev").addEventListener("click", function () {
      loadMskPage(state.mskPage - 1);
    });
    el("msk-next").addEventListener("click", function () {
      loadMskPage(state.mskPage + 1);
    });
    el("msk-page-input").addEventListener("change", function (ev) {
      loadMskPage(Number(ev.target.value));
    });
    el("msk-chapter-select").addEventListener("change", function (ev) {
      var chapterNumber = Number(ev.target.value);
      if (!chapterNumber || !state.mskInfo) { return; }
      var chapter = (state.mskInfo.chapters || []).find(function (ch) {
        return Number(ch.chapter) === chapterNumber;
      });
      if (chapter) { loadMskPage(Number(chapter.pdf_page)); }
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
  initMsk();
  initBook1();
})();
