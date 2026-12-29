"""Página web experimental de lectura del Libro I a dos columnas (HIR/PUA).

Genera una página HTML estática y autocontenida (sin recursos externos ni
JavaScript obligatorio) a partir de los fragmentos provisionales y de la
concordancia HIR↔PUA (ADR-014) y del OCR bruto del aparato de PUV. Todo el
contenido es un **borrador mecánico sin revisión humana**: no es la edición
publicada.

El texto se escapa siempre; no se altera ninguna lectura.
"""

from __future__ import annotations

from datetime import datetime, timezone
from html import escape
from typing import Any


def _e(value: Any) -> str:
    return escape("" if value is None else str(value), quote=True)


def _fmt_date(value: str | None) -> str:
    if not value:
        return "—"
    return _e(value)


def _render_meta_line(match: dict[str, Any]) -> str:
    parts: list[str] = []
    if match.get("section_marker"):
        parts.append(f"sección {_e(match['section_marker'])}")
    pages = match.get("hir_pages") or []
    if pages:
        parts.append("HIR PDF " + ", ".join(str(p) for p in pages))
    return " · ".join(parts)


def _render_hir_cell(match: dict[str, Any]) -> str:
    pid = _e(match.get("passage_id"))
    marker = match.get("section_marker")
    label = pid + (f" · sección {_e(marker)}" if marker else "")
    text = _e(match.get("hir_text") or "")
    meta = _render_meta_line(match)
    return (
        '<div class="b1-fragment">'
        f'<p class="b1-frag-label">{label}</p>'
        f'<div class="b1-latin">{text}</div>'
        f'<p class="b1-frag-meta">{meta}</p>'
        "</div>"
    )


def _render_pua_cell(match: dict[str, Any]) -> str:
    fragments = match.get("pua_fragments") or []
    if not fragments:
        return '<p class="b1-missing">Sin versículos PUA concordados para este fragmento.</p>'
    parts: list[str] = []
    for fragment in fragments:
        verse = fragment.get("verse")
        marker = fragment.get("section_marker")
        label_bits: list[str] = []
        if verse is not None:
            label_bits.append(f"v. {_e(verse)}")
        if marker:
            label_bits.append(f"sección {_e(marker)}")
        pages = fragment.get("pages") or []
        if pages:
            label_bits.append("PDF " + ", ".join(str(p) for p in pages))
        label = " · ".join(label_bits) or "versículo"
        parts.append(
            '<div class="b1-fragment b1-pua-fragment">'
            f'<p class="b1-frag-label">{label}</p>'
            f'<div class="b1-latin">{_e(fragment.get("text") or "")}</div>'
            "</div>"
        )
    return "".join(parts)


def _render_apparatus(blocks: list[dict[str, Any]]) -> str:
    if not blocks:
        return ""
    items = "".join(
        '<div class="b1-app-block">'
        f'<p class="b1-frag-meta">HIR PDF {_e(block.get("pdf_page"))} · aparato crítico</p>'
        f'<pre class="b1-pre">{_e(block.get("text") or "")}</pre>'
        "</div>"
        for block in blocks
    )
    return (
        '<details class="b1-details">'
        f"<summary>Aparato crítico de Hirsche (separado del cuerpo, {len(blocks)} bloque(s))</summary>"
        f'<div class="b1-details-body">{items}</div>'
        "</details>"
    )


def _render_puv(pages: list[dict[str, Any]]) -> str:
    if not pages:
        return ""
    items = []
    for page in pages:
        label = f"PUV PDF {page.get('pdf_page')}"
        if page.get("printed_page"):
            label += f" · p. impresa {page.get('printed_page')}"
        if page.get("role") == "title_apparatus":
            label += " · aparato del título (preliminar)"
        items.append(
            '<div class="b1-app-block">'
            f'<p class="b1-frag-meta">{_e(label)} · OCR bruto del aparato</p>'
            f'<pre class="b1-pre b1-puv-pre">{_e(page.get("text") or "")}</pre>'
            "</div>"
        )
    return (
        '<details class="b1-details">'
        f"<summary>Aparato de variantes de PUV (OCR bruto, {len(pages)} página(s))</summary>"
        f'<div class="b1-details-body">{"".join(items)}</div>'
        "</details>"
    )


def _render_variant_block(
    variants: list[dict[str, Any]], *, title: str | None = None
) -> str:
    if not variants:
        return ""
    items: list[str] = []
    for variant in variants:
        pieces: list[str] = []
        locator = variant.get("locator") or ""
        cats = ", ".join(variant.get("categories") or [])
        head_bits = [str(variant.get("variant_id") or "")]
        if locator:
            head_bits.append(locator)
        if cats:
            head_bits.append(cats)
        pieces.append(f'<p class="b1-variant-meta">{_e(" · ".join(head_bits))}</p>')
        lemma = variant.get("lemma")
        if lemma:
            pieces.append(
                f'<p class="b1-variant-lemma"><span class="b1-variant-key">lema</span> '
                f'<span class="b1-latin-inline">{_e(lemma)}</span></p>'
            )
        readings = variant.get("readings") or []
        if readings:
            ul = ['<ul class="b1-variant-readings">']
            for reading in readings:
                kind = str(reading.get("kind") or "")
                kind_label = {
                    "omission": "omisión",
                    "addition": "adición",
                    "transposition": "transposición",
                    "variant": "variante",
                    "base": "base",
                    "uncertain": "incierta",
                }.get(kind, kind)
                text = reading.get("text")
                text_html = _e(text) if text is not None else "<em>(omisión)</em>"
                attribution = reading.get("attribution") or ""
                bits = []
                if kind_label:
                    bits.append(f'<span class="b1-reading-kind">{_e(kind_label)}</span>')
                bits.append(f'<span class="b1-latin-inline">{text_html}</span>')
                if attribution:
                    bits.append(f'<span class="b1-attribution">— {_e(attribution)}</span>')
                ul.append("<li>" + " ".join(bits) + "</li>")
            ul.append("</ul>")
            pieces.append("".join(ul))
        notes = variant.get("notes") or []
        for commentary in variant.get("commentaries") or []:
            pieces.append(
                '<details class="b1-variant-commentary"><summary>Comentario de Puyol '
                f'({_e(commentary.get("kind") or "nota")})</summary>'
                f'<div class="b1-latin b1-commentary-text">{_e(commentary.get("text") or "")}</div>'
                "</details>"
            )
        if notes:
            pieces.append(
                '<p class="b1-variant-notes">' + _e(" · ".join(str(n) for n in notes[:2])) + "</p>"
            )
        items.append('<div class="b1-variant">' + "".join(pieces) + "</div>")
    heading = title or "PUV · variantes de Puyol"
    return (
        '<div class="b1-variants">'
        f'<p class="b1-variants-title">{_e(heading)} ({len(variants)}) · '
        'borrador mecánico sin revisión humana</p>'
        + "".join(items)
        + "</div>"
    )


def _render_fine_section(section: dict[str, Any]) -> str:
    marker = section.get("section_marker")
    label = f"Sección {_e(marker)}" if marker else "Sección"
    pages = section.get("hir_pages") or []
    rows = section.get("rows") or []
    page_note = "HIR PDF " + ", ".join(str(p) for p in pages) if pages else "HIR"
    row_html: list[str] = []
    for row in rows:
        pua = row.get("pua") or {}
        verse = pua.get("verse")
        pua_label_bits: list[str] = []
        if verse is not None:
            pua_label_bits.append(f"v. {_e(verse)}")
        else:
            pua_label_bits.append(f"frag. PUA {_e(pua.get('seq'))}")
        if pua.get("section_marker"):
            pua_label_bits.append(f"sección {_e(pua.get('section_marker'))}")
        pua_pages = pua.get("pages") or []
        if pua_pages:
            pua_label_bits.append("PDF " + ", ".join(str(p) for p in pua_pages))
        hir_text = str(row.get("hir_text") or "")
        if hir_text.strip():
            hir_body = f'<div class="b1-latin">{_e(hir_text)}</div>'
        else:
            hir_body = (
                '<p class="b1-missing b1-empty-hir">Sin texto HIR alineado en esta fila '
                '(revisar corte/OCR).</p>'
            )
        variants_html = _render_variant_block(row.get("variants") or [])
        row_html.append(
            '<div class="b1-fine-item">'
            '<div class="b1-row b1-row-fine">'
            '<div class="b1-col b1-col-hir">'
            f'<p class="b1-frag-label">{_e(row.get("fine_id"))} · '
            f'fila {_e(row.get("row_number"))} · similitud {_e(row.get("similarity"))}</p>'
            f"{hir_body}"
            "</div>"
            '<div class="b1-col b1-col-pua">'
            f'<p class="b1-frag-label">{" · ".join(pua_label_bits)}</p>'
            f'<div class="b1-latin">{_e(pua.get("text") or "")}</div>'
            "</div>"
            "</div>"
            f"{variants_html}"
            "</div>"
        )
    if section.get("variants_unplaced"):
        row_html.append(
            '<div class="b1-section-variants">'
            + _render_variant_block(section["variants_unplaced"])
            + "</div>"
        )
    if not row_html:
        row_html.append('<p class="b1-missing">Sección sin filas finas.</p>')
    return (
        '<div class="b1-section">'
        '<div class="b1-section-head">'
        f'<h3>{label} <span class="b1-section-id">{_e(section.get("passage_id"))}</span></h3>'
        f'<p class="b1-frag-meta">{page_note} · {len(rows)} fila(s) finas HIR↔PUA · '
        'corte mecánico provisional</p>'
        "</div>"
        f'{"".join(row_html)}'
        "</div>"
    )


def _render_chapter(chapter: dict[str, Any], *, first: bool) -> str:
    number = int(chapter["chapter"])
    title = chapter.get("hir_title") or chapter.get("pua_title") or f"Capítulo {number}"
    matches = chapter.get("matches") or []
    sections = chapter.get("sections") or []
    rows: list[str] = []
    if sections:
        for section in sections:
            rows.append(_render_fine_section(section))
    else:
        for match in matches:
            rows.append(
                '<div class="b1-row">'
                f'<div class="b1-col b1-col-hir">{_render_hir_cell(match)}</div>'
                f'<div class="b1-col b1-col-pua">{_render_pua_cell(match)}</div>'
                "</div>"
            )
    if not rows:
        rows.append('<p class="b1-missing">Sin fragmentos concordados en este capítulo.</p>')
    pua_title = chapter.get("pua_title")
    pua_note = (
        f'<p class="b1-subtitle-note">Título en PUA: <em>{_e(pua_title)}</em></p>'
        if pua_title and pua_title.strip().lower() != str(title).strip().lower()
        else ""
    )
    apparatus = _render_apparatus(chapter.get("hir_apparatus") or [])
    puv = _render_puv(chapter.get("puv_pages") or [])
    pending = chapter.get("pending_variants") or []
    pending_details = (
        '<details class="b1-details b1-pending">'
        f'<summary>Entradas de PUV pendientes de asignar a un fragmento ({len(pending)})</summary>'
        f'<div class="b1-details-body">{_render_variant_block(pending, title="PUV · pendientes")}</div>'
        "</details>"
        if pending
        else ""
    )
    pua_pages = len({p for m in matches for p in (m.get("pua_pages") or [])})
    if sections:
        total_rows = sum(len(section.get("rows") or []) for section in sections)
        count_meta = (
            f"{len(sections)} sección(es) HIR · {total_rows} fila(s) finas PUA · "
            f"HIR PDF {', '.join(str(p) for p in (matches[0].get('hir_pages') or [])) if matches else '—'} · "
            f"PUA {pua_pages} página(s)"
        )
    else:
        count_meta = (
            f"{len(matches)} fragmento(s) HIR · "
            f"{sum(len(m.get('pua_fragments') or []) for m in matches)} versículo(s) PUA · "
            f"HIR PDF {', '.join(str(p) for p in (matches[0].get('hir_pages') or [])) if matches else '—'} · "
            f"PUA {pua_pages} página(s)"
        )
    return (
        f'<section class="b1-chapter{" active" if first else ""}" id="cap-{number}" data-chapter="{number}">'
        '<div class="b1-chapter-head">'
        f'<h2><span class="b1-cap-num">Cap. {number}</span> {_e(title)}</h2>'
        f'<p class="b1-chapter-meta">{count_meta} · estado: borrador mecánico sin revisión humana</p>'
        f"{pua_note}"
        "</div>"
        '<div class="b1-parallel" role="group" aria-label="Texto HIR y texto PUA en paralelo">'
        '<div class="b1-columns-head">'
        '<div class="b1-col-head b1-col-head-hir"><strong>HIR</strong> · Hirsche 1891 (texto base) · cortes finos por sección</div>'
        '<div class="b1-col-head b1-col-head-pua"><strong>PUA</strong> · Puyol, Aronensis 1886 · versículos/divisiones finas</div>'
        "</div>"
        f'{"".join(rows)}'
        "</div>"
        f"{pending_details}{apparatus}{puv}"
        "</section>"
    )


def render_book1_page(
    chapters: list[dict[str, Any]],
    *,
    generated_at: str | None = None,
    run_id: str = "20261228-book1-ocr-v1-01",
    title: str = "Libro I · lectura experimental a dos columnas",
) -> str:
    """Devuelve el HTML completo de la página experimental del Libro I."""
    timestamp = generated_at or datetime.now(timezone.utc).isoformat(timespec="seconds")
    chapters_sorted = sorted(chapters, key=lambda c: int(c["chapter"]))
    total_hir = sum(len(c.get("matches") or []) for c in chapters_sorted)
    total_sections = sum(len(c.get("sections") or []) for c in chapters_sorted)
    total_rows = sum(
        len(section.get("rows") or [])
        for c in chapters_sorted
        for section in (c.get("sections") or [])
    )
    total_pua = sum(
        len(m.get("pua_fragments") or [])
        for c in chapters_sorted
        for m in (c.get("matches") or [])
    )
    total_puv = sum(len(c.get("puv_pages") or []) for c in chapters_sorted)
    total_variants = 0
    for c in chapters_sorted:
        for section in c.get("sections") or []:
            for row in section.get("rows") or []:
                total_variants += len(row.get("variants") or [])
            total_variants += len(section.get("variants_unplaced") or [])
    pending_variants = sum(len(c.get("pending_variants") or []) for c in chapters_sorted)
    variants_note = ""
    if total_variants:
        chapters_with_variants = []
        for c in chapters_sorted:
            count = sum(
                len(row.get("variants") or [])
                for section in (c.get("sections") or [])
                for row in (section.get("rows") or [])
            ) + sum(
                len(section.get("variants_unplaced") or [])
                for section in (c.get("sections") or [])
            )
            if count:
                chapters_with_variants.append(int(c["chapter"]))
        scope = (
            "capítulos " + ", ".join(str(n) for n in chapters_with_variants)
            if chapters_with_variants and len(chapters_with_variants) <= 25
            else "el Libro I"
        )
        variants_note = (
            f"Se muestran además <strong>{total_variants}</strong> variante(s) de PUV "
            f"codificadas y alineadas a la altura de su fragmento ({scope}), con sus "
            "lecturas y atribuciones; las entradas aún sin fragmento asignado quedan "
            "al final del capítulo en un desplegable."
        )
        if pending_variants:
            variants_note += (
                f" ({pending_variants} entrada(s) pendiente(s) de asignar a fragmento)."
            )

    options = []
    nav_links = []
    for c in chapters_sorted:
        n = int(c["chapter"])
        label = c.get("hir_title") or c.get("pua_title") or f"Capítulo {n}"
        options.append(f'<option value="{n}">Cap. {n} · {_e(label)}</option>')
        nav_links.append(
            f'<a class="b1-chapter-link" href="#cap-{n}" data-chapter="{n}">'
            f'<span class="b1-nav-num">{n}</span>'
            f'<span class="b1-nav-title">{_e(label)}</span></a>'
        )
    sections = "".join(
        _render_chapter(c, first=(i == 0)) for i, c in enumerate(chapters_sorted)
    )

    script = """
(function () {
  var root = document.documentElement;
  root.classList.add("js");
  var sections = Array.prototype.slice.call(document.querySelectorAll(".b1-chapter"));
  var links = Array.prototype.slice.call(document.querySelectorAll("[data-chapter]"));
  var select = document.getElementById("b1-chapter-select");
  var prev = document.getElementById("b1-prev");
  var next = document.getElementById("b1-next");
  var status = document.getElementById("b1-position");
  var current = 1;
  function show(number, updateHash) {
    var found = sections.some(function (section) { return Number(section.dataset.chapter) === number; });
    if (!found) { return; }
    current = number;
    sections.forEach(function (section) {
      section.classList.toggle("active", Number(section.dataset.chapter) === number);
    });
    links.forEach(function (link) {
      if (link.classList.contains("b1-chapter-link")) {
        link.classList.toggle("active", Number(link.dataset.chapter) === number);
        if (Number(link.dataset.chapter) === number) { link.setAttribute("aria-current", "page"); }
        else { link.removeAttribute("aria-current"); }
      }
    });
    if (select) { select.value = String(number); }
    if (prev) { prev.disabled = number <= 1; }
    if (next) { next.disabled = number >= 25; }
    if (status) { status.textContent = "Capítulo " + number + " de 25"; }
    if (updateHash) {
      try { history.replaceState(null, "", "#cap-" + number); } catch (err) { location.hash = "cap-" + number; }
    }
  }
  function fromHash() {
    var match = /^#cap-(\\d+)$/.exec(location.hash || "");
    return match ? Number(match[1]) : 1;
  }
  if (select) {
    select.addEventListener("change", function () { show(Number(select.value), true); });
  }
  if (prev) {
    prev.addEventListener("click", function () { if (current > 1) { show(current - 1, true); } });
  }
  if (next) {
    next.addEventListener("click", function () { if (current < 25) { show(current + 1, true); } });
  }
  links.forEach(function (link) {
    if (link.classList.contains("b1-chapter-link")) {
      link.addEventListener("click", function (ev) {
        var n = Number(link.dataset.chapter);
        if (n) { ev.preventDefault(); show(n, true); }
      });
    }
  });
  window.addEventListener("hashchange", function () { show(fromHash(), false); });
  show(fromHash(), false);
})();
"""

    css = """
.b1-warning { margin: 0 0 18px; padding: 15px 19px; color: #8a6d3b; background-color: #fcf8e3; border: 1px solid #fbeed5; border-radius: 4px; }
.b1-warning strong { color: #c09853; }
.b1-intro { margin: 0 0 16px; padding: 14px 19px; background: #f5f5f5; border: 1px solid #e3e3e3; border-radius: 4px; }
.b1-intro h2 { margin-top: 0; }
.b1-toolbar { display: flex; flex-wrap: wrap; align-items: center; gap: 8px; margin: 12px 0 16px; padding: 10px 12px; background: #fff; border: 1px solid #dddddd; border-radius: 4px; position: sticky; top: 0; z-index: 5; }
.b1-toolbar label { font-weight: bold; font-size: 13px; }
.b1-toolbar select { max-width: 100%; padding: 4px 6px; font: inherit; }
.b1-btn { padding: 4px 10px; font: inherit; color: #333; background-image: linear-gradient(to bottom, #fff, #e6e6e6); border: 1px solid #ccc; border-bottom-color: #b3b3b3; border-radius: 4px; cursor: pointer; }
.b1-btn[disabled] { opacity: .45; cursor: default; }
.b1-position { margin-left: auto; font-size: 12px; color: #777; }
.b1-layout { display: grid; grid-template-columns: 240px minmax(0, 1fr); gap: 20px; align-items: start; }
.b1-nav { position: sticky; top: 74px; max-height: calc(100vh - 96px); overflow: auto; background: #fff; border: 1px solid #e3e3e3; border-radius: 4px; padding: 8px; }
.b1-nav h2 { margin: 4px 6px 8px; font-size: 13px; text-transform: uppercase; letter-spacing: .05em; color: #3a87ad; }
.b1-chapter-link { display: flex; gap: 8px; align-items: baseline; padding: 5px 6px; color: #222; text-decoration: none; border-radius: 3px; font-size: 12px; }
.b1-chapter-link:hover { background: #e6eef4; text-decoration: none; }
.b1-chapter-link.active { background: #e6eef4; font-weight: bold; }
.b1-nav-num { flex: 0 0 22px; font-weight: bold; color: #3a87ad; }
.b1-nav-title { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.b1-chapter { margin: 0 0 30px; }
.js .b1-chapter { display: none; }
.js .b1-chapter.active { display: block; }
.b1-chapter-head { margin-bottom: 10px; }
.b1-chapter-head h2 { margin: 0 0 4px; font-size: 24px; line-height: 1.25; }
.b1-cap-num { color: #3a87ad; }
.b1-chapter-meta, .b1-subtitle-note { margin: 2px 0; font-size: 12px; color: #666; }
.b1-parallel { border: 1px solid #dddddd; border-radius: 4px; background: #fff; overflow: hidden; }
.b1-columns-head { display: grid; grid-template-columns: 1fr 1fr; background: #f5f5f5; border-bottom: 1px solid #dddddd; font-size: 12px; color: #555; }
.b1-col-head { padding: 8px 12px; }
.b1-col-head + .b1-col-head { border-left: 1px solid #dddddd; }
.b1-row { display: grid; grid-template-columns: 1fr 1fr; border-bottom: 1px solid #eeeeee; }
.b1-row:last-child { border-bottom: 0; }
.b1-col { padding: 10px 12px; min-width: 0; }
.b1-col-pua { border-left: 1px solid #eeeeee; background: #fcfcfc; }
.b1-section { border-bottom: 2px solid #d9d9d9; }
.b1-section:last-child { border-bottom: 0; }
.b1-section-head { padding: 10px 12px 8px; background: #eef4f8; border-top: 1px solid #c7ddef; border-bottom: 1px solid #c7ddef; }
.b1-section:first-of-type .b1-section-head { border-top: 0; }
.b1-section-head h3 { margin: 0 0 2px; font-size: 16px; color: #244a63; }
.b1-section-id { margin-left: 6px; font-size: 11px; font-weight: normal; color: #666; }
.b1-row-fine .b1-frag-label { font-size: 10px; color: #888; }
.b1-empty-hir { margin: 0; font-size: 12px; color: #8a6d3b; }
.b1-fine-item { border-bottom: 1px solid #eeeeee; }
.b1-fine-item:last-child { border-bottom: 0; }
.b1-fine-item .b1-row { border-bottom: 0; }
.b1-variants { padding: 8px 12px 10px; background: #fffdf5; border-top: 1px dashed #e2d4ae; }
.b1-variants-title { margin: 0 0 6px; font-size: 11px; font-weight: bold; letter-spacing: .03em; text-transform: uppercase; color: #8a6d3b; }
.b1-variant { padding: 6px 8px; background: #fff; border-left: 3px solid #c9a227; border-radius: 3px; }
.b1-variant + .b1-variant { margin-top: 6px; }
.b1-variant-meta { margin: 0 0 3px; font-size: 10px; color: #8a6d3b; }
.b1-variant-lemma { margin: 0 0 3px; font-size: 13px; color: #333; }
.b1-variant-key { display: inline-block; margin-right: 4px; padding: 1px 4px; font-size: 10px; font-weight: bold; text-transform: uppercase; color: #fff; background: #8a6d3b; border-radius: 2px; }
.b1-latin-inline { font-family: Georgia, "Times New Roman", serif; font-size: 14px; line-height: 1.5; white-space: pre-wrap; overflow-wrap: anywhere; color: #222; }
.b1-variant-readings { margin: 4px 0 0; padding-left: 18px; font-size: 13px; }
.b1-variant-readings li { margin: 3px 0; }
.b1-reading-kind { display: inline-block; margin-right: 4px; padding: 1px 4px; font-size: 10px; color: #555; background: #eeeeee; border-radius: 2px; }
.b1-attribution { font-size: 12px; color: #555; font-family: Georgia, "Times New Roman", serif; }
.b1-variant-notes { margin: 4px 0 0; font-size: 11px; color: #777; }
.b1-variant-commentary { margin-top: 5px; font-size: 12px; }
.b1-variant-commentary summary { cursor: pointer; color: #555; }
.b1-commentary-text { margin-top: 4px; padding: 6px 8px; background: #f7f5ef; border: 1px solid #e7e1cf; border-radius: 3px; font-size: 13px; }
.b1-section-variants { padding: 8px 12px; }
.b1-fragment + .b1-fragment { margin-top: 10px; padding-top: 10px; border-top: 1px dashed #e2e2e2; }
.b1-frag-label, .b1-frag-meta { margin: 0 0 3px; font-size: 11px; color: #777; }
.b1-frag-meta { margin: 4px 0 0; }
.b1-latin { font-family: Georgia, "Times New Roman", serif; font-size: 16px; line-height: 1.55; white-space: pre-wrap; overflow-wrap: anywhere; color: #222; }
.b1-missing { margin: 8px 12px; color: #8a6d3b; }
.b1-details { margin-top: 10px; padding: 8px 12px; background: #f9f9f9; border: 1px solid #e3e3e3; border-radius: 4px; font-size: 13px; }
.b1-details summary { cursor: pointer; font-weight: bold; color: #555; }
.b1-details-body { margin-top: 10px; }
.b1-app-block + .b1-app-block { margin-top: 12px; padding-top: 10px; border-top: 1px dashed #ddd; }
.b1-pre { margin: 4px 0 0; padding: 10px 12px; background: #fff; border: 1px solid #e3e3e3; border-radius: 4px; font-family: Georgia, "Times New Roman", serif; font-size: 14px; line-height: 1.5; white-space: pre-wrap; overflow-wrap: anywhere; }
.b1-puv-pre { font-size: 13px; color: #444; }
.b1-footer-note { margin-top: 24px; font-size: 12px; color: #777; }
@media (max-width: 900px) {
  .b1-layout { grid-template-columns: 1fr; }
  .b1-nav { position: static; max-height: 240px; }
  .b1-chapter-link .b1-nav-title { white-space: normal; }
}
@media (max-width: 720px) {
  .b1-columns-head { display: none; }
  .b1-row { grid-template-columns: 1fr; }
  .b1-col-pua { border-left: 0; border-top: 1px solid #eeeeee; }
  .b1-col::before { display: block; margin-bottom: 4px; font-size: 11px; font-weight: bold; color: #3a87ad; text-transform: uppercase; letter-spacing: .04em; }
  .b1-col-hir::before { content: "HIR · Hirsche 1891"; }
  .b1-col-pua::before { content: "PUA · Puyol, Aronensis 1886"; }
}
@media print {
  .b1-toolbar, .b1-nav { display: none; }
  .js .b1-chapter { display: block; }
  .b1-layout { display: block; }
  .b1-row { page-break-inside: avoid; }
}
"""

    return f"""<!doctype html>
<html lang="es" class="no-js">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{_e(title)} · Experimentos · IMITATIO</title>
<meta name="description" content="Borrador mecánico sin revisión humana del Libro I completo de De Imitatione Christi en HIR y PUA a dos columnas, con el aparato de PUV. Experimento de IMITATIO; no es la edición publicada.">
<meta name="color-scheme" content="light">
<link rel="stylesheet" href="../styles.css">
<link rel="stylesheet" href="experimentos.css">
<style>{css}</style>
</head>
<body>
<a class="skip-link" href="#contenido">Saltar al contenido</a>
<header class="masthead masthead--small">
  <p class="wordmark" aria-label="IMITATIO">IMITATIO</p>
  <div class="masthead-info">
    <p class="tagline">Experimentos · Libro I</p>
    <p class="lede">Borrador mecánico sin revisión humana del Libro I completo: HIR y PUA en paralelo, con el aparato de PUV en desplegables. No es la edición publicada.</p>
  </div>
</header>
<nav class="main-nav" aria-label="Navegación">
  <a class="brand" href="../">IMITATIO</a>
  <ul id="menu-principal">
    <li><a href="../">Volver al inicio</a></li>
    <li><a href="./">Experimentos</a></li>
    <li><a href="../#estado">Estado</a></li>
    <li><a href="../#edicion">Edición</a></li>
  </ul>
</nav>
<main id="contenido">
  <ul class="breadcrumb" aria-label="Ruta de navegación">
    <li><a href="../">Inicio</a></li>
    <li><a href="./">Experimentos</a></li>
    <li class="active" aria-current="page">Libro I a dos columnas</li>
  </ul>

  <div class="b1-warning" role="note">
    <strong>Borrador mecánico.</strong> Texto obtenido por OCR de IA
    (run <code>{_e(run_id)}</code>) y segmentado automáticamente; todas las páginas están
    pendientes de revisión humana. Puede contener errores de OCR, saltos de línea
    o cortes de capítulo imperfectos. <strong>No es la edición publicada</strong> ni
    sustituye a los facsímiles. MSK no se ha tocado ni se muestra.
  </div>

  <section class="b1-intro" aria-labelledby="b1-intro-t">
    <h2 id="b1-intro-t">Libro I completo · HIR y PUA a dos columnas</h2>
    <p>Esta página experimental muestra el resultado del OCR mecánico del
    <strong>Libro I completo</strong> (capítulos 1–25) para poder verlo y valorarlo
    antes de la revisión humana. Se ha generado el
    <time datetime="{_e(timestamp)}">{_fmt_date(timestamp)}</time> a partir de
    <strong>{total_sections or total_hir}</strong> secciones de HIR (texto base)
    proyectadas en <strong>{total_rows or total_pua}</strong> filas finas con los
    <strong>{total_pua}</strong> versículos de PUA, más
    <strong>{total_puv}</strong> páginas de OCR bruto del aparato de PUV en desplegables.</p>
    <p>La división principal es la <strong>sección de HIR</strong> (2–4 bloques
    por capítulo, con su marcador romano visible). Dentro de cada sección se
    muestran filas finas: a la izquierda, el corte literal correspondiente de
    HIR; a la derecha, el versículo o división de PUA (Puyol, Aronensis 1886)
    que la alineación automática asocia a esa fila. El texto de HIR no se
    reescribe: la unión de sus cortes reproduce el original. Las páginas y la
    similitud son mecánicas y <strong>no equivalen a una colación crítica
    revisada</strong>. El aparato crítico de Hirsche se muestra separado del
    cuerpo; el aparato de PUV completo sigue disponible en OCR bruto en
    desplegables. {variants_note} Términos como «HIR» y «PUA» remiten a las
    fuentes registradas en el proyecto.</p>
  </section>

  <div class="b1-toolbar" role="group" aria-label="Navegación por capítulos">
    <label for="b1-chapter-select">Capítulo</label>
    <select id="b1-chapter-select" autocomplete="off">{''.join(options)}</select>
    <button type="button" class="b1-btn" id="b1-prev" aria-label="Capítulo anterior">← Anterior</button>
    <button type="button" class="b1-btn" id="b1-next" aria-label="Capítulo siguiente">Siguiente →</button>
    <span class="b1-position" id="b1-position" aria-live="polite">Capítulo 1 de 25</span>
  </div>

  <div class="b1-layout">
    <nav class="b1-nav" aria-label="Capítulos del Libro I">
      <h2>Capítulos</h2>
      {''.join(nav_links)}
    </nav>
    <div class="b1-content">
      {sections}
      <p class="b1-footer-note">Página experimental generada localmente por
      <code>scripts/build_book1_web.py</code>; datos derivados de los runs OCR y
      de los mapas de página. Sin revisión humana. Si JavaScript está desactivado
      se muestran todos los capítulos seguidos.</p>
    </div>
  </div>
</main>
<footer class="site-footer">
  <p><strong>IMITATIO</strong> · Experimentos · <a href="../">Volver al inicio</a> · <a href="./">Todos los experimentos</a></p>
  <p>Borrador mecánico sin revisión humana; no es la edición publicada.</p>
</footer>
<script>{script}</script>
</body>
</html>
"""
