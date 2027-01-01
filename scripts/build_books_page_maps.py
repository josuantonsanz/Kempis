"""Amplía los mapas de página a los Libros II–IV (HIR, PUA y PUV).

Mantiene intactas las entradas existentes del Libro I y añade los libros II–IV
a partir de la capa de texto de los PDFs originales (sin API). La asignación de
capítulos y la deduplicación de escaneos PUV son mecánicas y quedan como
``machine_prepared_pending_review`` / ``human_reviewed: false``.

Uso:
    uv run python scripts/build_books_page_maps.py
    uv run imitatio page-map build --source HIR
    uv run imitatio page-map build --source PUA
    uv run imitatio page-map build --source PUV
"""

from __future__ import annotations

from difflib import SequenceMatcher
import json
from pathlib import Path
import re
import sys
from typing import Any

import pymupdf
import yaml

ROOT = Path(__file__).resolve().parents[1]
MAP_CONFIG = ROOT / "config" / "page-maps.yaml"
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from imitatio.core.books import (  # noqa: E402
    book_chapters,
    chapter_count,
    int_to_roman,
    normalize_book,
)
from imitatio.ingest.page_maps import build_page_maps  # noqa: E402
from imitatio.ingest.registry import load_registry  # noqa: E402

BOOK_RANGES: dict[str, dict[int, tuple[int, int]]] = {
    "HIR": {2: (138, 181), 3: (182, 353), 4: (354, 419)},
    "PUA": {2: (163, 212), 3: (213, 410), 4: (411, 482)},
    "PUV": {2: (359, 463), 3: (464, 816), 4: (817, 872)},
}

HIR_BOOK_TOKENS = {2: ("II", "2"), 3: ("III", "3"), 4: ("IV", "4")}

# Correcciones puntuales verificadas contra la capa de texto original y/o la
# imagen renderizada del PDF PUV. No se inventan valores: se documenta el
# valor impreso observado y la razón de la corrección.
PUV_PRINTED_PAGE_CORRECTIONS: dict[int, tuple[str, str]] = {
    376: (
        "186",
        "la capa de texto original muestra la cabecera 186 entre las páginas 185 y 187",
    ),
    416: (
        "206",
        "la capa de texto original muestra la cabecera 206 entre las páginas 205 y 207",
    ),
    419: (
        "209",
        "la capa de texto original OCR dice 200, pero la imagen renderizada muestra "
        "claramente 209 entre las páginas 208 y 210",
    ),
}


def _puv_text_key(text: str) -> str:
    raw = re.sub(r"\s+", " ", str(text or "")).strip()
    return re.sub(r"[^a-z0-9à-ÿ ]", "", raw.lower())[:700]


def _puv_printed_number(text: str) -> int | None:
    raw = re.sub(r"\s+", " ", str(text or "")).strip()
    match = re.match(r"[-–—]*\s*(\d{1,3})\b", raw)
    return int(match.group(1)) if match else None


def _source_path(source_id: str) -> Path:
    data = yaml.safe_load((ROOT / "config" / "sources.yaml").read_text(encoding="utf-8"))
    for src in data["sources"]:
        if src["source_id"] == source_id:
            return ROOT / src["file"]["path"]
    raise KeyError(source_id)


def _page_entry(
    pdf_page: int,
    printed_page: str | None,
    page_type: str,
    role: str,
    book: int,
    chapters: list[int],
    *,
    notes: list[str] | None = None,
    is_duplicate: bool = False,
    primary_pdf_page: int | None = None,
) -> dict[str, Any]:
    return {
        "pdf_page": int(pdf_page),
        "printed_page": printed_page,
        "page_type": page_type,
        "role": role,
        "book": int(book),
        "chapters": list(chapters),
        "in_pilot_scope": False,
        "is_duplicate": bool(is_duplicate),
        "primary_pdf_page": primary_pdf_page,
        "notes": notes or [],
    }


def _parse_chapter_token(token: str, max_chapters: int) -> int | None:
    raw = re.sub(r"[^0-9A-Za-z]", "", str(token or "")).upper()
    if not raw:
        return None
    if raw.isdigit():
        value = int(raw)
        return value if 1 <= value <= max_chapters else None
    # Roman numeral estricto; si hay letras ajenas (p. ej. LUI) no se fuerza
    # una lectura exacta y se deja para la comparación aproximada.
    values = {"I": 1, "V": 5, "X": 10, "L": 50, "C": 100, "D": 500, "M": 1000}
    if all(char in values for char in raw):
        total = 0
        previous = 0
        for char in reversed(raw):
            current = values[char]
            if current < previous:
                total -= current
            else:
                total += current
                previous = current
        # Solo se acepta la forma romana canónica; variantes OCR como «vili»
        # pasan a la comparación aproximada con el capítulo esperado.
        if 1 <= total <= max_chapters and int_to_roman(total) == raw:
            return total
    return None


def _fuzzy_expected_chapter(
    token: str, current: int, max_chapters: int
) -> int | None:
    raw = re.sub(r"[^0-9A-Za-z]", "", str(token or "")).upper()
    if not raw:
        return None
    exact = _parse_chapter_token(raw, max_chapters)
    if exact is not None:
        if exact == current:
            return None
        if current < exact <= min(max_chapters, current + 3):
            return exact
        return None
    # Algunas OCR escriben el numeral como cifras («111» por III) o mezclan
    # letras (LUI por LIII); se compara con el capítulo siguiente esperado.
    if raw.isdigit():
        raw = raw.replace("1", "I").replace("0", "O")
    # La comparación aproximada solo puede abrir el capítulo inmediatamente
    # siguiente; no se salta capítulos por parecido con un numeral posterior.
    chapter = current + 1
    if chapter > max_chapters:
        return None
    score = SequenceMatcher(None, raw, int_to_roman(chapter)).ratio()
    return chapter if score >= 0.55 else None


def _heading_tokens(text: str) -> list[str]:
    """Tokens de encabezados de capítulo en versales (CAPUT/CAP)."""
    lines = [line.strip() for line in str(text or "").splitlines() if line.strip()]
    tokens: list[str] = []
    index = 0
    while index < len(lines):
        line = lines[index]
        # Los encabezados de apertura van en versales (CAPUT / CAP); los
        # encabezados corridos «Caput ...» de páginas de continuación no
        # deben disparar un capítulo nuevo por errores OCR.
        match = re.match(
            r"^(?:CAPUT|CIPUT|CAP)\s*(?:\.\s*|\s+)([0-9A-Za-z]{1,10})\b",
            line,
        )
        if match:
            tokens.append(match.group(1))
        elif (
            re.fullmatch(r"(?:CAPUT|CIPUT|CAP)\s*\.?", line)
            and index + 1 < len(lines)
        ):
            next_line = lines[index + 1]
            next_match = re.match(
                r"^([0-9A-Za-z]{1,10})\.?(?:\s|$)", next_line
            )
            if next_match:
                tokens.append(next_match.group(1))
        for extra in re.finditer(
            r"\b(?:CAPUT|CAP)\s*(?:\.\s*|\s+)([0-9A-Za-z]{1,10})\b", line
        ):
            if extra.group(1) not in tokens:
                tokens.append(extra.group(1))
        index += 1
    return tokens


def _assign_chapter_lists_from_text(
    pages: list[tuple[int, str]], book: int
) -> dict[int, list[int]]:
    max_chapters = chapter_count(book)
    current = 1
    last_heading_token: str | None = None
    assignments: dict[int, list[int]] = {}
    for pdf_page, text in pages:
        starting = current
        transitions: list[int] = []
        for token in _heading_tokens(text):
            normalized_token = str(token or "").strip().upper()
            if normalized_token and normalized_token == last_heading_token:
                continue
            candidate = _fuzzy_expected_chapter(token, current, max_chapters)
            if candidate is not None:
                current = candidate
                transitions.append(candidate)
                last_heading_token = normalized_token
        if transitions:
            chapters = [starting] if starting not in transitions else []
            for chapter in transitions:
                if chapter not in chapters:
                    chapters.append(chapter)
            assignments[pdf_page] = sorted(
                chapter for chapter in chapters if 1 <= chapter <= max_chapters
            )
        else:
            assignments[pdf_page] = [min(current, max_chapters)]
    return assignments


def _printed_page_from_text(text: str) -> str | None:
    for line in str(text or "").splitlines()[:6]:
        stripped = line.strip()
        match = re.match(r"^[-–—]*\s*(\d{1,3})\s*[-–—]*$", stripped)
        if match:
            return match.group(1)
    return None


def _build_hir_pages(doc: pymupdf.Document) -> list[dict[str, Any]]:
    entries: list[dict[str, Any]] = []
    for book, (start, end) in BOOK_RANGES["HIR"].items():
        tokens = HIR_BOOK_TOKENS[book]
        chapter_by_page: dict[int, int] = {}
        current = 1
        pages_with_text: list[tuple[int, str]] = []
        for pdf_page in range(start, end + 1):
            text = doc[pdf_page - 1].get_text("text") or ""
            pages_with_text.append((pdf_page, text))
            match = re.search(
                r"Lib\s*\.?\s*(?:"
                + "|".join(tokens)
                + r")\s*\.?\s*Cap\s*\.?\s*([0-9]+|[IVXLC]+)",
                text,
                re.I,
            )
            if match:
                parsed = _parse_chapter_token(match.group(1), chapter_count(book))
                if parsed and parsed >= current:
                    current = parsed
            chapter_by_page[pdf_page] = min(current, chapter_count(book))
        text_pages = [
            pdf_page
            for pdf_page, text in pages_with_text
            if text.strip() and pdf_page not in {start, start + 1}
        ]
        for pdf_page, text in pages_with_text:
            printed = _printed_page_from_text(text)
            if pdf_page == start:
                entries.append(
                    _page_entry(
                        pdf_page,
                        printed,
                        "frontmatter",
                        "section_title",
                        book,
                        [],
                        notes=[f"Portadilla de sección del {int_to_roman(book)}; sin texto de cuerpo."],
                    )
                )
                continue
            if not text.strip():
                entries.append(
                    _page_entry(
                        pdf_page, printed, "blank", "blank_leaf", book, []
                    )
                )
                continue
            chapter = chapter_by_page[pdf_page]
            index = text_pages.index(pdf_page)
            prev_chapter = (
                chapter_by_page[text_pages[index - 1]] if index > 0 else None
            )
            next_chapter = (
                chapter_by_page[text_pages[index + 1]]
                if index + 1 < len(text_pages)
                else None
            )
            if chapter != prev_chapter:
                role = "chapter_opening"
            elif next_chapter is not None and next_chapter != chapter:
                role = "chapter_end"
            else:
                role = "chapter_continuation"
            entries.append(
                _page_entry(
                    pdf_page,
                    printed,
                    "text",
                    role,
                    book,
                    [chapter],
                    notes=["Capítulo asignado mecánicamente desde el encabezado de página."],
                )
            )
    return entries


def _build_pua_pages(doc: pymupdf.Document) -> list[dict[str, Any]]:
    entries: list[dict[str, Any]] = []
    for book, (start, end) in BOOK_RANGES["PUA"].items():
        pages = [(p, doc[p - 1].get_text("text") or "") for p in range(start, end + 1)]
        chapters = _assign_chapter_lists_from_text(pages, book)
        pdf_pages = [p for p, _text in pages]
        for pdf_page, text in pages:
            page_chapters = chapters[pdf_page]
            index = pdf_pages.index(pdf_page)
            prev_chapters = (
                chapters[pdf_pages[index - 1]] if index > 0 else []
            )
            next_chapters = (
                chapters[pdf_pages[index + 1]]
                if index + 1 < len(pdf_pages)
                else []
            )
            if page_chapters and page_chapters != prev_chapters:
                role = "chapter_opening"
            elif next_chapters and page_chapters != next_chapters:
                role = "chapter_end"
            else:
                role = "chapter_continuation"
            entries.append(
                _page_entry(
                    pdf_page,
                    str(pdf_page - 72) if pdf_page >= 73 else None,
                    "text",
                    role,
                    book,
                    page_chapters,
                    notes=["Capítulo asignado mecánicamente desde el texto PUA."],
                )
            )
    return entries


def _puv_primaries(
    doc: pymupdf.Document, start: int, end: int
) -> tuple[list[int], dict[int, int], dict[int, str]]:
    texts: dict[int, str] = {}
    raw_texts: dict[int, str] = {}
    nums: dict[int, int | None] = {}
    for pdf_page in range(start, end + 1):
        page_text = doc[pdf_page - 1].get_text("text") or ""
        raw = re.sub(r"\s+", " ", page_text).strip()
        raw_texts[pdf_page] = page_text
        texts[pdf_page] = re.sub(r"[^a-z0-9à-ÿ ]", "", raw.lower())[:700]
        match = re.match(r"[-–—]*\s*(\d{1,3})\b", raw)
        nums[pdf_page] = int(match.group(1)) if match else None
    root: dict[int, int] = {}
    for pdf_page in range(start, end + 1):
        best = None
        best_score = 0.0
        for previous in sorted(root):
            if previous >= pdf_page:
                continue
            score = SequenceMatcher(
                None, texts[pdf_page], texts[previous]
            ).ratio()
            if score > best_score:
                best_score = score
                best = previous
        same_num = (
            best is not None
            and nums[pdf_page] is not None
            and nums[best] is not None
            and nums[pdf_page] == nums[best]
        )
        if best is not None and (
            best_score > 0.90 or (same_num and best_score > 0.72)
        ):
            root[pdf_page] = root[best]
        else:
            root[pdf_page] = pdf_page
    primaries = sorted({root[p] for p in range(start, end + 1)})
    duplicates = {p: root[p] for p in range(start, end + 1) if root[p] != p}
    return primaries, duplicates, raw_texts


def _build_puv_pages(doc: pymupdf.Document) -> list[dict[str, Any]]:
    entries: list[dict[str, Any]] = []
    prior_primary_texts: dict[int, str] = {}
    prior_primary_entries: dict[int, dict[str, Any]] = {}
    existing = yaml.safe_load(MAP_CONFIG.read_text(encoding="utf-8"))
    for raw_entry in (existing.get("maps", {}).get("PUV", {}) or {}).get("pages") or []:
        if raw_entry.get("book") != 1 or raw_entry.get("is_duplicate"):
            continue
        pdf_page = int(raw_entry["pdf_page"])
        if 1 <= pdf_page <= doc.page_count:
            prior_primary_entries[pdf_page] = raw_entry
            prior_primary_texts[pdf_page] = _puv_text_key(
                doc[pdf_page - 1].get_text("text") or ""
            )
    for book, (start, end) in BOOK_RANGES["PUV"].items():
        primaries, duplicates, raw_texts = _puv_primaries(doc, start, end)
        texts = {p: _puv_text_key(raw_texts[p]) for p in range(start, end + 1)}
        nums = {p: _puv_printed_number(raw_texts[p]) for p in range(start, end + 1)}
        # Duplicados entre rangos de libros (p. ej. escaneos de páginas del
        # Libro I intercalados en el rango PDF del Libro II).
        cross_duplicates: dict[int, int] = {}
        kept_primaries: list[int] = []
        for pdf_page in primaries:
            best: int | None = None
            best_score = 0.0
            for previous in sorted(prior_primary_texts):
                score = SequenceMatcher(
                    None, texts[pdf_page], prior_primary_texts[previous]
                ).ratio()
                if score > best_score:
                    best_score = score
                    best = previous
            prior_entry = prior_primary_entries.get(best) if best is not None else None
            same_num = (
                best is not None
                and nums[pdf_page] is not None
                and prior_entry is not None
                and prior_entry.get("printed_page") is not None
                and str(prior_entry.get("printed_page")).isdigit()
                and nums[pdf_page] == int(prior_entry["printed_page"])
            )
            if best is not None and (
                best_score > 0.90 or (same_num and best_score > 0.72)
            ):
                cross_duplicates[pdf_page] = best
            else:
                kept_primaries.append(pdf_page)
        primaries = kept_primaries
        primary_pages = [(p, raw_texts[p]) for p in primaries]
        chapters = _assign_chapter_lists_from_text(primary_pages, book)
        for index, pdf_page in enumerate(primaries):
            page_chapters = chapters[pdf_page]
            prev_chapters = chapters[primaries[index - 1]] if index > 0 else []
            next_chapters = (
                chapters[primaries[index + 1]] if index + 1 < len(primaries) else []
            )
            if page_chapters and page_chapters != prev_chapters:
                role = "chapter_opening"
            elif next_chapters and page_chapters != next_chapters:
                role = "chapter_end"
            else:
                role = "chapter_continuation"
            raw = re.sub(r"\s+", " ", raw_texts[pdf_page]).strip()
            match = re.match(r"[-–—]*\s*(\d{1,3})\b", raw)
            printed = match.group(1) if match else None
            notes = []
            correction = PUV_PRINTED_PAGE_CORRECTIONS.get(pdf_page)
            if correction:
                printed, reason = correction
                notes.append(
                    f"Número impreso corregido a {printed}: {reason}."
                )
            elif printed is None:
                notes.append("Número impreso no reconocido en la capa de texto.")
            entries.append(
                _page_entry(
                    pdf_page,
                    printed,
                    "apparatus",
                    role,
                    book,
                    page_chapters,
                    notes=notes + ["Página primaria del aparato PUV; capítulo mecánico pendiente de revisión."],
                )
            )
        primary_map = {entry["pdf_page"]: entry for entry in entries if entry["book"] == book}
        for pdf_page, primary in sorted(duplicates.items()):
            if primary in cross_duplicates:
                resolved = cross_duplicates[primary]
                primary_entry = prior_primary_entries.get(resolved) or {}
                entries.append(
                    _page_entry(
                        pdf_page,
                        primary_entry.get("printed_page"),
                        "apparatus",
                        "duplicate_scan",
                        int(primary_entry.get("book") or book),
                        list(primary_entry.get("chapters") or []),
                        notes=[
                            f"Escaneo duplicado de PDF {resolved} (Libro {primary_entry.get('book')}) "
                            f"detectado por similitud de texto/número impreso; el duplicado intermedio "
                            f"PDF {primary} remite a su vez a {resolved}."
                        ],
                        is_duplicate=True,
                        primary_pdf_page=resolved,
                    )
                )
                continue
            primary_entry = primary_map.get(primary)
            printed = primary_entry.get("printed_page") if primary_entry else None
            if printed is None:
                match = re.match(r"[-–—]*\s*(\d{1,3})\b", raw_texts[pdf_page])
                printed = match.group(1) if match else None
            entries.append(
                _page_entry(
                    pdf_page,
                    printed,
                    "apparatus",
                    "duplicate_scan",
                    book,
                    list(primary_entry.get("chapters") or []) if primary_entry else [],
                    notes=[f"Escaneo duplicado de PDF {primary} detectado por similitud de texto/número impreso."],
                    is_duplicate=True,
                    primary_pdf_page=primary,
                )
            )
        for pdf_page, primary in sorted(cross_duplicates.items()):
            primary_entry = prior_primary_entries.get(primary) or {}
            entries.append(
                _page_entry(
                    pdf_page,
                    primary_entry.get("printed_page"),
                    "apparatus",
                    "duplicate_scan",
                    int(primary_entry.get("book") or book),
                    list(primary_entry.get("chapters") or []),
                    notes=[
                        f"Escaneo duplicado de PDF {primary} (Libro {primary_entry.get('book')}) "
                        "detectado por similitud de texto/número impreso entre rangos de libro."
                    ],
                    is_duplicate=True,
                    primary_pdf_page=primary,
                )
            )
        for entry in entries:
            if entry.get("book") == book and not entry.get("is_duplicate"):
                prior_primary_entries[int(entry["pdf_page"])] = entry
                prior_primary_texts[int(entry["pdf_page"])] = texts[int(entry["pdf_page"])]
    entries.sort(key=lambda item: item["pdf_page"])
    return entries


def main() -> None:
    data = yaml.safe_load(MAP_CONFIG.read_text(encoding="utf-8"))
    docs = {sid: pymupdf.open(_source_path(sid)) for sid in ("HIR", "PUA", "PUV")}
    try:
        for sid, builder in (
            ("HIR", _build_hir_pages),
            ("PUA", _build_pua_pages),
            ("PUV", _build_puv_pages),
        ):
            cfg = data["maps"][sid]
            existing_pages = list(cfg.get("pages") or [])
            # Se conservan las entradas del Libro I (curadas/mecánicas); los
            # libros II–IV se regeneran siempre para que el script sea idempotente.
            existing_by_page = {
                int(p["pdf_page"]): p
                for p in existing_pages
                if p.get("book") == 1 or p.get("book") is None
            }
            new_pages = builder(docs[sid])
            for entry in new_pages:
                if int(entry["pdf_page"]) not in existing_by_page:
                    existing_by_page[int(entry["pdf_page"])] = entry
            cfg["pages"] = [
                existing_by_page[page] for page in sorted(existing_by_page)
            ]
            cfg["scope"]["books"] = [1, 2, 3, 4]
            cfg["scope"]["chapters"] = list(range(1, 60))
            cfg["scope"]["complete"] = False
            cfg["scope"]["label"] = f"Libros I–IV ({sid})"
            cfg["scope"]["description"] = (
                "Libro I con entradas curadas y mecánicas; Libros II–IV añadidos "
                "mecánicamente desde la capa de texto de los PDFs. Capítulos, "
                "numeración impresa y duplicados PUV pendientes de revisión humana."
            )
            notes = cfg["identification"].setdefault("notes", [])
            note = (
                "Ampliación mecánica a los Libros II–IV (2026-12-30): mapas "
                "generados sin OCR de API desde la capa de texto preexistente; "
                "pendientes de revisión humana."
            )
            if note not in notes:
                notes.append(note)
            print(
                sid,
                "páginas totales",
                len(cfg["pages"]),
                "libro 2-4",
                sum(1 for p in cfg["pages"] if p.get("book") in {2, 3, 4}),
                "duplicados PUV",
                sum(1 for p in cfg["pages"] if p.get("is_duplicate")),
            )
    finally:
        for doc in docs.values():
            doc.close()
    data["updated"] = "2027-01-01"
    MAP_CONFIG.write_text(
        yaml.safe_dump(data, allow_unicode=True, sort_keys=False, width=120),
        encoding="utf-8",
    )
    registry = load_registry(ROOT)
    written = build_page_maps(ROOT, registry)
    print("Mapas regenerados:", ", ".join(sorted(written)))


if __name__ == "__main__":
    main()
