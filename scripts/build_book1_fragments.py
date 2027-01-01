"""Segmenta el Libro I en fragmentos provisionales y concuerda HIR↔PUA.

Lee el run OCR `20261228-book1-ocr-v1-01` y los mapas de página. Escribe:

- `data/structured/book-01/fragments/HIR/chapter-NNN.jsonl` (objetos Passage
  validados contra `schemas/passage.schema.json`; `passage_id` canónico
  `IC-B01-CNNN-UUU`).
- `data/structured/book-01/fragments/PUA/chapter-NNN.jsonl` (fragmentos PUA
  con versículo/sección visibles y `aligned_passage_id`).
- `data/structured/book-01/concordance/chapter-NNN.json` y
  `data/structured/book-01/manifest.json`.
- `manifests/fragments/book-01.json` (resumen versionado; sin textos completos).

Los artefactos derivados completos quedan en `data/` (ignorado por Git). Todo
es `machine_prepared_pending_review`; no se declara revisión humana.

Uso: uv run python scripts/build_book1_fragments.py [--run-id ...]
"""

from __future__ import annotations

import argparse
from collections import Counter
from datetime import datetime, timezone
import json
from pathlib import Path
import re
import sys
from typing import Any

from jsonschema import Draft202012Validator

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from imitatio.alignment.segments import (  # noqa: E402
    RUNNING_PUA,
    _is_page_number_line,
    align_sequences,
    hir_fragment_to_passage,
    parse_hir_book,
    parse_pua_chapter,
    passage_id,
    pua_fragment_to_record,
)
from imitatio.core.books import (  # noqa: E402
    book_chapters,
    book_prefix,
    book_slug,
    normalize_book,
)
from imitatio.ingest.page_maps import load_page_map  # noqa: E402

ROMAN_LIST = {
    1: "I", 2: "II", 3: "III", 4: "IV", 5: "V", 6: "VI", 7: "VII",
    8: "VIII", 9: "IX", 10: "X", 11: "XI", 12: "XII", 13: "XIII", 14: "XIV",
    15: "XV", 16: "XVI", 17: "XVII", 18: "XVIII", 19: "XIX", 20: "XX",
    21: "XXI", 22: "XXII", 23: "XXIII", 24: "XXIV", 25: "XXV",
}


def _normalize_run_ids(run_ids: str | list[str] | tuple[str, ...]) -> list[str]:
    if isinstance(run_ids, str):
        values = [part.strip() for part in run_ids.split(",")]
    else:
        values = [str(part).strip() for part in run_ids]
    cleaned = [value for value in values if value]
    if not cleaned:
        raise SystemExit("Debe indicarse al menos un --run-id")
    return cleaned


def _load_artifacts(
    root: Path, run_ids: str | list[str] | tuple[str, ...]
) -> dict[tuple[str, int], dict[str, Any]]:
    result: dict[tuple[str, int], dict[str, Any]] = {}
    for run_id in _normalize_run_ids(run_ids):
        manifest_path = root / "data" / "ocr-runs" / run_id / "run.json"
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        for entry in manifest.get("pages") or []:
            artifact_path = root / entry["artifact"]
            if not artifact_path.is_file():
                continue
            artifact = json.loads(artifact_path.read_text(encoding="utf-8"))
            text = artifact.get("reading_text") or artifact.get("text") or ""
            result[(entry["source_id"], int(entry["pdf_page"]))] = {
                "text": text,
                "transcription_id": artifact.get("transcription_id"),
                "artifact": artifact,
                "run_id": run_id,
            }
    return result


def _page_text(artifacts: dict[tuple[str, int], dict[str, Any]], source_id: str, pdf_page: int) -> str:
    entry = artifacts.get((source_id, pdf_page))
    return str(entry.get("text") or "") if entry else ""


def _has_meaningful_pua_text(text: str) -> bool:
    for raw in text.splitlines():
        line = raw.strip()
        if not line:
            continue
        if RUNNING_PUA.match(line) or _is_page_number_line(line):
            continue
        if any(ch.isalnum() for ch in line):
            return True
    return False


def _split_pua_heading(text: str) -> tuple[str, str] | None:
    """Divide una página PUA mixta por la línea de encabezado CAPUT.

    No se exige que el número romano OCR sea correcto (el OCR confunde a veces
    XIII/XII o XXIV/XIV): el mapa de página ya identifica el capítulo nuevo.
    """
    # Solo el encabezado impreso en mayúsculas (`CAPUT XIV.`); no el
    # encabezado de página corrido (`Caput xiv.`).
    match = re.search(r"(?m)^\s*CAPUT\s+[IVXLC]+\.?\s*$", text)
    if not match:
        return None
    line_start = text.rfind("\n", 0, match.start()) + 1
    before = text[:line_start].rstrip()
    after = text[line_start:].lstrip("\n")
    return before, after


def _source_pages(
    map_data: dict[str, Any],
    chapter: int,
    artifacts: dict[tuple[str, int], dict[str, Any]],
    source_id: str,
    *,
    book: int = 1,
    max_chapters: int = 25,
) -> tuple[list[dict[str, Any]], list[str]]:
    """Devuelve páginas de texto de un capítulo (con cortes en páginas mixtas)."""
    pages: list[dict[str, Any]] = []
    warnings: list[str] = []
    for entry in map_data["pages"]:
        if entry.get("book") != book:
            continue
        if entry.get("page_type") not in {"text", "apparatus"}:
            continue
        if entry.get("is_duplicate"):
            continue
        chapters = [
            int(c)
            for c in entry.get("chapters") or []
            if 1 <= int(c) <= max_chapters
        ]
        if chapter not in chapters:
            continue
        pdf_page = int(entry["pdf_page"])
        text = _page_text(artifacts, source_id, pdf_page)
        if not text.strip():
            continue
        if len(chapters) == 1:
            pages.append({"pdf_page": pdf_page, "text": text})
            continue
        # Página mixta: dividir por el encabezado CAPUT del capítulo nuevo.
        split = _split_pua_heading(text)
        if split is not None:
            before, after = split
            if chapter == chapters[0]:
                # Capítulo anterior: conservar solo si hay texto de cuerpo real.
                if _has_meaningful_pua_text(before):
                    pages.append({"pdf_page": pdf_page, "text": before})
                continue
            if chapter == chapters[-1]:
                if after.strip():
                    pages.append({"pdf_page": pdf_page, "text": after})
                continue
        # Sin división fiable: solo asignar al último capítulo (apertura del
        # capítulo nuevo) para no duplicar contenido en el anterior.
        if chapter == chapters[-1]:
            pages.append({"pdf_page": pdf_page, "text": text})
        warnings.append(
            f"{source_id} PDF {pdf_page}: página mixta {chapters}; división automática incompleta."
        )
    return pages, warnings


def build(
    root: Path,
    run_id: str | list[str] | tuple[str, ...],
    output_dir: Path | None = None,
    *,
    book: int = 1,
) -> dict[str, Any]:
    root = Path(root)
    book = normalize_book(book)
    max_chapters = max(book_chapters(book))
    run_ids = _normalize_run_ids(run_id)
    run_id_label = "+".join(run_ids)
    artifacts = _load_artifacts(root, run_ids)
    schema = json.loads((root / "schemas" / "passage.schema.json").read_text(encoding="utf-8"))
    validator = Draft202012Validator(schema)
    out_root = output_dir or (root / "data" / "structured" / book_slug(book))
    if not out_root.is_absolute():
        out_root = root / out_root
    out_root = out_root.resolve()
    (out_root / "fragments" / "HIR").mkdir(parents=True, exist_ok=True)
    (out_root / "fragments" / "PUA").mkdir(parents=True, exist_ok=True)
    (out_root / "concordance").mkdir(parents=True, exist_ok=True)
    (out_root / "chapters").mkdir(parents=True, exist_ok=True)

    hir_map = load_page_map(root, "HIR")
    pua_map = load_page_map(root, "PUA")
    summary: dict[str, Any] = {
        "run_id": run_id_label,
        "run_ids": run_ids,
        "book": book,
        "status": "machine_prepared_pending_review",
        "human_reviewed": False,
        "output_dir": str(out_root),
        "chapters": {},
        "totals": Counter(),
        "warnings": [],
    }
    # HIR se procesa en una pasada continua porque las páginas de apertura
    # pueden contener la cola del capítulo anterior antes de `Cap. X.`.
    hir_pages_all: list[dict[str, Any]] = []
    for entry in hir_map["pages"]:
        if entry.get("book") != book or entry.get("page_type") not in {"text", "apparatus"}:
            continue
        if entry.get("is_duplicate"):
            continue
        chapters = [
            int(c)
            for c in entry.get("chapters") or []
            if 1 <= int(c) <= max_chapters
        ]
        if not chapters:
            continue
        pdf_page = int(entry["pdf_page"])
        text = _page_text(artifacts, "HIR", pdf_page)
        if not text.strip():
            continue
        hir_pages_all.append(
            {
                "pdf_page": pdf_page,
                "text": text,
                "mapped_chapter": chapters[0],
            }
        )
    hir_books = parse_hir_book(hir_pages_all, max_chapters=max_chapters)

    for chapter in book_chapters(book):
        pua_pages, w2 = _source_pages(
            pua_map,
            chapter,
            artifacts,
            "PUA",
            book=book,
            max_chapters=max_chapters,
        )
        summary["warnings"].extend(w2)
        hir_parsed = hir_books[chapter]
        pua_parsed = parse_pua_chapter(chapter, pua_pages)
        hir_pages = [{"pdf_page": p} for p in sorted({pg for f in hir_parsed.fragments for pg in f.pages})]
        alignment = align_sequences(hir_parsed.fragments, pua_parsed.fragments)
        file_id_hir = hir_map.get("file_id") or "HIR-F001"
        file_id_pua = pua_map.get("file_id") or "PUA-F001"

        hir_records: list[dict[str, Any]] = []
        first_artifact_by_page = {
            int(p["pdf_page"]): artifacts.get(("HIR", int(p["pdf_page"])))
            for p in hir_pages
        }
        for fragment in hir_parsed.fragments:
            first_page = fragment.pages[0] if fragment.pages else None
            art = first_artifact_by_page.get(first_page) if first_page else None
            rec = hir_fragment_to_passage(
                fragment,
                book=book,
                chapter=chapter,
                file_id=file_id_hir,
                transcription_id=(art or {}).get("transcription_id"),
            )
            errors = list(validator.iter_errors(rec))
            if errors:
                raise SystemExit(
                    f"Pasaje inválido {book_prefix(book)}-C{chapter:03d}-U{fragment.seq:03d}: "
                    f"{errors[0].message}"
                )
            hir_records.append(rec)

        pua_alignment: dict[int, str] = {}
        for match in alignment["matches"]:
            pid = passage_id(book, chapter, match["hir_index"] + 1)
            for pj in match["pua_indices"]:
                pua_alignment[pj] = pid
        pua_records = [
            pua_fragment_to_record(
                fragment,
                chapter=chapter,
                file_id=file_id_pua,
                aligned_passage_id=pua_alignment.get(idx),
                book=book,
            )
            for idx, fragment in enumerate(pua_parsed.fragments)
        ]

        def _write_jsonl(path: Path, rows: list[dict[str, Any]]) -> None:
            path.write_text(
                "".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows),
                encoding="utf-8",
            )

        _write_jsonl(out_root / "fragments" / "HIR" / f"chapter-{chapter:03d}.jsonl", hir_records)
        _write_jsonl(out_root / "fragments" / "PUA" / f"chapter-{chapter:03d}.jsonl", pua_records)
        concordance = {
            "chapter": chapter,
            "hir_title": hir_parsed.title,
            "pua_title": pua_parsed.title,
            "status": "machine_prepared_pending_review",
            "human_reviewed": False,
            "hir_fragments": len(hir_parsed.fragments),
            "pua_fragments": len(pua_parsed.fragments),
            "matches": [
                {
                    "passage_id": passage_id(book, chapter, m["hir_index"] + 1),
                    "hir_fragment_seq": m["hir_index"] + 1,
                    "hir_pages": hir_parsed.fragments[m["hir_index"]].pages,
                    "pua_fragment_seqs": [idx + 1 for idx in m["pua_indices"]],
                    "pua_verses": [
                        pua_parsed.fragments[idx].verse for idx in m["pua_indices"]
                    ],
                    "similarity": m["similarity"],
                    "relation": m["relation"],
                }
                for m in alignment["matches"]
            ],
            "unmatched_hir": [idx + 1 for idx in alignment["unmatched_hir"]],
            "unmatched_pua": [idx + 1 for idx in alignment["unmatched_pua"]],
            "notes": [
                "Alineación automática por tokens normalizados; pendiente de revisión humana.",
            ],
        }
        (out_root / "concordance" / f"chapter-{chapter:03d}.json").write_text(
            json.dumps(concordance, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
        chapter_meta = {
            "chapter": chapter,
            "hir_title": hir_parsed.title,
            "pua_title": pua_parsed.title,
            "hir_fragment_count": len(hir_parsed.fragments),
            "pua_fragment_count": len(pua_parsed.fragments),
            "hir_apparatus": hir_parsed.apparatus,
            "hir_notes": hir_parsed.notes,
            "pua_notes": pua_parsed.notes,
            "status": "machine_prepared_pending_review",
            "human_reviewed": False,
        }
        (out_root / "chapters" / f"chapter-{chapter:03d}.json").write_text(
            json.dumps(chapter_meta, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
        summary["chapters"][str(chapter)] = {
            "hir_title": hir_parsed.title,
            "pua_title": pua_parsed.title,
            "hir_fragments": len(hir_parsed.fragments),
            "hir_apparatus_blocks": len(hir_parsed.apparatus),
            "pua_fragments": len(pua_parsed.fragments),
            "matched_hir": len(alignment["matches"]),
            "unmatched_hir": len(alignment["unmatched_hir"]),
            "unmatched_pua": len(alignment["unmatched_pua"]),
        }
        summary["totals"]["hir_fragments"] += len(hir_parsed.fragments)
        summary["totals"]["hir_apparatus_blocks"] += len(hir_parsed.apparatus)
        summary["totals"]["pua_fragments"] += len(pua_parsed.fragments)
        summary["totals"]["matched_hir"] += len(alignment["matches"])
        summary["totals"]["unmatched_hir"] += len(alignment["unmatched_hir"])
        summary["totals"]["unmatched_pua"] += len(alignment["unmatched_pua"])

    summary["totals"] = dict(summary["totals"])
    summary["generated_at"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
    (out_root / "manifest.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    versioned = {
        "run_id": run_id_label,
        "run_ids": run_ids,
        "book": book,
        "generated_at": summary["generated_at"],
        "status": summary["status"],
        "human_reviewed": False,
        "totals": summary["totals"],
        "chapters": summary["chapters"],
        "warnings": summary["warnings"],
        "notes": [
            f"Los fragmentos y textos completos quedan en data/structured/{book_slug(book)}/ (ignorado por Git).",
            "Segmentación y alineación automáticas; pendientes de revisión humana.",
        ],
    }
    manifest_out = root / "manifests" / "fragments" / f"{book_slug(book)}.json"
    manifest_out.parent.mkdir(parents=True, exist_ok=True)
    manifest_out.write_text(
        json.dumps(versioned, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(
        "Fragmentos HIR: {hir_fragments}; bloques de aparato HIR: {hir_apparatus_blocks}; "
        "fragmentos PUA: {pua_fragments}; emparejados HIR: {matched_hir}; "
        "HIR sin pareja: {unmatched_hir}; PUA sin pareja: {unmatched_pua}".format(**summary["totals"])
    )
    print(f"Salida: {out_root}")
    print(f"Resumen versionado: {manifest_out}")
    if summary["warnings"]:
        print(f"Avisos: {len(summary['warnings'])}")
        for warning in summary["warnings"][:10]:
            print("  -", warning)
    return summary


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--book", type=int, default=1, help="Libro 1-4 (por defecto 1).")
    parser.add_argument(
        "--run-id",
        action="append",
        default=None,
        help="Run OCR a leer (repetible; por defecto el run histórico del Libro I).",
    )
    parser.add_argument("--output", default=None)
    args = parser.parse_args()
    output = Path(args.output) if args.output else None
    run_ids = args.run_id or ["20261228-book1-ocr-v1-01"]
    build(ROOT, run_ids, output, book=args.book)


if __name__ == "__main__":
    main()
