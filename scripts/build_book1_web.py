"""Genera la página web experimental del Libro I a dos columnas (HIR/PUA).

Lee los fragmentos y la concordancia de `data/structured/book-01/` (ADR-014) y
el OCR bruto de PUV del run `20261228-book1-ocr-v1-01`, y escribe
`publication/web/experimentos/libro-i.html` (borrador mecánico sin revisión
humana; no es la edición publicada).

Uso:
    uv run python scripts/build_book1_web.py
    uv run python scripts/build_book1_web.py --run-id 20261228-book1-ocr-v1-01 \
        --output publication/web/experimentos/libro-i.html
"""

from __future__ import annotations

import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import re
import sys
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from imitatio.alignment.segments import normalize_comparison  # noqa: E402
from imitatio.ingest.page_maps import load_page_map  # noqa: E402
from imitatio.publication.book1_page import render_book1_page  # noqa: E402


def _read_jsonl(path: Path) -> list[dict[str, Any]]:
    if not path.is_file():
        return []
    rows: list[dict[str, Any]] = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.strip():
            rows.append(json.loads(line))
    return rows


def _load_ocr_texts(root: Path, run_id: str) -> dict[tuple[str, int], str]:
    manifest_path = root / "data" / "ocr-runs" / run_id / "run.json"
    if not manifest_path.is_file():
        return {}
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    texts: dict[tuple[str, int], str] = {}
    for page in manifest.get("pages") or []:
        artifact_path = root / page["artifact"]
        if not artifact_path.is_file():
            continue
        artifact = json.loads(artifact_path.read_text(encoding="utf-8"))
        texts[(str(page["source_id"]), int(page["pdf_page"]))] = str(
            artifact.get("reading_text") or artifact.get("text") or ""
        )
    return texts


def _section_marker(record: dict[str, Any]) -> str | None:
    for note in record.get("notes") or []:
        if isinstance(note, str) and note.startswith("section_marker="):
            return note.split("=", 1)[1]
    return None


def _read_jsonl(path: Path) -> list[dict[str, Any]]:
    if not path.is_file():
        return []
    return [
        json.loads(line)
        for line in path.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]


def _load_converted_variants(root: Path) -> dict[str, Any]:
    """Carga todos los directorios convertidos de `data/variants/book-01/`."""
    base = root / "data" / "variants" / "book-01"
    variants: dict[str, dict[str, Any]] = {}
    attestations: dict[str, dict[str, Any]] = {}
    commentaries: dict[str, dict[str, Any]] = {}
    pending: list[dict[str, Any]] = []
    if not base.is_dir():
        return {
            "variants": [],
            "attestations": attestations,
            "commentaries": commentaries,
            "pending": pending,
        }
    for run_dir in sorted(base.iterdir()):
        if not run_dir.is_dir():
            continue
        if not (run_dir / "variants.jsonl").is_file():
            continue
        for row in _read_jsonl(run_dir / "variants.jsonl"):
            key = str(row.get("variant_id"))
            if key not in variants:
                variants[key] = row
        for row in _read_jsonl(run_dir / "attestations.jsonl"):
            key = str(row.get("attestation_id"))
            if key not in attestations:
                attestations[key] = row
        for row in _read_jsonl(run_dir / "commentaries.jsonl"):
            key = str(row.get("commentary_id"))
            if key not in commentaries:
                commentaries[key] = row
        pending.extend(_read_jsonl(run_dir / "pending.jsonl"))
    return {
        "variants": list(variants.values()),
        "attestations": attestations,
        "commentaries": commentaries,
        "pending": pending,
    }


def _display_variant(
    variant: dict[str, Any],
    attestations: dict[str, dict[str, Any]],
    commentaries: dict[str, dict[str, Any]],
) -> dict[str, Any]:
    readings: list[dict[str, Any]] = []
    for reading in variant.get("readings") or []:
        labels: list[str] = []
        for att_id in reading.get("attestation_ids") or []:
            att = attestations.get(str(att_id))
            if not att:
                continue
            label = (
                att.get("collective_expression")
                or att.get("siglum")
                or att.get("witness_id")
                or ""
            )
            if label and label not in labels:
                labels.append(str(label))
        readings.append(
            {
                "text": reading.get("text"),
                "kind": reading.get("kind") or "",
                "is_base_reading": bool(reading.get("is_base_reading")),
                "attribution": ", ".join(labels),
            }
        )
    comms = []
    for com_id in variant.get("commentary_ids") or []:
        com = commentaries.get(str(com_id))
        if com and com.get("text"):
            comms.append({"kind": com.get("kind"), "text": com.get("text")})
    loc = variant.get("apparatus_locator") or {}
    loc_bits: list[str] = []
    if loc.get("pdf_page"):
        loc_bits.append(f"PUV PDF {loc['pdf_page']}")
    if loc.get("printed_page"):
        loc_bits.append(f"p. {loc['printed_page']}")
    if loc.get("entry_number"):
        loc_bits.append(f"entrada {loc['entry_number']}")
    return {
        "variant_id": variant.get("variant_id"),
        "lemma": (variant.get("base_reading") or {}).get("text") or None,
        "categories": variant.get("categories") or [],
        "readings": readings,
        "commentaries": comms,
        "notes": variant.get("notes") or [],
        "locator": " · ".join(loc_bits),
    }


def _display_pending(item: dict[str, Any]) -> dict[str, Any]:
    output = item.get("output") or {}
    readings: list[dict[str, Any]] = []
    for reading in output.get("readings") or []:
        labels: list[str] = []
        for key in ("explicit_sigla", "explicit_names", "collective_expressions"):
            for value in reading.get(key) or []:
                if str(value) not in labels:
                    labels.append(str(value))
        readings.append(
            {
                "text": reading.get("text"),
                "kind": reading.get("kind") or "",
                "is_base_reading": reading.get("kind") == "base",
                "attribution": ", ".join(labels),
            }
        )
    comms = []
    if output.get("commentary"):
        comms.append(
            {"kind": output.get("commentary_kind"), "text": output.get("commentary")}
        )
    return {
        "variant_id": item.get("call_id"),
        "lemma": output.get("lemma"),
        "categories": output.get("categories") or [],
        "readings": readings,
        "commentaries": comms,
        "notes": [
            f"pendiente de asignar a fragmento: {item.get('reason') or item.get('mapping', {}).get('status') or 'sin mapeo'}"
        ],
        "locator": f"PUV PDF {item.get('pdf_page')}",
    }


def _contains_subsequence(haystack: list[str], needle: list[str]) -> bool:
    if not needle or len(needle) > len(haystack):
        return False
    n = len(needle)
    return any(haystack[i:i + n] == needle for i in range(len(haystack) - n + 1))


def _dice(a: list[str], b: list[str]) -> float:
    if not a or not b:
        return 0.0
    from collections import Counter

    ca, cb = Counter(a), Counter(b)
    overlap = sum(min(count, cb[token]) for token, count in ca.items())
    return 2.0 * overlap / (len(a) + len(b))


def _assign_variant_to_section(
    raw_variant: dict[str, Any],
    display: dict[str, Any],
    section: dict[str, Any],
) -> None:
    target_row: dict[str, Any] | None = None
    locator = raw_variant.get("apparatus_locator") or {}
    entry = str(locator.get("entry_number") or "")
    marker = re.match(r"^\s*(\d{1,3})\s*[\).]?\s*$", entry)
    rows = section.get("rows") or []
    if marker:
        verse = int(marker.group(1))
        matches = [row for row in rows if (row.get("pua") or {}).get("verse") == verse]
        if len(matches) == 1:
            target_row = matches[0]
    if target_row is None:
        lemma_tokens = normalize_comparison(str((raw_variant.get("base_reading") or {}).get("text") or ""))
        if lemma_tokens:
            best_row = None
            best_score = 0.0
            for row in rows:
                for field in (row.get("hir_text"), (row.get("pua") or {}).get("text")):
                    tokens = normalize_comparison(str(field or ""))
                    if not tokens:
                        continue
                    if _contains_subsequence(tokens, lemma_tokens):
                        score = 1.0
                    else:
                        size = len(lemma_tokens)
                        score = max(
                            (
                                _dice(lemma_tokens, tokens[i:i + size])
                                for i in range(0, max(len(tokens) - size + 1, 1))
                            ),
                            default=0.0,
                        )
                    if score > best_score:
                        best_score = score
                        best_row = row
            if best_row is not None and best_score >= 0.6:
                target_row = best_row
    if target_row is not None:
        target_row.setdefault("variants", []).append(display)
    else:
        section.setdefault("variants_unplaced", []).append(display)


def load_book1_data(root: Path, run_id: str) -> list[dict[str, Any]]:
    root = Path(root)
    base = root / "data" / "structured" / "book-01"
    if not (base / "chapters").is_dir():
        raise SystemExit(
            "No existen los fragmentos del Libro I. Ejecuta primero: "
            "uv run python scripts/build_book1_fragments.py"
        )
    ocr_texts = _load_ocr_texts(root, run_id)
    variants_bundle = _load_converted_variants(root)

    # Páginas del aparato de PUV agrupadas por capítulo (las páginas sin
    # capítulo 156-157 pertenecen al aparato del título, se muestran en cap. 1).
    puv_pages_by_chapter: dict[int, list[dict[str, Any]]] = {
        ch: [] for ch in range(1, 26)
    }
    page_chapters: dict[int, list[int]] = {}
    try:
        puv_map = load_page_map(root, "PUV")
    except Exception:
        puv_map = {"pages": []}
    for entry in puv_map.get("pages") or []:
        if entry.get("book") != 1 or entry.get("page_type") not in {"text", "apparatus"}:
            continue
        if entry.get("is_duplicate"):
            continue
        pdf_page = int(entry["pdf_page"])
        if pdf_page < 156:
            continue
        text = ocr_texts.get(("PUV", pdf_page), "")
        if not text.strip():
            continue
        chapters = [int(c) for c in entry.get("chapters") or [] if 1 <= int(c) <= 25]
        page_chapters[pdf_page] = chapters
        if chapters:
            target = chapters[-1]
            role = "chapter_apparatus"
        else:
            target = 1
            role = "title_apparatus"
        puv_pages_by_chapter[target].append(
            {
                "pdf_page": pdf_page,
                "printed_page": entry.get("printed_page"),
                "role": role,
                "text": text,
            }
        )

    chapters: list[dict[str, Any]] = []
    for chapter in range(1, 26):
        meta_path = base / "chapters" / f"chapter-{chapter:03d}.json"
        if not meta_path.is_file():
            continue
        meta = json.loads(meta_path.read_text(encoding="utf-8"))
        hir_rows = _read_jsonl(base / "fragments" / "HIR" / f"chapter-{chapter:03d}.jsonl")
        pua_rows = _read_jsonl(base / "fragments" / "PUA" / f"chapter-{chapter:03d}.jsonl")
        conc_path = base / "concordance" / f"chapter-{chapter:03d}.json"
        concordance = (
            json.loads(conc_path.read_text(encoding="utf-8")) if conc_path.is_file() else {}
        )
        hir_by_id = {str(row.get("passage_id")): row for row in hir_rows}
        pua_by_seq = {int(row.get("seq") or 0): row for row in pua_rows}
        matches: list[dict[str, Any]] = []
        for match in concordance.get("matches") or []:
            pid = str(match.get("passage_id"))
            hir = hir_by_id.get(pid)
            if not hir:
                continue
            pua_fragments = []
            for seq in match.get("pua_fragment_seqs") or []:
                row = pua_by_seq.get(int(seq))
                if not row:
                    continue
                pua_fragments.append(
                    {
                        "seq": int(seq),
                        "verse": row.get("verse"),
                        "section_marker": row.get("section_marker"),
                        "text": row.get("text") or "",
                        "pages": [int(p) for p in (row.get("pdf_pages") or [])],
                    }
                )
            pua_pages: list[int] = []
            for fragment in pua_fragments:
                for page in fragment["pages"]:
                    if page not in pua_pages:
                        pua_pages.append(page)
            matches.append(
                {
                    "passage_id": pid,
                    "unit": hir.get("unit"),
                    "section_marker": _section_marker(hir),
                    "hir_text": hir.get("base_text") or "",
                    "hir_pages": [int(p) for p in (match.get("hir_pages") or [])],
                    "pua_fragments": pua_fragments,
                    "pua_pages": pua_pages,
                    "relation": match.get("relation"),
                    "similarity": match.get("similarity"),
                }
            )
        matches.sort(key=lambda item: int(item.get("unit") or 0))
        fine_path = base / "fine" / f"chapter-{chapter:03d}.json"
        fine = (
            json.loads(fine_path.read_text(encoding="utf-8"))
            if fine_path.is_file()
            else {}
        )
        chapters.append(
            {
                "chapter": chapter,
                "hir_title": meta.get("hir_title"),
                "pua_title": meta.get("pua_title"),
                "matches": matches,
                "sections": fine.get("sections") or [],
                "hir_apparatus": meta.get("hir_apparatus") or [],
                "puv_pages": sorted(
                    puv_pages_by_chapter.get(chapter, []), key=lambda p: p["pdf_page"]
                ),
            }
        )
    # Asignar variantes PUV a la fila fina correspondiente (o a la sección si
    # no se puede situar en una fila) y pendientes al capítulo de su página.
    section_by_pid = {
        str(section.get("passage_id")): section
        for chapter_data in chapters
        for section in (chapter_data.get("sections") or [])
    }
    chapters_by_num = {int(chapter_data["chapter"]): chapter_data for chapter_data in chapters}
    for variant in variants_bundle["variants"]:
        display = _display_variant(
            variant,
            variants_bundle["attestations"],
            variants_bundle["commentaries"],
        )
        section = section_by_pid.get(str(variant.get("passage_id")))
        if section is None:
            continue
        _assign_variant_to_section(variant, display, section)
    seen_pending: set[str] = set()
    for item in variants_bundle["pending"]:
        call_id = str(item.get("call_id") or "")
        if call_id in seen_pending:
            continue
        seen_pending.add(call_id)
        page = item.get("pdf_page")
        try:
            pdf_page = int(page)
        except (TypeError, ValueError):
            continue
        ch_list = page_chapters.get(pdf_page) or ([1] if pdf_page in (156, 157) else [])
        if not ch_list:
            continue
        chapter_data = chapters_by_num.get(ch_list[-1])
        if chapter_data is None:
            continue
        chapter_data.setdefault("pending_variants", []).append(_display_pending(item))
    return chapters


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run-id", default="20261228-book1-ocr-v1-01")
    parser.add_argument(
        "--output",
        default="publication/web/experimentos/libro-i.html",
        help="Ruta de salida relativa a la raíz del proyecto.",
    )
    args = parser.parse_args()
    chapters = load_book1_data(ROOT, args.run_id)
    generated_at = datetime.now(timezone.utc).isoformat(timespec="seconds")
    html = render_book1_page(
        chapters, generated_at=generated_at, run_id=args.run_id
    )
    output = Path(args.output)
    if not output.is_absolute():
        output = ROOT / output
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(html, encoding="utf-8", newline="\n")
    total_matches = sum(len(c["matches"]) for c in chapters)
    total_pua = sum(len(m["pua_fragments"]) for c in chapters for m in c["matches"])
    total_puv = sum(len(c["puv_pages"]) for c in chapters)
    print(
        f"Página del Libro I escrita en {output} "
        f"({len(chapters)} capítulos, {total_matches} fragmentos HIR, "
        f"{total_pua} versículos PUA, {total_puv} páginas PUV brutas)"
    )


if __name__ == "__main__":
    main()
