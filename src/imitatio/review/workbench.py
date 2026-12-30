"""Mesa de trabajo local del Libro I: texto editable + capa de cambios.

La interfaz local no modifica los artefactos originales (OCR, fragmentos,
variantes ni PDFs). Las ediciones, marcas de rol y reordenaciones se guardan
como eventos append-only en una capa de trabajo ignorada por Git:

    data/reviews/book-01/workbench_events.jsonl

Cada capítulo se sirve reconstruyendo el estado efectivo a partir de los datos
originales y de esos eventos. Todo es local, sin API y sin coste.
"""

from __future__ import annotations

import copy
from datetime import datetime, timezone
import json
from pathlib import Path
import re
import threading
from typing import Any
from uuid import uuid4

from imitatio.alignment.apparatus import (
    build_pua_verse_index,
    reference_for_variant,
    split_pua_fragment_text,
)
from imitatio.alignment.segments import SUPERSCRIPT_CHARS
from imitatio.core.books import book_prefix, book_slug, normalize_book
from imitatio.extraction.variants import load_converted_variants
from imitatio.review.locate import (
    locate_in_page,
    merge_highlight_boxes,
    merge_paragraph_boxes,
)
from imitatio.review.library import (
    _image_rel,
    _load_artifacts,
    get_book_chapter,
    get_msk_info,
    page_image_path,
    resolve_runs,
)

WORKBENCH_REL = Path("data") / "reviews" / "book-01"
EVENTS_FILENAME = "workbench_events.jsonl"


def workbench_rel(book: int = 1) -> Path:
    return Path("data") / "reviews" / book_slug(book)

ALLOWED_ROLES = ("main_text", "note", "page_number", "heading", "other", "excluded")
ALLOWED_ACTIONS = (
    "set_text",
    "set_role",
    "set_verse",
    "set_field",
    "set_witnesses",
    "set_review_status",
    "split",
    "reorder",
    "restore",
)
REVIEW_STATUSES = (
    "unprocessed",
    "machine_processed",
    "machine_checked",
    "needs_review",
    "human_reviewed",
    "human_verified",
    "approved",
    "superseded",
    "disputed",
)

_EVENT_LOCK = threading.Lock()


def events_path(root: Path, book: int = 1) -> Path:
    return Path(root) / workbench_rel(book) / EVENTS_FILENAME


def chapter_prefix(chapter: int, book: int = 1) -> str:
    return f"{book_prefix(book)}-C{int(chapter):03d}"


def _page_links(root: Path, source_id: str, pages: list[int]) -> list[dict[str, Any]]:
    links: list[dict[str, Any]] = []
    for page in pages:
        image = page_image_path(root, source_id, int(page))
        links.append(
            {
                "pdf_page": int(page),
                "image_url": f"/media/page/{source_id}/{int(page)}" if image else None,
            }
        )
    return links


def _artifact_reading_text(
    artifacts: dict[tuple[str, int], dict[str, Any]],
    source_id: str,
    page_number: int,
) -> str:
    entry = artifacts.get((str(source_id).upper(), int(page_number)))
    if not entry:
        return ""
    artifact = entry.get("artifact") or {}
    return str(artifact.get("reading_text") or artifact.get("text") or "")


def _hint_fraction(page_text: str, target: str) -> float | None:
    if not page_text or not target:
        return None
    value = target.strip()
    if not value:
        return None
    needles: list[str] = []
    first_line = value.splitlines()[0].strip()
    if len(first_line) >= 8:
        needles.append(first_line[:70])
    needles.append(value[:70])
    for needle in needles:
        if not needle:
            continue
        position = page_text.find(needle)
        if position >= 0:
            fraction = (position + len(needle) / 2) / max(1, len(page_text))
            return max(0.0, min(1.0, fraction))
    return None


def _attach_page_highlights(
    root: Path,
    items: list[dict[str, Any]],
    artifacts: dict[tuple[str, int], dict[str, Any]],
) -> None:
    """Añade cajas normalizadas del PDF a los enlaces de página de cada elemento."""
    for item in items:
        links = item.get("page_links") or []
        if not links:
            continue
        is_variant = item.get("target_type") == "variant"
        source_id = "PUV" if is_variant else str(item.get("source_id") or "HIR")
        target = str(
            item.get("original_base_text")
            if is_variant
            else item.get("original_text")
        ) if (item.get("original_base_text") or item.get("original_text")) else str(
            item.get("base_text") if is_variant else item.get("text") or ""
        )
        locator = item.get("locator") or {}
        target_page = int(
            locator.get("pdf_page") or item.get("pdf_page") or 0
        ) if is_variant else 0
        char_start = locator.get("char_start") if is_variant else None
        char_end = locator.get("char_end") if is_variant else None
        if is_variant and target_page:
            page_text = _artifact_reading_text(artifacts, "PUV", target_page)
            if (
                page_text
                and isinstance(char_start, int)
                and isinstance(char_end, int)
                and 0 <= char_start < char_end <= len(page_text)
            ):
                span = page_text[char_start:char_end].strip()
                if span:
                    target = span
        for link in links:
            page_number = int(link.get("pdf_page") or 0)
            if not page_number:
                continue
            page_text = _artifact_reading_text(artifacts, source_id, page_number)
            hint: float | None = None
            if (
                is_variant
                and page_number == target_page
                and isinstance(char_start, int)
                and isinstance(char_end, int)
                and char_end > char_start
                and page_text
            ):
                hint = max(
                    0.0,
                    min(1.0, ((char_start + char_end) / 2) / max(1, len(page_text))),
                )
            elif page_text:
                hint = _hint_fraction(page_text, target)
            highlights = locate_in_page(
                root,
                source_id,
                page_number,
                target,
                hint_fraction=hint,
            )
            if highlights and (
                source_id in {"PUA", "PUV"}
                or (source_id == "HIR" and item.get("kind") == "hir_fragment")
            ):
                # En Puyol, variantes y fragmentos finos de HIR basta un
                # rectángulo aproximado del área.
                highlights = merge_highlight_boxes(highlights)
            elif highlights and source_id == "HIR":
                # Fallback de sección HIR sin alineación fina: bloques de párrafo.
                highlights = merge_paragraph_boxes(highlights)
            if highlights:
                link["highlights"] = highlights


def _load_fine_sections(
    root: Path, chapter: int, book: int = 1
) -> list[dict[str, Any]] | None:
    path = (
        Path(root)
        / "data"
        / "structured"
        / book_slug(book)
        / "fine"
        / f"chapter-{int(chapter):03d}.json"
    )
    if not path.is_file():
        return None
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None
    sections = data.get("sections")
    if isinstance(sections, list) and sections:
        return [item for item in sections if isinstance(item, dict)]
    return None


def _extract_section_marker(text: str | None) -> str | None:
    match = re.match(r"^\s*(?:\(?\d+\)?\s*)?([IVXLC]+)\b", str(text or ""))
    return match.group(1) if match else None


def _clean_hir_editable_text(
    text: str | None,
    *,
    section_start: bool = False,
    section_marker: str | None = None,
) -> str:
    """Texto HIR limpio solo para la capa editable de la mesa de trabajo.

    Quita espacios/saltos de línea en los extremos de cada fragmento, los
    números de línea de Hirsche al inicio de línea (incluidas líneas que solo
    contienen el número) y, en el primer fragmento de una sección, el marcador
    romano de inicio de sección. Los datos originales no se modifican; el
    texto bruto se conserva en ``raw_text``.
    """
    value = str(text or "").strip()
    if not value:
        return ""
    lines = value.splitlines()
    if section_start and lines:
        # Ejemplos reales: "I. Qui...", "35 II. In quibus...", "1. Felix..."
        lines[0] = re.sub(
            r"^\s*(?:\d{1,3}\s+)?(?:[IVXLC]+|\d{1,2})\.\s*",
            "",
            lines[0],
        )
    cleaned: list[str] = []
    for raw_line in lines:
        line = raw_line.strip()
        if not line:
            continue
        if re.fullmatch(r"\d{1,3}", line):
            continue
        line = re.sub(r"^\d{1,3}[ \t]+", "", line).strip()
        if line:
            cleaned.append(line)
    return "\n".join(cleaned).strip()


_PUA_ROMAN_RE = re.compile(
    r"^((?:XXIV|XXIII|XXII|XXI|XX|XIX|XVIII|XVII|XVI|XV|XIV|XIII|XII|XI|X|IX|VIII|VII|VI|V|IV|III|II|I))"
    r"(?=$|[.,:\s§º]|[" + re.escape(SUPERSCRIPT_CHARS) + r"]|\d)"
)
_PUA_SUPERSCRIPT_RE = re.compile(
    r"^[" + re.escape(SUPERSCRIPT_CHARS) + r"]+\s*"
)
_PUA_ARABIC_RE = re.compile(r"^\d{1,3}(?:[.,:]\s*|\s+)")


def _strip_pua_leading_markers(line: str) -> str:
    value = str(line or "").lstrip()
    for _ in range(4):
        changed = False
        roman = _PUA_ROMAN_RE.match(value)
        if roman:
            value = value[roman.end():].lstrip()
            while value[:1] in ".,:§º":
                value = value[1:].lstrip()
            changed = True
        superscript = _PUA_SUPERSCRIPT_RE.match(value)
        if superscript:
            value = value[superscript.end():]
            changed = True
        else:
            arabic = _PUA_ARABIC_RE.match(value)
            if arabic:
                value = value[arabic.end():]
                changed = True
        while value[:1] in "§ ":
            value = value[1:].lstrip()
        if not changed:
            break
    return value.strip()


def _clean_pua_editable_text(text: str | None) -> str:
    """Texto PUA limpio solo para la mesa de trabajo: sin números ni secciones."""
    cleaned: list[str] = []
    for raw_line in str(text or "").strip().splitlines():
        line = _strip_pua_leading_markers(raw_line)
        if line:
            cleaned.append(line)
    return "\n".join(cleaned).strip()


def _clean_editable_fragment_text(item: dict[str, Any], text: str | None) -> str:
    kind = str(item.get("kind") or "")
    if kind == "pua_fragment":
        return _clean_pua_editable_text(text)
    if kind in {"hir_fragment", "hir_section"}:
        return _clean_hir_editable_text(
            text,
            section_start=(
                kind == "hir_section" or item.get("row_number") == 1
            ),
            section_marker=item.get("section_marker"),
        )
    return str(text or "")


def _fine_row_pages(
    row_text: str,
    section_pages: list[int],
    artifacts: dict[tuple[str, int], dict[str, Any]],
) -> list[int]:
    lines = [
        line.strip()
        for line in str(row_text or "").splitlines()
        if len(line.strip()) >= 8
    ]
    if not lines:
        return list(section_pages)
    matched: list[int] = []
    for page_number in section_pages:
        page_text = _artifact_reading_text(artifacts, "HIR", int(page_number))
        if not page_text:
            continue
        if any(line in page_text or line[:30] in page_text for line in lines):
            matched.append(int(page_number))
    return matched or list(section_pages)


def _read_events(root: Path, book: int = 1) -> list[dict[str, Any]]:
    path = events_path(root, book)
    if not path.is_file():
        return []
    events: list[dict[str, Any]] = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        try:
            event = json.loads(line)
        except json.JSONDecodeError:
            continue
        if isinstance(event, dict):
            events.append(event)
    return events


def _base_chapter(
    root: Path,
    chapter: int,
    run_ids: list[str] | None = None,
    *,
    include_highlights: bool = True,
    book: int = 1,
) -> dict[str, Any] | None:
    """Construye el capítulo base (sin eventos) a partir de los datos actuales."""
    root = Path(root)
    book = normalize_book(book)
    legacy = get_book_chapter(root, book, chapter)
    if legacy is None:
        return None
    prefix = chapter_prefix(chapter, book)

    verse_index = build_pua_verse_index(root, chapter, book=book, prefix=prefix)
    puyol_verses: list[dict[str, Any]] = []
    for chunk in verse_index["verses"]:
        pages = [int(page) for page in (chunk.get("pages") or [])]
        raw_chunk_text = str(chunk.get("text") or "")
        clean_chunk_text = _clean_pua_editable_text(raw_chunk_text)
        puyol_verses.append(
            {
                "verse": int(chunk["verse"]),
                "visible_verse": chunk.get("visible_verse"),
                "inferred": bool(chunk.get("inferred")),
                "inferred_reason": chunk.get("inferred_reason"),
                "text": clean_chunk_text,
                "original_text": clean_chunk_text,
                "raw_text": raw_chunk_text,
                "fragment_seq": int(chunk.get("fragment_seq") or 0),
                "fragment_id": chunk.get("fragment_id"),
                "pages": pages,
                "page_links": _page_links(root, "PUA", pages),
                "aligned_passage_id": chunk.get("aligned_passage_id"),
            }
        )
    verse_chunks_by_fragment: dict[int, list[dict[str, Any]]] = {}
    for record in puyol_verses:
        verse_chunks_by_fragment.setdefault(int(record["fragment_seq"]), []).append(
            record
        )

    artifacts = _load_artifacts(root, resolve_runs(root, run_ids))
    fine_sections = _load_fine_sections(root, chapter, book)
    hir_fragments: list[dict[str, Any]] = []
    hir_sections: list[dict[str, Any]] = []
    pua_fragments: list[dict[str, Any]] = []
    pua_page_numbers: list[int] = []
    for match in legacy.get("matches") or []:
        passage_id = str(match.get("passage_id"))
        hir_pages = [int(p) for p in (match.get("hir_pages") or [])]
        if not fine_sections:
            section_id = f"HIR:{passage_id}"
            marker = match.get("section_marker") or _extract_section_marker(
                match.get("hir_text")
            )
            raw_text = str(match.get("hir_text") or "")
            clean_text = _clean_hir_editable_text(
                raw_text, section_start=True, section_marker=marker
            )
            hir_fragments.append(
                {
                    "id": section_id,
                    "target_type": "fragment",
                    "source_id": "HIR",
                    "kind": "hir_section",
                    "passage_id": passage_id,
                    "section_marker": marker,
                    "text": clean_text,
                    "original_text": clean_text,
                    "raw_text": raw_text,
                    "role": "main_text",
                    "original_role": "main_text",
                    "review_status": "needs_review",
                    "pages": hir_pages,
                    "page_links": _page_links(root, "HIR", hir_pages),
                }
            )
            hir_sections.append(
                {
                    "id": section_id,
                    "passage_id": passage_id,
                    "section_marker": marker,
                    "label": f"Sección {marker}" if marker else f"Sección {match.get('unit') or ''}".strip(),
                    "unit": match.get("unit"),
                    "pages": hir_pages,
                    "page_links": _page_links(root, "HIR", hir_pages),
                    "fragment_ids": [section_id],
                    "text": match.get("hir_text") or "",
                }
            )
        for pua in match.get("pua_fragments") or []:
            seq = int(pua.get("seq") or 0)
            pages = [int(p) for p in (pua.get("pages") or [])]
            for page in pages:
                if page not in pua_page_numbers:
                    pua_page_numbers.append(page)
            fragment_chunks = verse_chunks_by_fragment.get(seq) or []
            first_chunk = fragment_chunks[0] if fragment_chunks else None
            last_chunk = fragment_chunks[-1] if fragment_chunks else None
            effective_verse = (
                first_chunk["verse"] if first_chunk else pua.get("verse")
            )
            inferred_verse = bool(first_chunk.get("inferred")) if first_chunk else False
            raw_pua_text = str(pua.get("text") or "")
            clean_pua_text = _clean_pua_editable_text(raw_pua_text)
            pua_fragments.append(
                {
                    "id": f"PUA:{prefix}-S{seq:03d}",
                    "target_type": "fragment",
                    "source_id": "PUA",
                    "kind": "pua_fragment",
                    "passage_id": passage_id,
                    "seq": seq,
                    "verse": pua.get("verse"),
                    "verse_effective": effective_verse,
                    "verse_inferred": inferred_verse,
                    "verse_range": (
                        [first_chunk["verse"], last_chunk["verse"]]
                        if first_chunk and last_chunk
                        else None
                    ),
                    "original_verse": pua.get("verse"),
                    "original_verse_effective": effective_verse,
                    "original_verse_inferred": inferred_verse,
                    "section_marker": pua.get("section_marker"),
                    "text": clean_pua_text,
                    "original_text": clean_pua_text,
                    "raw_text": raw_pua_text,
                    "role": "main_text",
                    "original_role": "main_text",
                    "review_status": "needs_review",
                    "pages": pages,
                    "page_links": _page_links(root, "PUA", pages),
                }
            )
    if fine_sections:
        matches_by_pid = {
            str(match.get("passage_id")): match
            for match in legacy.get("matches") or []
        }
        for section in fine_sections:
            passage_id = str(section.get("passage_id") or "")
            match = matches_by_pid.get(passage_id) or {}
            marker = (
                section.get("section_marker")
                or match.get("section_marker")
                or _extract_section_marker(section.get("hir_text"))
            )
            section_pages = [
                int(page)
                for page in (
                    section.get("hir_pages")
                    or match.get("hir_pages")
                    or []
                )
            ]
            section_id = f"HIR:{passage_id}"
            fragment_ids: list[str] = []
            for row in section.get("rows") or []:
                if not isinstance(row, dict):
                    continue
                row_number = int(row.get("row_number") or 0)
                fine_id = str(
                    row.get("fine_id")
                    or f"{passage_id}-F{row_number:03d}"
                )
                row_text = str(row.get("hir_text") or "")
                clean_text = _clean_hir_editable_text(
                    row_text,
                    section_start=(row_number == 1),
                    section_marker=marker,
                )
                pages = _fine_row_pages(row_text, section_pages, artifacts)
                fragment_id = f"HIR:{fine_id}"
                hir_fragments.append(
                    {
                        "id": fragment_id,
                        "target_type": "fragment",
                        "source_id": "HIR",
                        "kind": "hir_fragment",
                        "passage_id": passage_id,
                        "fine_id": fine_id,
                        "row_number": row_number,
                        "section_id": section_id,
                        "section_marker": marker,
                        "text": clean_text,
                        "original_text": clean_text,
                        "raw_text": row_text,
                        "role": "main_text",
                        "original_role": "main_text",
                        "review_status": "needs_review",
                        "empty_hir": bool(row.get("empty_hir")),
                        "pages": pages,
                        "page_links": _page_links(root, "HIR", pages),
                    }
                )
                fragment_ids.append(fragment_id)
            hir_sections.append(
                {
                    "id": section_id,
                    "passage_id": passage_id,
                    "section_marker": marker,
                    "label": (
                        f"Sección {marker}"
                        if marker
                        else f"Sección {section.get('unit') or match.get('unit') or ''}".strip()
                    ),
                    "unit": section.get("unit") or match.get("unit"),
                    "pages": section_pages,
                    "page_links": _page_links(root, "HIR", section_pages),
                    "fragment_ids": fragment_ids,
                    "text": section.get("hir_text")
                    or match.get("hir_text")
                    or "",
                }
            )
    hir_fragments.sort(key=lambda item: item["id"])
    pua_fragments.sort(key=lambda item: item["seq"])

    notes: list[dict[str, Any]] = []
    for index, block in enumerate(legacy.get("hir_apparatus") or [], 1):
        pdf_page = block.get("pdf_page")
        pages = [int(pdf_page)] if pdf_page else []
        notes.append(
            {
                "id": f"NOTE:HIR:{prefix}-A{index:02d}",
                "target_type": "note",
                "source_id": "HIR",
                "kind": "hir_apparatus",
                "label": f"Aparato HIR PDF {pdf_page}" if pdf_page else "Aparato HIR",
                "text": block.get("text") or "",
                "original_text": block.get("text") or "",
                "role": "note",
                "original_role": "note",
                "review_status": "needs_review",
                "pages": pages,
                "page_links": _page_links(root, "HIR", pages),
            }
        )

    # Notas marginales/a pie de PUA de las páginas usadas por el capítulo.
    for page_number in sorted(pua_page_numbers):
        entry = artifacts.get(("PUA", int(page_number)))
        if entry is None:
            continue
        artifact = entry.get("artifact") or {}
        image_url = (
            f"/media/page/PUA/{int(page_number)}"
            if _image_rel("PUA", int(page_number))
            else None
        )
        page_links = [
            {
                "pdf_page": int(page_number),
                "image_url": image_url,
            }
        ]
        for index, item in enumerate(artifact.get("marginalia") or [], 1):
            text = str(item.get("text") or "")
            if not text.strip():
                continue
            notes.append(
                {
                    "id": f"NOTE:PUA:{prefix}-P{int(page_number):04d}-M{index:02d}",
                    "target_type": "note",
                    "source_id": "PUA",
                    "kind": "pua_marginalia",
                    "label": (
                        f"Nota marginal PUA PDF {page_number}"
                        + (f" ({item.get('side')})" if item.get("side") else "")
                    ),
                    "text": text,
                    "original_text": text,
                    "side": item.get("side"),
                    "anchor": item.get("anchor"),
                    "role": "note",
                    "original_role": "note",
                    "review_status": "needs_review",
                    "pages": [int(page_number)],
                    "page_links": page_links,
                }
            )
        for index, item in enumerate(artifact.get("footnotes") or [], 1):
            text = str(item.get("text") or "")
            if not text.strip():
                continue
            notes.append(
                {
                    "id": f"NOTE:PUA:{prefix}-P{int(page_number):04d}-F{index:02d}",
                    "target_type": "note",
                    "source_id": "PUA",
                    "kind": "pua_footnote",
                    "label": (
                        f"Nota a pie PUA PDF {page_number}"
                        + (f" · {item.get('label')}" if item.get("label") else "")
                    ),
                    "text": text,
                    "original_text": text,
                    "footnote_label": item.get("label"),
                    "role": "note",
                    "original_role": "note",
                    "review_status": "needs_review",
                    "pages": [int(page_number)],
                    "page_links": page_links,
                }
            )

    variants = _base_variants(root, prefix, book=book)
    if include_highlights:
        _attach_page_highlights(
            root, hir_fragments + pua_fragments + variants, artifacts
        )
    for item in hir_fragments:
        if item.get("kind") != "hir_fragment":
            continue
        links = item.get("page_links") or []
        matched = [link for link in links if link.get("highlights")]
        if matched:
            item["page_links"] = matched
            item["pages"] = [int(link["pdf_page"]) for link in matched]
    msk_info = get_msk_info(root)
    msk_chapter = next(
        (
            ch
            for ch in msk_info.get("chapters") or []
            if int(ch.get("chapter") or 0) == int(chapter)
        ),
        None,
    )
    return {
        "book": book,
        "chapter": int(chapter),
        "prefix": prefix,
        "hir_title": legacy.get("hir_title"),
        "pua_title": legacy.get("pua_title"),
        "puyol_title": legacy.get("pua_title") or legacy.get("hir_title"),
        "status": legacy.get("status") or "machine_prepared_pending_review",
        "human_reviewed": False,
        "hir_fragments": hir_fragments,
        "hir_sections": hir_sections,
        "pua_fragments": pua_fragments,
        "puyol_verses": puyol_verses,
        "notes": notes,
        "variants": variants,
        "msk_chapter": msk_chapter,
        "msk_start_page": (
            int(msk_chapter.get("pdf_page"))
            if msk_chapter and msk_chapter.get("pdf_page")
            else None
        ),
    }


_WITNESS_KIND_LABELS = {
    "manuscript": "Manuscrito",
    "printed_edition": "Edición impresa",
    "unknown": "Testigo sin descripción localizada",
}

_ROMAN_BOOK_NUMBERS = {1: "I", 2: "II", 3: "III", 4: "IV", 5: "V"}

_WITNESS_NOTE_PREFIXES_TO_SKIP = (
    "Extraído de PUV, páginas introductorias:",
    "Mencionado en los perfiles de publicación",
)


def _witness_brief_description(witness: dict[str, Any]) -> str:
    """Descripción breve y determinista a partir de los datos observados.

    No añade información externa ni completa campos ausentes: solo reorganiza
    en frases legibles los campos de ``config/witnesses.yaml``.
    """
    kind_key = str(witness.get("witness_kind") or "unknown")
    kind_label = _WITNESS_KIND_LABELS.get(kind_key, "Testigo")
    parts: list[str] = [kind_label + "."]

    library = witness.get("library")
    shelfmark = witness.get("shelfmark")
    if library or shelfmark:
        location = "Biblioteca: " + (str(library) if library else "no registrada")
        if shelfmark:
            location += f"; signatura {shelfmark}"
        parts.append(location + ".")

    books_sequence = [
        int(book)
        for book in (witness.get("books_sequence") or [])
        if str(book).isdigit()
    ]
    if books_sequence:
        labels = [_ROMAN_BOOK_NUMBERS.get(book, str(book)) for book in books_sequence]
        suffix = " (en ese orden)" if books_sequence != sorted(books_sequence) else ""
        if len(labels) == 1:
            parts.append(f"Contiene el libro {labels[0]}{suffix}.")
        else:
            books_text = ", ".join(labels[:-1]) + " y " + labels[-1]
            parts.append(f"Contiene los libros {books_text}{suffix}.")

    books_note = str(witness.get("books_note") or "").strip()
    if books_note:
        label = "Contenido" if books_sequence else "Nota"
        parts.append(f"{label}: {books_note}")

    related_sources = [
        str(item).strip()
        for item in (witness.get("related_sources") or [])
        if str(item).strip()
    ]
    if related_sources:
        parts.append("Fuentes relacionadas: " + ", ".join(related_sources) + ".")

    joined = " ".join(parts)
    for raw_note in witness.get("notes") or []:
        note = str(raw_note or "").strip()
        if not note:
            continue
        if note.startswith(_WITNESS_NOTE_PREFIXES_TO_SKIP):
            continue
        if note in joined:
            continue
        parts.append(note)
        joined += " " + note

    if str(witness.get("status") or "") == "pending_verification":
        parts.append("Pendiente de verificación humana.")
    return " ".join(parts)


def list_witness_catalog(root: Path) -> list[dict[str, Any]]:
    """Catálogo local de testigos de Puyol para los selectores de la interfaz."""
    path = Path(root) / "config" / "witnesses.yaml"
    if not path.is_file():
        return []
    try:
        import yaml

        config = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    except Exception:
        return []
    out: list[dict[str, Any]] = []
    for witness in config.get("witnesses") or []:
        if not isinstance(witness, dict):
            continue
        sigla = witness.get("puyol_sigla") or []
        siglum = witness.get("puyol_siglum") or (sigla[0] if sigla else None)
        books_sequence = witness.get("books_sequence")
        out.append(
            {
                "witness_id": str(witness.get("witness_id") or ""),
                "siglum": str(siglum) if siglum else None,
                "sigla": [str(item) for item in sigla],
                "name": witness.get("abbreviated_name"),
                "editorial_name": witness.get("editorial_name"),
                "status": witness.get("status"),
                "witness_kind": witness.get("witness_kind"),
                "library": witness.get("library"),
                "shelfmark": witness.get("shelfmark"),
                "books_sequence": (
                    [int(book) for book in books_sequence if str(book).isdigit()]
                    if isinstance(books_sequence, list)
                    else None
                ),
                "books_note": witness.get("books_note"),
                "contains_book_i": witness.get("contains_book_i"),
                "proposed_sigla": witness.get("proposed_sigla"),
                "related_sources": [
                    str(item) for item in (witness.get("related_sources") or [])
                ],
                "notes": [str(item) for item in (witness.get("notes") or [])],
                "brief_description": _witness_brief_description(witness),
            }
        )
    out.sort(key=lambda item: (str(item.get("siglum") or ""), str(item.get("witness_id") or "")))
    return out


def _witness_labels(root: Path) -> dict[str, str]:
    labels: dict[str, str] = {}
    for item in list_witness_catalog(root):
        wid = item.get("witness_id")
        if wid:
            labels[wid] = str(item.get("siglum") or wid)
    return labels


def _base_variants(
    root: Path, prefix: str, *, book: int = 1
) -> list[dict[str, Any]]:
    bundle = load_converted_variants(
        Path(root) / "data" / "variants" / book_slug(book)
    )
    commentaries = bundle.get("commentaries") or {}
    attestations = bundle.get("attestations") or {}
    labels_by_reading: dict[str, list[str]] = {}
    for attestation in attestations.values():
        reading_id = str(attestation.get("reading_id") or "")
        label = (
            attestation.get("collective_expression")
            or attestation.get("siglum")
            or attestation.get("witness_id")
        )
        if reading_id and label and label not in labels_by_reading.setdefault(reading_id, []):
            labels_by_reading[reading_id].append(str(label))

    out: list[dict[str, Any]] = []
    for variant in bundle.get("variants") or []:
        passage_id = str(variant.get("passage_id") or "")
        if not passage_id.startswith(prefix + "-"):
            continue
        locator = variant.get("apparatus_locator") or {}
        pdf_page = locator.get("pdf_page")
        pages = [int(pdf_page)] if pdf_page else []
        readings: list[dict[str, Any]] = []
        for reading in variant.get("readings") or []:
            reading_id = reading.get("reading_id")
            text = reading.get("text")
            readings.append(
                {
                    "reading_id": reading_id,
                    "text": text,
                    "original_text": text,
                    "is_base_reading": bool(reading.get("is_base_reading")),
                    "witness_ids_explicit": list(reading.get("witness_ids_explicit") or []),
                    "original_witness_ids_explicit": list(reading.get("witness_ids_explicit") or []),
                    "collective_expressions": list(reading.get("collective_expressions") or []),
                    "attribution_labels": labels_by_reading.get(str(reading_id), []),
                    "original_attribution_labels": labels_by_reading.get(str(reading_id), []),
                }
            )
        commentary_items = []
        for commentary_id in variant.get("commentary_ids") or []:
            commentary = commentaries.get(commentary_id)
            if commentary:
                commentary_items.append(
                    {
                        "commentary_id": commentary_id,
                        "kind": commentary.get("kind"),
                        "text": commentary.get("text"),
                    }
                )
        out.append(
            {
                "id": str(variant.get("variant_id")),
                "variant_id": str(variant.get("variant_id")),
                "target_type": "variant",
                "source_id": "PUV",
                "passage_id": passage_id,
                "locator": locator,
                "pdf_page": int(pdf_page) if pdf_page else None,
                "printed_page": locator.get("printed_page"),
                "entry_number": locator.get("entry_number"),
                "base_text": (variant.get("base_reading") or {}).get("text") or "",
                "original_base_text": (variant.get("base_reading") or {}).get("text") or "",
                "categories": list(variant.get("categories") or []),
                "readings": readings,
                "commentaries": commentary_items,
                "notes": list(variant.get("notes") or []),
                "apparatus_reference": variant.get("apparatus_reference"),
                "review_status": variant.get("review_status") or "needs_review",
                "original_review_status": variant.get("review_status") or "needs_review",
                "pages": pages,
                "page_links": _page_links(root, "PUV", pages),
            }
        )

    def _variant_sort_key(item: dict[str, Any]) -> tuple[Any, ...]:
        reference = item.get("apparatus_reference")
        if isinstance(reference, dict) and reference.get("order") is not None:
            return (0, int(reference["order"]), str(item.get("variant_id") or ""))
        return (
            1,
            str(item.get("passage_id") or ""),
            int(item.get("pdf_page") or 0),
            str(item.get("variant_id") or ""),
        )

    out.sort(key=_variant_sort_key)
    return out


def _chapter_events(events: list[dict[str, Any]], chapter: int) -> list[dict[str, Any]]:
    return [event for event in events if int(event.get("chapter") or 0) == int(chapter)]


def _apply_events(
    base: dict[str, Any],
    events: list[dict[str, Any]],
    witness_labels: dict[str, str] | None = None,
) -> dict[str, Any]:
    witness_labels = witness_labels or {}
    chapter = copy.deepcopy(base)
    lists: dict[str, list[dict[str, Any]]] = {
        "hir_fragments": chapter.get("hir_fragments") or [],
        "pua_fragments": chapter.get("pua_fragments") or [],
        "notes": chapter.get("notes") or [],
    }
    variants: list[dict[str, Any]] = chapter.get("variants") or []

    def find_item(item_id: str) -> tuple[str, int, dict[str, Any]] | None:
        for key, items in lists.items():
            for index, item in enumerate(items):
                if str(item.get("id")) == item_id:
                    return key, index, item
        return None

    def find_variant(variant_id: str) -> dict[str, Any] | None:
        for item in variants:
            if str(item.get("variant_id")) == variant_id:
                return item
        return None

    def descendants(root_id: str) -> set[str]:
        found: set[str] = set()
        changed = True
        while changed:
            changed = False
            for items in lists.values():
                for item in items:
                    item_id = str(item.get("id"))
                    parent = str(item.get("split_from") or "")
                    if item_id in found:
                        continue
                    if parent == root_id or parent in found:
                        found.add(item_id)
                        changed = True
        return found

    for event in events:
        action = str(event.get("action") or "")
        target_type = str(event.get("target_type") or "")
        target_id = str(event.get("target_id") or "")
        if target_type == "order":
            group = target_id.split(":", 1)[0] if ":" in target_id else ""
            key = {
                "hir": "hir_fragments",
                "pua": "pua_fragments",
                "notes": "notes",
                "variants": "variants",
            }.get(group)
            value = event.get("value")
            if not isinstance(value, list) or key is None:
                continue
            if key == "variants":
                index = {str(item.get("variant_id")): item for item in variants}
                ordered = [index[str(item_id)] for item_id in value if str(item_id) in index]
                ordered_ids = {str(item.get("variant_id")) for item in ordered}
                ordered.extend(
                    item for item in variants if str(item.get("variant_id")) not in ordered_ids
                )
                variants = ordered
                chapter["variants"] = ordered
            else:
                items = lists[key]
                index = {str(item.get("id")): item for item in items}
                ordered = [index[str(item_id)] for item_id in value if str(item_id) in index]
                ordered_ids = {str(item.get("id")) for item in ordered}
                ordered.extend(item for item in items if str(item.get("id")) not in ordered_ids)
                lists[key] = ordered
            continue

        if target_type == "variant":
            variant = find_variant(target_id)
            if variant is None:
                continue
            if action == "set_field":
                field = str(event.get("field") or "")
                value = str(event.get("value") or "")
                if field == "base_text":
                    variant["base_text"] = value
                elif field.startswith("reading:"):
                    reading_id = field[len("reading:") :]
                    for reading in variant.get("readings") or []:
                        if str(reading.get("reading_id")) == reading_id:
                            reading["text"] = value
            elif action == "set_witnesses":
                field = str(event.get("field") or "")
                value = event.get("value")
                if field.startswith("reading:") and isinstance(value, list):
                    reading_id = field[len("reading:") :]
                    witness_ids = [str(item) for item in value]
                    for reading in variant.get("readings") or []:
                        if str(reading.get("reading_id")) == reading_id:
                            reading["witness_ids_explicit"] = list(witness_ids)
                            reading["attribution_labels"] = [
                                witness_labels.get(witness_id, witness_id)
                                for witness_id in witness_ids
                            ]
            elif action == "set_review_status":
                variant["review_status"] = str(
                    event.get("value") or variant.get("review_status") or "needs_review"
                )
            elif action == "restore":
                variant["base_text"] = variant.get("original_base_text", variant.get("base_text", ""))
                variant["review_status"] = variant.get(
                    "original_review_status", "needs_review"
                )
                for reading in variant.get("readings") or []:
                    reading["text"] = reading.get("original_text")
                    reading["witness_ids_explicit"] = list(
                        reading.get("original_witness_ids_explicit")
                        or reading.get("witness_ids_explicit")
                        or []
                    )
                    reading["attribution_labels"] = list(
                        reading.get("original_attribution_labels")
                        or reading.get("attribution_labels")
                        or []
                    )
            continue

        found = find_item(target_id)
        if found is None:
            continue
        key, index, item = found
        if action == "set_text":
            item["text"] = _clean_editable_fragment_text(
                item, str(event.get("value") or "")
            )
        elif action == "set_role":
            item["role"] = str(event.get("value") or item.get("role") or "main_text")
        elif action == "set_verse":
            value = event.get("value")
            if value is None or value == "":
                item["verse"] = item.get("original_verse")
                item["verse_effective"] = item.get("original_verse_effective")
                item["verse_inferred"] = bool(item.get("original_verse_inferred"))
            else:
                item["verse"] = int(value)
                item["verse_effective"] = int(value)
                item["verse_inferred"] = False
        elif action == "set_review_status":
            item["review_status"] = str(
                event.get("value") or item.get("review_status") or "needs_review"
            )
        elif action == "split":
            value = event.get("value")
            if not isinstance(value, dict):
                continue
            try:
                offset = int(value.get("offset"))
            except (TypeError, ValueError):
                continue
            text = str(item.get("text") or "")
            if offset <= 0 or offset >= len(text):
                continue
            item["text"] = text[:offset]
            second_text = text[offset:]
            existing_ids = {
                str(other.get("id")) for items in lists.values() for other in items
            }
            suffix = 1
            while f"{target_id}~S{suffix:02d}" in existing_ids:
                suffix += 1
            sibling = copy.deepcopy(item)
            sibling["id"] = f"{target_id}~S{suffix:02d}"
            sibling["text"] = second_text
            sibling["original_text"] = second_text
            sibling["original_role"] = item.get("role")
            sibling["original_review_status"] = item.get("review_status", "needs_review")
            sibling["split_from"] = target_id
            sibling["edited_fields"] = []
            sibling["edited"] = False
            lists[key].insert(index + 1, sibling)
        elif action == "restore":
            root_item = item
            seen: set[str] = set()
            while root_item.get("split_from") and str(root_item.get("id")) not in seen:
                seen.add(str(root_item.get("id")))
                parent = find_item(str(root_item["split_from"]))
                if parent is None:
                    break
                root_item = parent[2]
            root_id = str(root_item.get("id"))
            remove_ids = descendants(root_id)
            if remove_ids:
                for list_key in list(lists):
                    lists[list_key] = [
                        other
                        for other in lists[list_key]
                        if str(other.get("id")) not in remove_ids
                    ]
            root_item["text"] = root_item.get("original_text", root_item.get("text", ""))
            root_item["role"] = root_item.get("original_role", root_item.get("role"))
            root_item["review_status"] = root_item.get(
                "original_review_status", "needs_review"
            )
            if root_item.get("kind") == "pua_fragment":
                root_item["verse"] = root_item.get("original_verse")
                root_item["verse_effective"] = root_item.get(
                    "original_verse_effective"
                )
                root_item["verse_inferred"] = bool(
                    root_item.get("original_verse_inferred")
                )

    for key in ("hir_fragments", "pua_fragments", "notes"):
        items = lists[key]
        parents = {
            str(item.get("split_from"))
            for item in items
            if item.get("split_from")
        }
        for item in items:
            item["text"] = _clean_editable_fragment_text(item, item.get("text") or "")
            item["original_text"] = _clean_editable_fragment_text(
                item, item.get("original_text", item.get("text", ""))
            )
            item["original_role"] = item.get(
                "original_role",
                "note" if item.get("target_type") == "note" else "main_text",
            )
            item["original_review_status"] = item.get(
                "original_review_status", "needs_review"
            )
            is_pua = item.get("kind") == "pua_fragment"
            if is_pua:
                item["original_verse"] = item.get("original_verse", item.get("verse"))
                item["original_verse_effective"] = item.get(
                    "original_verse_effective", item.get("verse_effective", item.get("verse"))
                )
                item["original_verse_inferred"] = bool(
                    item.get(
                        "original_verse_inferred", item.get("verse_inferred", False)
                    )
                )
            fields: list[str] = []
            if str(item.get("text", "")) != str(item.get("original_text", "")):
                fields.append("text")
            if str(item.get("role", "")) != str(item.get("original_role", "")):
                fields.append("role")
            if str(item.get("review_status", "needs_review")) != str(
                item.get("original_review_status", "needs_review")
            ):
                fields.append("review_status")
            if is_pua and item.get("verse") != item.get("original_verse"):
                fields.append("verse")
            if item.get("split_from") or str(item.get("id")) in parents:
                fields.append("split")
            item["edited_fields"] = fields
            item["edited"] = bool(fields)
            item["is_main_text"] = item.get("role") == "main_text"
        chapter[key] = items

    for variant in variants:
        variant["original_base_text"] = variant.get(
            "original_base_text", variant.get("base_text", "")
        )
        variant["original_review_status"] = variant.get(
            "original_review_status", "needs_review"
        )
        fields = []
        if str(variant.get("base_text", "")) != str(variant.get("original_base_text", "")):
            fields.append("base_text")
        for reading in variant.get("readings") or []:
            reading_id = str(reading.get("reading_id"))
            reading["original_text"] = reading.get("original_text", reading.get("text"))
            reading["original_witness_ids_explicit"] = list(
                reading.get("original_witness_ids_explicit")
                or reading.get("witness_ids_explicit")
                or []
            )
            reading["original_attribution_labels"] = list(
                reading.get("original_attribution_labels")
                or reading.get("attribution_labels")
                or []
            )
            if reading.get("text") != reading.get("original_text"):
                fields.append(f"reading:{reading_id}")
            if list(reading.get("witness_ids_explicit") or []) != list(
                reading.get("original_witness_ids_explicit") or []
            ):
                fields.append(f"witnesses:{reading_id}")
            reading["edited"] = (
                reading.get("text") != reading.get("original_text")
                or list(reading.get("witness_ids_explicit") or [])
                != list(reading.get("original_witness_ids_explicit") or [])
            )
        if str(variant.get("review_status", "needs_review")) != str(
            variant.get("original_review_status", "needs_review")
        ):
            fields.append("review_status")
        variant["edited_fields"] = fields
        variant["edited"] = bool(fields)
    chapter["variants"] = variants
    return chapter


def _refresh_puyol_verses(
    chapter_data: dict[str, Any],
    base_verses: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    """Actualiza el texto de los versículos Puyol con las ediciones locales de PUA."""
    pua_by_id = {
        str(item.get("id")): item
        for item in chapter_data.get("pua_fragments") or []
    }
    grouped: dict[str, list[dict[str, Any]]] = {}
    for record in base_verses or []:
        grouped.setdefault(str(record.get("fragment_id") or ""), []).append(
            copy.deepcopy(record)
        )
    refreshed: list[dict[str, Any]] = []
    processed: set[str] = set()
    for record in base_verses or []:
        fragment_id = str(record.get("fragment_id") or "")
        if fragment_id in processed:
            continue
        processed.add(fragment_id)
        group = grouped.get(fragment_id) or [copy.deepcopy(record)]
        fragment = pua_by_id.get(fragment_id)
        if fragment:
            related_fragments = [
                item
                for item in chapter_data.get("pua_fragments") or []
                if item.get("id") == fragment_id
                or item.get("split_from") == fragment_id
            ]
            effective_text = "".join(
                str(item.get("text") or "") for item in related_fragments
            )
            original_text = "".join(
                str(item.get("original_text") or "") for item in related_fragments
            )
            if len(group) == 1:
                group[0]["text"] = effective_text
                if fragment.get("verse_inferred") is False and fragment.get("verse") is not None:
                    if fragment.get("verse") != fragment.get("original_verse") or not fragment.get(
                        "original_verse_inferred"
                    ):
                        try:
                            edited_verse = int(fragment["verse"])
                        except (TypeError, ValueError):
                            edited_verse = None
                        if edited_verse is not None:
                            group[0]["verse"] = edited_verse
                            group[0]["visible_verse"] = edited_verse
                            group[0]["inferred"] = False
                            group[0]["inferred_reason"] = None
            elif effective_text != original_text:
                parts = split_pua_fragment_text(effective_text)
                if len(parts) == len(group):
                    for item, part in zip(group, parts):
                        item["text"] = part["text"]
        refreshed.extend(group)
    return refreshed


def _attach_variant_groups(
    chapter_data: dict[str, Any],
    base_verses: list[dict[str, Any]],
) -> None:
    verses = _refresh_puyol_verses(chapter_data, base_verses)
    by_verse: dict[int, list[dict[str, Any]]] = {}
    for record in verses:
        by_verse.setdefault(int(record["verse"]), []).append(record)

    title_ids: list[str] = []
    verse_ids: dict[int, list[str]] = {}
    other_ids: list[str] = []
    for variant in chapter_data.get("variants") or []:
        variant_id = str(variant.get("variant_id") or variant.get("id"))
        reference = reference_for_variant(variant)
        if reference and reference.get("kind") == "title":
            title_ids.append(variant_id)
        elif reference and reference.get("kind") == "verse" and reference.get("verse") is not None:
            verse_ids.setdefault(int(reference["verse"]), []).append(variant_id)
        else:
            other_ids.append(variant_id)

    groups: list[dict[str, Any]] = []
    title_text = str(chapter_data.get("puyol_title") or "")
    groups.append(
        {
            "kind": "title",
            "label": "Título del capítulo",
            "verse": None,
            "text": title_text,
            "inferred": False,
            "inferred_reason": None,
            "visible_verse": None,
            "fragment_id": None,
            "has_text": bool(title_text.strip()),
            "variant_ids": title_ids,
        }
    )
    for number in sorted(set(by_verse) | set(verse_ids)):
        records = by_verse.get(number) or []
        texts = [str(item.get("text") or "") for item in records if str(item.get("text") or "")]
        inferred = bool(records) and all(bool(item.get("inferred")) for item in records)
        inferred_reason = next(
            (item.get("inferred_reason") for item in records if item.get("inferred_reason")),
            None,
        )
        groups.append(
            {
                "kind": "verse",
                "label": f"v. {number}",
                "verse": number,
                "text": "\n".join(texts),
                "inferred": inferred,
                "inferred_reason": inferred_reason,
                "visible_verse": records[0].get("visible_verse") if records else None,
                "fragment_id": records[0].get("fragment_id") if records else None,
                "has_text": any(text.strip() for text in texts),
                "variant_ids": verse_ids.get(number, []),
            }
        )
    if other_ids:
        groups.append(
            {
                "kind": "other",
                "label": "Sin referencia de versículo",
                "verse": None,
                "text": "",
                "inferred": False,
                "inferred_reason": "referencia_no_resuelta",
                "visible_verse": None,
                "fragment_id": None,
                "has_text": False,
                "variant_ids": other_ids,
            }
        )
    chapter_data["puyol_verses"] = verses
    chapter_data["variant_groups"] = groups


def build_workbench_chapter(
    root: Path,
    chapter: int,
    run_ids: list[str] | None = None,
    *,
    include_highlights: bool = True,
    book: int = 1,
) -> dict[str, Any] | None:
    """Devuelve el capítulo con el estado efectivo de la capa de trabajo local."""
    root = Path(root)
    book = normalize_book(book)
    base = _base_chapter(
        root, chapter, run_ids, include_highlights=include_highlights, book=book
    )
    if base is None:
        return None
    events = _chapter_events(_read_events(root, book), int(chapter))
    chapter_data = _apply_events(base, events, _witness_labels(root))
    _attach_variant_groups(chapter_data, copy.deepcopy(base.get("puyol_verses") or []))
    chapter_data["editing"] = {
        "working_layer": True,
        "originals_untouched": True,
        "events_file": (workbench_rel(book) / EVENTS_FILENAME).as_posix(),
        "events_count": len(events),
        "last_event_at": events[-1].get("created_at") if events else None,
        "note": (
            "Las ediciones, marcas de rol y reordenaciones se guardan solo en "
            "la capa local de trabajo; los artefactos originales no se modifican."
        ),
    }
    chapter_data["counts"] = {
        "hir_fragments": len(chapter_data["hir_fragments"]),
        "pua_fragments": len(chapter_data["pua_fragments"]),
        "notes": len(chapter_data["notes"]),
        "variants": len(chapter_data["variants"]),
        "edited": sum(
            1
            for key in ("hir_fragments", "pua_fragments", "notes", "variants")
            for item in chapter_data.get(key) or []
            if item.get("edited")
        ),
    }
    return chapter_data


def _ids_for_group(base: dict[str, Any], group_id: str) -> list[str]:
    if group_id == "hir:" + base["prefix"]:
        return [str(item["id"]) for item in base.get("hir_fragments") or []]
    if group_id == "pua:" + base["prefix"]:
        return [str(item["id"]) for item in base.get("pua_fragments") or []]
    if group_id == "notes:" + base["prefix"]:
        return [str(item["id"]) for item in base.get("notes") or []]
    if group_id == "variants:" + base["prefix"]:
        return [str(item["variant_id"]) for item in base.get("variants") or []]
    return []


def _validate_event(base: dict[str, Any], event: dict[str, Any], root: Path) -> None:
    action = str(event.get("action") or "")
    target_type = str(event.get("target_type") or "")
    target_id = str(event.get("target_id") or "")
    if action not in ALLOWED_ACTIONS:
        raise ValueError(f"Acción no permitida: {action!r}")
    if target_type not in {"fragment", "note", "variant", "order"}:
        raise ValueError(f"Tipo de destino no permitido: {target_type!r}")

    fragment_ids = {str(item["id"]) for item in base.get("hir_fragments") or []} | {
        str(item["id"]) for item in base.get("pua_fragments") or []
    }
    note_ids = {str(item["id"]) for item in base.get("notes") or []}
    variant_ids = {str(item["variant_id"]) for item in base.get("variants") or []}

    if target_type == "order":
        if action != "reorder":
            raise ValueError("El tipo order solo admite reorder")
        group_ids = _ids_for_group(base, target_id)
        if not group_ids:
            raise ValueError("Grupo de orden desconocido")
        value = event.get("value")
        if not isinstance(value, list):
            raise ValueError("El orden debe ser una lista")
        ordered_ids = [str(item) for item in value]
        if len(ordered_ids) != len(set(ordered_ids)):
            raise ValueError("El orden debe ser una lista sin duplicados")
        if len(ordered_ids) != len(group_ids) or set(ordered_ids) != set(group_ids):
            raise ValueError("El nuevo orden no coincide con los elementos del grupo")
        return

    if target_type == "fragment" and target_id not in fragment_ids:
        raise ValueError("Fragmento desconocido")
    if target_type == "note" and target_id not in note_ids:
        raise ValueError("Nota desconocida")
    if target_type == "variant" and target_id not in variant_ids:
        raise ValueError("Variante desconocida")

    if action == "set_text":
        if target_type == "variant":
            raise ValueError("Las variantes se editan con set_field")
        if not isinstance(event.get("value"), str):
            raise ValueError("set_text requiere texto")
        return
    if action == "set_role":
        if target_type == "variant":
            raise ValueError("Las variantes no tienen rol de texto")
        if str(event.get("value") or "") not in ALLOWED_ROLES:
            raise ValueError("Rol no permitido")
        return
    if action == "split":
        if target_type not in {"fragment", "note"}:
            raise ValueError("Solo se pueden dividir fragmentos o notas")
        items = (
            (base.get("hir_fragments") or [])
            + (base.get("pua_fragments") or [])
            + (base.get("notes") or [])
        )
        item = next((row for row in items if str(row.get("id")) == target_id), None)
        if item is None:
            raise ValueError("Fragmento o nota desconocida")
        value = event.get("value")
        if not isinstance(value, dict):
            raise ValueError("split requiere un objeto con offset")
        offset = value.get("offset")
        if isinstance(offset, bool) or not isinstance(offset, int):
            raise ValueError("El punto de división debe ser un entero")
        text = str(item.get("text") or "")
        if offset <= 0 or offset >= len(text):
            raise ValueError("El punto de división debe estar dentro del texto")
        if not text[:offset].strip() or not text[offset:].strip():
            raise ValueError("Las dos partes de la división deben tener texto")
        return
    if action == "set_verse":
        if target_type != "fragment":
            raise ValueError("set_verse solo se aplica a fragmentos PUA")
        if not target_id.startswith("PUA:"):
            raise ValueError("El número de versículo solo se edita en fragmentos PUA")
        value = event.get("value")
        if value is not None:
            if isinstance(value, bool) or not isinstance(value, int):
                raise ValueError("El número de versículo debe ser un entero o null")
            if value < 1 or value > 999:
                raise ValueError("Número de versículo fuera de rango")
        return
    if action == "set_field":
        if target_type != "variant":
            raise ValueError("set_field solo se aplica a variantes")
        field = str(event.get("field") or "")
        variant = next(
            item for item in base.get("variants") or [] if str(item["variant_id"]) == target_id
        )
        allowed_fields = {"base_text"} | {
            f"reading:{reading.get('reading_id')}" for reading in variant.get("readings") or []
        }
        if field not in allowed_fields:
            raise ValueError("Campo de variante no permitido")
        if not isinstance(event.get("value"), str):
            raise ValueError("set_field requiere texto")
        return
    if action == "set_witnesses":
        if target_type != "variant":
            raise ValueError("set_witnesses solo se aplica a variantes")
        field = str(event.get("field") or "")
        variant = next(
            item for item in base.get("variants") or [] if str(item["variant_id"]) == target_id
        )
        allowed_fields = {
            f"reading:{reading.get('reading_id')}" for reading in variant.get("readings") or []
        }
        if field not in allowed_fields:
            raise ValueError("Lectura de variante no permitida")
        value = event.get("value")
        if not isinstance(value, list):
            raise ValueError("set_witnesses requiere una lista de testigos")
        witness_ids = [str(item) for item in value]
        if len(witness_ids) != len(set(witness_ids)):
            raise ValueError("La lista de testigos contiene duplicados")
        valid_ids = {item["witness_id"] for item in list_witness_catalog(root) if item.get("witness_id")}
        unknown = [item for item in witness_ids if item not in valid_ids]
        if unknown:
            raise ValueError("Testigo(s) fuera del catálogo: " + ", ".join(unknown))
        return
    if action == "set_review_status":
        if str(event.get("value") or "") not in REVIEW_STATUSES:
            raise ValueError("Estado de revisión no permitido")
        return
    if action == "restore":
        return
    raise ValueError("Evento no válido")


def list_workbench_events(
    root: Path, chapter: int | None = None, *, book: int = 1
) -> list[dict[str, Any]]:
    events = _read_events(root, book)
    if chapter is None:
        return events
    return _chapter_events(events, int(chapter))


def record_workbench_event(
    root: Path, payload: dict[str, Any], *, book: int = 1
) -> dict[str, Any]:
    """Valida y añade un evento a la capa local de trabajo (append-only)."""
    root = Path(root)
    book = normalize_book(book)
    if not isinstance(payload, dict):
        raise ValueError("Evento vacío o inválido")
    try:
        chapter = int(payload.get("chapter"))
    except (TypeError, ValueError) as exc:
        raise ValueError("Capítulo no válido") from exc
    base = _base_chapter(root, chapter, book=book)
    if base is None:
        raise ValueError("Capítulo sin fragmentos estructurados")
    existing_events = _chapter_events(_read_events(root, book), chapter)
    current = _apply_events(base, existing_events, _witness_labels(root))
    event = {
        "event_id": f"EV-{uuid4().hex[:12]}",
        "created_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "book": book,
        "chapter": chapter,
        "target_type": str(payload.get("target_type") or ""),
        "target_id": str(payload.get("target_id") or ""),
        "action": str(payload.get("action") or ""),
        "reviewer": str(payload.get("reviewer") or "local"),
    }
    if payload.get("field") is not None:
        event["field"] = str(payload.get("field"))
    if "value" in payload:
        event["value"] = payload.get("value")
    if payload.get("note"):
        event["note"] = str(payload.get("note"))[:500]
    _validate_event(current, event, root)
    with _EVENT_LOCK:
        path = events_path(root, book)
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("a", encoding="utf-8", newline="\n") as handle:
            handle.write(json.dumps(event, ensure_ascii=False) + "\n")
    return event
