// Lector público de De Imitatione Christi: texto por capítulos y secciones,
// cambio de versión (Puyol / Hirsche), aparato crítico en popover e información.
// Sin dependencias externas ni llamadas a API; los datos vienen de data/reader.json.
(function () {
  "use strict";

  var state = {
    data: null,
    status: null,
    version: "HIR",
    book: 1,
    chapter: 1,
    popoverTimer: null,
    popoverAnchor: null,
  };

  function el(id) { return document.getElementById(id); }

  function node(tag, className, text) {
    var element = document.createElement(tag);
    if (className) { element.className = className; }
    if (text !== undefined && text !== null) { element.textContent = text; }
    return element;
  }

  function availableBooks() {
    if (!state.data) { return []; }
    if (Array.isArray(state.data.books) && state.data.books.length) {
      return state.data.books;
    }
    return [{
      book: (state.data.meta && state.data.meta.book) || 1,
      slug: "book-01",
      label: "Libro I",
      stats: state.data.stats || {},
      chapters: state.data.chapters || [],
      entries: state.data.entries || {},
    }];
  }

  function currentBook() {
    var books = availableBooks();
    if (!books.length) { return null; }
    return books.find(function (item) {
      return Number(item.book) === Number(state.book);
    }) || books[0];
  }

  function chapterByNumber(number) {
    var book = currentBook();
    if (!book) { return null; }
    return (book.chapters || []).find(function (chapter) {
      return Number(chapter.chapter) === Number(number);
    }) || null;
  }

  function parseHash() {
    var hash = String(window.location.hash || "");
    var match = hash.match(/^#(?:lib-(\d+)\/)?cap-(\d+)(?:\/(pua|hir))?$/i);
    if (!match) { return; }
    if (match[1]) { state.book = Number(match[1]); }
    state.chapter = Number(match[2]);
    if (match[3]) { state.version = match[3].toUpperCase(); }
  }

  function writeHash() {
    var book = currentBook();
    var prefix = book && Number(book.book) !== 1
      ? "lib-" + Number(book.book) + "/"
      : "";
    var hash = "#" + prefix + "cap-" + state.chapter + "/" + state.version.toLowerCase();
    if (window.location.hash !== hash) {
      window.history.replaceState(null, "", hash);
    }
  }

  // -------------------------------------------------------------------------
  // Popover de aparato crítico (solo texto; sin enlaces al PDF)
  // -------------------------------------------------------------------------

  function cancelPopoverHide() {
    if (state.popoverTimer) {
      clearTimeout(state.popoverTimer);
      state.popoverTimer = null;
    }
  }

  function hidePopover() {
    cancelPopoverHide();
    var popover = el("apparatus-popover");
    if (popover) {
      popover.hidden = true;
      popover.textContent = "";
    }
    state.popoverAnchor = null;
  }

  function schedulePopoverHide() {
    cancelPopoverHide();
    state.popoverTimer = setTimeout(hidePopover, 200);
  }

  function positionPopover(anchor) {
    var popover = el("apparatus-popover");
    if (!popover || popover.hidden) { return; }
    var rect = anchor.getBoundingClientRect();
    var margin = 10;
    var width = popover.offsetWidth;
    var height = popover.offsetHeight;
    var left = rect.left + rect.width / 2 - width / 2;
    left = Math.max(margin, Math.min(window.innerWidth - width - margin, left));
    var top = rect.bottom + 8;
    if (top + height > window.innerHeight - margin) {
      top = rect.top - height - 8;
    }
    top = Math.max(margin, Math.min(window.innerHeight - height - margin, top));
    popover.style.left = Math.round(left) + "px";
    popover.style.top = Math.round(top) + "px";
  }

  function showPopover(anchor, variantIds) {
    var popover = el("apparatus-popover");
    if (!popover || !state.data) { return; }
    var book = currentBook() || {};
    var allEntries = book.entries || state.data.entries || {};
    var entries = (allEntries && allEntries[state.version]) || {};
    var ids = String(variantIds || "").split(",").filter(Boolean);
    cancelPopoverHide();
    popover.textContent = "";
    popover.appendChild(node("p", "popover-caption", "Aparato crítico"));
    var added = 0;
    ids.forEach(function (variantId) {
      var entry = entries[variantId];
      if (!entry) { return; }
      var block = node("div", "apparatus-entry");
      var text = node("div", "apparatus-text");
      text.appendChild(node("strong", null, entry.lemma || "(sin lema)"));
      text.appendChild(document.createTextNode("] " + (entry.readings || "")));
      block.appendChild(text);
      if (entry.commentary) {
        block.appendChild(node("div", "apparatus-commentary", entry.commentary));
      }
      popover.appendChild(block);
      added += 1;
    });
    if (!added) {
      popover.hidden = true;
      return;
    }
    popover.hidden = false;
    popover.style.visibility = "hidden";
    positionPopover(anchor);
    popover.style.visibility = "visible";
    state.popoverAnchor = anchor;
  }

  // -------------------------------------------------------------------------
  // Índice y texto
  // -------------------------------------------------------------------------

  function populateBookSelect() {
    var select = el("book-select");
    if (!select || !state.data) { return; }
    var books = availableBooks();
    select.textContent = "";
    books.forEach(function (book) {
      var option = node("option", null, book.label || ("Libro " + book.book));
      option.value = String(book.book);
      select.appendChild(option);
    });
    select.value = String(Number((currentBook() || {}).book || 1));
  }

  function buildToc() {
    var list = el("toc-list");
    if (!list || !state.data) { return; }
    var book = currentBook();
    if (!book) { return; }
    var heading = el("toc-heading");
    if (heading) {
      heading.textContent = (book.label || "Libro") + " · capítulos";
    }
    populateBookSelect();
    list.textContent = "";
    (book.chapters || []).forEach(function (chapter) {
      var number = Number(chapter.chapter);
      var button = node("button", "toc-link");
      button.type = "button";
      button.dataset.chapter = String(number);
      var title = (chapter.titles && chapter.titles[state.version]) || "";
      button.appendChild(node("span", "toc-num", String(number)));
      button.appendChild(node("span", "toc-title", title));
      button.title = "Capítulo " + number + (title ? " · " + title : "");
      if (number === Number(state.chapter)) {
        button.classList.add("is-current");
        button.setAttribute("aria-current", "true");
      }
      button.addEventListener("click", function () {
        if (Number(state.chapter) === number) { return; }
        state.chapter = number;
        hidePopover();
        writeHash();
        render();
        window.scrollTo(0, 0);
      });
      list.appendChild(button);
    });
  }

  function updateTocCurrent() {
    document.querySelectorAll(".toc-link").forEach(function (button) {
      var current = Number(button.dataset.chapter) === Number(state.chapter);
      button.classList.toggle("is-current", current);
      if (current) {
        button.setAttribute("aria-current", "true");
      } else {
        button.removeAttribute("aria-current");
      }
    });
  }

  function renderMarkedText(paragraph, target) {
    var text = String(paragraph.text || "");
    var marks = (paragraph.marks || []).slice().sort(function (a, b) {
      return Number(a.start) - Number(b.start);
    });
    var cursor = 0;
    marks.forEach(function (mark) {
      var start = Math.max(cursor, Math.min(text.length, Number(mark.start) || 0));
      var end = Math.max(start, Math.min(text.length, Number(mark.end) || 0));
      if (start > cursor) {
        target.appendChild(document.createTextNode(text.slice(cursor, start)));
      }
      if (end > start) {
        var span = node("span", "variant-mark", text.slice(start, end));
        var ids = (mark.variant_ids || []).join(",");
        span.tabIndex = 0;
        span.setAttribute("role", "button");
        span.dataset.variantIds = ids;
        span.setAttribute("aria-label", "Ver aparato crítico");
        span.addEventListener("mouseenter", function () { showPopover(span, ids); });
        span.addEventListener("mouseleave", schedulePopoverHide);
        span.addEventListener("focus", function () { showPopover(span, ids); });
        span.addEventListener("blur", schedulePopoverHide);
        span.addEventListener("click", function (ev) {
          ev.stopPropagation();
          showPopover(span, ids);
        });
        span.addEventListener("keydown", function (ev) {
          if (ev.key === "Enter" || ev.key === " ") {
            ev.preventDefault();
            showPopover(span, ids);
          }
          if (ev.key === "Escape") { hidePopover(); }
        });
        target.appendChild(span);
      }
      cursor = Math.max(cursor, end);
    });
    if (cursor < text.length) {
      target.appendChild(document.createTextNode(text.slice(cursor)));
    }
  }

  function renderParagraph(paragraph) {
    var container = node("p");
    if (paragraph.lines && paragraph.lines.length) {
      container.className = "hir-paragraph";
      paragraph.lines.forEach(function (line) {
        var lineEl = node("span", "text-line");
        renderMarkedText(line, lineEl);
        container.appendChild(lineEl);
      });
      return container;
    }
    renderMarkedText(paragraph, container);
    return container;
  }

  function renderColophon() {
    var footer = node("footer", "colophon");
    var note = (state.data.meta && state.data.meta.note) || "";
    if (note) {
      footer.appendChild(node("p", null, note));
    }
    var second = node("p");
    second.appendChild(document.createTextNode(
      "Fuentes: Puyol · Aronensis (1886) y Hirsche (1891); aparato PUV (Puyol, 1898). "
    ));
    if (state.status && state.status.site) {
      var repo = state.status.site.repository_url;
      if (repo) {
        var repoLink = node("a", null, "Repositorio");
        repoLink.href = repo;
        repoLink.rel = "noopener";
        second.appendChild(repoLink);
        second.appendChild(document.createTextNode(" · "));
      }
      var license = (state.status.site.license && state.status.site.license.content) || "CC BY 4.0";
      if (repo) {
        var licenseLink = node("a", null, license);
        licenseLink.href = repo + "/blob/main/LICENSE";
        licenseLink.rel = "noopener";
        second.appendChild(licenseLink);
      } else {
        second.appendChild(document.createTextNode(license));
      }
    }
    footer.appendChild(second);
    return footer;
  }

  function render() {
    var reader = el("reader");
    if (!reader || !state.data) { return; }
    var book = currentBook();
    if (!book) {
      reader.textContent = "";
      reader.appendChild(node("p", "error-state", "No hay libros disponibles."));
      return;
    }
    state.book = Number(book.book) || 1;
    var chapter = chapterByNumber(state.chapter);
    if (!chapter) {
      chapter = (book.chapters || [])[0];
      if (!chapter) {
        reader.textContent = "";
        reader.appendChild(node("p", "error-state", "No hay capítulos disponibles."));
        return;
      }
      state.chapter = Number(chapter.chapter);
    }
    if (!chapter.versions || !chapter.versions[state.version]) {
      state.version = "PUA";
    }
    var version = chapter.versions[state.version];
    var title = (chapter.titles && chapter.titles[state.version]) || "";
    reader.textContent = "";

    var head = node("header", "chapter-head");
    head.appendChild(node("p", "chapter-kicker",
      (book.label || "Libro") + " · Capítulo " + chapter.chapter));
    head.appendChild(node("h1", "chapter-title", title));
    reader.appendChild(head);

    (version.sections || []).forEach(function (section) {
      var block = node("section", "edition-section");
      block.appendChild(node("h2", "edition-section-title", section.label || "Sección"));
      var body = node("div", "section-text");
      (section.paragraphs || []).forEach(function (paragraph) {
        body.appendChild(renderParagraph(paragraph));
      });
      block.appendChild(body);
      reader.appendChild(block);
    });

    reader.appendChild(renderColophon());
    updateTocCurrent();
    document.title = (book.label ? book.label + " · " : "") + "Cap. " + chapter.chapter +
      (title ? " · " + title : "") + " · IMITATIO";
    writeHash();
  }

  // -------------------------------------------------------------------------
  // Panel de información: versiones, fuentes, testigos
  // -------------------------------------------------------------------------

  function sourceCitation(source) {
    var bits = [];
    if (source.editor) {
      bits.push(source.editor);
    } else if (source.creator) {
      bits.push(source.creator);
    }
    if (source.title) { bits.push(source.title); }
    var year = source.imprint && source.imprint.year;
    if (year) { bits.push("(" + year + ")"); }
    return bits.join(". ");
  }

  function buildInfoContent() {
    var container = el("info-content");
    if (!container || !state.data) { return; }
    container.textContent = "";
    var meta = state.data.meta || {};
    var book = currentBook() || {};
    var stats = book.stats || state.data.stats || {};
    var versions = state.data.versions || {};
    var books = availableBooks();

    var about = node("section", "info-block");
    about.appendChild(node("h3", null, "Sobre esta edición"));
    about.appendChild(node("p", null, meta.note || "Edición en borrador."));
    if (books.length > 1) {
      about.appendChild(node(
        "p",
        "info-note",
        "Libro seleccionado: " + (book.label || ("Libro " + book.book)) +
        ". Libros disponibles: " + books.map(function (item) {
          return item.label || ("Libro " + item.book);
        }).join(", ") + "."
      ));
    }
    var counts = [];
    counts.push((versions.PUA && versions.PUA.label ? versions.PUA.label : "Puyol") +
      ": " + ((stats.PUA && stats.PUA.entries) || 0) + " variantes ancladas");
    counts.push((versions.HIR && versions.HIR.label ? versions.HIR.label : "Hirsche") +
      ": " + ((stats.HIR && stats.HIR.entries) || 0) + " variantes ancladas");
    about.appendChild(node("p", "info-note", counts.join(" · ") +
      ". Total de variantes PUV: " + (stats.total_variants || 0) +
      "; las que no tienen lema localizable no se subrayan."));
    if (!stats.total_variants) {
      about.appendChild(node(
        "p",
        "info-note",
        "Este libro aún no tiene variantes PUV extraídas; el texto se muestra sin aparato."
      ));
    }
    about.appendChild(node("p", "info-note",
      "En Puyol se muestra primero Kempensis (s2) cuando consta; en Hirsche, Aronensis (a1). " +
      "Pasa el cursor sobre una palabra subrayada para ver su aparato crítico."));
    container.appendChild(about);

    var versionsBlock = node("section", "info-block");
    versionsBlock.appendChild(node("h3", null, "Versiones del texto"));
    var versionList = node("ul");
    ["PUA", "HIR"].forEach(function (key) {
      var info = versions[key] || {};
      var item = node("li");
      item.appendChild(node("span", "source-id", key));
      item.appendChild(document.createTextNode(info.label || key));
      versionList.appendChild(item);
    });
    versionsBlock.appendChild(versionList);
    container.appendChild(versionsBlock);

    if (state.status && Array.isArray(state.status.sources)) {
      var sourcesBlock = node("section", "info-block");
      sourcesBlock.appendChild(node("h3", null, "Fuentes"));
      var sourceList = node("ul");
      state.status.sources.forEach(function (source) {
        var item = node("li");
        item.appendChild(node("span", "source-id", source.source_id || ""));
        item.appendChild(document.createTextNode(sourceCitation(source)));
        sourceList.appendChild(item);
      });
      sourcesBlock.appendChild(sourceList);
      container.appendChild(sourcesBlock);
    }

    var witnesses = state.data.witnesses || [];
    var witnessesBlock = node("section", "info-block");
    witnessesBlock.appendChild(node("h3", null,
      "Testigos (" + witnesses.length + ")"));
    var filter = node("input", "witness-filter");
    filter.type = "search";
    filter.placeholder = "Filtrar sigla o nombre…";
    filter.setAttribute("aria-label", "Filtrar testigos");
    witnessesBlock.appendChild(filter);
    var witnessList = node("div", "witness-list");
    witnesses.forEach(function (witness) {
      var sigla = (witness.sigla && witness.sigla.length)
        ? witness.sigla.join(", ")
        : (witness.siglum || witness.witness_id || "—");
      var name = witness.name || "";
      var editorial = witness.editorial_name || "";
      var details = node("details", "witness-item");
      details.dataset.search = [
        sigla,
        name,
        editorial,
        witness.witness_id,
      ].filter(Boolean).join(" ").toLowerCase();
      var summary = node("summary");
      summary.appendChild(node("span", "witness-siglum", sigla));
      if (name) {
        summary.appendChild(node("span", "witness-name", name));
      }
      if (editorial && editorial !== name) {
        summary.appendChild(node("span", "witness-editorial", "· " + editorial));
      }
      details.appendChild(summary);
      details.appendChild(node(
        "p",
        "witness-description",
        witness.brief_description || "Sin descripción disponible."
      ));
      witnessList.appendChild(details);
    });
    witnessesBlock.appendChild(witnessList);
    witnessesBlock.appendChild(node(
      "p",
      "info-note",
      "Descripciones breves tomadas de los datos observados en PUV y en config/witnesses.yaml; pendientes de verificación humana."
    ));
    container.appendChild(witnessesBlock);

    filter.addEventListener("input", function () {
      var query = filter.value.trim().toLowerCase();
      witnessList.querySelectorAll(".witness-item").forEach(function (item) {
        item.hidden = Boolean(query) &&
          (item.dataset.search || "").indexOf(query) < 0;
      });
    });

    var project = node("section", "info-block");
    project.appendChild(node("h3", null, "Proyecto"));
    var repo = state.status && state.status.site && state.status.site.repository_url;
    var paragraph = node("p");
    if (repo) {
      var link = node("a", null, "Repositorio en GitHub");
      link.href = repo;
      link.rel = "noopener";
      paragraph.appendChild(link);
      paragraph.appendChild(document.createTextNode(" · "));
    }
    var license = state.status && state.status.site && state.status.site.license;
    paragraph.appendChild(document.createTextNode(
      (license && license.content ? license.content : "CC BY 4.0") +
      " · Código " + ((license && license.code) || "MIT")
    ));
    project.appendChild(paragraph);
    project.appendChild(node(
      "p",
      "info-note",
      "Edición filológica digital de De Imitatione Christi. Borrador mecánico sin revisión humana publicada."
    ));
    container.appendChild(project);
  }

  function setInfoOpen(open) {
    var panel = el("info-panel");
    var backdrop = el("info-backdrop");
    var toggle = el("info-toggle");
    if (!panel || !backdrop || !toggle) { return; }
    panel.hidden = !open;
    backdrop.hidden = !open;
    toggle.setAttribute("aria-expanded", open ? "true" : "false");
    document.body.classList.toggle("info-open", open);
    if (open) {
      buildInfoContent();
      var close = el("info-close");
      if (close) { close.focus(); }
    }
  }

  // -------------------------------------------------------------------------
  // Inicialización
  // -------------------------------------------------------------------------

  function bindControls() {
    document.querySelectorAll(".version-button").forEach(function (button) {
      button.addEventListener("click", function () {
        var version = button.dataset.version;
        if (!version || version === state.version) { return; }
        state.version = version;
        document.querySelectorAll(".version-button").forEach(function (other) {
          var active = other.dataset.version === version;
          other.classList.toggle("is-active", active);
          other.setAttribute("aria-pressed", active ? "true" : "false");
        });
        hidePopover();
        buildToc();
        render();
      });
    });
    var bookSelect = el("book-select");
    if (bookSelect) {
      bookSelect.addEventListener("change", function () {
        state.book = Number(bookSelect.value) || 1;
        state.chapter = 1;
        hidePopover();
        buildToc();
        render();
        window.scrollTo(0, 0);
      });
    }
    var infoToggle = el("info-toggle");
    if (infoToggle) {
      infoToggle.addEventListener("click", function () {
        var panel = el("info-panel");
        setInfoOpen(Boolean(panel && panel.hidden));
      });
    }
    var infoClose = el("info-close");
    if (infoClose) {
      infoClose.addEventListener("click", function () { setInfoOpen(false); });
    }
    var backdrop = el("info-backdrop");
    if (backdrop) {
      backdrop.addEventListener("click", function () { setInfoOpen(false); });
    }
    var popover = el("apparatus-popover");
    if (popover) {
      popover.addEventListener("mouseenter", cancelPopoverHide);
      popover.addEventListener("mouseleave", schedulePopoverHide);
    }
    document.addEventListener("click", function (ev) {
      var current = el("apparatus-popover");
      if (!current || current.hidden) { return; }
      if (current.contains(ev.target)) { return; }
      if (ev.target && ev.target.closest && ev.target.closest(".variant-mark")) { return; }
      hidePopover();
    });
    document.addEventListener("keydown", function (ev) {
      if (ev.key !== "Escape") { return; }
      hidePopover();
      var panel = el("info-panel");
      if (panel && !panel.hidden) { setInfoOpen(false); }
    });
    window.addEventListener("scroll", hidePopover, { passive: true });
    window.addEventListener("resize", hidePopover);
    window.addEventListener("hashchange", function () {
      parseHash();
      if (!state.data) { return; }
      var books = availableBooks();
      if (books.length && !books.some(function (item) {
        return Number(item.book) === Number(state.book);
      })) {
        state.book = Number(books[0].book) || 1;
      }
      document.querySelectorAll(".version-button").forEach(function (button) {
        var active = button.dataset.version === state.version;
        button.classList.toggle("is-active", active);
        button.setAttribute("aria-pressed", active ? "true" : "false");
      });
      buildToc();
      render();
    });
  }

  function init() {
    bindControls();
    parseHash();
    var requests = [
      fetch("data/reader.json").then(function (response) {
        if (!response.ok) { throw new Error("HTTP " + response.status); }
        return response.json();
      }),
      fetch("data/status.json").then(function (response) {
        return response.ok ? response.json() : null;
      }).catch(function () { return null; }),
    ];
    Promise.all(requests).then(function (results) {
      state.data = results[0];
      state.status = results[1];
      var books = availableBooks();
      if (!state.data || !books.length || !books.some(function (item) {
        return item.chapters && item.chapters.length;
      })) {
        var reader = el("reader");
        if (reader) {
          reader.textContent = "";
          reader.appendChild(node("p", "error-state", "No hay datos del lector disponibles."));
        }
        return;
      }
      if (!books.some(function (item) {
        return Number(item.book) === Number(state.book);
      })) {
        state.book = Number(books[0].book) || 1;
      }
      if (!state.data.versions || !state.data.versions[state.version]) {
        state.version = "PUA";
      }
      document.querySelectorAll(".version-button").forEach(function (button) {
        var active = button.dataset.version === state.version;
        button.classList.toggle("is-active", active);
        button.setAttribute("aria-pressed", active ? "true" : "false");
      });
      buildToc();
      render();
    }).catch(function (err) {
      var reader = el("reader");
      if (reader) {
        reader.textContent = "";
        reader.appendChild(node("p", "error-state",
          "No se pudo cargar el lector: " + err.message));
      }
    });
  }

  init();
})();
