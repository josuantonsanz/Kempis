"""Referencia de las entradas del aparato PUV a capítulos, títulos y versículos PUA.

La conversión inicial de PUV asignaba cada entrada al ``passage_id`` de la
sección HIR mediante coincidencia de lema/marcador, pero perdía el versículo
concreto de Puyol y el orden de imprenta. Este módulo añade una referencia
mecánica y trazable a partir del propio aparato impreso:

- El capítulo se determina por los encabezados ``CAP. ...`` del OCR PUV y el
  mapa de páginas; en páginas mixtas las entradas anteriores al encabezado
  pertenecen al capítulo anterior.
- Las entradas se ordenan por página impresa y orden de segmento (no por orden
  del PDF); las unidades Q-30 corregidas ocupan el lugar de su componente
  izquierdo.
- Un marcador numérico ``N)`` abre el versículo N; ``—`` y los marcadores no
  capturados continúan la referencia vigente dentro del mismo capítulo. Una
  página impresa ausente rompe la herencia.
- ``Titre)`` abre el título del capítulo. Las continuaciones de título se
  contrastan con el texto del título y del versículo 1 para no agrupar como
  título variantes que Puyol imprimió sin el número ``1)``.
- Si no hay contexto, se intenta una coincidencia literal conservadora del
  lema con el texto de un versículo PUA (secuencia contigua única).

Los fragmentos PUA se cortan también por marcadores romanos pegados al número
arábigo o superíndice (``VI²⁹``, ``V21``, ``III¹⁰``) y los números ausentes o
no monótonos se infieren solo para la referencia de trabajo, dejando constancia
de que son inferidos. No se modifica el texto OCR ni los artefactos originales.
"""

from __future__ import annotations

import json
from pathlib import Path
import re
from typing import Any

from imitatio.alignment.segments import (
    SUPERSCRIPT_CHARS,
    SUPERSCRIPT_TO_ASCII,
    normalize_comparison,
)
from imitatio.core.books import (
    book_chapters,
    book_slug,
    chapter_count,
    normalize_book,
)

ROMAN_VALUES = {
    "I": 1, "II": 2, "III": 3, "IV": 4, "V": 5, "VI": 6, "VII": 7,
    "VIII": 8, "IX": 9, "X": 10, "XI": 11, "XII": 12, "XIII": 13, "XIV": 14,
    "XV": 15, "XVI": 16, "XVII": 17, "XVIII": 18, "XIX": 19, "XX": 20,
    "XXI": 21, "XXII": 22, "XXIII": 23, "XXIV": 24, "XXV": 25,
}

CAP_RE = re.compile(
    r"(?im)^[ \t]*CAP(?:UT)?\.?[ \t]+([IVXLC]+|\d{1,2})\.?[ \t]*$"
)
ROMAN_PREFIX_RE = re.compile(
    r"^((?:XXIV|XXIII|XXII|XXI|XX|XIX|XVIII|XVII|XVI|XV|XIV|XIII|XII|XI|X|IX|VIII|VII|VI|V|IV|III|II|I))"
    r"(?=$|[.,\sº]|[" + re.escape(SUPERSCRIPT_CHARS) + r"]|\d)"
)
SUPER_RE = re.compile(r"^([" + re.escape(SUPERSCRIPT_CHARS) + r"]+)\s*")
ARABIC_RE = re.compile(r"^(\d{1,3})(?:[.,]\s*|\s+)")
NUM_MARKER_RE = re.compile(r"^\s*(\d{1,3})\s*[\).]?\s*$")
PAGE_CALL_RE = re.compile(r"^PUV-P(\d{4})-page__S(\d+)$")
BOUNDARY_SEG_RE = re.compile(r"__S(\d+)")


def parse_pua_marker(line: str) -> tuple[str | None, int | None]:
    """Devuelve (marcador romano, versículo visible) al inicio de una línea PUA."""
    text = str(line or "").strip()
    if not text:
        return None, None
    roman: str | None = None
    pos = 0
    match = ROMAN_PREFIX_RE.match(text)
    if match:
        roman = match.group(1)
        pos = match.end()
        while pos < len(text) and text[pos] in ".,º":
            pos += 1
        while pos < len(text) and text[pos].isspace():
            pos += 1
    rest = text[pos:]
    sup = SUPER_RE.match(rest)
    if sup:
        digits = sup.group(1).translate(SUPERSCRIPT_TO_ASCII)
        if digits.isdigit():
            return roman, int(digits)
    arabic = ARABIC_RE.match(rest)
    if arabic:
        return roman, int(arabic.group(1))
    return roman, None


def split_pua_fragment_text(text: str) -> list[dict[str, Any]]:
    """Corta el texto de un fragmento PUA en bloques por marcador visible."""
    chunks: list[dict[str, Any]] = []
    lines: list[str] = []
    current_roman: str | None = None
    current_visible: int | None = None

    def flush() -> None:
        nonlocal lines
        value = "\n".join(lines).strip()
        if value:
            chunks.append(
                {
                    "roman_marker": current_roman,
                    "visible_verse": current_visible,
                    "text": value,
                }
            )
        lines = []

    for raw_line in str(text or "").splitlines():
        roman, verse = parse_pua_marker(raw_line)
        if (roman or verse is not None) and lines:
            flush()
        if not lines:
            current_roman = roman
            current_visible = verse
        lines.append(raw_line)
    flush()
    return chunks


def build_puyol_verse_chunks(fragments: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Construye los bloques de versículo PUA con numeración efectiva inferida.

    Los números ausentes o no monótonos se infieren por secuencia solo para la
    referencia de trabajo y se marcan con ``inferred=True``.
    """
    ordered = sorted(fragments, key=lambda row: int(row.get("seq") or 0))
    chunks: list[dict[str, Any]] = []
    for fragment in ordered:
        seq = int(fragment.get("seq") or 0)
        split_chunks = split_pua_fragment_text(str(fragment.get("text") or ""))
        pages = [
            int(page)
            for page in (fragment.get("pdf_pages") or fragment.get("pages") or [])
        ]
        for part in split_chunks:
            chunks.append(
                {
                    "fragment_seq": seq,
                    "fragment_id": None,
                    "pages": pages,
                    "section_marker": fragment.get("section_marker"),
                    "aligned_passage_id": fragment.get("aligned_passage_id"),
                    "roman_marker": part["roman_marker"],
                    "visible_verse": part["visible_verse"],
                    "text": part["text"],
                }
            )

    previous = 0
    for chunk in chunks:
        visible = chunk["visible_verse"]
        if visible is None:
            effective = previous + 1
            inferred = True
            reason = "sin_numero_visible"
        elif visible > previous:
            effective = int(visible)
            inferred = False
            reason = None
        else:
            effective = previous + 1
            inferred = True
            reason = f"numero_visible_{visible}_no_monotono"
        chunk["verse"] = effective
        chunk["inferred"] = inferred
        chunk["inferred_reason"] = reason
        previous = effective
    return chunks


def chapter_prefix(book: int, chapter: int) -> str:
    return f"IC-B{int(book):02d}-C{int(chapter):03d}"


def _read_jsonl(path: Path) -> list[dict[str, Any]]:
    if not path.is_file():
        return []
    rows: list[dict[str, Any]] = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        try:
            row = json.loads(line)
        except json.JSONDecodeError:
            continue
        if isinstance(row, dict):
            rows.append(row)
    return rows


def build_pua_verse_index(
    root: Path,
    chapter: int,
    *,
    book: int = 1,
    prefix: str | None = None,
) -> dict[str, Any]:
    """Índice de versículos PUA de un capítulo con su pasaje HIR alineado."""
    root = Path(root)
    number = int(chapter)
    book = normalize_book(book)
    prefix_value = prefix or chapter_prefix(book, number)
    base = root / "data" / "structured" / book_slug(book)
    rows = _read_jsonl(base / "fragments" / "PUA" / f"chapter-{number:03d}.jsonl")
    chunks = build_puyol_verse_chunks(rows)
    for chunk in chunks:
        chunk["fragment_id"] = f"PUA:{prefix_value}-S{int(chunk['fragment_seq']):03d}"

    title = None
    meta_path = base / "chapters" / f"chapter-{number:03d}.json"
    if meta_path.is_file():
        try:
            meta = json.loads(meta_path.read_text(encoding="utf-8"))
            title = meta.get("pua_title") or meta.get("hir_title")
        except (OSError, json.JSONDecodeError):
            title = None

    by_verse: dict[int, dict[str, Any]] = {}
    verse_to_passages: dict[int, set[str]] = {}
    fragments: dict[int, list[dict[str, Any]]] = {}
    for chunk in chunks:
        by_verse.setdefault(int(chunk["verse"]), chunk)
        fragments.setdefault(int(chunk["fragment_seq"]), []).append(chunk)
        passage_id = chunk.get("aligned_passage_id")
        if passage_id:
            verse_to_passages.setdefault(int(chunk["verse"]), set()).add(
                str(passage_id)
            )
    return {
        "chapter": number,
        "prefix": prefix_value,
        "title": title,
        "verses": chunks,
        "by_verse": by_verse,
        "verse_to_passages": verse_to_passages,
        "fragments": fragments,
    }


def _first_hir_passages(root: Path, book: int = 1) -> dict[int, str]:
    book = normalize_book(book)
    base = (
        Path(root)
        / "data"
        / "structured"
        / book_slug(book)
        / "fragments"
        / "HIR"
    )
    out: dict[int, str] = {}
    for chapter in book_chapters(book):
        rows = _read_jsonl(base / f"chapter-{chapter:03d}.jsonl")
        if rows and rows[0].get("passage_id"):
            out[chapter] = str(rows[0]["passage_id"])
    return out


def discover_run_ids(
    root: Path, include: str | None = None, *, book: int = 1
) -> list[str]:
    book = normalize_book(book)
    base = Path(root) / "data" / "variants" / book_slug(book)
    run_ids: set[str] = set()
    if base.is_dir():
        for directory in base.iterdir():
            if not directory.is_dir():
                continue
            if (directory / "variants.jsonl").is_file() or (
                directory / "manifest.json"
            ).is_file():
                run_ids.add(directory.name)
    if include:
        run_ids.add(str(include))
    return sorted(run_ids)


def _load_ocr_pages(root: Path, ocr_run: str) -> dict[int, str]:
    manifest_path = root / "data" / "ocr-runs" / ocr_run / "run.json"
    if not manifest_path.is_file():
        return {}
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    pages: dict[int, str] = {}
    for entry in manifest.get("pages") or []:
        if entry.get("source_id") != "PUV":
            continue
        artifact_path = root / str(entry.get("artifact") or "")
        if not artifact_path.is_file():
            continue
        try:
            artifact = json.loads(artifact_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            continue
        pages[int(entry["pdf_page"])] = str(
            artifact.get("reading_text") or artifact.get("text") or ""
        )
    return pages


def _chapter_for_position(
    page_entry: dict[str, Any],
    text: str,
    char_pos: int | None,
    *,
    max_chapters: int = 25,
) -> int | None:
    chapters = [
        int(chapter)
        for chapter in (page_entry.get("chapters") or [])
        if str(chapter).isdigit() and 1 <= int(chapter) <= max_chapters
    ]
    headings: list[tuple[int, int]] = []
    for match in CAP_RE.finditer(text):
        token = match.group(1).upper()
        chapter = int(token) if token.isdigit() else ROMAN_VALUES.get(token)
        if chapter:
            headings.append((match.start(), chapter))
    headings.sort()
    if headings:
        if char_pos is None:
            return chapters[0] if len(chapters) == 1 else None
        if char_pos < headings[0][0]:
            return chapters[0] if chapters else None
        chosen = None
        for position, chapter in headings:
            if position <= char_pos:
                chosen = chapter
        return chosen if chosen is not None else headings[0][1]
    if len(chapters) == 1:
        return chapters[0]
    return None


def _longest_common_run(left: list[str], right: list[str]) -> int:
    if not left or not right:
        return 0
    right_grams: set[tuple[str, ...]] = set()
    maximum = min(len(left), len(right))
    for size in range(1, maximum + 1):
        for index in range(0, len(right) - size + 1):
            right_grams.add(tuple(right[index:index + size]))
    best = 0
    for index in range(len(left)):
        for size in range(min(maximum, len(left) - index), 0, -1):
            if tuple(left[index:index + size]) in right_grams:
                if size > best:
                    best = size
                break
    return best


def _token_cover(lemma_tokens: list[str], text_tokens: list[str]) -> float:
    if not lemma_tokens or not text_tokens:
        return 0.0
    remaining = list(text_tokens)
    used = 0
    for token in lemma_tokens:
        if token in remaining:
            used += 1
            remaining.remove(token)
    return used / len(lemma_tokens)


def _best_verse_for_lemma(
    lemma: str | None, verses: dict[int, dict[str, Any]]
) -> int | None:
    lemma_tokens = normalize_comparison(lemma or "")
    if not lemma_tokens or not verses:
        return None
    scored: list[tuple[int, float, int]] = []
    for verse, chunk in verses.items():
        text_tokens = normalize_comparison(str(chunk.get("text") or ""))
        run = _longest_common_run(lemma_tokens, text_tokens)
        cover = _token_cover(lemma_tokens, text_tokens)
        scored.append((run, cover, int(verse)))
    scored.sort(reverse=True)
    best_run, best_cover, best_verse = scored[0]
    second_run = scored[1][0] if len(scored) > 1 else 0
    second_cover = scored[1][1] if len(scored) > 1 else 0.0
    accepted = best_run >= 3 or (best_run >= 2 and best_run == len(lemma_tokens))
    if not accepted:
        return None
    if second_run == best_run and second_cover >= best_cover - 0.05:
        return None
    return best_verse


def resolve_puv_apparatus(
    root: Path,
    run_ids: list[str],
    *,
    ocr_run: str = "20261228-book1-ocr-v1-01",
    book: int = 1,
) -> dict[str, dict[str, Any]]:
    """Resuelve capítulo, título/versículo, orden y pasaje de cada entrada PUV."""
    root = Path(root)
    book = normalize_book(book)
    max_chapters = chapter_count(book)
    pages_path = root / "manifests" / "page-maps" / "PUV.json"
    if not pages_path.is_file():
        return {}
    page_map = json.loads(pages_path.read_text(encoding="utf-8"))
    pages_by_num = {
        int(page["pdf_page"]): page
        for page in page_map.get("pages") or []
        if page.get("book") in (None, book) and not page.get("is_duplicate")
    }
    ocr_pages = _load_ocr_pages(root, ocr_run)
    pua_indexes = {
        ch: build_pua_verse_index(root, ch, book=book)
        for ch in book_chapters(book)
    }
    titles_by_ch = {
        ch: str(index.get("title") or "") for ch, index in pua_indexes.items()
    }
    hir_first = _first_hir_passages(root, book)

    boundary_meta: dict[str, dict[str, Any]] = {}
    superseded: set[str] = set()
    for run_id in run_ids:
        exp_dir = root / "data" / "ocr-experiments" / run_id
        units_path = exp_dir / "boundary_units.json"
        if units_path.is_file():
            try:
                units_doc = json.loads(units_path.read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError):
                units_doc = {}
            for unit in units_doc.get("units") or []:
                if not isinstance(unit, dict):
                    continue
                call_id = str(unit.get("call_id") or "")
                if call_id:
                    boundary_meta[call_id] = unit
                for component in unit.get("component_call_ids") or []:
                    superseded.add(str(component))
        manifest_path = root / "data" / "variants" / book_slug(book) / run_id / "manifest.json"
        if manifest_path.is_file():
            try:
                manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError):
                manifest = {}
            for call_id in manifest.get("supersedes_call_ids") or []:
                superseded.add(str(call_id))

    entries: list[dict[str, Any]] = []
    for run_id in run_ids:
        variants_dir = root / "data" / "ocr-experiments" / run_id / "variants"
        if not variants_dir.is_dir():
            continue
        for path in sorted(variants_dir.glob("*.json")):
            call_id = path.stem
            if call_id in superseded:
                continue
            try:
                output = json.loads(path.read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError):
                continue
            if not isinstance(output, dict):
                continue
            if call_id in boundary_meta:
                unit = boundary_meta[call_id]
                left_pdf = int(unit.get("left_pdf_page"))
                components = [str(x) for x in unit.get("component_call_ids") or []]
                segment = 0
                if components:
                    match = BOUNDARY_SEG_RE.search(components[0])
                    if match:
                        segment = int(match.group(1))
            else:
                match = PAGE_CALL_RE.match(call_id)
                if match:
                    left_pdf = int(match.group(1))
                    segment = int(match.group(2))
                else:
                    continue
            if left_pdf not in pages_by_num:
                continue
            page_entry = pages_by_num.get(left_pdf, {})
            printed_raw = page_entry.get("printed_page")
            try:
                printed_num = int(str(printed_raw))
            except (TypeError, ValueError):
                printed_num = left_pdf
            page_text = ocr_pages.get(left_pdf, "")
            span = str(output.get("source_span") or "").strip()
            char_pos: int | None = None
            if span and page_text:
                found = page_text.find(span)
                if found < 0:
                    first_line = span.splitlines()[0].strip()
                    if first_line:
                        found = page_text.find(first_line)
                if found >= 0:
                    char_pos = found
            chapter = _chapter_for_position(
                page_entry, page_text, char_pos, max_chapters=max_chapters
            )
            entries.append(
                {
                    "call_id": call_id,
                    "run_id": run_id,
                    "pdf_page": left_pdf,
                    "printed_num": printed_num,
                    "segment": segment,
                    "chapter": chapter,
                    "output": output,
                    "kind": output.get("kind"),
                    "marker": output.get("local_marker"),
                    "lemma": output.get("lemma"),
                }
            )

    references: dict[str, dict[str, Any]] = {}
    by_chapter: dict[int, list[dict[str, Any]]] = {}
    for entry in entries:
        chapter = entry.get("chapter")
        if chapter is None:
            references[entry["call_id"]] = {
                "chapter": None,
                "kind": None,
                "verse": None,
                "inferred": False,
                "resolution": "capitulo_no_determinado",
                "order": None,
                "passage_id": None,
            }
        else:
            by_chapter.setdefault(int(chapter), []).append(entry)

    for chapter in sorted(by_chapter):
        verses = pua_indexes.get(chapter, {}).get("by_verse", {})
        title_text = titles_by_ch.get(chapter, "")
        verse_one_text = str(verses.get(1, {}).get("text") or "")
        sequence = sorted(
            by_chapter[chapter],
            key=lambda item: (
                item["printed_num"],
                item["segment"],
                item["run_id"],
                item["call_id"],
            ),
        )
        current: tuple[str | None, int | None, bool, str] | None = None
        previous_printed: int | None = None
        for order, entry in enumerate(sequence):
            marker = str(entry.get("marker") or "").strip()
            lemma = str(entry.get("lemma") or "").strip()
            if previous_printed is not None and entry["printed_num"] > previous_printed + 1:
                if not marker:
                    current = None
            previous_printed = entry["printed_num"]
            output = entry.get("output") or {}
            lemma_kind = output.get("lemma_kind")
            is_title = (
                marker.lower().startswith("titre")
                or lemma.lower().startswith("titre)")
                or lemma_kind == "heading"
                or entry.get("kind") == "heading"
            )
            numeric = NUM_MARKER_RE.match(marker)
            if is_title:
                current = ("title", None, False, "marcador_titre")
            elif numeric:
                current = ("verse", int(numeric.group(1)), False, "marcador_numerico")
            elif marker in {"—", "--"} or marker == "":
                is_dash = marker in {"—", "--"}
                if current and current[0] == "title":
                    lemma_tokens = normalize_comparison(lemma)
                    title_cover = _token_cover(
                        lemma_tokens, normalize_comparison(title_text)
                    )
                    verse_one_cover = _token_cover(
                        lemma_tokens, normalize_comparison(verse_one_text)
                    )
                    if lemma and verse_one_cover > title_cover and verse_one_cover >= 0.5:
                        current = (
                            "verse",
                            1,
                            True,
                            "continuacion_titulo_es_versiculo_1",
                        )
                    else:
                        current = (
                            "title",
                            None,
                            is_dash,
                            "continuacion_titulo" if is_dash else "sin_marcador_en_aparato",
                        )
                elif current:
                    current = (
                        current[0],
                        current[1],
                        True,
                        "guion_continuacion" if is_dash else "sin_marcador_en_aparato",
                    )
                else:
                    verse = _best_verse_for_lemma(lemma, verses)
                    if verse is not None:
                        current = (
                            "verse",
                            verse,
                            True,
                            "lema_coincide_versiculo_pua",
                        )
                    else:
                        current = (
                            None,
                            None,
                            False,
                            "guion_sin_contexto" if is_dash else "sin_contexto",
                        )
            else:
                current = (
                    None,
                    None,
                    False,
                    f"marcador_desconocido_{marker}",
                )

            kind, verse_number, inferred, resolution = current
            passage_id = None
            passage_anchor = None
            if kind == "title":
                passage_id = hir_first.get(chapter)
                if passage_id:
                    passage_anchor = "titulo_capitulo"
            elif kind == "verse" and verse_number is not None:
                number_value = int(verse_number)
                chunk = verses.get(number_value)
                if chunk and chunk.get("aligned_passage_id"):
                    passage_id = str(chunk["aligned_passage_id"])
                    passage_anchor = "pua_verse"
                elif number_value not in verses and verses:
                    previous = verses.get(number_value - 1) or {}
                    following = verses.get(number_value + 1) or {}
                    previous_pid = previous.get("aligned_passage_id")
                    following_pid = following.get("aligned_passage_id")
                    if previous_pid and following_pid and previous_pid == following_pid:
                        passage_id = str(previous_pid)
                        passage_anchor = "versiculos_adyacentes"
                    elif (
                        previous_pid
                        and not following
                        and number_value > max(verses)
                    ):
                        passage_id = str(previous_pid)
                        passage_anchor = "versiculo_anterior"
            references[entry["call_id"]] = {
                "chapter": int(chapter),
                "kind": kind,
                "verse": verse_number,
                "inferred": inferred,
                "resolution": resolution,
                "order": order,
                "passage_id": passage_id,
                "passage_anchor": passage_anchor,
            }
    return references


def reference_for_variant(variant: dict[str, Any]) -> dict[str, Any] | None:
    """Devuelve la referencia de aparato de una variante (o la deduce del localizador)."""
    ref = variant.get("apparatus_reference")
    if isinstance(ref, dict):
        return {
            "chapter": ref.get("chapter"),
            "kind": ref.get("kind"),
            "verse": ref.get("verse"),
            "inferred": bool(ref.get("inferred")),
            "resolution": ref.get("resolution"),
            "order": ref.get("order"),
            "passage_id": variant.get("passage_id"),
        }
    locator = variant.get("apparatus_locator") or {}
    marker = str(locator.get("entry_number") or "").strip()
    if marker.lower().startswith("titre"):
        return {
            "chapter": None,
            "kind": "title",
            "verse": None,
            "inferred": False,
            "resolution": "entrada_impresa",
            "order": None,
            "passage_id": variant.get("passage_id"),
        }
    numeric = NUM_MARKER_RE.match(marker)
    if numeric:
        return {
            "chapter": None,
            "kind": "verse",
            "verse": int(numeric.group(1)),
            "inferred": False,
            "resolution": "entrada_impresa",
            "order": None,
            "passage_id": variant.get("passage_id"),
        }
    return None
