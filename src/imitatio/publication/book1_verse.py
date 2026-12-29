"""Experimento de lectura minimalista: HIR en verso con variantes al margen.

Genera una página HTML estática y autocontenida del Libro I:
- HIR se presenta en líneas contadas por capítulo (1..N), agrupadas en
  estancias por sección HIR; los números de línea impresos de Hirsche se
  separan del cuerpo y se conservan como `data-printed-line`.
- Margen izquierdo:
  * Aronensis: diferencias de palabras entre el texto continuo PUA (Puyol,
    1886) y HIR, alineadas por capítulo;
  * De Advocatis: lecturas del aparato PUV (1898) con atribución explícita a
    `W-ADV` (siglum c1); las ediciones ADG/ADP no están transcritas (Q-01).
-Todo es un borrador mecánico sin revisión humana; no se inventan lecturas ni
  atribuciones, no se editan los textos originales y no se muestran las
  entradas pendientes de PUV.
"""

from __future__ import annotations

from collections import defaultdict
from datetime import datetime, timezone
from difflib import SequenceMatcher
from html import escape
import json
from pathlib import Path
import re
from typing import Any

from imitatio.extraction.variants import load_converted_variants
from imitatio.validation.cross_audit import (
    clean_pua_row_text,
    contains_sequence,
    token_text,
    tokenize_comparison,
)

LEADING_NUMBER_RE = re.compile(r"^(\d{1,3})\s+(.*)$")
PARATEXT_WORDS = {
    "amen",
    "deo",
    "explicit",
    "finis",
    "gratias",
    "incipit",
    "libellus",
    "liber",
    "libri",
    "primi",
    "primus",
}


def _e(value: Any) -> str:
    return escape("" if value is None else str(value), quote=True)


def split_section_lines(
    section: dict[str, Any],
    first_line_no: int,
) -> tuple[list[dict[str, Any]], int]:
    """Divide `hir_text` de una sección en líneas contadas y con offsets.

    Si una línea empieza por un número de línea impreso de Hirsche (p. ej.
    «5 si velimus…»), el número se separa del cuerpo y se guarda en
    `printed_no`; el texto mostrado es el resto. Devuelve las líneas y el
    siguiente número de línea del capítulo.
    """
    lines: list[dict[str, Any]] = []
    offset = 0
    line_no = first_line_no
    text = str(section.get("hir_text") or "")
    for index, raw_line in enumerate(text.split("\n")):
        start = offset
        end = start + len(raw_line)
        offset = end + 1  # salto de línea
        match = LEADING_NUMBER_RE.match(raw_line)
        printed_no = int(match.group(1)) if match else None
        display_text = match.group(2) if match else raw_line
        lines.append(
            {
                "line_no": line_no,
                "section_line_index": index,
                "section_id": str(section.get("passage_id")),
                "printed_no": printed_no,
                "text": display_text,
                "raw_line": raw_line,
                "char_start": start,
                "char_end": end,
                "notes": {"aron": [], "adv": []},
            }
        )
        line_no += 1
    return lines, line_no


def line_for_offset(lines: list[dict[str, Any]], offset: int) -> dict[str, Any]:
    """Localiza la línea que contiene una posición de carácter de la sección."""
    for line in lines:
        if line["char_start"] <= offset <= line["char_end"]:
            return line
    if not lines:
        raise ValueError("Sección sin líneas")
    return lines[0] if offset < lines[0]["char_start"] else lines[-1]


def _raw_join(tokens: list[dict[str, Any]]) -> str:
    return " ".join(str(token.get("raw") or "").strip() for token in tokens if str(token.get("raw") or "").strip())


def _pua_rows_tokens(section: dict[str, Any]) -> list[tuple[dict[str, Any], list[dict[str, Any]]]]:
    rows: list[tuple[dict[str, Any], list[dict[str, Any]]]] = []
    for row in section.get("rows") or []:
        pua = row.get("pua") or {}
        cleaned, _dropped = clean_pua_row_text(pua.get("text") or "")
        tokens, _noise = tokenize_comparison(cleaned, pua=True)
        rows.append((row, tokens))
    return rows


def _chapter_tokens(
    section_data: list[tuple[dict[str, Any], list[dict[str, Any]], list[tuple[dict[str, Any], list[dict[str, Any]]]]]],
) -> tuple[list[dict[str, Any]], list[dict[str, Any]], dict[tuple[str, Any], list[str]]]:
    """Reúne tokens HIR y PUA del capítulo con su sección/fila de origen."""
    hir_tokens: list[dict[str, Any]] = []
    pua_tokens: list[dict[str, Any]] = []
    pua_rows: dict[tuple[str, Any], list[str]] = {}
    for section, section_tokens, rows in section_data:
        section_id = str(section.get("passage_id"))
        for token in section_tokens:
            item = dict(token)
            item["section_id"] = section_id
            hir_tokens.append(item)
        for row, row_tokens in rows:
            row_seq = (row.get("pua") or {}).get("seq")
            pua_rows[(section_id, row_seq)] = [token["token"] for token in row_tokens]
            for token in row_tokens:
                item = dict(token)
                item["section_id"] = section_id
                item["row_seq"] = row_seq
                pua_tokens.append(item)
    return hir_tokens, pua_tokens, pua_rows


def _add_aronensis_notes(
    *,
    chapter: int,
    section_data: list[tuple[dict[str, Any], list[dict[str, Any]], list[tuple[dict[str, Any], list[dict[str, Any]]]]]],
    lines_by_section: dict[str, list[dict[str, Any]]],
    stats: dict[str, int],
) -> None:
    """Anota diferencias de palabras entre HIR y el texto continuo PUA."""
    hir_tokens, pua_tokens, pua_rows = _chapter_tokens(section_data)
    hir_norm = [token["token"] for token in hir_tokens]
    pua_norm = [token["token"] for token in pua_tokens]
    matcher = SequenceMatcher(None, hir_norm, pua_norm, autojunk=False)
    for tag, i1, i2, j1, j2 in matcher.get_opcodes():
        if tag == "equal":
            continue
        hir_hunk = hir_tokens[i1:i2]
        pua_hunk = pua_tokens[j1:j2]
        if not hir_hunk and not pua_hunk:
            continue
        if (
            hir_hunk
            and pua_hunk
            and "".join(token["token"] for token in hir_hunk)
            == "".join(token["token"] for token in pua_hunk)
        ):
            stats["aron_join_skipped"] += 1
            continue
        if (
            not hir_hunk
            and len(pua_hunk) >= 2
            and {token["token"] for token in pua_hunk} <= PARATEXT_WORDS
        ):
            stats["aron_paratext_skipped"] += 1
            continue
        if pua_hunk:
            current_row = pua_hunk[0].get("row_seq")
            pua_sequence = [token["token"] for token in pua_hunk]
            duplicate = None
            for (section_id, row_seq), row_tokens in pua_rows.items():
                if (
                    row_seq != current_row
                    and section_id == pua_hunk[0].get("section_id")
                    and contains_sequence(row_tokens, pua_sequence)
                ):
                    duplicate = row_seq
                    break
            if duplicate is not None and len(pua_hunk) >= 2:
                stats["aron_duplicate_skipped"] += 1
                continue

        if hir_hunk:
            anchor = hir_hunk[0]
        elif i1 < len(hir_tokens):
            anchor = hir_tokens[i1]
        elif hir_tokens:
            anchor = hir_tokens[-1]
        else:
            continue
        section_lines = lines_by_section.get(str(anchor.get("section_id")))
        if not section_lines:
            continue
        line = line_for_offset(section_lines, int(anchor["start"]))
        if hir_hunk and pua_hunk:
            kind = "replace"
            reading = _raw_join(pua_hunk)
            omitted = None
        elif pua_hunk:
            kind = "add"
            reading = _raw_join(pua_hunk)
            omitted = None
        else:
            kind = "om"
            reading = None
            omitted = _raw_join(hir_hunk)
        key = (kind, reading, omitted)
        existing = {
            (note["kind"], note.get("reading"), note.get("omitted"))
            for note in line["notes"]["aron"]
        }
        if key in existing:
            continue
        line["notes"]["aron"].append(
            {
                "kind": kind,
                "reading": reading,
                "omitted": omitted,
                "hir": _raw_join(hir_hunk),
                "pua": _raw_join(pua_hunk),
            }
        )
        stats["aron_notes"] += 1


def _find_exact(tokens: list[str], needle: list[str]) -> int | None:
    if not needle or len(needle) > len(tokens):
        return None
    size = len(needle)
    for index in range(len(tokens) - size + 1):
        if tokens[index:index + size] == needle:
            return index
    return None


def _find_fuzzy(tokens: list[str], needle: list[str]) -> int | None:
    """Ventana contigua de HIR superficialmente próxima al lema (para anclar)."""
    size = len(needle)
    if size < 2 or size > len(tokens):
        return None
    best_score = 0
    best_index: int | None = None
    for index in range(len(tokens) - size + 1):
        score = sum(1 for left, right in zip(tokens[index:index + size], needle) if left == right)
        if score > best_score:
            best_score = score
            best_index = index
    threshold = 0.5 if size == 2 else 0.66
    if best_index is not None and best_score / size >= threshold:
        return best_index
    return None


def _add_advocatis_notes(
    *,
    section: dict[str, Any],
    section_tokens: list[dict[str, Any]],
    rows: list[tuple[dict[str, Any], list[dict[str, Any]]]],
    lines: list[dict[str, Any]],
    variants: list[dict[str, Any]],
    stats: dict[str, int],
) -> None:
    """Anota lecturas PUV con atribución explícita a W-ADV (c1, Advocatis)."""
    hir_norm = [token["token"] for token in section_tokens]
    for variant in variants:
        lemma = (variant.get("base_reading") or {}).get("text") or ""
        lemma_tokens = token_text(lemma)
        for reading in variant.get("readings") or []:
            witnesses = reading.get("witness_ids_explicit") or []
            if "W-ADV" not in witnesses:
                continue
            text = reading.get("text")
            stats["adv_readings"] += 1
            if text is not None and lemma_tokens and token_text(text) == lemma_tokens:
                stats["adv_same_as_lemma"] += 1
                continue
            anchor_line: dict[str, Any] | None = None
            precision: str | None = None
            if lemma_tokens:
                index = _find_exact(hir_norm, lemma_tokens)
                if index is not None:
                    anchor_line = line_for_offset(lines, int(section_tokens[index]["start"]))
                    precision = "hir_exact"
            if anchor_line is None and lemma_tokens:
                index = _find_fuzzy(hir_norm, lemma_tokens)
                if index is not None:
                    anchor_line = line_for_offset(lines, int(section_tokens[index]["start"]))
                    precision = "hir_approx"
            if anchor_line is None and lemma_tokens:
                for row, row_tokens in rows:
                    if contains_sequence([tok["token"] for tok in row_tokens], lemma_tokens):
                        hir_slice_start = int(row.get("hir_char_start") or 0)
                        hir_slice_end = int(row.get("hir_char_end") or 0)
                        slice_tokens = [
                            token
                            for token in section_tokens
                            if hir_slice_start <= int(token["start"])
                            and int(token["end"]) <= hir_slice_end
                        ]
                        if slice_tokens:
                            anchor_line = line_for_offset(lines, int(slice_tokens[0]["start"]))
                        else:
                            anchor_line = line_for_offset(lines, hir_slice_start)
                        precision = "pua_row"
                        break
            if anchor_line is None:
                anchor_line = lines[0]
                precision = "section"
            stats[f"adv_{precision}"] += 1
            if text is None:
                kind = "om"
                reading_text = None
            else:
                kind = "replace"
                reading_text = " ".join(str(text).split())
            key = (kind, reading_text)
            existing = {
                (note["kind"], note.get("reading"))
                for note in anchor_line["notes"]["adv"]
            }
            if key in existing:
                continue
            anchor_line["notes"]["adv"].append(
                {
                    "kind": kind,
                    "reading": reading_text,
                    "lemma": lemma,
                    "variant_id": variant.get("variant_id"),
                    "anchor": precision,
                }
            )
            stats["adv_notes"] += 1


def _chapter_meta(root: Path, chapter: int) -> dict[str, Any]:
    path = root / "data" / "structured" / "book-01" / "chapters" / f"chapter-{chapter:03d}.json"
    if not path.is_file():
        return {}
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return {}


def build_verse_data(root: Path, *, chapter_limit: int | None = None) -> dict[str, Any]:
    """Construye los datos de la página de HIR en verso con notas al margen."""
    root = Path(root)
    fine_dir = root / "data" / "structured" / "book-01" / "fine"
    if not fine_dir.is_dir():
        raise SystemExit(
            "No existe la alineación fina del Libro I. Ejecuta primero: "
            "uv run python scripts/build_book1_fine_alignment.py"
        )
    paths = sorted(fine_dir.glob("chapter-*.json"))
    if not paths:
        raise SystemExit(f"No hay capítulos finos en {fine_dir}")

    bundle = load_converted_variants(root / "data" / "variants" / "book-01")
    variants_by_passage: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for variant in bundle.get("variants") or []:
        variants_by_passage[str(variant.get("passage_id"))].append(variant)

    stats: dict[str, int] = defaultdict(int)
    chapters: list[dict[str, Any]] = []
    for path in paths:
        fine = json.loads(path.read_text(encoding="utf-8"))
        chapter = int(fine.get("chapter") or int(path.stem.split("-")[-1]))
        if chapter_limit is not None and chapter > chapter_limit:
            continue
        meta = _chapter_meta(root, chapter)
        line_number = 1
        section_data: list[
            tuple[
                dict[str, Any],
                list[dict[str, Any]],
                list[tuple[dict[str, Any], list[dict[str, Any]]]],
            ]
        ] = []
        lines_by_section: dict[str, list[dict[str, Any]]] = {}
        stanzas: list[dict[str, Any]] = []
        section_tokens_by_id: dict[str, list[dict[str, Any]]] = {}

        for section in fine.get("sections") or []:
            section_id = str(section.get("passage_id"))
            lines, line_number = split_section_lines(section, line_number)
            lines_by_section[section_id] = lines
            section_tokens, _noise = tokenize_comparison(section.get("hir_text") or "")
            section_tokens_by_id[section_id] = section_tokens
            rows = _pua_rows_tokens(section)
            section_data.append((section, section_tokens, rows))
            stanzas.append({"passage_id": section_id, "lines": lines})

        _add_aronensis_notes(
            chapter=chapter,
            section_data=section_data,
            lines_by_section=lines_by_section,
            stats=stats,
        )
        for section, section_tokens, rows in section_data:
            section_id = str(section.get("passage_id"))
            _add_advocatis_notes(
                section=section,
                section_tokens=section_tokens,
                rows=rows,
                lines=lines_by_section[section_id],
                variants=variants_by_passage.get(section_id, []),
                stats=stats,
            )

        chapter_lines = [line for stanza in stanzas for line in stanza["lines"]]
        aron_count = sum(len(line["notes"]["aron"]) for line in chapter_lines)
        adv_count = sum(len(line["notes"]["adv"]) for line in chapter_lines)
        approx_count = sum(
            1
            for line in chapter_lines
            for note in line["notes"]["adv"]
            if note.get("anchor") != "hir_exact"
        )
        chapters.append(
            {
                "chapter": chapter,
                "title": meta.get("hir_title"),
                "stanzas": stanzas,
                "line_count": len(chapter_lines),
                "aron_notes": aron_count,
                "adv_notes": adv_count,
                "adv_approx_notes": approx_count,
            }
        )

    return {
        "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "book": 1,
        "status": "machine_prepared_pending_review",
        "human_reviewed": False,
        "chapters": chapters,
        "totals": {
            "chapters": len(chapters),
            "stanzas": sum(len(chapter["stanzas"]) for chapter in chapters),
            "lines": sum(chapter["line_count"] for chapter in chapters),
            "aron_notes": sum(chapter["aron_notes"] for chapter in chapters),
            "adv_notes": sum(chapter["adv_notes"] for chapter in chapters),
            "adv_approx_notes": sum(chapter["adv_approx_notes"] for chapter in chapters),
            "aron_join_skipped": stats.get("aron_join_skipped", 0),
            "aron_duplicate_skipped": stats.get("aron_duplicate_skipped", 0),
            "aron_paratext_skipped": stats.get("aron_paratext_skipped", 0),
            "adv_same_as_lemma_skipped": stats.get("adv_same_as_lemma", 0),
            "adv_section_fallback": stats.get("adv_section", 0),
        },
    }


def _render_notes(line: dict[str, Any]) -> str:
    parts: list[str] = []
    for note in line["notes"]["aron"]:
        kind = note.get("kind")
        if kind == "replace":
            body = f'<span class="note-reading">{_e(note.get("reading"))}</span>'
        elif kind == "add":
            body = (
                '<span class="note-op">+</span> '
                f'<span class="note-reading">{_e(note.get("reading"))}</span>'
            )
        else:
            body = (
                '<span class="note-op">om.</span> '
                f'<span class="note-omitted">{_e(note.get("omitted"))}</span>'
            )
        parts.append(
            '<p class="note note-aron">'
            f'<span class="note-src">Aron.</span> {body}</p>'
        )
    for note in line["notes"]["adv"]:
        approximate = note.get("anchor") != "hir_exact"
        title_bits = [f"PUV {note.get('variant_id')}", f"lema: {note.get('lemma')}"]
        if approximate:
            title_bits.append("anclaje aproximado")
        if note.get("kind") == "om":
            body = '<span class="note-op">om.</span>'
        else:
            body = f'<span class="note-reading">{_e(note.get("reading"))}</span>'
        flag = (
            ' <span class="anchor-flag" title="Anclaje aproximado por lema">*</span>'
            if approximate
            else ""
        )
        classes = "note note-adv" + (" note-adv--approx" if approximate else "")
        parts.append(
            f'<p class="{classes}" title="{_e(" · ".join(title_bits))}">'
            f'<span class="note-src">Adv.</span> {body}{flag}</p>'
        )
    if not parts:
        return '<aside class="marginalia" aria-hidden="true"></aside>'
    return '<aside class="marginalia">' + "".join(parts) + "</aside>"


def render_verse_page(data: dict[str, Any]) -> str:
    """Renderiza la página HTML autocontenida del experimento."""
    totals = data["totals"]
    toc_links = "".join(
        f'<a href="#cap-{chapter["chapter"]}">{chapter["chapter"]}</a>'
        for chapter in data["chapters"]
    )
    chapter_blocks: list[str] = []
    for chapter in data["chapters"]:
        number = chapter["chapter"]
        title = chapter.get("title")
        title_html = f'<span class="chapter-title">{_e(title)}</span>' if title else ""
        stanza_blocks: list[str] = []
        for stanza in chapter["stanzas"]:
            line_rows: list[str] = []
            for line in stanza["lines"]:
                printed_attr = (
                    f' data-printed-line="{line["printed_no"]}"'
                    if line.get("printed_no") is not None
                    else ""
                )
                line_rows.append(
                    f'<div class="line-row" data-line="{line["line_no"]}"{printed_attr}>'
                    f'{_render_notes(line)}'
                    f'<span class="line-no" aria-label="Línea {line["line_no"]}">{line["line_no"]}</span>'
                    f'<span class="verse">{_e(line["text"])}</span>'
                    "</div>"
                )
            stanza_blocks.append(
                '<div class="stanza" data-passage="'
                + _e(stanza["passage_id"])
                + '">'
                + "".join(line_rows)
                + "</div>"
            )
        chapter_blocks.append(
            f'<section class="chapter" id="cap-{number}" aria-labelledby="cap-{number}-title">'
            f'<header class="chapter-head"><h2 id="cap-{number}-title">Capítulo {number}</h2>{title_html}'
            f'<p class="chapter-meta">{chapter["line_count"]} líneas · {chapter["aron_notes"]} notas Aron. · '
            f'{chapter["adv_notes"]} notas Adv.</p></header>'
            + "".join(stanza_blocks)
            + "</section>"
        )

    return f"""<!doctype html>
<html lang="es">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="color-scheme" content="light">
<title>Hirsche en verso · variantes de Aronensis y De Advocatis · IMITATIO</title>
<meta name="description" content="Experimento minimalista: Hirsche en verso con variantes al margen de Aronensis (PUA) y De Advocatis (c1, PUV). Borrador mecánico sin revisión humana.">
<style>
:root {{
  --paper: #fbfaf6;
  --ink: #1f1c18;
  --muted: #777166;
  --faint: #a39c8f;
  --rule: #ddd8cc;
  --aron: #5c665a;
  --adv: #8a4b2b;
  --serif: "Iowan Old Style", "Palatino Linotype", Palatino, Georgia, "Times New Roman", serif;
  --sans: ui-sans-serif, system-ui, -apple-system, "Segoe UI", Roboto, Arial, sans-serif;
  --mono: ui-monospace, "SFMono-Regular", Consolas, "Liberation Mono", monospace;
}}
* {{ box-sizing: border-box; }}
html {{ scroll-behavior: smooth; }}
body {{
  margin: 0;
  background: var(--paper);
  color: var(--ink);
  font-family: var(--serif);
  line-height: 1.5;
  text-rendering: optimizeLegibility;
}}
.skip {{ position: absolute; left: -999px; top: 0; padding: .5rem .75rem; background: var(--ink); color: #fff; z-index: 10; }}
.skip:focus {{ left: .75rem; top: .75rem; }}
.site-head {{
  max-width: 1040px;
  margin: 0 auto;
  padding: 1.1rem 1.25rem .4rem;
  display: flex;
  justify-content: space-between;
  align-items: baseline;
  gap: 1rem;
  font-family: var(--sans);
  font-size: .78rem;
  letter-spacing: .08em;
  text-transform: uppercase;
  color: var(--muted);
}}
.site-head a {{ color: inherit; text-decoration: none; }}
.site-head a:hover {{ color: var(--ink); }}
.intro {{ max-width: 760px; margin: 0 auto; padding: 2.5rem 1.25rem 1.75rem; }}
.kicker, .chapter-meta, .totals {{
  font-family: var(--sans);
  font-size: .74rem;
  letter-spacing: .08em;
  text-transform: uppercase;
  color: var(--muted);
}}
.kicker {{ margin: 0 0 .9rem; }}
h1 {{ font-size: clamp(2.2rem, 6vw, 3.7rem); line-height: 1.02; margin: 0 0 .45rem; font-weight: 500; letter-spacing: -.02em; }}
.subtitle {{ font-size: 1.08rem; margin: 0 0 1.2rem; color: #49443b; }}
.notice {{ font-family: var(--sans); font-size: .82rem; line-height: 1.55; color: var(--muted); border-top: 1px solid var(--rule); border-bottom: 1px solid var(--rule); padding: .85rem 0; margin: 0 0 1.2rem; }}
.about {{ font-family: var(--sans); font-size: .8rem; color: #5f594f; margin-bottom: 1.2rem; }}
.about summary {{ cursor: pointer; color: var(--ink); }}
.about ul {{ margin: .6rem 0 0; padding-left: 1.2rem; }}
.about li {{ margin-bottom: .35rem; }}
.toc {{ display: flex; flex-wrap: wrap; gap: .3rem; padding-top: .3rem; }}
.toc a {{
  display: inline-block;
  min-width: 1.9rem;
  padding: .25rem .35rem;
  text-align: center;
  font-family: var(--sans);
  font-size: .74rem;
  text-decoration: none;
  color: var(--muted);
  border-bottom: 1px solid transparent;
}}
.toc a:hover, .toc a:focus {{ color: var(--ink); border-color: var(--ink); }}
main {{ padding-bottom: 4rem; }}
.chapter {{ max-width: 900px; margin: 0 auto; padding: 2.5rem 1.25rem 1rem; }}
.chapter-head {{ margin: 0 0 1.5rem; padding-bottom: .75rem; border-bottom: 1px solid var(--rule); }}
.chapter-head h2 {{ font-size: 1.45rem; font-weight: 500; margin: 0 0 .15rem; }}
.chapter-title {{ display: block; font-style: italic; color: #4d473e; }}
.chapter-meta {{ margin: .4rem 0 0; }}
.stanza {{ margin: 0 0 2.4rem; }}
.line-row {{
  display: grid;
  grid-template-columns: minmax(150px, 235px) 2rem minmax(0, 1fr);
  column-gap: .85rem;
  align-items: start;
  padding: .18rem 0;
}}
.marginalia {{ grid-column: 1; grid-row: 1; text-align: right; font-family: var(--sans); font-size: .72rem; line-height: 1.38; color: var(--muted); padding-top: .18rem; }}
.note {{ margin: 0 0 .22rem; overflow-wrap: anywhere; }}
.note-src {{ font-size: .64rem; letter-spacing: .06em; text-transform: uppercase; color: var(--faint); }}
.note-aron .note-src {{ color: var(--aron); }}
.note-adv .note-src {{ color: var(--adv); }}
.note-reading {{ font-family: var(--serif); font-size: .78rem; font-style: italic; color: #4a443b; }}
.note-op {{ font-family: var(--sans); font-size: .68rem; color: var(--faint); }}
.note-omitted {{ font-family: var(--serif); font-size: .76rem; font-style: italic; text-decoration: line-through; color: #7d7568; }}
.anchor-flag {{ color: var(--faint); font-size: .7rem; }}
.line-no {{
  grid-column: 2;
  grid-row: 1;
  font-family: var(--mono);
  font-size: .72rem;
  line-height: 1.75;
  color: var(--faint);
  text-align: right;
  user-select: none;
}}
.verse {{ grid-column: 3; grid-row: 1; font-size: 1.08rem; line-height: 1.68; }}
.chapter + .chapter {{ border-top: 1px solid var(--rule); }}
.site-foot {{ max-width: 900px; margin: 2rem auto 0; padding: 1.2rem 1.25rem 0; border-top: 1px solid var(--rule); font-family: var(--sans); font-size: .76rem; color: var(--muted); }}
@media (max-width: 560px) {{
  .intro {{ padding-top: 1.6rem; }}
  .chapter {{ padding-top: 1.8rem; }}
  .line-row {{ grid-template-columns: 1.8rem minmax(0, 1fr); column-gap: .55rem; padding: .3rem 0; }}
  .line-no {{ grid-column: 1; grid-row: 1; }}
  .verse {{ grid-column: 2; grid-row: 1; font-size: 1.04rem; }}
  .marginalia {{ grid-column: 1 / -1; grid-row: 2; text-align: left; padding: .1rem 0 0 2.35rem; }}
}}
@media print {{
  body {{ background: #fff; }}
  .site-head, .toc, .site-foot {{ display: none; }}
  .chapter {{ page-break-before: always; }}
  .chapter:first-of-type {{ page-break-before: auto; }}
  .line-row {{ grid-template-columns: 160px 1.5rem 1fr; }}
  a {{ color: inherit; text-decoration: none; }}
}}
</style>
</head>
<body>
<a class="skip" href="#cap-1">Saltar al capítulo 1</a>
<header class="site-head">
  <a href="index.html">← Experimentos</a>
  <span>IMITATIO · experimento</span>
</header>
<main>
<header class="intro">
  <p class="kicker">Experimento · borrador mecánico sin revisión humana</p>
  <h1>Hirsche en verso</h1>
  <p class="subtitle">Libro I · líneas contadas · variantes al margen de Aronensis y De Advocatis</p>
  <p class="notice">Vista derivada y experimental. El texto de Hirsche es el OCR mecánico de HIR; las líneas se cuentan por capítulo y los números impresos de Hirsche se separan del cuerpo. Las variantes de Aronensis proceden del texto continuo PUA (Puyol, 1886) comparado palabra a palabra con HIR; las de De Advocatis son lecturas del aparato PUV (1898) atribuidas explícitamente a <code>c1</code> (<code>W-ADV</code>). No se muestran las entradas pendientes de PUV, ni se edita la puntuación o las marcas de Hirsche.</p>
  <details class="about">
    <summary>Fuentes, límites y cómo leer las notas</summary>
    <ul>
      <li><strong>Aron.</strong> = texto continuo de Aronensis (PUA, Puyol 1886), OCR mecánico. Solo se anotan diferencias de palabras frente a HIR; la puntuación no se compara. <span class="note-op">+</span> añade y <span class="note-op">om.</span> omite respecto a HIR.</li>
      <li><strong>Adv.</strong> = lectura del aparato PUV (Puyol 1898) con atribución explícita a <code>c1</code> (<code>W-ADV</code>, Advocatis). Las ediciones ADG/ADP de De Advocatis no están transcritas (Q-01), por lo que no se usa su texto continuo.</li>
      <li><strong>*</strong> = anclaje aproximado de una lectura de Advocatis: el lema de PUV no coincide exactamente con la línea de HIR y se ha localizado por semejanza o en la sección. Pasa el cursor para ver el lema y el identificador PUV.</li>
      <li>Numeración visible: 1…N por capítulo. Si Hirsche imprime un número de línea al inicio de una línea OCR, se conserva en el atributo <code>data-printed-line</code> y no se muestra en el cuerpo.</li>
      <li>Todo es borrador mecánico (<code>pending_review</code>): puede contener errores de OCR, de segmentación o de anclaje. No es la edición publicada.</li>
    </ul>
  </details>
  <nav class="toc" aria-label="Capítulos">{toc_links}</nav>
</header>
{''.join(chapter_blocks)}
<footer class="site-foot">
  <p class="totals">{totals['chapters']} capítulos · {totals['stanzas']} estancias · {totals['lines']} líneas · {totals['aron_notes']} notas de Aronensis · {totals['adv_notes']} notas de De Advocatis ({totals['adv_approx_notes']} con anclaje aproximado)</p>
  <p>Generado el {_e(data.get('generated_at'))} · <code>{_e(data.get('status'))}</code> · <code>human_reviewed: false</code>. Sin llamadas a la API.</p>
</footer>
</main>
</body>
</html>
"""
