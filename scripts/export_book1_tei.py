"""Exporta el Libro I a archivos TEI por fuente y capítulo (ADR-013).

Lee un run OCR de ámbito `book1` y los mapas de página, agrupa las páginas por
capítulo y escribe `exports/book-01/tei/<fuente>/chapter-NNN.xml` con el
subconjunto TEI mínimo de `schemas/tei-imitatio.rng`. No modifica los
artefactos OCR ni llama a la API.

Uso:
    uv run python scripts/export_book1_tei.py --run-id 20261228-book1-ocr-v1-01
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import re
import sys
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from imitatio.core.books import (  # noqa: E402
    book_chapters,
    book_label,
    book_slug,
    int_to_roman,
    normalize_book,
)
from imitatio.ingest.page_maps import load_page_map  # noqa: E402
from imitatio.publication.tei import (  # noqa: E402
    build_chapter_document,
    to_xml_string,
    validate_tei_subset,
    write_tei,
)

SOURCES = ["HIR", "PUA", "PUV"]
ROMAN = {number: int_to_roman(number) for number in range(1, 61)}
SOURCE_TITLES = {
    "HIR": "Hirsche, Thomae Kempensis De imitatione Christi libri quatuor (editio altera, Berolini, 1891)",
    "PUA": "Puyol, De imitatione Christi libri quatuor (editio Aronensis, Parisiis, 1886)",
    "PUV": "Puyol, Variantes du livre De imitatione Christi (Parisiis, 1898)",
}
EDITORS = {"HIR": "Karl Hirsche", "PUA": "Pierre Édouard Puyol", "PUV": "Pierre Édouard Puyol"}


def _split_boundary_page(text: str, chapter: int) -> tuple[str, str] | None:
    """Intenta dividir una página que contiene el final de un capítulo y el
    inicio del capítulo `chapter`."""
    roman = ROMAN.get(chapter, str(chapter))
    patterns = [
        rf"(?im)^\s*(?:CAPUT|Caput|CAP\.?|Cap\.?)\s*{roman}\b.*$",
        rf"(?im)^\s*CAPUT\s+{roman}\b.*$",
    ]
    best = None
    for pattern in patterns:
        m = re.search(pattern, text)
        if m and (best is None or m.start() < best):
            best = m.start()
    if best is None or best == 0:
        if best == 0:
            return ("", text)
        return None
    return (text[:best].rstrip(), text[best:].lstrip("\n"))


def _load_pages(root: Path, run_id: str) -> list[dict[str, Any]]:
    manifest_path = root / "data" / "ocr-runs" / run_id / "run.json"
    if not manifest_path.is_file():
        raise SystemExit(f"No existe el manifiesto del run: {manifest_path}")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    pages = []
    for page in manifest.get("pages") or []:
        artifact_path = root / page.get("artifact", "")
        if not artifact_path.is_file():
            continue
        artifact = json.loads(artifact_path.read_text(encoding="utf-8"))
        text = artifact.get("reading_text") or artifact.get("text") or ""
        if not text.strip():
            continue
        pages.append(
            {
                "source_id": page["source_id"],
                "pdf_page": int(page["pdf_page"]),
                "printed_page": page.get("printed_page"),
                "text": text,
                "artifact": artifact,
                "run_id": run_id,
                "review_status": artifact.get("review_status", "needs_review"),
            }
        )
    return pages


def _facs(source_id: str, pdf_page: int) -> str:
    rel = Path("data") / "images" / source_id / "300dpi" / f"page-{pdf_page:04d}.png"
    return rel.as_posix()


def export(
    root: Path,
    run_id: str,
    output_dir: Path | None = None,
    *,
    book: int = 1,
) -> dict[str, Any]:
    root = Path(root)
    book = normalize_book(book)
    max_chapters = max(book_chapters(book))
    pages = _load_pages(root, run_id)
    out_root = output_dir or (root / "exports" / book_slug(book) / "tei")
    if not out_root.is_absolute():
        out_root = root / out_root
    out_root = out_root.resolve()
    summary: dict[str, Any] = {"run_id": run_id, "book": book, "output_dir": str(out_root), "sources": {}}
    for source_id in SOURCES:
        map_data = load_page_map(root, source_id)
        by_page = {p["pdf_page"]: p for p in map_data["pages"]}
        chapters: dict[int, list[dict[str, Any]]] = {n: [] for n in book_chapters(book)}
        notes: dict[int, list[dict[str, Any]]] = {n: [] for n in book_chapters(book)}
        for page in sorted(
            (p for p in pages if p["source_id"] == source_id),
            key=lambda p: p["pdf_page"],
        ):
            mapped = by_page.get(page["pdf_page"])
            if not mapped:
                continue
            if mapped.get("book") not in (None, book):
                continue
            chs = [
                int(c)
                for c in mapped.get("chapters", [])
                if 1 <= int(c) <= max_chapters
            ]
            text = page["text"]
            if not chs:
                # Aparato del título del libro (p. ej. PUV 156-157, pp. 68-69):
                # se conserva al inicio del capítulo 1, marcado como preliminar.
                if (
                    mapped.get("book") == book
                    and mapped.get("page_type") in {"text", "apparatus"}
                    and not mapped.get("is_duplicate")
                    and text.strip()
                ):
                    chapters[1].append(
                        {
                            "pdf_page": page["pdf_page"],
                            "printed_page": page["printed_page"],
                            "facs": _facs(source_id, page["pdf_page"]),
                            "text": text,
                            "type": "book_title_apparatus",
                        }
                    )
                continue
            parts: list[tuple[int, str]] = []
            if len(chs) == 1:
                parts = [(chs[0], text)]
            else:
                split = _split_boundary_page(text, chs[-1])
                if split and split[0].strip():
                    parts = [(chs[0], split[0]), (chs[-1], split[1])]
                elif split and not split[0].strip():
                    parts = [(chs[-1], split[1])]
                else:
                    # Sin corte fiable: la página se asigna al capítulo que
                    # comienza en ella y se anota la limitación.
                    parts = [(chs[-1], text)]
            for ch, part in parts:
                if not part.strip():
                    continue
                chapters[ch].append(
                    {
                        "pdf_page": page["pdf_page"],
                        "printed_page": page["printed_page"],
                        "facs": _facs(source_id, page["pdf_page"]),
                        "text": part,
                        "type": "chapter_text",
                    }
                )
            artifact = page["artifact"]
            for item in artifact.get("marginalia") or []:
                notes[chs[-1]].append(
                    {
                        "type": "marginal",
                        "place": item.get("side") or "margin",
                        "text": item.get("text") or "",
                    }
                )
            for item in artifact.get("footnotes") or []:
                notes[chs[-1]].append(
                    {
                        "type": "footnote",
                        "place": "foot",
                        "n": item.get("label"),
                        "text": item.get("text") or "",
                    }
                )
        source_out = out_root / source_id
        written = []
        for ch in book_chapters(book):
            if not chapters[ch]:
                continue
            chapter_roman = ROMAN[ch]
            doc = build_chapter_document(
                source_id=source_id,
                source_title=SOURCE_TITLES[source_id],
                editor=EDITORS[source_id],
                file_id=map_data.get("file_id"),
                book=book,
                chapter=ch,
                chapter_number=f"Cap. {chapter_roman}",
                chapter_title=None,
                chapter_subtitle=None,
                argumentum=None,
                book_title=book_label(book),
                book_subtitle=None,
                pages=chapters[ch],
                notes=notes[ch],
                run_id=run_id,
                review_status="needs_review",
            )
            errors = validate_tei_subset(doc)
            if errors:
                raise SystemExit(f"TEI inválido {source_id} cap. {ch}: {errors}")
            target = source_out / f"chapter-{ch:03d}.xml"
            write_tei(target, doc)
            try:
                written.append(target.resolve().relative_to(root.resolve()).as_posix())
            except ValueError:
                written.append(str(target))
        summary["sources"][source_id] = {
            "chapters_written": len(written),
            "pages_with_text": sum(len(v) for v in chapters.values()),
            "files": written,
        }
        print(f"{source_id}: {len(written)} capítulos exportados; {sum(len(v) for v in chapters.values())} páginas")
    (out_root / "manifest.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(f"TEI exportado en {out_root}")
    return summary


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--book", type=int, default=1, help="Libro 1-4 (por defecto 1).")
    parser.add_argument("--run-id", default="20261228-book1-ocr-v1-01")
    parser.add_argument("--output", default=None)
    args = parser.parse_args()
    output = Path(args.output) if args.output else None
    export(ROOT, args.run_id, output, book=args.book)


if __name__ == "__main__":
    main()
