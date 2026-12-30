"""Alineación fina HIR↔PUA: divisiones de PUA proyectadas sobre HIR.

Lee los fragmentos y la concordancia de `data/structured/book-01/` (ADR-014)
y genera, dentro de cada sección de HIR, una fila por fragmento/versículo de
PUA con el corte literal correspondiente de HIR. La división principal sigue
siendo la sección HIR (`IC-B01-CNNN-UUU`); las filas finas son una ayuda
mecánica de comparación (`machine_prepared_pending_review`).

Escribe:
- `data/structured/book-01/fine/chapter-NNN.json` (textos completos; ignorado
  por Git);
- `manifests/fragments/book-01-fine.json` (resumen versionado, sin textos).

Uso: uv run python scripts/build_book1_fine_alignment.py
"""

from __future__ import annotations

from datetime import datetime, timezone
import json
from pathlib import Path
import sys
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from imitatio.alignment.fine import align_section_to_verses  # noqa: E402
from imitatio.core.books import book_chapters, book_slug, normalize_book  # noqa: E402


def _read_jsonl(path: Path) -> list[dict[str, Any]]:
    if not path.is_file():
        return []
    return [
        json.loads(line)
        for line in path.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]


def build(
    root: Path, output_dir: Path | None = None, *, book: int = 1
) -> dict[str, Any]:
    root = Path(root)
    book = normalize_book(book)
    base = root / "data" / "structured" / book_slug(book)
    if not (base / "concordance").is_dir():
        raise SystemExit(
            f"No existen los fragmentos del Libro {book}. Ejecuta primero: "
            f"uv run python scripts/build_book1_fragments.py --book {book}"
        )
    out_root = output_dir or (base / "fine")
    if not out_root.is_absolute():
        out_root = root / out_root
    out_root = out_root.resolve()
    out_root.mkdir(parents=True, exist_ok=True)

    summary: dict[str, Any] = {
        "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "status": "machine_prepared_pending_review",
        "human_reviewed": False,
        "chapters": {},
        "totals": {},
        "warnings": [],
        "notes": [
            "La división principal es la sección de HIR; las filas finas proyectan "
            "las divisiones de PUA sobre el texto literal de HIR.",
            "La concatenación de los cortes de HIR de cada sección reproduce exactamente "
            "el texto original de la sección; no se reescribe ni completa HIR.",
            "Alineación automática; pendiente de revisión humana.",
        ],
    }
    totals = {
        "sections": 0,
        "rows": 0,
        "empty_hir_rows": 0,
        "concat_mismatches": 0,
    }
    similarity_values: list[float] = []

    for chapter in book_chapters(book):
        meta_path = base / "chapters" / f"chapter-{chapter:03d}.json"
        conc_path = base / "concordance" / f"chapter-{chapter:03d}.json"
        if not meta_path.is_file() or not conc_path.is_file():
            continue
        meta = json.loads(meta_path.read_text(encoding="utf-8"))
        concordance = json.loads(conc_path.read_text(encoding="utf-8"))
        hir_rows = _read_jsonl(base / "fragments" / "HIR" / f"chapter-{chapter:03d}.jsonl")
        pua_rows = _read_jsonl(base / "fragments" / "PUA" / f"chapter-{chapter:03d}.jsonl")
        hir_by_id = {str(row["passage_id"]): row for row in hir_rows}
        pua_by_seq = {int(row["seq"]): row for row in pua_rows}

        sections: list[dict[str, Any]] = []
        chapter_warnings: list[str] = []
        chapter_rows = 0
        chapter_empty = 0
        for match in concordance.get("matches") or []:
            pid = str(match.get("passage_id"))
            hir = hir_by_id.get(pid)
            if not hir:
                continue
            pua_fragments: list[dict[str, Any]] = []
            for seq in match.get("pua_fragment_seqs") or []:
                row = pua_by_seq.get(int(seq))
                if not row:
                    continue
                pua_fragments.append(
                    {
                        "seq": row.get("seq"),
                        "verse": row.get("verse"),
                        "section_marker": row.get("section_marker"),
                        "text": row.get("text") or "",
                        "pages": [int(p) for p in (row.get("pdf_pages") or [])],
                    }
                )
            section = align_section_to_verses(
                str(hir.get("base_text") or ""),
                pua_fragments,
                passage_id=pid,
                section_marker=match.get("section_marker"),
                hir_pages=[int(p) for p in (match.get("hir_pages") or [])],
            )
            section["unit"] = hir.get("unit")
            section["hir_fragment_seq"] = match.get("hir_fragment_seq")
            sections.append(section)
            totals["sections"] += 1
            totals["rows"] += len(section["rows"])
            chapter_rows += len(section["rows"])
            empty_count = sum(1 for row in section["rows"] if row["empty_hir"])
            totals["empty_hir_rows"] += empty_count
            chapter_empty += empty_count
            if not section["concat_matches_original"]:
                totals["concat_mismatches"] += 1
                chapter_warnings.append(
                    f"{pid}: la concatenación de cortes no reproduce el original"
                )
            for row in section["rows"]:
                similarity_values.append(float(row["similarity"]))
                if row["empty_hir"]:
                    chapter_warnings.append(
                        f"{row['fine_id']}: fila sin texto HIR (PUA v. {row['pua'].get('verse')}, "
                        f"seq {row['pua'].get('seq')}); revisar OCR/alineación"
                    )
        chapter_data = {
            "chapter": chapter,
            "hir_title": meta.get("hir_title"),
            "pua_title": meta.get("pua_title"),
            "status": "machine_prepared_pending_review",
            "human_reviewed": False,
            "sections": sections,
            "warnings": chapter_warnings,
            "notes": [
                "Filas finas: una por fragmento PUA; el texto HIR es el corte literal "
                "correspondiente y la unión de cortes reconstruye el original.",
            ],
        }
        (out_root / f"chapter-{chapter:03d}.json").write_text(
            json.dumps(chapter_data, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
        summary["chapters"][str(chapter)] = {
            "sections": len(sections),
            "rows": chapter_rows,
            "empty_hir_rows": chapter_empty,
            "hir_fragments": meta.get("hir_fragment_count"),
            "pua_fragments": meta.get("pua_fragment_count"),
        }
        summary["warnings"].extend(chapter_warnings)

    summary["totals"] = totals
    if similarity_values:
        summary["similarity"] = {
            "min": round(min(similarity_values), 4),
            "max": round(max(similarity_values), 4),
            "mean": round(sum(similarity_values) / len(similarity_values), 4),
        }
    else:
        summary["similarity"] = {"min": None, "max": None, "mean": None}
    (out_root / "manifest.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    versioned = {
        "generated_at": summary["generated_at"],
        "status": summary["status"],
        "human_reviewed": False,
        "totals": summary["totals"],
        "similarity": summary["similarity"],
        "chapters": summary["chapters"],
        "warnings": summary["warnings"],
        "notes": summary["notes"],
    }
    manifest_out = root / "manifests" / "fragments" / f"{book_slug(book)}-fine.json"
    manifest_out.parent.mkdir(parents=True, exist_ok=True)
    manifest_out.write_text(
        json.dumps(versioned, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(
        f"Alineación fina: {totals['sections']} secciones, {totals['rows']} filas, "
        f"{totals['empty_hir_rows']} filas sin HIR, {totals['concat_mismatches']} desajustes "
        f"de concatenación; similitud {summary['similarity']}"
    )
    print(f"Salida: {out_root}")
    print(f"Resumen versionado: {manifest_out}")
    return summary


def main() -> None:
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--book", type=int, default=1, help="Libro 1-4 (por defecto 1).")
    args = parser.parse_args()
    build(ROOT, book=args.book)


if __name__ == "__main__":
    main()
