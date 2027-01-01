(function () {
  "use strict";

  var ROLE_LABELS = {
    main_text: "Texto principal",
    note: "Nota",
    page_number: "Número de página",
    heading: "Encabezado",
    other: "Otro / paratexto",
    excluded: "Excluido",
  };

  var REVIEW_LABELS = {
    unprocessed: "sin procesar",
    machine_processed: "procesado por máquina",
    machine_checked: "comprobado por máquina",
    needs_review: "pendiente de revisión",
    human_reviewed: "revisado por humano",
    human_verified: "verificado por humano",
    approved: "aprobado",
    superseded: "sustituido",
    disputed: "en disputa",
  };

  var state = {
    books: [],
    book: 1,
    chapters: [],
    chapterNumber: null,
    chapter: null,
    mode: "hir",
    selectedId: null,
    onlyMain: false,
    viewer: {
      mode: "page",
      itemId: null,
      pages: [],
      index: 0,
      zoom: 1,
      fit: true,
      highlights: [],
    },
    mskInfo: null,
    mskPage: 31,
    drag: null,
    witnesses: [],
    witnessById: {},
    edition: {
      source: "PUA",
      data: null,
      chapter: null,
      loading: false,
      error: null,
      entryById: {},
      popoverAnchor: null,
    },
    anchors: {
      data: null,
      book: null,
      priority: "",
      status: "open",
    },
  };

  var editionPopoverTimer = null;
  var witnessPopoverTimer = null;
  var witnessPopoverAnchor = null;

  function el(id) { return document.getElementById(id); }

  function workbenchUrl(suffix) {
    return "/api/workbench/book" + encodeURIComponent(state.book) + "/" + suffix;
  }

  function currentBookInfo() {
    return state.books.find(function (item) {
      return Number(item.book) === Number(state.book);
    }) || null;
  }

  function api(url, options) {
    options = options || {};
    var init = {
      method: options.method || "GET",
      headers: Object.assign({}, options.headers || {}),
    };
    if (options.body !== undefined) {
      init.headers["Content-Type"] = "application/json";
      init.body = JSON.stringify(options.body);
    }
    return fetch(url, init).then(function (res) {
      return res.json().catch(function () { return {}; }).then(function (data) {
        if (!res.ok) { throw new Error(data.error || ("HTTP " + res.status)); }
        return data;
      });
    });
  }

  function textNode(tag, className, text) {
    var node = document.createElement(tag);
    if (className) { node.className = className; }
    if (text !== undefined && text !== null) { node.textContent = text; }
    return node;
  }

  function autoGrow(textarea, allowShrink) {
    if (!textarea) { return; }
    if (allowShrink) {
      textarea.style.height = "auto";
      textarea.style.height = Math.max(textarea.scrollHeight, 34) + "px";
      textarea.scrollTop = 0;
      return;
    }
    // Mientras se escribe, no colapsar la altura: un colapso provisional
    // hace que el navegador ajuste el scroll interno de la lista y deje la
    // línea del cursor abajo del todo.
    var current = textarea.getBoundingClientRect().height;
    var needed = textarea.scrollHeight;
    if (needed > current + 1) {
      textarea.style.height = Math.ceil(needed) + "px";
    }
    textarea.scrollTop = 0;
  }

  function setSaveStatus(text, kind) {
    var chip = el("save-status");
    chip.textContent = text;
    chip.classList.remove("ok", "err");
    if (kind) { chip.classList.add(kind); }
  }

  function updateLayerStatus() {
    var chapter = state.chapter;
    if (!chapter || !chapter.editing) { return; }
    var editing = chapter.editing;
    var edited = chapter.counts ? chapter.counts.edited : 0;
    el("layer-status").textContent =
      "Capa local: " + editing.events_count + " evento(s) · " +
      edited + " elemento(s) editado(s) · " + editing.events_file;
  }

  function modeItems(mode) {
    var chapter = state.chapter;
    if (!chapter) { return []; }
    if (mode === "hir") { return chapter.hir_fragments || []; }
    if (mode === "pua") { return chapter.pua_fragments || []; }
    if (mode === "notes") { return chapter.notes || []; }
    if (mode === "variants") { return chapter.variants || []; }
    if (mode === "edition") { return []; }
    return [];
  }

  function visibleItems() {
    var items = modeItems(state.mode);
    if (state.onlyMain && (state.mode === "hir" || state.mode === "pua")) {
      return items.filter(function (item) { return item.role === "main_text"; });
    }
    return items;
  }

  function findItemById(id) {
    if (!state.chapter || !id) { return null; }
    var keys = ["hir_fragments", "pua_fragments", "notes", "variants"];
    for (var k = 0; k < keys.length; k += 1) {
      var found = (state.chapter[keys[k]] || []).find(function (item) {
        return (item.id || item.variant_id) === id;
      });
      if (found) { return found; }
    }
    return null;
  }

  function groupForItem(item) {
    var prefix = state.chapter && state.chapter.prefix;
    if (!prefix) { return { group: "", ids: [] }; }
    if (item.target_type === "variant") {
      return {
        group: "variants:" + prefix,
        ids: (state.chapter.variants || []).map(function (x) { return x.id; }),
      };
    }
    if (item.target_type === "note") {
      return {
        group: "notes:" + prefix,
        ids: (state.chapter.notes || []).map(function (x) { return x.id; }),
      };
    }
    if (state.mode === "pua" || item.source_id === "PUA") {
      return {
        group: "pua:" + prefix,
        ids: (state.chapter.pua_fragments || []).map(function (x) { return x.id; }),
      };
    }
    return {
      group: "hir:" + prefix,
      ids: (state.chapter.hir_fragments || []).map(function (x) { return x.id; }),
    };
  }

  function puaVerseText(item) {
    if (item.verse_range && item.verse_range.length === 2 && item.verse_range[0] !== item.verse_range[1]) {
      return item.verse_range[0] + "–" + item.verse_range[1];
    }
    if (item.verse_effective !== null && item.verse_effective !== undefined) {
      return String(item.verse_effective);
    }
    if (item.verse !== null && item.verse !== undefined) {
      return String(item.verse);
    }
    return "—";
  }

  function itemLabel(item) {
    if (item.target_type === "variant") {
      var extra = item.entry_number && item.entry_number !== "—" ? " · entrada " + item.entry_number : "";
      return "PUV · " + item.variant_id + extra;
    }
    if (item.target_type === "note") {
      return item.label || item.id;
    }
    if (item.kind === "pua_fragment") {
      return "PUA · v. " + puaVerseText(item) + (item.verse_inferred ? " (inferido)" : "") +
        " · fragmento " + item.seq + (item.section_marker ? " · sección " + item.section_marker : "");
    }
    if (item.kind === "hir_fragment") {
      return "HIR · sección " + (item.section_marker || "—") +
        " · fragmento " + item.row_number;
    }
    return "HIR · " + item.passage_id + (item.section_marker ? " · sección " + item.section_marker : "");
  }

  function itemMeta(item) {
    var bits = [];
    if (item.target_type === "variant") {
      bits.push(item.passage_id);
      if (item.printed_page) { bits.push("PUV p. impresa " + item.printed_page); }
      if (item.pdf_page) { bits.push("PDF " + item.pdf_page); }
    } else {
      if (item.kind === "hir_fragment" && item.passage_id) { bits.push(item.passage_id); }
      if (item.pages && item.pages.length) { bits.push("PDF " + item.pages.join(", ")); }
      if (item.target_type === "note" && item.anchor) { bits.push("junto a: " + item.anchor); }
      if (item.target_type === "note" && item.passage_id) { bits.push(item.passage_id); }
    }
    return bits.join(" · ");
  }

  function addBadge(container, className, text) {
    container.appendChild(textNode("span", "badge " + (className || ""), text));
  }

  function witnessInfo(witnessId) {
    return state.witnessById[witnessId] || { siglum: witnessId, name: "", editorial_name: "" };
  }

  function witnessDisplay(witnessId) {
    var info = witnessInfo(witnessId);
    return info.siglum || witnessId;
  }

  function witnessTitle(witnessId) {
    var info = witnessInfo(witnessId);
    var bits = [witnessId];
    if (info.siglum) { bits.unshift("sigla " + info.siglum); }
    if (info.editorial_name) { bits.push(info.editorial_name); }
    if (info.name) { bits.push(info.name); }
    return bits.join(" · ");
  }

  function setMode(mode) {
    state.mode = mode;
    document.querySelectorAll(".mode-tab").forEach(function (button) {
      var active = button.dataset.mode === mode;
      button.classList.toggle("active", active);
      button.setAttribute("aria-selected", String(active));
    });
    var workbench = document.querySelector(".workbench");
    if (workbench) { workbench.classList.toggle("edition-mode", mode === "edition"); }
    var onlyMainLabel = el("only-main") ? el("only-main").parentElement : null;
    if (onlyMainLabel) { onlyMainLabel.style.visibility = (mode === "edition" || mode === "anchors") ? "hidden" : ""; }
    var anchorControls = el("anchor-controls");
    if (anchorControls) { anchorControls.hidden = mode !== "anchors"; }
    var legend = el("witness-legend");
    if (legend) { legend.hidden = mode !== "edition"; }
    hideEditionPopover();
    if (mode !== "edition") { hideWitnessPopover(); }
    state.selectedId = null;
    state.viewer.itemId = null;
    renderChapterHeader();
    if (mode === "anchors") {
      renderList();
      clearViewer("Selecciona una propuesta para abrir sus páginas PUV/PUA.");
      loadAnchors(false);
      return;
    }
    if (mode === "edition") {
      renderList();
      var editionList = el("item-list");
      if (editionList) { editionList.scrollTop = 0; }
      clearViewer("Pasa el cursor sobre una palabra subrayada para ver su aparato; pulsa una variante para abrir su página PUV.");
      loadEdition(true);
      return;
    }
    renderList();
    var items = visibleItems();
    if (items.length) {
      state.selectedId = items[0].id;
      updateActiveCards();
      state.viewer.itemId = items[0].id;
      showViewerForItem(items[0]);
    } else {
      clearViewer("No hay elementos en esta vista.");
    }
  }

  function updateActiveCards() {
    document.querySelectorAll(".item-card").forEach(function (card) {
      card.classList.toggle("active", card.dataset.id === state.selectedId);
    });
  }

  function selectItem(id, options) {
    options = options || {};
    var item = findItemById(id);
    if (!item) { return; }
    var changed = state.selectedId !== id;
    state.selectedId = id;
    updateActiveCards();
    if (!options.silent && (changed || state.viewer.itemId !== id)) {
      state.viewer.itemId = id;
      showViewerForItem(item);
    }
  }

  function renderChapterHeader() {
    if (state.mode === "anchors") {
      var bookInfo = currentBookInfo();
      var proposals = state.anchors.data || [];
      var p1 = proposals.filter(function (item) { return item.priority === "P1"; }).length;
      var p2 = proposals.filter(function (item) { return item.priority === "P2"; }).length;
      var p3 = proposals.filter(function (item) { return item.priority === "P3"; }).length;
      var decided = proposals.filter(function (item) { return item.decision; }).length;
      el("chapter-title").textContent = "Anclaje PUV" + (bookInfo ? " · " + bookInfo.label : "");
      el("chapter-meta").textContent =
        proposals.length + " propuestas · P1 " + p1 + " · P2 " + p2 + " · P3 " + p3 +
        " · " + decided + " con decisión · propuestas mecánicas pendientes de verificación humana";
      var countAnchors = el("count-anchors");
      if (countAnchors) { countAnchors.textContent = "(" + proposals.length + ")"; }
      el("mode-hint").textContent = state.anchors.data === null
        ? "Cargando propuestas…"
        : "Filtra por prioridad o estado; abre las páginas y registra tu decisión en la capa local";
      return;
    }
    var chapter = state.chapter;
    if (!chapter) { return; }
    var title = chapter.hir_title || chapter.pua_title || "";
    el("chapter-title").textContent = "Cap. " + chapter.chapter + (title ? " · " + title : "");
    var counts = chapter.counts || {};
    var hirSummary = (counts.hir_fragments || 0) + " fragmentos HIR";
    if ((chapter.hir_sections || []).length) {
      hirSummary += " (" + chapter.hir_sections.length + " secciones)";
    }
    el("chapter-meta").textContent =
      hirSummary + " · " +
      (counts.pua_fragments || 0) + " fragmentos PUA · " +
      (counts.notes || 0) + " notas · " +
      (counts.variants || 0) + " variantes PUV · " +
      "borrador mecánico, revisión humana pendiente";
    el("count-hir").textContent = "(" + (counts.hir_fragments || 0) + ")";
    el("count-pua").textContent = "(" + (counts.pua_fragments || 0) + ")";
    el("count-variants").textContent = "(" + (counts.variants || 0) + ")";
    el("count-notes").textContent = "(" + (counts.notes || 0) + ")";
    el("mode-hint").textContent =
      state.mode === "variants"
        ? "Agrupadas por versículo de Puyol (texto no editable); edita lema y lecturas"
        : state.mode === "edition"
          ? "Puyol · Aronensis · capítulo por secciones y aparato crítico derivados (borrador)"
          : "Edita el texto; clic para ver la página";
    updateLayerStatus();
  }

  function loadAnchors(force) {
    if (!force && state.anchors.data && state.anchors.book === state.book) {
      return Promise.resolve(state.anchors.data);
    }
    state.anchors.data = null;
    state.anchors.book = state.book;
    renderChapterHeader();
    return api(workbenchUrl("anchors"))
      .then(function (data) {
        if (state.anchors.book !== state.book) { return []; }
        state.anchors.data = data.proposals || [];
        if (state.mode === "anchors") { renderChapterHeader(); renderList(); }
        return state.anchors.data;
      })
      .catch(function (err) {
        state.anchors.data = [];
        setSaveStatus("Error al cargar propuestas de anclaje: " + err.message, "err");
        if (state.mode === "anchors") { renderChapterHeader(); renderList(); }
        return [];
      });
  }

  function showAnchorPages(proposal, startIndex) {
    var pages = proposal.page_links || [];
    if (!pages.length) {
      clearViewer("Esta propuesta no tiene páginas enlazadas.");
      return;
    }
    state.viewer.mode = "page";
    state.viewer.itemId = "anchor:" + proposal.proposal_id;
    state.viewer.pages = pages;
    state.viewer.index = Math.max(0, Math.min(pages.length - 1, Number(startIndex) || 0));
    state.viewer.zoom = 1;
    state.viewer.fit = true;
    el("btn-msk").setAttribute("aria-pressed", "false");
    el("msk-viewer").hidden = true;
    el("msk-wrap").hidden = true;
    el("msk-image").hidden = true;
    el("msk-image").removeAttribute("src");
    el("msk-chapter-note").hidden = true;
    state.viewer.highlights = [];
    var ref = proposal.mechanical_reference || {};
    el("viewer-title").textContent = "Anclaje " + proposal.variant_id;
    el("viewer-meta").textContent =
      "Ref. mecánica cap. " + (ref.chapter !== null && ref.chapter !== undefined ? ref.chapter : "-") +
      ", v. " + (ref.verse !== null && ref.verse !== undefined ? ref.verse : "-") +
      " · propuesta " + (proposal.proposal.proposed_chapter != null ? proposal.proposal.proposed_chapter : "-") +
      ", v. " + (proposal.proposal.proposed_verse != null ? proposal.proposal.proposed_verse : "-") +
      " (" + (proposal.proposal.confidence || "-") + ")";
    el("viewer-note").textContent =
      "Páginas PUV/PUA de la propuesta mecánica; usa las pestañas y el zoom para contrastar. Originales intactos.";
    loadViewerPage(state.viewer.index);
  }

  function saveAnchorDecision(proposal, action, note, savedNode) {
    setSaveStatus("Guardando decisión de anclaje…", "");
    return api(workbenchUrl("anchors/" + encodeURIComponent(proposal.proposal_id) + "/decision"), {
      method: "POST",
      body: { action: action, note: note || "", reviewer: "local" },
    }).then(function (result) {
      proposal.decision = result.decision || proposal.decision;
      setSaveStatus("Decisión guardada en la capa local", "ok");
      if (savedNode) { savedNode.textContent = "guardado"; savedNode.className = "saved-state ok"; }
      renderChapterHeader();
      renderList();
      return result;
    }).catch(function (err) {
      setSaveStatus("Error al guardar decisión: " + err.message, "err");
      throw err;
    });
  }

  function renderAnchors(container) {
    if (state.anchors.data === null) {
      container.appendChild(textNode("p", "empty-list", "Cargando propuestas…"));
      return;
    }
    var priorityFilter = state.anchors.priority || "";
    var statusFilter = state.anchors.status || "open";
    var items = state.anchors.data.filter(function (item) {
      if (priorityFilter && item.priority !== priorityFilter) { return false; }
      var action = item.decision ? item.decision.action : null;
      if (statusFilter === "all") { return true; }
      if (statusFilter === "open") { return !action; }
      return action === statusFilter;
    });
    if (!items.length) {
      container.appendChild(textNode("p", "empty-list", "No hay propuestas con estos filtros."));
      return;
    }
    items.forEach(function (proposal) {
      var card = textNode("article", "item-card anchor-card");
      card.dataset.id = proposal.proposal_id;
      var head = textNode("div", "anchor-head");
      head.appendChild(textNode("span", "anchor-id", proposal.variant_id));
      head.appendChild(textNode("span", "badge priority-" + String(proposal.priority || "").toLowerCase(), proposal.priority || "-"));
      (proposal.flags || []).forEach(function (flag) {
        head.appendChild(textNode("span", "badge", flag));
      });
      if (proposal.decision) {
        head.appendChild(textNode(
          "span",
          "badge badge-" + proposal.decision.action,
          "decisión: " + proposal.decision.action
        ));
      }
      card.appendChild(head);

      var ref = proposal.mechanical_reference || {};
      var prop = proposal.proposal || {};
      var meta = textNode("div", "item-meta");
      meta.appendChild(textNode("span", null,
        "Ref. mecánica: cap. " + (ref.chapter != null ? ref.chapter : "-") +
        " · v. " + (ref.verse != null ? ref.verse : "-")
      ));
      meta.appendChild(textNode("span", null,
        "→ propuesta: cap. " + (prop.proposed_chapter != null ? prop.proposed_chapter : "-") +
        " · v. " + (prop.proposed_verse != null ? prop.proposed_verse : "-") +
        (prop.proposed_passage_id ? " · " + prop.proposed_passage_id : "") +
        " · " + (prop.status || "-") + " (" + (prop.confidence || "-") + ")"
      ));
      card.appendChild(meta);
      if (prop.matched_text) {
        card.appendChild(textNode("p", "anchor-quote", "«" + prop.matched_text + "»"));
      }
      if (proposal.evidence_excerpt) {
        card.appendChild(textNode("p", "anchor-evidence", proposal.evidence_excerpt));
      }
      var validation = proposal.validation || {};
      var valBits = [
        "cita literal: " + (validation.matched_text_literal_in_verse ? "sí" : "no"),
        "normalizada: " + (validation.matched_text_in_verse_normalized ? "sí" : "no"),
        "solapamiento: " + ((validation.overlap_with_variant_terms || []).join(", ") || "ninguno"),
      ];
      card.appendChild(textNode("p", "anchor-validation", valBits.join(" · ")));

      var actions = textNode("div", "anchor-actions");
      (proposal.page_links || []).forEach(function (page, index) {
        var pageButton = textNode("button", null, page.label || ("PDF " + page.pdf_page));
        pageButton.type = "button";
        if (!page.image_url) { pageButton.disabled = true; }
        pageButton.addEventListener("click", function (ev) {
          ev.stopPropagation();
          showAnchorPages(proposal, index);
        });
        actions.appendChild(pageButton);
      });
      var noteInput = document.createElement("input");
      noteInput.type = "text";
      noteInput.className = "anchor-note";
      noteInput.placeholder = "Nota de revisión (opcional)";
      noteInput.value = proposal.decision && proposal.decision.note ? proposal.decision.note : "";
      actions.appendChild(noteInput);
      var saved = textNode("span", "saved-state", "");
      [
        ["accept", "Aceptar"],
        ["defer", "Diferir"],
        ["reject", "Rechazar"],
        ["note", "Guardar nota"],
      ].forEach(function (pair) {
        var action = pair[0];
        var label = pair[1];
        var button = textNode("button", null, label);
        button.type = "button";
        if (proposal.decision && proposal.decision.action === action) {
          button.classList.add("active");
        }
        button.addEventListener("click", function (ev) {
          ev.stopPropagation();
          saveAnchorDecision(proposal, action, noteInput.value, saved).catch(function () {});
        });
        actions.appendChild(button);
      });
      actions.appendChild(saved);
      card.appendChild(actions);
      card.addEventListener("click", function (ev) {
        if (ev.target && ev.target.closest && ev.target.closest("button, input, textarea, select")) { return; }
        showAnchorPages(proposal, 0);
      });
      container.appendChild(card);
    });
  }

  function renderList() {
    var container = el("item-list");
    container.textContent = "";
    if (state.mode === "anchors") {
      renderAnchors(container);
      return;
    }
    if (state.mode === "edition") {
      renderEdition(container);
      return;
    }
    var items = visibleItems();
    if (!items.length) {
      var message = state.mode === "variants"
        ? "No hay variantes PUV activas para este capítulo."
        : state.mode === "notes"
          ? "No hay notas para este capítulo."
          : "No hay elementos que mostrar con el filtro actual.";
      container.appendChild(textNode("p", "empty-list", message));
      return;
    }
    if (state.mode === "variants") {
      renderVariantGroups(container);
    } else if (state.mode === "hir" && (state.chapter.hir_sections || []).length) {
      renderHirSections(container);
    } else {
      items.forEach(function (item) {
        container.appendChild(
          item.target_type === "variant" ? buildVariantCard(item) : buildFragmentCard(item)
        );
      });
    }
    container.querySelectorAll("textarea").forEach(function (textarea) {
      autoGrow(textarea, true);
    });
  }

  function renderHirSections(container) {
    (state.chapter.hir_sections || []).forEach(function (section) {
      var group = textNode("section", "hir-section-group");
      var head = textNode("div", "hir-section-head");
      head.appendChild(textNode(
        "div",
        "hir-section-title",
        section.label || ("Sección " + (section.section_marker || "—"))
      ));
      var metaBits = [];
      if (section.passage_id) { metaBits.push(section.passage_id); }
      metaBits.push((section.fragment_ids || []).length + " fragmento(s)");
      if (section.pages && section.pages.length) {
        metaBits.push("PDF " + section.pages.join(", "));
      }
      head.appendChild(textNode("div", "hir-section-meta", metaBits.join(" · ")));
      group.appendChild(head);
      var cards = textNode("div", "hir-section-cards");
      (section.fragment_ids || []).forEach(function (fragmentId) {
        var item = findItemById(fragmentId);
        if (!item) { return; }
        cards.appendChild(buildFragmentCard(item));
      });
      if (!cards.children.length) {
        cards.appendChild(textNode("p", "empty-verse", "Sin fragmentos en esta sección."));
      }
      group.appendChild(cards);
      container.appendChild(group);
    });
  }

  function renderVariantGroups(container) {
    var groups = state.chapter.variant_groups || [];
    if (!groups.length) {
      visibleItems().forEach(function (item) {
        container.appendChild(buildVariantCard(item));
      });
      return;
    }
    groups.forEach(function (group) {
      var section = textNode("section", "variant-verse-group verse-group-" + (group.kind || "verse"));
      var head = textNode("div", "verse-head");
      var title = textNode("div", "verse-title", group.label || (group.verse ? "v. " + group.verse : "Versículo"));
      head.appendChild(title);
      if (group.inferred) {
        var badge = textNode("span", "badge verse-inferred-badge", "número inferido");
        if (group.inferred_reason) {
          badge.title = group.inferred_reason;
        }
        head.appendChild(badge);
      }
      if (group.kind === "verse") {
        head.appendChild(textNode("span", "verse-source", "Puyol · texto no editable"));
      }
      section.appendChild(head);
      var textBlock = textNode("div", "verse-text", group.text || "");
      if (!group.has_text) {
        textBlock.className += " verse-missing";
        textBlock.textContent = group.kind === "title"
          ? "(sin título localizado)"
          : "Texto de Puyol no localizado en la segmentación actual para este versículo (revisar OCR/segmentación).";
      }
      section.appendChild(textBlock);

      var cards = textNode("div", "variant-group-cards");
      var variantIds = group.variant_ids || [];
      var count = 0;
      variantIds.forEach(function (variantId) {
        var variant = findItemById(variantId);
        if (!variant) { return; }
        cards.appendChild(buildVariantCard(variant));
        count += 1;
      });
      if (!count) {
        cards.appendChild(textNode(
          "p",
          "empty-verse",
          group.kind === "title"
            ? "Sin variantes de título localizadas para este capítulo."
            : "Sin variantes PUV en este versículo."
        ));
      }
      section.appendChild(cards);
      container.appendChild(section);
    });
  }

  function cancelEditionPopoverHide() {
    if (editionPopoverTimer) {
      clearTimeout(editionPopoverTimer);
      editionPopoverTimer = null;
    }
  }

  function hideEditionPopover() {
    cancelEditionPopoverHide();
    var popover = el("edition-popover");
    if (popover) {
      popover.hidden = true;
      popover.textContent = "";
    }
    state.edition.popoverAnchor = null;
  }

  function scheduleHideEditionPopover() {
    cancelEditionPopoverHide();
    editionPopoverTimer = setTimeout(hideEditionPopover, 200);
  }

  function positionEditionPopover(anchor) {
    var popover = el("edition-popover");
    if (!popover || popover.hidden) { return; }
    var rect = anchor.getBoundingClientRect();
    var margin = 8;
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

  function buildEditionPopoverEntry(entry) {
    var block = document.createElement("div");
    block.className = "edition-popover-entry";
    block.tabIndex = 0;
    block.setAttribute("role", "button");
    block.title = "Abrir variante y página PUV";
    var apparatus = textNode("div", "popover-apparatus");
    apparatus.appendChild(textNode("span", "apparatus-label", entry.label || "s. l."));
    apparatus.appendChild(document.createTextNode(" "));
    apparatus.appendChild(textNode(
      "span",
      "apparatus-lemma",
      (entry.lemma || "(sin lema)") + "]"
    ));
    apparatus.appendChild(document.createTextNode(" "));
    apparatus.appendChild(textNode(
      "span",
      "apparatus-readings",
      entry.readings_text || ""
    ));
    block.appendChild(apparatus);
    if (entry.commentary) {
      block.appendChild(textNode(
        "div",
        "popover-commentary",
        " | " + entry.commentary
      ));
    }
    var metaBits = ["PUV"];
    if (entry.printed_page) { metaBits.push("p. impresa " + entry.printed_page); }
    if (entry.pdf_page) { metaBits.push("PDF " + entry.pdf_page); }
    if (entry.entry_number && entry.entry_number !== "—") {
      metaBits.push("entrada " + entry.entry_number);
    }
    if (entry.edited) { metaBits.push("editado"); }
    block.appendChild(textNode("div", "popover-meta", metaBits.join(" · ")));
    function open(ev) {
      ev.stopPropagation();
      hideEditionPopover();
      openEditionVariant(entry.variant_id, null);
    }
    block.addEventListener("click", open);
    block.addEventListener("keydown", function (ev) {
      if (ev.key === "Enter" || ev.key === " ") {
        ev.preventDefault();
        open(ev);
      }
    });
    return block;
  }

  function showEditionPopover(anchor) {
    var ids = String(anchor.dataset.variantIds || "")
      .split(",")
      .filter(Boolean);
    if (!ids.length) { return; }
    var popover = el("edition-popover");
    if (!popover) { return; }
    cancelEditionPopoverHide();
    popover.textContent = "";
    var header = textNode("div", "popover-head");
    header.appendChild(textNode(
      "strong",
      null,
      ids.length > 1
        ? "Aparato crítico · " + ids.length + " variantes"
        : "Aparato crítico"
    ));
    header.appendChild(textNode("span", "popover-close", "Esc"));
    popover.appendChild(header);
    var added = 0;
    ids.forEach(function (id) {
      var entry = state.edition.entryById[id];
      if (!entry) { return; }
      popover.appendChild(buildEditionPopoverEntry(entry));
      added += 1;
    });
    if (!added) {
      popover.hidden = true;
      return;
    }
    popover.hidden = false;
    popover.style.visibility = "hidden";
    positionEditionPopover(anchor);
    popover.style.visibility = "visible";
    state.edition.popoverAnchor = anchor;
  }

  function buildEditionLine(line) {
    var row = textNode(
      "div",
      "edition-line" + (line.verse_start ? " verse-start" : "")
    );
    row.dataset.line = String(line.line_number);
    row.appendChild(textNode("span", "edition-line-no", String(line.line_number)));
    var textSpan = textNode("span", "edition-line-text");
    var text = line.text || "";
    var marks = (line.marks || []).slice().sort(function (left, right) {
      return Number(left.start) - Number(right.start);
    });
    var cursor = 0;
    marks.forEach(function (mark) {
      var start = Math.max(cursor, Math.min(text.length, Number(mark.start) || 0));
      var end = Math.max(start, Math.min(text.length, Number(mark.end) || 0));
      if (start > cursor) {
        textSpan.appendChild(document.createTextNode(text.slice(cursor, start)));
      }
      if (end > start) {
        var markEl = textNode("span", "edition-mark", text.slice(start, end));
        markEl.tabIndex = 0;
        markEl.setAttribute("role", "button");
        markEl.dataset.variantIds = (mark.variant_ids || []).join(",");
        markEl.setAttribute("aria-label", "Ver aparato crítico");
        markEl.addEventListener("mouseenter", function () { showEditionPopover(markEl); });
        markEl.addEventListener("mouseleave", scheduleHideEditionPopover);
        markEl.addEventListener("focus", function () { showEditionPopover(markEl); });
        markEl.addEventListener("blur", scheduleHideEditionPopover);
        markEl.addEventListener("click", function (ev) {
          ev.stopPropagation();
          showEditionPopover(markEl);
        });
        markEl.addEventListener("keydown", function (ev) {
          if (ev.key === "Enter" || ev.key === " ") {
            ev.preventDefault();
            showEditionPopover(markEl);
          }
          if (ev.key === "Escape") { hideEditionPopover(); }
        });
        textSpan.appendChild(markEl);
      }
      cursor = Math.max(cursor, end);
    });
    if (cursor < text.length) {
      textSpan.appendChild(document.createTextNode(text.slice(cursor)));
    }
    row.appendChild(textSpan);
    if (line.verse_start) {
      row.title = "v. " + line.verse +
        (line.verse_inferred ? " (número inferido)" : "");
    }
    return row;
  }

  function loadEdition(force) {
    var chapterNumber = state.chapterNumber;
    if (!chapterNumber) { return Promise.resolve(null); }
    if (
      !force &&
      state.edition.data &&
      state.edition.chapter === chapterNumber
    ) {
      return Promise.resolve(state.edition.data);
    }
    state.edition.loading = true;
    state.edition.error = null;
    state.edition.chapter = chapterNumber;
    state.edition.data = null;
    if (state.mode === "edition") { renderList(); }
    var url = workbenchUrl("edition/" + encodeURIComponent(chapterNumber)) +
      "?source=" + encodeURIComponent(state.edition.source);
    return api(url)
      .then(function (data) {
        if (state.chapterNumber !== chapterNumber) { return data; }
        state.edition.data = data;
        state.edition.loading = false;
        state.edition.chapter = chapterNumber;
        if (state.mode === "edition") { renderList(); }
        return data;
      })
      .catch(function (err) {
        if (state.chapterNumber !== chapterNumber) { return null; }
        state.edition.loading = false;
        state.edition.error = err.message;
        state.edition.data = null;
        if (state.mode === "edition") {
          renderList();
          setSaveStatus("Error al cargar la edición: " + err.message, "err");
        }
        return null;
      });
  }

  function openEditionVariant(variantId, node) {
    var item = findItemById(variantId);
    if (!item) { return; }
    document.querySelectorAll(".edition-apparatus-entry.active").forEach(function (entry) {
      entry.classList.remove("active");
    });
    if (node) { node.classList.add("active"); }
    state.selectedId = variantId;
    state.viewer.itemId = null;
    showViewerForItem(item);
  }

  function buildEditionEntry(entry) {
    var li = document.createElement("div");
    var isAnchored = entry.anchor_status === "exact" || entry.anchor_status === "title";
    li.className = "edition-apparatus-entry" + (isAnchored ? "" : " approx");
    li.dataset.variantId = entry.variant_id || "";
    li.tabIndex = 0;
    li.setAttribute("role", "button");
    li.title = entry.anchor_note || "Ver variante y página PUV";
    li.appendChild(textNode("span", "apparatus-label", entry.label || "s. l."));
    li.appendChild(document.createTextNode(" "));
    li.appendChild(textNode(
      "span",
      "apparatus-lemma",
      (entry.lemma || "(sin lema)") + "]"
    ));
    li.appendChild(document.createTextNode(" "));
    li.appendChild(textNode("span", "apparatus-readings", entry.readings_text || ""));
    if (entry.commentary) {
      li.appendChild(textNode("span", "apparatus-sep", " | "));
      li.appendChild(textNode("span", "apparatus-commentary", entry.commentary));
    }
    if (!isAnchored) {
      li.appendChild(textNode("span", "apparatus-flag", " *"));
    }
    function open(ev) {
      ev.stopPropagation();
      openEditionVariant(entry.variant_id, li);
    }
    li.addEventListener("click", open);
    li.addEventListener("keydown", function (ev) {
      if (ev.key === "Enter" || ev.key === " ") {
        ev.preventDefault();
        open(ev);
      }
    });
    return li;
  }

  function renderEdition(container) {
    if (!state.chapter) { return; }
    var edition = state.edition;
    var toolbar = textNode("div", "edition-toolbar");
    var sourceLabel = document.createElement("label");
    sourceLabel.appendChild(document.createTextNode("Fuente "));
    var sourceSelect = document.createElement("select");
    sourceSelect.id = "edition-source";
    sourceSelect.setAttribute("aria-label", "Fuente de la edición");
    var puyolOption = document.createElement("option");
    puyolOption.value = "PUA";
    puyolOption.textContent = "Puyol · Aronensis";
    var hirscheOption = document.createElement("option");
    hirscheOption.value = "HIR";
    hirscheOption.textContent = "Hirsche (próximamente)";
    hirscheOption.disabled = true;
    sourceSelect.appendChild(puyolOption);
    sourceSelect.appendChild(hirscheOption);
    sourceSelect.value = edition.source || "PUA";
    sourceSelect.addEventListener("change", function () {
      edition.source = sourceSelect.value;
      loadEdition(true);
    });
    sourceLabel.appendChild(sourceSelect);
    toolbar.appendChild(sourceLabel);
    toolbar.appendChild(textNode(
      "span",
      "hint",
      "Capítulo por secciones, de corrido; pasa el cursor o pulsa sobre las palabras subrayadas"
    ));
    container.appendChild(toolbar);

    if (edition.loading && !edition.data) {
      container.appendChild(textNode("p", "empty-list", "Cargando edición…"));
      return;
    }
    if (edition.error) {
      container.appendChild(textNode(
        "p",
        "empty-list",
        "No se pudo cargar la edición: " + edition.error
      ));
      return;
    }
    if (!edition.data || edition.chapter !== state.chapterNumber) {
      container.appendChild(textNode("p", "empty-list", "Cargando edición…"));
      return;
    }
    var data = edition.data;
    edition.entryById = {};
    var markCount = 0;
    (data.entries || []).forEach(function (entry) {
      if (entry.variant_id) { edition.entryById[entry.variant_id] = entry; }
    });
    (data.sections || []).forEach(function (section) {
      (section.lines || []).forEach(function (line) {
        markCount += (line.marks || []).length;
      });
    });
    (data.unanchored || []).forEach(function (entry) {
      if (entry.variant_id) { edition.entryById[entry.variant_id] = entry; }
    });
    var summary = data.source_label + " · " +
      ((data.summary && data.summary.sections) || 0) + " sección(es) · " +
      ((data.summary && data.summary.lines) || 0) + " líneas · " +
      ((data.summary && data.summary.anchored) || 0) + " entrada(s) anclada(s) · " +
      ((data.summary && data.summary.unanchored) || 0) + " sin anclar · " +
      markCount + " marca(s) subrayada(s)";
    var preferred = data.preferred_witness || {};
    if (preferred.siglum) {
      summary += " · Primero " + preferred.siglum +
        (preferred.editorial_name ? " (" + preferred.editorial_name + ")" : "") +
        " cuando consta";
    }
    container.appendChild(textNode("p", "edition-summary", summary));
    if (markCount === 0 && data.summary && data.summary.anchored > 0) {
      container.appendChild(textNode(
        "p",
        "edition-warning",
        "El servidor no está devolviendo las marcas inline. Reinicia el servidor local (o recarga la página) para cargar la versión actual."
      ));
    }

    if (!data.sections || !data.sections.length) {
      container.appendChild(textNode(
        "p",
        "empty-list",
        "No hay texto Puyol suficiente para mostrar este capítulo."
      ));
      return;
    }

    data.sections.forEach(function (section) {
      var sectionEl = document.createElement("article");
      sectionEl.className = "edition-page edition-section";
      sectionEl.dataset.section = String(section.section || "");
      var head = textNode("header", "edition-page-head");
      head.appendChild(textNode(
        "h2",
        null,
        section.label || ("Sección " + section.section)
      ));
      head.appendChild(textNode(
        "span",
        "edition-page-range",
        "líneas " + section.line_start + "–" + section.line_end
      ));
      sectionEl.appendChild(head);

      var textBox = textNode("div", "edition-text");
      (section.lines || []).forEach(function (line) {
        textBox.appendChild(buildEditionLine(line));
      });
      sectionEl.appendChild(textBox);
      container.appendChild(sectionEl);
    });

    if (data.unanchored && data.unanchored.length) {
      var details = document.createElement("details");
      details.className = "edition-unanchored-details";
      details.appendChild(textNode(
        "summary",
        null,
        "Aparato sin anclar / revisar (" + data.unanchored.length + ")"
      ));
      details.appendChild(textNode(
        "p",
        "hint",
        "El lema no se localiza literalmente en el versículo o falta la referencia; no se subraya ni se asigna número de línea por aproximación."
      ));
      var list = textNode("div", "edition-unanchored-list");
      data.unanchored.forEach(function (entry) {
        list.appendChild(buildEditionEntry(entry));
      });
      details.appendChild(list);
      container.appendChild(details);
    }
  }

  function witnessSiglaLabel(witness) {
    var sigla = witness.sigla && witness.sigla.length
      ? witness.sigla.slice()
      : (witness.siglum ? [witness.siglum] : []);
    return sigla.length ? sigla.join(", ") : (witness.witness_id || "—");
  }

  function cancelWitnessPopoverHide() {
    if (witnessPopoverTimer) {
      clearTimeout(witnessPopoverTimer);
      witnessPopoverTimer = null;
    }
  }

  function hideWitnessPopover() {
    cancelWitnessPopoverHide();
    var popover = el("witness-popover");
    if (popover) {
      popover.hidden = true;
      popover.textContent = "";
    }
    witnessPopoverAnchor = null;
  }

  function scheduleHideWitnessPopover() {
    cancelWitnessPopoverHide();
    witnessPopoverTimer = setTimeout(hideWitnessPopover, 200);
  }

  function positionWitnessPopover(anchor) {
    var popover = el("witness-popover");
    if (!popover || popover.hidden) { return; }
    var rect = anchor.getBoundingClientRect();
    var margin = 8;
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

  function showWitnessPopover(anchor, witnessId) {
    var witness = state.witnessById[witnessId];
    var popover = el("witness-popover");
    if (!witness || !popover) { return; }
    cancelWitnessPopoverHide();
    popover.textContent = "";
    var label = witnessSiglaLabel(witness);
    var header = textNode("div", "popover-head");
    header.appendChild(textNode("strong", null, "Testigo " + label));
    header.appendChild(textNode("span", "popover-close", "Esc"));
    popover.appendChild(header);
    var title = witness.name || "";
    if (witness.editorial_name && witness.editorial_name !== title) {
      title += (title ? " · " : "") + witness.editorial_name;
    }
    if (title) {
      popover.appendChild(textNode("div", "witness-popover-name", title));
    }
    popover.appendChild(textNode(
      "p",
      "witness-popover-description",
      witness.brief_description || "Sin descripción disponible."
    ));
    popover.hidden = false;
    popover.style.visibility = "hidden";
    positionWitnessPopover(anchor);
    popover.style.visibility = "visible";
    witnessPopoverAnchor = anchor;
  }

  function renderWitnessLegend() {
    var list = el("witness-legend-list");
    if (!list) { return; }
    list.textContent = "";
    var witnesses = (state.witnesses || []).slice();
    witnesses.sort(function (left, right) {
      if (left.witness_id === "W-KEMP" && right.witness_id !== "W-KEMP") { return -1; }
      if (right.witness_id === "W-KEMP" && left.witness_id !== "W-KEMP") { return 1; }
      return String(left.siglum || "~").localeCompare(
        String(right.siglum || "~"),
        undefined,
        { numeric: true, sensitivity: "base" }
      );
    });
    witnesses.forEach(function (witness) {
      var label = witnessSiglaLabel(witness);
      var item = textNode(
        "li",
        witness.witness_id === "W-KEMP" ? "preferred" : ""
      );
      item.dataset.search = [
        label,
        witness.name,
        witness.editorial_name,
        witness.witness_id,
      ].filter(Boolean).join(" ").toLowerCase();
      item.appendChild(textNode("span", "witness-siglum", label));
      var meaning = witness.name || "";
      if (witness.editorial_name && witness.editorial_name !== meaning) {
        meaning += (meaning ? " · " : "") + witness.editorial_name;
      }
      if (meaning) {
        item.appendChild(textNode("span", "witness-meaning", " " + meaning));
      }
      if (witness.witness_id === "W-KEMP") {
        item.appendChild(textNode(
          "span",
          "witness-preferred-badge",
          " preferido en Puyol"
        ));
      }
      item.title = [
        witness.witness_id,
        witness.name,
        witness.editorial_name,
      ].filter(Boolean).join(" · ");
      item.tabIndex = 0;
      item.setAttribute("role", "button");
      item.setAttribute("aria-label", "Ver descripción de " + label);
      item.addEventListener("mouseenter", function () {
        showWitnessPopover(item, witness.witness_id);
      });
      item.addEventListener("mouseleave", scheduleHideWitnessPopover);
      item.addEventListener("focus", function () {
        showWitnessPopover(item, witness.witness_id);
      });
      item.addEventListener("blur", scheduleHideWitnessPopover);
      item.addEventListener("click", function (ev) {
        ev.stopPropagation();
        showWitnessPopover(item, witness.witness_id);
      });
      item.addEventListener("keydown", function (ev) {
        if (ev.key === "Enter" || ev.key === " ") {
          ev.preventDefault();
          showWitnessPopover(item, witness.witness_id);
        }
        if (ev.key === "Escape") { hideWitnessPopover(); }
      });
      list.appendChild(item);
    });
    var count = el("witness-legend-count");
    if (count) {
      count.textContent = "(" + witnesses.length + " testigos · Puyol)";
    }
  }

  function filterWitnessLegend(value) {
    var query = String(value || "").trim().toLowerCase();
    document.querySelectorAll("#witness-legend-list li").forEach(function (item) {
      item.hidden = Boolean(query) &&
        (item.dataset.search || "").indexOf(query) < 0;
    });
  }

  function buildCardHeader(item) {
    var card = document.createElement("article");
    var classes = ["item-card"];
    if (item.target_type === "variant") { classes.push("variant-card"); }
    if (item.id === state.selectedId) { classes.push("active"); }
    var role = item.role || "";
    if (item.target_type === "note" || (role && role !== "main_text")) { classes.push("nonmain"); }
    if (role === "excluded" || item.review_status === "superseded") { classes.push("excluded"); }
    card.className = classes.join(" ");
    card.dataset.id = item.id;

    var head = textNode("div", "item-head");
    var select = textNode("button", "item-select", itemLabel(item));
    select.type = "button";
    select.addEventListener("click", function () { selectItem(item.id); });
    head.appendChild(select);

    var actions = textNode("div", "item-actions");
    var group = groupForItem(item);
    var index = group.ids.indexOf(item.id);
    var up = textNode("button", null, "↑");
    up.type = "button";
    up.title = "Subir";
    up.setAttribute("aria-label", "Subir " + itemLabel(item));
    up.disabled = index <= 0;
    up.addEventListener("click", function (ev) { ev.stopPropagation(); saveReorder(item, -1); });
    var down = textNode("button", null, "↓");
    down.type = "button";
    down.title = "Bajar";
    down.setAttribute("aria-label", "Bajar " + itemLabel(item));
    down.disabled = index < 0 || index >= group.ids.length - 1;
    down.addEventListener("click", function (ev) { ev.stopPropagation(); saveReorder(item, 1); });
    var restore = textNode("button", null, "Restaurar");
    restore.type = "button";
    restore.disabled = !item.edited;
    restore.title = "Restaurar la versión original (deshace también divisiones si las hay)";
    restore.addEventListener("click", function (ev) {
      ev.stopPropagation();
      restoreItem(item);
    });
    actions.appendChild(up);
    actions.appendChild(down);
    actions.appendChild(restore);
    head.appendChild(actions);
    card.appendChild(head);

    var meta = textNode("div", "item-meta");
    var metaText = itemMeta(item);
    if (metaText) { meta.appendChild(document.createTextNode(metaText)); }
    if (item.edited) { addBadge(meta, "badge-edited", "editado"); }
    if (item.split_from) { addBadge(meta, "badge-split", "dividido de " + item.split_from); }
    if (item.role && item.role !== "main_text") {
      addBadge(meta, "badge-nonmain", "no principal · " + (ROLE_LABELS[item.role] || item.role));
    }
    card.appendChild(meta);
    card.addEventListener("click", function (ev) {
      if (ev.target && ["TEXTAREA", "BUTTON", "SELECT", "INPUT", "A"].indexOf(ev.target.tagName) >= 0) { return; }
      selectItem(item.id);
    });
    card.addEventListener("focusin", function () { selectItem(item.id); });
    return card;
  }

  function buildFragmentCard(item) {
    var card = buildCardHeader(item);
    var textarea = document.createElement("textarea");
    textarea.className = "item-text";
    textarea.value = item.text || "";
    textarea.rows = 1;
    textarea.spellcheck = false;
    textarea.setAttribute("aria-label", "Texto de " + itemLabel(item));
    textarea.addEventListener("focus", function () { selectItem(item.id); });
    textarea.addEventListener("input", function () { autoGrow(textarea, false); });
    var saved = textNode("span", "saved-state", item.edited ? "editado" : "");
    textarea.addEventListener("change", function () {
      saveText(item, textarea.value, textarea, saved);
    });
    card.appendChild(textarea);

    var foot = textNode("div", "item-foot");
    if (item.kind === "pua_fragment") {
      var verseRow = textNode("label", "verse-row", "v. ");
      var verseInput = document.createElement("input");
      verseInput.type = "number";
      verseInput.min = "1";
      verseInput.max = "999";
      verseInput.className = "verse-input";
      if (item.verse_effective !== null && item.verse_effective !== undefined) {
        verseInput.value = String(item.verse_effective);
      } else {
        verseInput.value = puaVerseText(item) === "—" ? "" : puaVerseText(item);
      }
      verseInput.setAttribute("aria-label", "Versículo de " + item.id);
      var verseSaved = textNode(
        "span",
        "saved-state",
        item.edited_fields && item.edited_fields.indexOf("verse") >= 0 ? "editado" : ""
      );
      verseInput.addEventListener("change", function () {
        saveVerse(item, verseInput.value, verseSaved);
      });
      verseRow.appendChild(verseInput);
      if (item.verse_range && item.verse_range.length === 2 && item.verse_range[0] !== item.verse_range[1]) {
        verseRow.appendChild(textNode("span", "hint", "–" + item.verse_range[1] + " (varios)"));
      }
      if (item.verse_inferred) {
        verseRow.appendChild(textNode("span", "badge verse-inferred-badge", "inferido"));
      }
      foot.appendChild(verseRow);
      foot.appendChild(verseSaved);
    }
    var roleRow = textNode("label", "role-row", "Rol ");
    var roleSelect = document.createElement("select");
    roleSelect.className = "role-select";
    roleSelect.setAttribute("aria-label", "Rol de " + itemLabel(item));
    Object.keys(ROLE_LABELS).forEach(function (role) {
      var option = document.createElement("option");
      option.value = role;
      option.textContent = ROLE_LABELS[role];
      roleSelect.appendChild(option);
    });
    roleSelect.value = item.role || (item.target_type === "note" ? "note" : "main_text");
    roleSelect.addEventListener("change", function () {
      saveRole(item, roleSelect.value, saved);
    });
    roleRow.appendChild(roleSelect);
    foot.appendChild(roleRow);
    var splitButton = textNode("button", "split-button", "Dividir aquí");
    splitButton.type = "button";
    splitButton.title = "Divide el fragmento en la posición del cursor (deshacer con Restaurar)";
    splitButton.addEventListener("click", function (ev) {
      ev.stopPropagation();
      splitItem(item, textarea, saved);
    });
    foot.appendChild(splitButton);
    foot.appendChild(saved);
    card.appendChild(foot);
    return card;
  }

  function buildVariantCard(item) {
    var card = buildCardHeader(item);
    var meta = card.querySelector(".item-meta");
    (item.categories || []).forEach(function (category) { addBadge(meta, "badge-role", category); });
    addBadge(meta, "", "estado: " + (item.review_status || "needs_review"));

    var block = textNode("div", "variant-block");
    var baseField = textNode("div", "variant-field");
    var baseLabel = textNode("label", null, "Lema / lectura base");
    baseField.appendChild(baseLabel);
    var baseArea = document.createElement("textarea");
    baseArea.value = item.base_text || "";
    baseArea.rows = 1;
    baseArea.spellcheck = false;
    baseArea.setAttribute("aria-label", "Lema de " + item.variant_id);
    baseArea.addEventListener("focus", function () { selectItem(item.id); });
    baseArea.addEventListener("input", function () { autoGrow(baseArea, false); });
    var baseSaved = textNode("span", "saved-state", item.edited_fields && item.edited_fields.indexOf("base_text") >= 0 ? "editado" : "");
    baseArea.addEventListener("change", function () {
      saveVariantField(item, "base_text", baseArea.value, baseArea, baseSaved);
    });
    baseField.appendChild(baseArea);
    var baseFoot = textNode("div", "reading-tools");
    baseFoot.appendChild(baseSaved);
    baseField.appendChild(baseFoot);
    block.appendChild(baseField);

    (item.readings || []).forEach(function (reading) {
      var field = textNode("div", "variant-field");
      var label = textNode("label", null);
      label.appendChild(document.createTextNode(
        "Lectura " + reading.reading_id + (reading.is_base_reading ? " · base" : "")
      ));
      var attrBits = [];
      if (reading.attribution_labels && reading.attribution_labels.length) {
        attrBits = reading.attribution_labels;
      } else if (reading.collective_expressions && reading.collective_expressions.length) {
        attrBits = reading.collective_expressions;
      } else if (reading.witness_ids_explicit && reading.witness_ids_explicit.length) {
        attrBits = reading.witness_ids_explicit;
      }
      if (attrBits.length) {
        label.appendChild(textNode("span", "attr", attrBits.join(", ")));
      }
      field.appendChild(label);
      var area = document.createElement("textarea");
      area.value = reading.text === null || reading.text === undefined ? "" : reading.text;
      area.rows = 1;
      area.spellcheck = false;
      if (reading.text === null || reading.text === undefined) {
        area.placeholder = "(omisión / sin texto)";
      }
      area.setAttribute("aria-label", "Lectura " + reading.reading_id + " de " + item.variant_id);
      area.addEventListener("focus", function () { selectItem(item.id); });
      area.addEventListener("input", function () { autoGrow(area, false); });
      var saved = textNode("span", "saved-state", reading.edited ? "editado" : "");
      area.addEventListener("change", function () {
        saveVariantField(item, "reading:" + reading.reading_id, area.value, area, saved);
      });
      field.appendChild(area);
      var tools = textNode("div", "reading-tools");
      tools.appendChild(saved);
      field.appendChild(tools);

      var witnessBox = textNode("div", "witness-box");
      witnessBox.appendChild(textNode("span", "witness-label", "Testigos: "));
      var witnessIds = reading.witness_ids_explicit || [];
      var chips = textNode("span", "witness-chips");
      witnessIds.forEach(function (witnessId) {
        var chip = textNode("span", "witness-chip");
        chip.title = witnessTitle(witnessId);
        chip.appendChild(document.createTextNode(witnessDisplay(witnessId)));
        var remove = textNode("button", "witness-remove", "×");
        remove.type = "button";
        remove.title = "Quitar " + witnessDisplay(witnessId);
        remove.setAttribute(
          "aria-label",
          "Quitar testigo " + witnessDisplay(witnessId) + " de la lectura " + reading.reading_id
        );
        remove.addEventListener("click", function (ev) {
          ev.stopPropagation();
          saveWitnesses(item, reading, witnessIds.filter(function (id) { return id !== witnessId; }));
        });
        chip.appendChild(remove);
        chips.appendChild(chip);
      });
      if (!witnessIds.length) {
        chips.appendChild(textNode("span", "hint", "sin testigos explícitos"));
      }
      witnessBox.appendChild(chips);
      var addSelect = document.createElement("select");
      addSelect.className = "witness-add";
      addSelect.setAttribute("aria-label", "Añadir testigo a la lectura " + reading.reading_id);
      var placeholder = document.createElement("option");
      placeholder.value = "";
      placeholder.textContent = "+ testigo…";
      addSelect.appendChild(placeholder);
      state.witnesses.forEach(function (witness) {
        if (!witness.witness_id || witnessIds.indexOf(witness.witness_id) >= 0) { return; }
        var option = document.createElement("option");
        option.value = witness.witness_id;
        option.textContent = (witness.siglum ? witness.siglum + " · " : "") +
          (witness.name || witness.editorial_name || witness.witness_id);
        addSelect.appendChild(option);
      });
      addSelect.addEventListener("change", function () {
        if (!addSelect.value) { return; }
        saveWitnesses(item, reading, witnessIds.concat([addSelect.value]));
      });
      witnessBox.appendChild(addSelect);
      (reading.collective_expressions || []).forEach(function (expression) {
        witnessBox.appendChild(textNode("span", "badge", "colectiva: " + expression));
      });
      field.appendChild(witnessBox);
      block.appendChild(field);
    });
    card.appendChild(block);

    var foot = textNode("div", "item-foot");
    var statusRow = textNode("label", "role-row", "Estado de revisión ");
    var statusSelect = document.createElement("select");
    statusSelect.className = "status-select";
    statusSelect.setAttribute("aria-label", "Estado de revisión de " + item.variant_id);
    Object.keys(REVIEW_LABELS).forEach(function (status) {
      var opt = document.createElement("option");
      opt.value = status;
      opt.textContent = REVIEW_LABELS[status];
      statusSelect.appendChild(opt);
    });
    statusSelect.value = item.review_status || "needs_review";
    statusSelect.addEventListener("change", function () {
      saveReviewStatus(item, statusSelect.value);
    });
    statusRow.appendChild(statusSelect);
    foot.appendChild(statusRow);
    var savedState = textNode("span", "saved-state", item.edited ? "editado" : "");
    foot.appendChild(savedState);
    card.appendChild(foot);

    (item.commentaries || []).forEach(function (commentary) {
      card.appendChild(textNode("p", "variant-comment", "Comentario PUV (" + (commentary.kind || "nota") + "): " + (commentary.text || "")));
    });
    if (item.notes && item.notes.length) {
      card.appendChild(textNode("p", "variant-notes", item.notes.join(" · ")));
    }
    return card;
  }

  function postEvent(payload, options) {
    options = options || {};
    setSaveStatus("Guardando en capa local…", "");
    return api(workbenchUrl("events"), { method: "POST", body: payload })
      .then(function (result) {
        setSaveStatus("Guardado en capa local", "ok");
        if (options.reload) {
          return loadChapter(state.chapterNumber, {
            selectId: options.selectId || state.selectedId,
            keepViewer: true,
          });
        }
        if (state.chapter && state.chapter.editing) {
          state.chapter.editing.events_count += 1;
          state.chapter.editing.last_event_at = result.event.created_at;
          updateLayerStatus();
        }
        return result;
      })
      .catch(function (err) {
        setSaveStatus("Error al guardar: " + err.message, "err");
        throw err;
      });
  }

  function markCardEdited(item, savedNode) {
    var wasEdited = Boolean(item.edited);
    item.edited = true;
    if (!item.edited_fields) { item.edited_fields = []; }
    if (item.edited_fields.indexOf("text") < 0) { item.edited_fields.push("text"); }
    if (!wasEdited && state.chapter && state.chapter.counts) {
      state.chapter.counts.edited = (state.chapter.counts.edited || 0) + 1;
      updateLayerStatus();
    }
    if (savedNode) { savedNode.textContent = "guardado ✓"; savedNode.className = "saved-state ok"; }
    var card = document.querySelector('.item-card[data-id="' + CSS.escape(item.id) + '"]');
    if (card && !card.querySelector(".badge-edited")) {
      var meta = card.querySelector(".item-meta");
      if (meta) { addBadge(meta, "badge-edited", "editado"); }
    }
  }

  function saveText(item, value, textarea, savedNode) {
    if (value === (item.text || "")) { return Promise.resolve(); }
    var old = item.text || "";
    savedNode.textContent = "guardando…";
    savedNode.className = "saved-state";
    return postEvent({
      chapter: state.chapterNumber,
      target_type: item.target_type,
      target_id: item.id,
      action: "set_text",
      value: value,
    }).then(function () {
      item.text = value;
      markCardEdited(item, savedNode);
    }).catch(function (err) {
      textarea.value = old;
      savedNode.textContent = "error de guardado";
      savedNode.className = "saved-state err";
      throw err;
    });
  }

  function splitItem(item, textarea, savedNode) {
    var value = textarea.value;
    var offset = textarea.selectionStart;
    if (
      offset <= 0 ||
      offset >= value.length ||
      !value.slice(0, offset).trim() ||
      !value.slice(offset).trim()
    ) {
      savedNode.textContent = "Coloca el cursor dentro del texto para dividir";
      savedNode.className = "saved-state err";
      return;
    }
    function doSplit() {
      savedNode.textContent = "dividiendo…";
      savedNode.className = "saved-state";
      postEvent({
        chapter: state.chapterNumber,
        target_type: item.target_type,
        target_id: item.id,
        action: "split",
        value: { offset: offset },
      }, { reload: true, selectId: item.id }).catch(function () {
        savedNode.textContent = "error al dividir";
        savedNode.className = "saved-state err";
      });
    }
    if (value !== (item.text || "")) {
      saveText(item, value, textarea, savedNode).then(doSplit).catch(function () {});
    } else {
      doSplit();
    }
  }

  function saveRole(item, role, savedNode) {
    if (!role || role === item.role) { return; }
    savedNode.textContent = "guardando…";
    postEvent({
      chapter: state.chapterNumber,
      target_type: item.target_type,
      target_id: item.id,
      action: "set_role",
      value: role,
    }, { reload: true }).catch(function () {
      savedNode.textContent = "error de guardado";
      savedNode.className = "saved-state err";
    });
  }

  function saveVerse(item, rawValue, savedNode) {
    var value = rawValue === "" ? null : parseInt(rawValue, 10);
    if (value !== null && (!isFinite(value) || value < 1)) {
      savedNode.textContent = "número no válido";
      savedNode.className = "saved-state err";
      return;
    }
    var current = item.verse !== null && item.verse !== undefined ? item.verse : item.verse_effective;
    if (value === current && !item.verse_inferred) { return; }
    savedNode.textContent = "guardando…";
    savedNode.className = "saved-state";
    postEvent({
      chapter: state.chapterNumber,
      target_type: "fragment",
      target_id: item.id,
      action: "set_verse",
      value: value,
    }, { reload: true, selectId: item.id }).catch(function () {
      savedNode.textContent = "error de guardado";
      savedNode.className = "saved-state err";
    });
  }

  function saveVariantField(item, field, value, textarea, savedNode) {
    var old;
    if (field === "base_text") {
      old = item.base_text || "";
    } else {
      var readingId = field.slice("reading:".length);
      var reading = (item.readings || []).find(function (r) { return r.reading_id === readingId; });
      old = reading && reading.text !== null && reading.text !== undefined ? reading.text : "";
    }
    if (value === old) { return; }
    savedNode.textContent = "guardando…";
    savedNode.className = "saved-state";
    postEvent({
      chapter: state.chapterNumber,
      target_type: "variant",
      target_id: item.id,
      action: "set_field",
      field: field,
      value: value,
    }, { reload: true }).catch(function () {
      textarea.value = old;
      savedNode.textContent = "error de guardado";
      savedNode.className = "saved-state err";
    });
  }

  function saveWitnesses(item, reading, witnessIds) {
    postEvent({
      chapter: state.chapterNumber,
      target_type: "variant",
      target_id: item.id,
      action: "set_witnesses",
      field: "reading:" + reading.reading_id,
      value: witnessIds,
    }, { reload: true, selectId: item.id }).catch(function () {});
  }

  function saveReviewStatus(item, status) {
    if (!status || status === item.review_status) { return; }
    postEvent({
      chapter: state.chapterNumber,
      target_type: "variant",
      target_id: item.id,
      action: "set_review_status",
      value: status,
    }, { reload: true }).catch(function () {});
  }

  function saveReorder(item, delta) {
    var group = groupForItem(item);
    var index = group.ids.indexOf(item.id);
    var target = index + delta;
    if (index < 0 || target < 0 || target >= group.ids.length) { return; }
    var ids = group.ids.slice();
    ids[index] = ids[target];
    ids[target] = item.id;
    postEvent({
      chapter: state.chapterNumber,
      target_type: "order",
      target_id: group.group,
      action: "reorder",
      value: ids,
    }, { reload: true, selectId: item.id }).catch(function () {});
  }

  function restoreItem(item) {
    if (!item.edited) { return; }
    postEvent({
      chapter: state.chapterNumber,
      target_type: item.target_type,
      target_id: item.id,
      action: "restore",
    }, { reload: true, selectId: item.id }).catch(function () {});
  }

  // -------------------------------------------------------------------------
  // Visor de imagen (página y MSK)
  // -------------------------------------------------------------------------

  function clearViewer(message) {
    el("viewer-title").textContent = "Sin fragmento seleccionado";
    el("viewer-meta").textContent = "";
    el("viewer-page-tabs").textContent = "";
    el("viewer-stage").hidden = true;
    el("viewer-highlights").textContent = "";
    state.viewer.highlights = [];
    el("viewer-image").hidden = true;
    el("viewer-image").removeAttribute("src");
    el("msk-wrap").hidden = true;
    el("msk-image").hidden = true;
    el("msk-viewer").hidden = true;
    el("btn-msk").setAttribute("aria-pressed", "false");
    el("viewer-missing").hidden = false;
    el("viewer-missing").textContent = message || "Selecciona un fragmento para ver su página.";
    el("viewer-note").textContent = "";
  }

  function viewerDescription(item) {
    var bits = [];
    if (item.target_type === "variant") {
      bits.push(item.passage_id);
      if (item.printed_page) { bits.push("PUV p. " + item.printed_page); }
      if (item.pdf_page) { bits.push("PDF " + item.pdf_page); }
      if (item.entry_number && item.entry_number !== "—") { bits.push("entrada " + item.entry_number); }
    } else {
      if (item.target_type === "note") { bits.push(item.kind || "nota"); }
      if (item.pages && item.pages.length) { bits.push("PDF " + item.pages.join(", ")); }
      if (item.passage_id) { bits.push(item.passage_id); }
    }
    return bits.join(" · ");
  }

  function renderPageTabs() {
    var container = el("viewer-page-tabs");
    container.textContent = "";
    var pages = state.viewer.pages || [];
    if (pages.length <= 1) { return; }
    pages.forEach(function (page, index) {
      var button = textNode("button", "page-tab" + (index === state.viewer.index ? " active" : ""), page.label || ("PDF " + page.pdf_page));
      button.type = "button";
      button.setAttribute("role", "tab");
      button.setAttribute("aria-selected", String(index === state.viewer.index));
      button.addEventListener("click", function () { loadViewerPage(index); });
      container.appendChild(button);
    });
  }

  function resetViewerScroll() {
    var scroll = el("viewer-scroll");
    if (scroll) {
      scroll.scrollTop = 0;
      scroll.scrollLeft = 0;
    }
  }

  function renderHighlights(highlights) {
    var container = el("viewer-highlights");
    container.textContent = "";
    (highlights || []).forEach(function (box) {
      var highlight = textNode("div", "viewer-highlight");
      highlight.style.left = (Number(box.x) * 100) + "%";
      highlight.style.top = (Number(box.y) * 100) + "%";
      highlight.style.width = (Number(box.w) * 100) + "%";
      highlight.style.height = (Number(box.h) * 100) + "%";
      container.appendChild(highlight);
    });
  }

  function focusHighlight() {
    var scroll = el("viewer-scroll");
    var img = el("viewer-image");
    var highlights = state.viewer.highlights || [];
    if (!highlights.length || img.hidden) { return; }
    var box = highlights[0];
    var scrollRect = scroll.getBoundingClientRect();
    var imgRect = img.getBoundingClientRect();
    if (!imgRect.height || !imgRect.width) { return; }
    var contentTop = (imgRect.top - scrollRect.top) + scroll.scrollTop;
    var contentLeft = (imgRect.left - scrollRect.left) + scroll.scrollLeft;
    var targetTop = contentTop + Number(box.y) * imgRect.height;
    var targetLeft = contentLeft + Number(box.x) * imgRect.width;
    var boxWidth = Number(box.w) * imgRect.width;
    var desiredTop = targetTop - Math.max(48, scroll.clientHeight * 0.22);
    scroll.scrollTop = Math.max(0, desiredTop);
    if (scroll.scrollWidth > scroll.clientWidth + 1) {
      var desiredLeft = targetLeft - Math.max(24, (scroll.clientWidth - boxWidth) / 2);
      scroll.scrollLeft = Math.max(
        0,
        Math.min(scroll.scrollWidth - scroll.clientWidth, desiredLeft)
      );
    } else {
      scroll.scrollLeft = 0;
    }
  }

  function loadViewerPage(index) {
    var pages = state.viewer.pages || [];
    var img = el("viewer-image");
    var stage = el("viewer-stage");
    var missing = el("viewer-missing");
    resetViewerScroll();
    el("viewer-highlights").textContent = "";
    state.viewer.highlights = [];
    if (!pages.length) {
      img.hidden = true;
      stage.hidden = true;
      img.removeAttribute("src");
      missing.hidden = false;
      missing.textContent = "Este elemento no tiene página asociada.";
      return;
    }
    state.viewer.index = index;
    var page = pages[index];
    state.viewer.highlights = page.highlights || [];
    if (page.image_url) {
      stage.hidden = false;
      img.hidden = false;
      missing.hidden = true;
      renderHighlights(state.viewer.highlights);
      img.onload = function () {
        applyZoom();
        renderHighlights(state.viewer.highlights);
        focusHighlight();
      };
      img.onerror = function () {
        img.hidden = true;
        stage.hidden = true;
        missing.hidden = false;
        missing.textContent = "No se pudo cargar la imagen de la página PDF " + page.pdf_page + ".";
      };
      img.src = page.image_url;
      img.alt = "Imagen de la página PDF " + page.pdf_page;
    } else {
      img.hidden = true;
      stage.hidden = true;
      img.removeAttribute("src");
      missing.hidden = false;
      missing.textContent = "No hay imagen renderizada para la página PDF " + page.pdf_page + ".";
    }
    renderPageTabs();
  }

  function showViewerForItem(item) {
    if (!item) { return; }
    state.viewer.mode = "page";
    state.viewer.itemId = item.id;
    state.viewer.pages = item.page_links || [];
    state.viewer.index = 0;
    state.viewer.zoom = 1;
    state.viewer.fit = true;
    el("btn-msk").setAttribute("aria-pressed", "false");
    el("msk-viewer").hidden = true;
    el("msk-wrap").hidden = true;
    el("msk-image").hidden = true;
    el("msk-image").removeAttribute("src");
    el("msk-chapter-note").hidden = true;
    state.viewer.highlights = [];
    el("viewer-title").textContent = itemLabel(item);
    el("viewer-meta").textContent = viewerDescription(item);
    el("viewer-note").textContent = item.target_type === "variant"
      ? "Página del aparato PUV. Texto editable a la izquierda; original PUV intacto."
      : "Página completa de la fuente; usa el zoom y arrastra para contrastar.";
    loadViewerPage(0);
  }

  function applyZoom() {
    var scroll = el("viewer-scroll");
    var isMsk = state.viewer.mode === "msk";
    var img = isMsk ? el("msk-image") : el("viewer-image");
    if (!img || img.hidden || !img.getAttribute("src")) { return; }
    var label = el("zoom-label");
    var baseWidth = Math.max(260, scroll.clientWidth - 28);
    if (isMsk) {
      if (state.viewer.fit) {
        img.classList.add("fit");
        img.style.width = "";
        label.textContent = "Ajustar";
      } else {
        img.classList.remove("fit");
        img.style.width = Math.round(baseWidth * state.viewer.zoom) + "px";
        label.textContent = Math.round(state.viewer.zoom * 100) + "%";
      }
      return;
    }
    var stage = el("viewer-stage");
    var displayWidth = state.viewer.fit
      ? baseWidth
      : Math.round(baseWidth * state.viewer.zoom);
    if (state.viewer.fit) {
      img.classList.add("fit");
      label.textContent = "Ajustar";
    } else {
      img.classList.remove("fit");
      label.textContent = Math.round(state.viewer.zoom * 100) + "%";
    }
    img.style.width = displayWidth + "px";
    stage.style.width = displayWidth + "px";
  }

  function updateMskChapterNote(page) {
    var info = state.mskInfo || {};
    var chapters = info.chapters || [];
    var matches = chapters.filter(function (ch) { return Number(ch.pdf_page) === Number(page); });
    var note = el("msk-chapter-note");
    if (matches.length) {
      note.textContent = matches.map(function (ch) {
        return "Cap. " + ch.chapter + " · PDF " + ch.pdf_page +
          (ch.title_hir ? " · " + ch.title_hir : "") +
          " · estado " + (ch.status || "pending_review");
      }).join("  |  ");
      note.hidden = false;
    } else {
      note.textContent = "";
      note.hidden = true;
    }
    var select = el("msk-chapter-select");
    if (select) {
      select.value = matches.length === 1 ? String(matches[0].chapter) : "";
    }
  }

  function loadMskPage(page) {
    var info = state.mskInfo;
    resetViewerScroll();
    if (!info || !info.available) {
      el("msk-missing").hidden = false;
      el("msk-missing").textContent = "MSK no está disponible en la interfaz.";
      return;
    }
    var total = Number(info.page_count || 270);
    var target = Math.max(1, Math.min(total, Number(page) || Number(info.default_pdf_page) || 31));
    state.mskPage = target;
    el("msk-page-input").value = String(target);
    el("msk-page-label").textContent = "PDF " + target + " de " + total;
    el("msk-prev").disabled = target <= 1;
    el("msk-next").disabled = target >= total;
    var img = el("msk-image");
    var missing = el("msk-missing");
    img.hidden = false;
    missing.hidden = true;
    img.onload = function () { applyZoom(); };
    img.onerror = function () {
      img.hidden = true;
      missing.hidden = false;
      missing.textContent = "No se pudo cargar la página MSK PDF " + target + ".";
    };
    img.src = "/media/msk/" + target + "?v=" + Date.now();
    img.alt = "Facsímil del manuscrito MSK, PDF " + target;
    updateMskChapterNote(target);
  }

  function toggleMsk() {
    var info = state.mskInfo;
    if (!info || !info.available) {
      el("viewer-note").textContent = (info && info.note) || "MSK no está disponible.";
      return;
    }
    if (state.viewer.mode === "msk") {
      state.viewer.mode = "page";
      state.viewer.zoom = 1;
      state.viewer.fit = true;
      el("btn-msk").setAttribute("aria-pressed", "false");
      el("msk-viewer").hidden = true;
      el("msk-wrap").hidden = true;
      el("msk-image").hidden = true;
      el("msk-chapter-note").hidden = true;
      el("viewer-image").hidden = false;
      el("viewer-stage").hidden = false;
      el("viewer-missing").hidden = true;
      loadViewerPage(state.viewer.index);
      return;
    }
    state.viewer.mode = "msk";
    state.viewer.zoom = 1;
    state.viewer.fit = true;
    el("btn-msk").setAttribute("aria-pressed", "true");
    el("viewer-stage").hidden = true;
    el("viewer-highlights").textContent = "";
    state.viewer.highlights = [];
    el("viewer-image").hidden = true;
    el("viewer-missing").hidden = true;
    el("msk-viewer").hidden = false;
    el("msk-wrap").hidden = false;
    el("viewer-page-tabs").textContent = "";
    var target = state.mskPage || (state.chapter && state.chapter.msk_start_page) || info.default_pdf_page || 31;
    el("viewer-note").textContent = "Facsímil MSK (ed. Ruelens, 1885): sin OCR ni colación automática; pendiente de revisión humana.";
    loadMskPage(target);
  }

  // -------------------------------------------------------------------------
  // Carga de capítulo
  // -------------------------------------------------------------------------

  function loadChapter(number, options) {
    options = options || {};
    return api(workbenchUrl("chapters/" + encodeURIComponent(number)))
      .then(function (chapter) {
        state.chapter = chapter;
        state.chapterNumber = chapter.chapter;
        state.edition.data = null;
        state.edition.chapter = null;
        if (state.mode === "edition") {
          if (chapter.msk_start_page) { state.mskPage = chapter.msk_start_page; }
          hideEditionPopover();
          state.selectedId = null;
          state.viewer.itemId = null;
          renderChapterHeader();
          renderList();
          var scrolledList = el("item-list");
          if (scrolledList) { scrolledList.scrollTop = 0; }
          clearViewer("Pasa el cursor sobre una palabra subrayada para ver su aparato; pulsa una variante para abrir su página PUV.");
          loadEdition(true);
          return chapter;
        }
        var keepId = options.selectId !== undefined ? options.selectId : state.selectedId;
        if (options.keepViewer) {
          // Conservar la vista y el visor; solo se refresca la lista/estado.
          var existing = keepId ? findItemById(keepId) : null;
          var vis = visibleItems();
          if (!existing || !vis.some(function (item) { return item.id === keepId; })) {
            keepId = vis.length ? vis[0].id : null;
          }
          state.selectedId = keepId;
          renderChapterHeader();
          renderList();
          updateActiveCards();
          if (state.chapter.msk_start_page && state.viewer.mode !== "msk") {
            // No mover la página MSK mientras el usuario está en la página.
          }
          return chapter;
        }
        // Capítulo nuevo o cambio de modo: página MSK al inicio del capítulo.
        if (chapter.msk_start_page) { state.mskPage = chapter.msk_start_page; }
        if (options.selectId === null) { state.selectedId = null; }
        state.viewer.itemId = null;
        renderChapterHeader();
        var visible = visibleItems();
        if (options.selectId && findItemById(options.selectId)) {
          state.selectedId = options.selectId;
        } else if (!state.selectedId || !findItemById(state.selectedId)) {
          state.selectedId = visible.length ? visible[0].id : null;
        }
        renderList();
        updateActiveCards();
        if (state.selectedId) {
          state.viewer.itemId = state.selectedId;
          showViewerForItem(findItemById(state.selectedId));
        } else {
          clearViewer("No hay elementos en esta vista.");
        }
        return chapter;
      })
      .catch(function (err) {
        setSaveStatus("Error al cargar capítulo: " + err.message, "err");
        el("item-list").textContent = "No se pudo cargar el capítulo: " + err.message;
        throw err;
      });
  }

  function populateChapterSelect() {
    var select = el("chapter-select");
    select.textContent = "";
    state.chapters.forEach(function (chapter) {
      var option = document.createElement("option");
      option.value = String(chapter.chapter);
      option.textContent = "Cap. " + chapter.chapter +
        (chapter.hir_title ? " · " + chapter.hir_title : "");
      select.appendChild(option);
    });
  }

  function populateBookSelect() {
    var select = el("book-select");
    if (!select) { return; }
    select.textContent = "";
    state.books.forEach(function (book) {
      var option = document.createElement("option");
      option.value = String(book.book);
      option.textContent = book.label + " (" + book.chapters + " cap.)";
      select.appendChild(option);
    });
    select.value = String(state.book);
  }

  function loadBookChapters(bookNumber, options) {
    state.book = Number(bookNumber) || 1;
    populateBookSelect();
    var info = currentBookInfo();
    var subtitle = el("app-subtitle");
    if (subtitle) {
      subtitle.textContent = "Mesa de trabajo local" + (info ? " · " + info.label : "");
    }
    return api("/api/books/" + encodeURIComponent(state.book) + "/chapters")
      .then(function (data) {
        state.chapters = data.chapters || [];
        populateChapterSelect();
        if (!state.chapters.length) {
          el("chapter-title").textContent = "Sin capítulos";
          el("chapter-meta").textContent = "";
          el("item-list").textContent = "";
          el("item-list").appendChild(textNode(
            "p",
            "empty-list",
            "No hay capítulos estructurados para este libro."
          ));
          return null;
        }
        el("chapter-select").value = String(state.chapters[0].chapter);
        if (state.mode === "anchors") {
          state.anchors.data = null;
          renderChapterHeader();
          renderList();
          return loadAnchors(true);
        }
        return loadChapter(Number(state.chapters[0].chapter), options || {});
      });
  }

  function initMskControls() {
    var info = state.mskInfo;
    if (!info || !info.available) { return; }
    state.mskPage = Number(info.default_pdf_page) || 31;
    var select = el("msk-chapter-select");
    if (select) {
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
      select.addEventListener("change", function (ev) {
        var chapterNumber = Number(ev.target.value);
        if (!chapterNumber) { return; }
        var chapter = (info.chapters || []).find(function (ch) {
          return Number(ch.chapter) === chapterNumber;
        });
        if (chapter && state.viewer.mode === "msk") {
          loadMskPage(Number(chapter.pdf_page));
        }
      });
    }
    el("msk-prev").addEventListener("click", function () { loadMskPage(state.mskPage - 1); });
    el("msk-next").addEventListener("click", function () { loadMskPage(state.mskPage + 1); });
    el("msk-page-input").addEventListener("change", function (ev) {
      loadMskPage(Number(ev.target.value));
    });
  }

  function bindControls() {
    document.querySelectorAll(".mode-tab").forEach(function (button) {
      button.addEventListener("click", function () { setMode(button.dataset.mode); });
    });
    var bookSelect = el("book-select");
    if (bookSelect) {
      bookSelect.addEventListener("change", function () {
        state.selectedId = null;
        state.viewer.itemId = null;
        state.chapters = [];
        state.chapter = null;
        loadBookChapters(Number(bookSelect.value), { selectId: null }).catch(function (err) {
          setSaveStatus("Error al cargar libro: " + err.message, "err");
        });
      });
    }
    var anchorPriority = el("anchor-priority-filter");
    if (anchorPriority) {
      anchorPriority.addEventListener("change", function () {
        state.anchors.priority = anchorPriority.value;
        if (state.mode === "anchors") { renderList(); }
      });
    }
    var anchorStatus = el("anchor-status-filter");
    if (anchorStatus) {
      anchorStatus.addEventListener("change", function () {
        state.anchors.status = anchorStatus.value;
        if (state.mode === "anchors") { renderList(); }
      });
    }
    var chapterSelect = el("chapter-select");
    if (chapterSelect) {
      chapterSelect.addEventListener("change", function () {
        if (state.mode === "anchors") { return; }
        var keepEdition = state.mode === "edition";
        if (!keepEdition) {
          state.mode = "hir";
          document.querySelectorAll(".mode-tab").forEach(function (button) {
            var active = button.dataset.mode === "hir";
            button.classList.toggle("active", active);
            button.setAttribute("aria-selected", String(active));
          });
        }
        loadChapter(Number(chapterSelect.value), { selectId: null });
      });
    }
    el("only-main").addEventListener("change", function (ev) {
      state.onlyMain = Boolean(ev.target.checked);
      var visible = visibleItems();
      if (state.selectedId && !visible.some(function (item) { return item.id === state.selectedId; })) {
        state.selectedId = null;
        state.viewer.itemId = null;
      }
      renderList();
      updateActiveCards();
    });
    document.querySelectorAll("#zoom-in, #zoom-out, #zoom-fit").forEach(function (button) {
      button.addEventListener("click", function () {
        if (button.id === "zoom-fit") {
          state.viewer.fit = true;
          state.viewer.zoom = 1;
        } else {
          state.viewer.fit = false;
          state.viewer.zoom = Math.max(0.5, Math.min(4, state.viewer.zoom + (button.id === "zoom-in" ? 0.25 : -0.25)));
        }
        applyZoom();
      });
    });
    el("btn-msk").addEventListener("click", toggleMsk);
    var scroll = el("viewer-scroll");
    scroll.addEventListener("mousedown", function (ev) {
      if (ev.button !== 0 || ev.target.tagName !== "IMG") { return; }
      state.drag = {
        x: ev.clientX,
        y: ev.clientY,
        left: scroll.scrollLeft,
        top: scroll.scrollTop,
      };
      scroll.classList.add("dragging");
      ev.preventDefault();
    });
    window.addEventListener("mousemove", function (ev) {
      if (!state.drag) { return; }
      scroll.scrollLeft = state.drag.left - (ev.clientX - state.drag.x);
      scroll.scrollTop = state.drag.top - (ev.clientY - state.drag.y);
    });
    window.addEventListener("mouseup", function () {
      state.drag = null;
      scroll.classList.remove("dragging");
    });
    var legendFilter = el("witness-legend-filter");
    if (legendFilter) {
      legendFilter.addEventListener("input", function () {
        hideWitnessPopover();
        filterWitnessLegend(legendFilter.value);
      });
    }
    var popover = el("edition-popover");
    if (popover) {
      popover.addEventListener("mouseenter", cancelEditionPopoverHide);
      popover.addEventListener("mouseleave", scheduleHideEditionPopover);
    }
    var witnessPopover = el("witness-popover");
    if (witnessPopover) {
      witnessPopover.addEventListener("mouseenter", cancelWitnessPopoverHide);
      witnessPopover.addEventListener("mouseleave", scheduleHideWitnessPopover);
    }
    document.addEventListener("click", function (ev) {
      var current = el("edition-popover");
      if (current && !current.hidden &&
          !current.contains(ev.target) &&
          !(ev.target && ev.target.closest && ev.target.closest(".edition-mark"))) {
        hideEditionPopover();
      }
      var witnessCurrent = el("witness-popover");
      if (witnessCurrent && !witnessCurrent.hidden &&
          !witnessCurrent.contains(ev.target) &&
          !(ev.target && ev.target.closest && ev.target.closest(".witness-legend-list li"))) {
        hideWitnessPopover();
      }
    });
    document.addEventListener("keydown", function (ev) {
      if (ev.key === "Escape") {
        hideEditionPopover();
        hideWitnessPopover();
      }
    });
    var itemList = el("item-list");
    if (itemList) {
      itemList.addEventListener("scroll", function () {
        if (state.mode === "edition") { hideEditionPopover(); }
      }, { passive: true });
    }
    var legendBody = document.querySelector(".witness-legend-body");
    if (legendBody) {
      legendBody.addEventListener("scroll", hideWitnessPopover, { passive: true });
    }
    window.addEventListener("resize", function () {
      hideEditionPopover();
      hideWitnessPopover();
    });
  }

  function init() {
    bindControls();
    Promise.all([
      api("/api/books"),
      api("/api/msk").catch(function (err) {
        return { available: false, note: "MSK no disponible: " + err.message };
      }),
      api("/api/workbench/book1/witnesses").catch(function () {
        return { witnesses: [] };
      }),
    ]).then(function (results) {
      state.books = results[0].books || [];
      state.book = state.books.length ? Number(state.books[0].book) : 1;
      state.mskInfo = results[1];
      state.witnesses = results[2].witnesses || [];
      state.witnesses.forEach(function (witness) {
        if (witness.witness_id) { state.witnessById[witness.witness_id] = witness; }
      });
      renderWitnessLegend();
      populateBookSelect();
      initMskControls();
      if (!state.books.length) {
        el("item-list").appendChild(textNode("p", "empty-list", "No hay capítulos estructurados. Ejecuta scripts/build_book1_fragments.py --book N."));
        return;
      }
      return loadBookChapters(state.book, {});
    }).catch(function (err) {
      setSaveStatus("Error de carga: " + err.message, "err");
      el("item-list").textContent = "No se pudo iniciar la mesa de trabajo: " + err.message;
    });
  }

  init();
})();
