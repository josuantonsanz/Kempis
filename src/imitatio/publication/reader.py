"""Datos compactos del lector público del Libro I para GitHub Pages.

La página pública es un lector de solo lectura que muestra el texto limpio de
Puyol o de Hirsche por capítulos y secciones, con las variantes ancladas
subrayadas y su aparato en un popover. Este módulo construye el JSON estático
que consume `site.js` a partir de la capa de trabajo local (texto, variantes y
eventos locales), sin llamadas a API.

Los datos derivados de `data/` están ignorados por Git; el JSON resultante se
versiona en `publication/web/data/reader.json` para que GitHub Actions pueda
publicarlo sin regenerar la capa de trabajo. Si no existen los datos locales,
`build_reader_data` devuelve ``None`` y el generador conserva el JSON ya
versionado.
"""

from __future__ import annotations

from collections import defaultdict
from pathlib import Path
import re
from typing import Any

from imitatio.alignment.segments import normalize_comparison
from imitatio.core.books import book_chapters, book_label, book_slug
from imitatio.review.edition import (
    _catalog_index,
    _commentary_text,
    _find_occurrences,
    _flatten_lines,
    _normalized_tokens_with_spans,
    _readings_display,
)
from imitatio.review.workbench import build_workbench_chapter, list_witness_catalog

BOOK_CHAPTERS = 25
BOOK_PREFIX = "IC-B01"

_READER_CACHE: dict[str, tuple[tuple[Any, ...], dict[str, Any]]] = {}


def _reader_fingerprint(root: Path) -> tuple[Any, ...]:
    tracked: list[tuple[Any, ...]] = []
    candidates = [
        root / "config" / "witnesses.yaml",
        root / "data" / "reviews",
        root / "data" / "structured",
        root / "data" / "variants",
    ]
    for base in candidates:
        if base.is_file():
            stat = base.stat()
            tracked.append((str(base), stat.st_mtime_ns, stat.st_size))
        elif base.is_dir():
            for path in sorted(base.rglob("*")):
                if path.is_file():
                    stat = path.stat()
                    tracked.append((str(path), stat.st_mtime_ns, stat.st_size))
    return tuple(tracked)


def _public_text(text: str | None) -> str:
    """Texto limpio para el lector público (sin el marcador OCR de Hirsche)."""
    value = " ".join(_flatten_lines(text).split())
    value = re.sub(r"\s*⟨marca⟩\s*", " ", value)
    return " ".join(value.split())


def _public_hir_lines(text: str | None) -> list[str]:
    """Conserva los cortes de línea originales del texto de Hirsche.

    Solo se recortan espacios en los extremos de cada línea y se elimina el
    marcador OCR ``⟨marca⟩``; no se unen líneas ni se recompone el texto.
    """
    lines: list[str] = []
    for raw_line in str(text or "").splitlines():
        line = raw_line.strip()
        if not line:
            continue
        line = re.sub(r"\s*⟨marca⟩\s*", " ", line)
        line = " ".join(line.split())
        if line:
            lines.append(line)
    return lines


_PROPER_TITLE_WORDS = {
    "christi": "Christi",
    "jesu": "Jesu",
    "dei": "Dei",
    "domini": "Domini",
}


def _display_title(text: str | None) -> str:
    """Título en caja de frase: mayúscula inicial, sin títulos en versales."""
    value = " ".join(str(text or "").split())
    if not value:
        return value
    letters = [ch for ch in value if ch.isalpha()]
    if letters and all(ch.isupper() for ch in letters):
        value = value.lower()
        value = value[0].upper() + value[1:]
        for lower, proper in _PROPER_TITLE_WORDS.items():
            value = re.sub(rf"\b{lower}\b", proper, value)
    else:
        value = value[0].upper() + value[1:]
    return value


def _merge_marks(marks: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Fusiona marcas solapadas (o contiguas del mismo lema) preservando IDs."""
    if not marks:
        return []
    ordered = sorted(
        marks,
        key=lambda item: (int(item["start"]), int(item["end"])),
    )
    merged: list[dict[str, Any]] = []
    for mark in ordered:
        start = int(mark["start"])
        end = int(mark["end"])
        ids = [str(item) for item in (mark.get("variant_ids") or [])]
        if end <= start or not ids:
            continue
        if merged:
            previous = merged[-1]
            shared = set(previous["variant_ids"]) & set(ids)
            bridged = (
                start < previous["end"]
                or (start <= previous["end"] + 1 and shared)
            )
            if bridged:
                previous["end"] = max(previous["end"], end)
                for variant_id in ids:
                    if variant_id not in previous["variant_ids"]:
                        previous["variant_ids"].append(variant_id)
                continue
        merged.append({"start": start, "end": end, "variant_ids": ids})
    return merged


def _compact_entry(
    variant: dict[str, Any],
    catalog: dict[str, dict[str, Any]],
    known_labels: set[str],
    preferred_witness: str,
) -> dict[str, Any]:
    readings_text, _ = _readings_display(
        variant, catalog, known_labels, preferred_witness
    )
    return {
        "lemma": _flatten_lines(variant.get("base_text")),
        "readings": readings_text,
        "commentary": _commentary_text(variant),
    }


def _build_pua_version(
    chapter_data: dict[str, Any],
    catalog: dict[str, dict[str, Any]],
    known_labels: set[str],
) -> tuple[dict[str, Any], set[str], int]:
    meta_by_passage = {
        str(section.get("passage_id") or ""): section
        for section in chapter_data.get("hir_sections") or []
    }
    order: list[str] = []
    grouped_records: dict[str, list[dict[str, Any]]] = {}
    for record in chapter_data.get("puyol_verses") or []:
        passage_id = str(record.get("aligned_passage_id") or "")
        if passage_id not in grouped_records:
            order.append(passage_id)
            grouped_records[passage_id] = []
        grouped_records[passage_id].append(record)

    variants_by_verse: dict[int, list[dict[str, Any]]] = defaultdict(list)
    for variant in chapter_data.get("variants") or []:
        reference = variant.get("apparatus_reference") or {}
        if reference.get("kind") == "verse" and reference.get("verse") is not None:
            variants_by_verse[int(reference["verse"])].append(variant)

    sections: list[dict[str, Any]] = []
    used_ids: set[str] = set()
    mark_count = 0
    for passage_id in order:
        paragraphs: list[dict[str, Any]] = []
        paragraph_by_verse: dict[int, list[dict[str, Any]]] = defaultdict(list)
        for record in grouped_records[passage_id]:
            text = _public_text(record.get("text"))
            if not text:
                continue
            paragraph = {"text": text, "marks": []}
            paragraphs.append(paragraph)
            verse = record.get("verse")
            if verse is not None:
                paragraph_by_verse[int(verse)].append(paragraph)
        if not paragraphs:
            continue
        for verse, verse_paragraphs in paragraph_by_verse.items():
            for variant in variants_by_verse.get(verse, []):
                lemma = normalize_comparison(variant.get("base_text") or "")
                if not lemma:
                    continue
                matches: list[
                    tuple[dict[str, Any], list[dict[str, Any]], list[int]]
                ] = []
                for paragraph in verse_paragraphs:
                    tokens = _normalized_tokens_with_spans(paragraph["text"])
                    occurrences = _find_occurrences(tokens, lemma)
                    if occurrences:
                        matches.append((paragraph, tokens, occurrences))
                if len(matches) != 1 or len(matches[0][2]) != 1:
                    continue
                paragraph, tokens, occurrences = matches[0]
                start_index = occurrences[0]
                first_token = tokens[start_index]
                last_token = tokens[start_index + len(lemma) - 1]
                variant_id = str(variant.get("variant_id") or "")
                if not variant_id:
                    continue
                paragraph["marks"].append(
                    {
                        "start": int(first_token["start"]),
                        "end": int(last_token["end"]),
                        "variant_ids": [variant_id],
                    }
                )
                used_ids.add(variant_id)
        for paragraph in paragraphs:
            paragraph["marks"] = _merge_marks(paragraph["marks"])
            mark_count += len(paragraph["marks"])
        meta = meta_by_passage.get(passage_id) or {}
        label = meta.get("label") or (
            "Sin sección asignada" if not passage_id else f"Sección {len(sections) + 1}"
        )
        sections.append({"label": label, "paragraphs": paragraphs})
    entries = {
        str(variant.get("variant_id")): _compact_entry(
            variant, catalog, known_labels, "W-KEMP"
        )
        for variant in chapter_data.get("variants") or []
        if str(variant.get("variant_id")) in used_ids
    }
    total_variants = len(chapter_data.get("variants") or [])
    version = {
        "sections": sections,
        "marks": mark_count,
        "shown_variants": len(used_ids),
        "total_variants": total_variants,
        "unshown_variants": max(0, total_variants - len(used_ids)),
    }
    return version, entries, total_variants


def _build_hir_version(
    chapter_data: dict[str, Any],
) -> tuple[dict[str, Any], set[str], int]:
    variants = list(chapter_data.get("variants") or [])
    variants_by_passage: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for variant in variants:
        passage_id = str(variant.get("passage_id") or "")
        if passage_id:
            variants_by_passage[passage_id].append(variant)
    fragments = [
        fragment
        for fragment in (chapter_data.get("hir_fragments") or [])
        if fragment.get("kind") in {"hir_fragment", "hir_section"}
    ]
    fragments_by_section: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for fragment in fragments:
        section_id = str(fragment.get("section_id") or fragment.get("passage_id") or "")
        fragments_by_section[section_id].append(fragment)
    for items in fragments_by_section.values():
        items.sort(
            key=lambda item: (
                int(item.get("row_number") or 0),
                str(item.get("id") or ""),
            )
        )

    sections: list[dict[str, Any]] = []
    used_ids: set[str] = set()
    mark_count = 0
    section_metas = list(chapter_data.get("hir_sections") or [])
    if not section_metas:
        for passage_id in fragments_by_section:
            section_metas.append(
                {
                    "passage_id": passage_id,
                    "label": "Sección",
                }
            )
    for index, meta in enumerate(section_metas, 1):
        passage_id = str(meta.get("passage_id") or "")
        key = passage_id
        if key not in fragments_by_section:
            key = str(meta.get("id") or "")
        section_fragments = fragments_by_section.get(key) or []
        paragraphs: list[dict[str, Any]] = []
        for fragment in section_fragments:
            lines = _public_hir_lines(fragment.get("text"))
            if lines:
                paragraphs.append(
                    {
                        "lines": [
                            {"text": line, "marks": []} for line in lines
                        ]
                    }
                )
        if not paragraphs:
            continue

        tokens: list[dict[str, Any]] = []
        token_paragraph: list[int] = []
        token_line: list[int] = []
        for paragraph_index, paragraph in enumerate(paragraphs):
            for line_index, line in enumerate(paragraph["lines"]):
                for token in _normalized_tokens_with_spans(line["text"]):
                    tokens.append(token)
                    token_paragraph.append(paragraph_index)
                    token_line.append(line_index)

        for variant in variants_by_passage.get(passage_id, []):
            lemma = normalize_comparison(variant.get("base_text") or "")
            if not lemma:
                continue
            occurrences = _find_occurrences(tokens, lemma)
            if len(occurrences) != 1:
                continue
            start_index = occurrences[0]
            spans: dict[tuple[int, int], list[int]] = {}
            for offset in range(len(lemma)):
                token = tokens[start_index + offset]
                key_line = (
                    token_paragraph[start_index + offset],
                    token_line[start_index + offset],
                )
                if key_line not in spans:
                    spans[key_line] = [int(token["start"]), int(token["end"])]
                else:
                    spans[key_line][0] = min(
                        spans[key_line][0], int(token["start"])
                    )
                    spans[key_line][1] = max(
                        spans[key_line][1], int(token["end"])
                    )
            variant_id = str(variant.get("variant_id") or "")
            if not variant_id:
                continue
            for (paragraph_index, line_index), (char_start, char_end) in spans.items():
                if char_end > char_start:
                    paragraphs[paragraph_index]["lines"][line_index]["marks"].append(
                        {
                            "start": char_start,
                            "end": char_end,
                            "variant_ids": [variant_id],
                        }
                    )
            used_ids.add(variant_id)

        for paragraph in paragraphs:
            for line in paragraph["lines"]:
                line["marks"] = _merge_marks(line.get("marks") or [])
                mark_count += len(line["marks"])
        sections.append(
            {
                "label": meta.get("label") or f"Sección {index}",
                "paragraphs": paragraphs,
            }
        )
    total_variants = len(variants)
    version = {
        "sections": sections,
        "marks": mark_count,
        "shown_variants": len(used_ids),
        "total_variants": total_variants,
        "unshown_variants": max(0, total_variants - len(used_ids)),
    }
    return version, used_ids, total_variants


def _load_witness_data(root: Path) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    for witness in list_witness_catalog(root):
        out.append(
            {
                "witness_id": witness.get("witness_id"),
                "siglum": witness.get("siglum"),
                "sigla": witness.get("sigla") or [],
                "name": witness.get("name"),
                "editorial_name": witness.get("editorial_name"),
                "witness_kind": witness.get("witness_kind"),
                "status": witness.get("status"),
                "brief_description": witness.get("brief_description") or "",
            }
        )
    return out


def _book_has_fragments(root: Path, book: int) -> bool:
    base = root / "data" / "structured" / book_slug(book) / "fragments"
    return (base / "PUA" / "chapter-001.jsonl").is_file() and (
        base / "HIR" / "chapter-001.jsonl"
    ).is_file()


def _build_book_reader_data(
    root: Path,
    book: int,
    catalog: dict[str, dict[str, Any]],
    known_labels: set[str],
) -> dict[str, Any]:
    chapters: list[dict[str, Any]] = []
    entries_by_version: dict[str, dict[str, Any]] = {"PUA": {}, "HIR": {}}
    total_variants = 0
    for chapter in book_chapters(book):
        chapter_data = build_workbench_chapter(
            root, chapter, include_highlights=False, book=book
        )
        if chapter_data is None:
            continue
        pua_version, pua_entries, _ = _build_pua_version(
            chapter_data, catalog, known_labels
        )
        hir_version, hir_ids, _ = _build_hir_version(chapter_data)
        hir_entries = {
            str(variant.get("variant_id")): _compact_entry(
                variant, catalog, known_labels, "W-ARON"
            )
            for variant in chapter_data.get("variants") or []
            if str(variant.get("variant_id")) in hir_ids
        }
        entries_by_version["PUA"].update(pua_entries)
        entries_by_version["HIR"].update(hir_entries)
        total_variants += int(pua_version.get("total_variants") or 0)
        chapters.append(
            {
                "chapter": int(chapter_data.get("chapter") or chapter),
                "titles": {
                    "PUA": _display_title(
                        chapter_data.get("puyol_title")
                        or chapter_data.get("pua_title")
                        or chapter_data.get("hir_title")
                        or ""
                    ),
                    "HIR": _display_title(chapter_data.get("hir_title") or ""),
                },
                "versions": {
                    "PUA": pua_version,
                    "HIR": hir_version,
                },
            }
        )
    return {
        "book": int(book),
        "slug": book_slug(book),
        "label": book_label(book),
        "stats": {
            "chapters": len(chapters),
            "total_variants": total_variants,
            "PUA": {
                "entries": len(entries_by_version["PUA"]),
            },
            "HIR": {
                "entries": len(entries_by_version["HIR"]),
            },
        },
        "chapters": chapters,
        "entries": entries_by_version,
    }


def build_reader_data(root: Path) -> dict[str, Any] | None:
    """Construye el JSON del lector público; None si faltan datos locales."""
    root = Path(root).resolve()
    available_books = [
        book for book in (1, 2, 3, 4) if _book_has_fragments(root, book)
    ]
    if not available_books:
        return None
    cache_key = str(root)
    fingerprint = _reader_fingerprint(root)
    cached = _READER_CACHE.get(cache_key)
    if cached and cached[0] == fingerprint:
        return cached[1]
    witnesses = list_witness_catalog(root)
    if not witnesses:
        return None
    catalog, known_labels = _catalog_index(witnesses)
    books: list[dict[str, Any]] = []
    for book in available_books:
        book_data = _build_book_reader_data(root, book, catalog, known_labels)
        if book_data["chapters"]:
            books.append(book_data)
    if not books:
        return None
    primary = next((item for item in books if item["book"] == 1), books[0])
    total_chapters = sum(int(item["stats"]["chapters"]) for item in books)
    result = {
        "meta": {
            "work": "De Imitatione Christi",
            "book": primary["book"],
            "status": "machine_prepared_pending_review",
            "human_reviewed": False,
            "note": (
                "Borrador mecánico derivado de la capa de trabajo local; "
                "revisión humana pendiente. Los originales no se modifican."
            ),
        },
        "versions": {
            "PUA": {
                "label": "Puyol · Aronensis",
                "short": "Puyol",
                "preferred_witness": "s2",
            },
            "HIR": {
                "label": "Hirsche",
                "short": "Hirsche",
                "preferred_witness": "a1",
            },
        },
        "stats": {
            **primary["stats"],
            "books": len(books),
            "total_chapters": total_chapters,
        },
        "witnesses": _load_witness_data(root),
        "chapters": primary["chapters"],
        "entries": primary["entries"],
        "books": books,
    }
    _READER_CACHE[cache_key] = (fingerprint, result)
    return result
