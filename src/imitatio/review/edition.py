"""Edición paginada y aparato crítico tradicional derivados de la mesa local.

La edición paginada es una vista **derivada de solo lectura**: toma el texto
efectivo de la capa de trabajo (fragmentos PUA y variantes PUV con sus eventos
locales), recompone la paginación siguiendo el texto, numera las líneas de nuevo
y formatea debajo de cada página el aparato crítico en estilo tradicional:

    N. lema] lectura testigos; om. testigos | comentario

No modifica originales ni inventa lecturas, testigos, lemas o anclajes. Las
variantes cuyo lema no se puede anclar con seguridad al texto paginado se
separan en un bloque «sin anclar / revisar» con su referencia de versículo.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from imitatio.alignment.segments import normalize_comparison
from imitatio.review.workbench import (
    build_workbench_chapter,
    list_witness_catalog,
)

EDITION_LINE_WIDTH = 60
EDITION_LINES_PER_PAGE = 26

EDITION_SOURCES = {
    "PUA": {
        "source": "PUA",
        "label": "Puyol · Aronensis",
        "preferred_witness": "W-KEMP",
        "preferred_rule": (
            "En la edición de Puyol se coloca primero el testigo Kempensis "
            "(s2) cuando consta en la lectura, para facilitar el contraste."
        ),
    },
    "HIR": {
        "source": "HIR",
        "label": "Hirsche",
        "preferred_witness": "W-ARON",
        "preferred_rule": (
            "En la edición de Hirsche se colocará primero el testigo Aronensis "
            "(a1) cuando consta en la lectura."
        ),
    },
}


def normalize_edition_source(value: str | None) -> str:
    raw = str(value or "PUA").strip().upper().replace(" ", "_")
    if raw in {"PUA", "PUYOL", "PUYOL_ARONENSIS", "ARONENSIS"}:
        return "PUA"
    if raw in {"HIR", "HIRSCHE", "HIRSCH", "HIRSCHE_1891"}:
        return "HIR"
    raise ValueError(f"Fuente de edición no reconocida: {value!r}")


def _flatten_lines(text: str | None) -> str:
    """Une líneas de un texto sin perder caracteres visibles.

    Si una línea termina en guion, la siguiente se une directamente (`San-` +
    `ctórum` -> `San-ctórum`); en los demás casos se separa con un espacio.
    Solo se colapsan espacios en los extremos y saltos de línea.
    """
    lines = [line.strip() for line in str(text or "").splitlines() if line.strip()]
    out = ""
    for line in lines:
        if not out:
            out = line
        elif out.endswith("-"):
            out += line
        else:
            out += " " + line
    return out


def _wrap_line_text(text: str, width: int) -> list[str]:
    words = text.split()
    if not words:
        return []
    lines: list[str] = []
    current = ""
    for word in words:
        if not current:
            current = word
        elif len(current) + 1 + len(word) <= width:
            current += " " + word
        else:
            lines.append(current)
            current = word
    if current:
        lines.append(current)
    return lines


def _edition_lines(
    chapter_data: dict[str, Any], width: int = EDITION_LINE_WIDTH
) -> list[dict[str, Any]]:
    lines: list[dict[str, Any]] = []
    line_number = 0
    for record in chapter_data.get("puyol_verses") or []:
        verse_text = _flatten_lines(record.get("text"))
        wrapped = _wrap_line_text(verse_text, width)
        if not wrapped:
            continue
        for index, text in enumerate(wrapped):
            line_number += 1
            lines.append(
                {
                    "line_number": line_number,
                    "text": text,
                    "verse": record.get("verse"),
                    "verse_start": index == 0,
                    "verse_inferred": bool(record.get("inferred")),
                    "fragment_id": record.get("fragment_id"),
                }
            )
    return lines


def _catalog_index(witnesses: list[dict[str, Any]]) -> tuple[dict[str, dict[str, Any]], set[str]]:
    by_id: dict[str, dict[str, Any]] = {}
    known_labels: set[str] = set()
    for item in witnesses:
        wid = str(item.get("witness_id") or "")
        if not wid:
            continue
        by_id[wid] = item
        for key in ("siglum",):
            value = item.get(key)
            if value:
                known_labels.add(str(value).casefold())
        for value in item.get("sigla") or []:
            if value:
                known_labels.add(str(value).casefold())
        for key in ("name", "editorial_name", "witness_id"):
            value = item.get(key)
            if value:
                known_labels.add(str(value).casefold())
    return by_id, known_labels


def _witness_label(witness_id: str, catalog: dict[str, dict[str, Any]]) -> str:
    item = catalog.get(witness_id) or {}
    return str(item.get("siglum") or witness_id)


def _reading_witness_labels(
    reading: dict[str, Any],
    catalog: dict[str, dict[str, Any]],
    known_labels: set[str],
    preferred_witness: str | None,
) -> tuple[list[str], list[str], bool]:
    """Devuelve (etiquetas ordenadas, colectivas, kemp/aron presente)."""
    explicit_ids = [str(item) for item in (reading.get("witness_ids_explicit") or [])]
    preferred_present = bool(preferred_witness and preferred_witness in explicit_ids)
    if preferred_present:
        explicit_ids = [preferred_witness] + [
            item for item in explicit_ids if item != preferred_witness
        ]
    labels: list[str] = []
    seen: set[str] = set()

    def add(label: str) -> None:
        value = str(label or "").strip()
        if value and value not in seen:
            seen.add(value)
            labels.append(value)

    for wid in explicit_ids:
        add(_witness_label(wid, catalog))

    collectives = [
        str(item).strip()
        for item in (reading.get("collective_expressions") or [])
        if str(item).strip()
    ]
    original_ids = (
        reading.get("original_witness_ids_explicit")
        or reading.get("witness_ids_explicit")
        or []
    )
    original_labels = {
        _witness_label(str(wid), catalog) for wid in original_ids if str(wid)
    }
    # Siglas o nombres explícitos no catalogados que la extracción conservó en
    # attribution_labels; se excluyen los que pertenecen a testigos del catálogo
    # (para que quitar un testigo en la mesa no lo reintroduzca) y las colectivas.
    for raw_label in reading.get("attribution_labels") or []:
        label = str(raw_label or "").strip()
        if not label:
            continue
        if label in original_labels or label.casefold() in known_labels:
            continue
        if label in collectives:
            continue
        add(label)
    for collective in collectives:
        add(collective)
    return labels, collectives, preferred_present


def _readings_display(
    variant: dict[str, Any],
    catalog: dict[str, dict[str, Any]],
    known_labels: set[str],
    preferred_witness: str | None,
) -> tuple[str, list[dict[str, Any]]]:
    lemma_flat = _flatten_lines(variant.get("base_text"))
    parts: list[str] = []
    structured: list[dict[str, Any]] = []

    for reading in variant.get("readings") or []:
        raw_text = reading.get("text")
        is_base = bool(reading.get("is_base_reading"))
        is_omission = raw_text is None
        reading_text = "" if raw_text is None else _flatten_lines(str(raw_text))
        labels, collectives, preferred_present = _reading_witness_labels(
            reading, catalog, known_labels, preferred_witness
        )
        witness_text = ", ".join(labels)

        show_text = True
        if is_base and not is_omission and reading_text == lemma_flat:
            # La lectura base coincide con el lema: en el aparato tradicional
            # se muestran solo sus testigos (indican quiénes leen el lema).
            show_text = False

        if is_omission:
            body = "om."
            if witness_text:
                body += " " + witness_text
            else:
                body += " [sin testigo]"
        elif show_text:
            body = reading_text
            if witness_text:
                body += " " + witness_text
            else:
                body += " [sin testigo]"
        else:
            if not witness_text:
                continue
            body = witness_text

        parts.append(body)
        structured.append(
            {
                "reading_id": reading.get("reading_id"),
                "text": None if is_base and not show_text else reading_text,
                "display": body,
                "is_base_reading": is_base,
                "is_omission": is_omission,
                "witness_labels": labels,
                "collective_expressions": collectives,
                "preferred_witness_present": preferred_present,
            }
        )

    if not parts:
        parts.append("[sin lecturas registradas]")
    return "; ".join(parts), structured


def _commentary_text(variant: dict[str, Any]) -> str:
    comments: list[str] = []
    for commentary in variant.get("commentaries") or []:
        text = _flatten_lines(commentary.get("text"))
        if text:
            comments.append(text)
    return " | ".join(comments)


def _make_entry(
    variant: dict[str, Any],
    *,
    line_number: int | None,
    label: str,
    anchor_status: str,
    anchor_note: str | None,
    catalog: dict[str, dict[str, Any]],
    known_labels: set[str],
    preferred_witness: str | None,
    order_index: int,
) -> dict[str, Any]:
    lemma = _flatten_lines(variant.get("base_text"))
    readings_text, readings = _readings_display(
        variant, catalog, known_labels, preferred_witness
    )
    commentary = _commentary_text(variant)
    shown_lemma = lemma if lemma else "(sin lema)"
    body = f"{shown_lemma}] {readings_text}"
    formatted = f"{label} {body}"
    if commentary:
        formatted += f" | {commentary}"
    reference = variant.get("apparatus_reference") or {}
    return {
        "variant_id": variant.get("variant_id") or variant.get("id"),
        "line_number": line_number,
        "label": label,
        "anchor_status": anchor_status,
        "anchor_note": anchor_note,
        "lemma": lemma,
        "readings_text": readings_text,
        "readings": readings,
        "commentary": commentary,
        "text": formatted,
        "categories": list(variant.get("categories") or []),
        "reference": reference,
        "order_index": order_index,
        "locator": variant.get("locator") or {},
        "pdf_page": variant.get("pdf_page"),
        "printed_page": variant.get("printed_page"),
        "entry_number": variant.get("entry_number"),
        "edited": bool(variant.get("edited")),
        "edited_fields": list(variant.get("edited_fields") or []),
        "review_status": variant.get("review_status") or "needs_review",
    }


def _find_occurrences(tokens: list[str], lemma: list[str]) -> list[int]:
    if not lemma:
        return []
    found: list[int] = []
    start = 0
    last_start = len(tokens) - len(lemma)
    while start <= last_start:
        try:
            index = tokens.index(lemma[0], start)
        except ValueError:
            break
        if tokens[index:index + len(lemma)] == lemma:
            found.append(index)
        start = index + 1
    return found


def _build_apparatus(
    chapter_data: dict[str, Any],
    lines: list[dict[str, Any]],
    catalog: dict[str, dict[str, Any]],
    known_labels: set[str],
    preferred_witness: str | None,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    lines_by_verse: dict[int, list[dict[str, Any]]] = {}
    for line in lines:
        verse = line.get("verse")
        if verse is None:
            continue
        lines_by_verse.setdefault(int(verse), []).append(line)

    verse_token_data: dict[int, tuple[list[str], list[int]]] = {}
    for verse, verse_lines in lines_by_verse.items():
        tokens: list[str] = []
        token_lines: list[int] = []
        for line in verse_lines:
            line_tokens = normalize_comparison(line.get("text") or "")
            tokens.extend(line_tokens)
            token_lines.extend([int(line["line_number"])] * len(line_tokens))
        verse_token_data[verse] = (tokens, token_lines)

    title = _flatten_lines(chapter_data.get("puyol_title"))
    entries: list[dict[str, Any]] = []
    unanchored: list[dict[str, Any]] = []

    for order_index, variant in enumerate(chapter_data.get("variants") or []):
        reference = variant.get("apparatus_reference")
        kind = reference.get("kind") if isinstance(reference, dict) else None
        verse = reference.get("verse") if isinstance(reference, dict) else None
        lemma_tokens = normalize_comparison(variant.get("base_text") or "")

        line_number: int | None = None
        anchor_status = "sin_anclar"
        anchor_note: str | None = None
        label = "s. l."

        if kind == "title":
            if title:
                anchor_status = "title"
                label = "Título."
            else:
                anchor_status = "titulo_no_localizado"
                anchor_note = "Variante de título sin título de capítulo localizado."
        elif kind == "verse" and verse is not None:
            verse_number = int(verse)
            label = f"v. {verse_number}."
            if verse_number not in verse_token_data:
                anchor_status = "versiculo_no_localizado"
                anchor_note = (
                    f"El versículo Puyol {verse_number} no tiene texto paginado; "
                    "variante sin número de línea."
                )
            elif not lemma_tokens:
                anchor_status = "lema_vacio"
                anchor_note = (
                    "La variante no trae lema en la capa PUV; sin número de línea."
                )
            else:
                tokens, token_lines = verse_token_data[verse_number]
                occurrences = _find_occurrences(tokens, lemma_tokens)
                if len(occurrences) == 1:
                    line_number = int(token_lines[occurrences[0]])
                    label = f"{line_number}."
                    anchor_status = "exact"
                elif len(occurrences) > 1:
                    anchor_status = "lema_ambiguo"
                    anchor_note = (
                        "El lema aparece más de una vez en el versículo; "
                        "variante sin número de línea."
                    )
                else:
                    anchor_status = "lema_no_localizado"
                    anchor_note = (
                        "El lema no se localiza literalmente en el versículo "
                        "paginado; variante sin número de línea."
                    )
        else:
            anchor_status = "sin_referencia"
            anchor_note = (
                "La variante no tiene referencia de título o versículo Puyol; "
                "sin número de línea."
            )

        entry = _make_entry(
            variant,
            line_number=line_number,
            label=label,
            anchor_status=anchor_status,
            anchor_note=anchor_note,
            catalog=catalog,
            known_labels=known_labels,
            preferred_witness=preferred_witness,
            order_index=order_index,
        )
        if anchor_status in {"exact", "title"}:
            entries.append(entry)
        else:
            unanchored.append(entry)
    return entries, unanchored


def _build_puyol_edition(
    chapter_data: dict[str, Any],
    witnesses: list[dict[str, Any]],
    *,
    line_width: int = EDITION_LINE_WIDTH,
    lines_per_page: int = EDITION_LINES_PER_PAGE,
) -> dict[str, Any]:
    if line_width < 20:
        raise ValueError("El ancho de línea de la edición debe ser >= 20")
    if lines_per_page < 2:
        raise ValueError("Las líneas por página deben ser >= 2")
    catalog, known_labels = _catalog_index(witnesses)
    source_meta = EDITION_SOURCES["PUA"]
    preferred_witness = source_meta["preferred_witness"]
    preferred_info = catalog.get(preferred_witness) or {}

    lines = _edition_lines(chapter_data, line_width)
    entries, unanchored = _build_apparatus(
        chapter_data, lines, catalog, known_labels, preferred_witness
    )
    pages: list[dict[str, Any]] = []
    for page_index in range(0, len(lines), lines_per_page):
        page_lines = lines[page_index:page_index + lines_per_page]
        pages.append(
            {
                "page": len(pages) + 1,
                "line_start": page_lines[0]["line_number"],
                "line_end": page_lines[-1]["line_number"],
                "lines": page_lines,
                "apparatus": [],
            }
        )
    for entry in entries:
        if not pages:
            break
        if entry["anchor_status"] == "title":
            page = pages[0]
        else:
            line_number = int(entry["line_number"])
            page_index = (line_number - 1) // lines_per_page
            if page_index < 0 or page_index >= len(pages):
                unanchored.append(entry)
                continue
            page = pages[page_index]
        page["apparatus"].append(entry)

    for page in pages:
        page["apparatus"].sort(
            key=lambda item: (
                0 if item["anchor_status"] == "title" else 1,
                item["line_number"] or 0,
                item["order_index"],
            )
        )
    unanchored.sort(key=lambda item: item["order_index"])

    editing = chapter_data.get("editing") or {}
    return {
        "source": "PUA",
        "source_label": source_meta["label"],
        "chapter": int(chapter_data.get("chapter") or 0),
        "title": chapter_data.get("puyol_title")
        or chapter_data.get("pua_title")
        or chapter_data.get("hir_title"),
        "status": chapter_data.get("status") or "machine_prepared_pending_review",
        "human_reviewed": False,
        "editorial_note": (
            "Borrador mecánico derivado de la capa local; revisión humana "
            "pendiente. La paginación y los números de línea son nuevos y "
            "siguen el texto; los originales no se modifican."
        ),
        "line_width": line_width,
        "lines_per_page": lines_per_page,
        "total_lines": len(lines),
        "pages": pages,
        "unanchored": unanchored,
        "preferred_witness": {
            "witness_id": preferred_witness,
            "siglum": preferred_info.get("siglum"),
            "name": preferred_info.get("name"),
            "editorial_name": preferred_info.get("editorial_name"),
            "rule": source_meta["preferred_rule"],
            "found_in_catalog": bool(preferred_info),
        },
        "summary": {
            "pages": len(pages),
            "lines": len(lines),
            "apparatus_entries": len(entries) + len(unanchored),
            "anchored": len(entries),
            "unanchored": len(unanchored),
            "title_entries": sum(
                1 for item in entries if item["anchor_status"] == "title"
            ),
            "events_count": int(editing.get("events_count") or 0),
        },
        "editing": {
            "working_layer": True,
            "originals_untouched": True,
            "events_count": int(editing.get("events_count") or 0),
            "events_file": editing.get("events_file"),
        },
    }


def build_edition(
    root: Path,
    chapter: int,
    *,
    source: str = "PUA",
    run_ids: list[str] | None = None,
    line_width: int = EDITION_LINE_WIDTH,
    lines_per_page: int = EDITION_LINES_PER_PAGE,
) -> dict[str, Any] | None:
    """Construye la edición paginada efectiva de un capítulo.

    De momento solo está implementada la fuente Puyol (PUA); Hirsche (HIR) se
    reserva para la fase siguiente. Lanza ValueError si la fuente no existe o
    no está disponible.
    """
    normalized = normalize_edition_source(source)
    if normalized == "HIR":
        raise ValueError(
            "La edición paginada de Hirsche aún no está disponible; "
            "esta primera entrega es la de Puyol · Aronensis."
        )
    chapter_data = build_workbench_chapter(root, chapter, run_ids)
    if chapter_data is None:
        return None
    witnesses = list_witness_catalog(root)
    return _build_puyol_edition(
        chapter_data,
        witnesses,
        line_width=line_width,
        lines_per_page=lines_per_page,
    )
