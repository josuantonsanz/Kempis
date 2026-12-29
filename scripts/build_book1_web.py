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
import sys
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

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


def load_book1_data(root: Path, run_id: str) -> list[dict[str, Any]]:
    root = Path(root)
    base = root / "data" / "structured" / "book-01"
    if not (base / "chapters").is_dir():
        raise SystemExit(
            "No existen los fragmentos del Libro I. Ejecuta primero: "
            "uv run python scripts/build_book1_fragments.py"
        )
    ocr_texts = _load_ocr_texts(root, run_id)

    # Páginas del aparato de PUV agrupadas por capítulo (las páginas sin
    # capítulo 156-157 pertenecen al aparato del título, se muestran en cap. 1).
    puv_pages_by_chapter: dict[int, list[dict[str, Any]]] = {
        ch: [] for ch in range(1, 26)
    }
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
