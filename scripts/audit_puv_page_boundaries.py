"""Auditoría mecánica de fronteras de página de PUV (Q-30).

Recorre las páginas primarias del aparato de PUV del Libro I en orden, localiza
el último segmento con contenido de una página y el primero de la siguiente, y
clasifica la frontera (unidad completa, frase/lectura/comentario/traducción
partidos, lista de Explicit, hueco de escaneo o continuación ambigua).

No modifica los artefactos originales ni inventa texto: solo produce un
informe para revisión y para el reproceso posterior con contexto de ambas
páginas.
"""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path
import sys
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from imitatio.core.books import book_slug, normalize_book  # noqa: E402
from imitatio.extraction.boundaries import (  # noqa: E402
    BoundaryClassification,
    classify_page_boundary,
)

RUN_DIRS = [
    "puv-variants-2pass-20261229-03",
    "puv-chapter1-variants-20261229-01",
    "puv-book1-variants-20261229-b1",
    "puv-book1-variants-20261229-b2",
    "puv-book1-variants-20261229-b3",
    "puv-book1-variants-20261229-b4",
    "puv-book1-variants-20261229-b5",
]

# Criterios de auditoría documentados para dos fronteras que la heurística
# mecánica no resuelve por sí sola. No son revisión humana:
# - 235→236: la continuación de la página derecha («profecerit... Cast.:
#   — profecerit... Val.») retoma el lema de la última unidad de variante de
#   la página izquierda (S011), con el comentario S012 intercalado. Se
#   reprocesa la unidad compuesta S011+S012+S001 con contexto de ambas páginas.
# - 289→290: la página derecha empieza en minúscula con la lectura «e1»
#   («quoties inter homines fui, solus fui...») que continúa la entrada de
#   variante «— minor homo redii» de la página izquierda (S016); se reprocesa
#   la unidad S016+S001.
MANUAL_OVERRIDES: dict[tuple[int, int], dict[str, Any]] = {
    (235, 236): {
        "decision": "reprocess",
        "split_kind": "split_variant_commentary",
        "extra_left_segment_ids": ["S011"],
        "note": (
            "La continuación de la página derecha retoma el lema de la variante "
            "anterior de la página izquierda (S011), con el comentario S012 "
            "intercalado; se reprocesa la unidad compuesta S011+S012+S001 con "
            "contexto de ambas páginas. Criterio de auditoría, no revisión humana."
        ),
    },
    (289, 290): {
        "decision": "reprocess",
        "split_kind": "split_variant",
        "note": (
            "La página derecha empieza en minúscula con la lectura «e1» que "
            "continúa la entrada de variante «— minor homo redii» de la página "
            "izquierda (S016); se reprocesa la unidad S016+S001 con contexto de "
            "ambas páginas. Criterio de auditoría, no revisión humana."
        ),
    },
}


def _printed_page_int(page: dict[str, Any]) -> int | None:
    match = re.search(r"\d+", str(page.get("printed_page") or ""))
    return int(match.group(0)) if match else None


def audit_filename(book: int = 1) -> str:
    if normalize_book(book) == 1:
        return "puv-book1-page-boundaries.json"
    return f"puv-{book_slug(book)}-page-boundaries.json"


def page_map(root: Path, book: int = 1) -> list[dict[str, Any]]:
    """Devuelve las páginas primarias del libro en orden lógico de lectura.

    El escaneo de PUV tiene al menos una anomalía de orden: el PDF 279
    (impreso 133) precede al PDF 280 (impreso 132). Las fronteras deben
    auditarse en orden de página impresa, no en orden de PDF.
    """
    book = normalize_book(book)
    data = json.loads((root / "manifests" / "page-maps" / "PUV.json").read_text(encoding="utf-8"))
    pages = [
        p
        for p in data["pages"]
        if p.get("page_type") == "apparatus"
        and not p.get("is_duplicate")
        and (p.get("book") == book or (book == 1 and p.get("book") is None))
    ]
    # Algunos mapas tienen páginas sin número impreso o con un número impreso
    # duplicado/erróneo. Para ordenar la auditoría se usan esos valores solo si
    # son únicos; si no, se interpola únicamente la posición entre las páginas
    # PDF vecinas con número válido (sin modificar el mapa ni inventar un
    # número impreso en los datos).
    by_pdf = {int(p["pdf_page"]): _printed_page_int(p) for p in pages}
    counts: dict[int, int] = {}
    for value in by_pdf.values():
        if value is not None:
            counts[value] = counts.get(value, 0) + 1
    valid = {
        pdf_page: value
        for pdf_page, value in by_pdf.items()
        if value is not None and counts.get(value) == 1
    }
    ordered_pdfs = sorted(by_pdf)

    def _sort_key(page: dict[str, Any]) -> tuple[float, int]:
        pdf_page = int(page["pdf_page"])
        value = by_pdf.get(pdf_page)
        if value is not None and counts.get(value) == 1:
            return float(value), pdf_page
        position = ordered_pdfs.index(pdf_page)
        previous = next(
            (valid[ordered_pdfs[i]] for i in range(position - 1, -1, -1) if ordered_pdfs[i] in valid),
            None,
        )
        following = next(
            (valid[ordered_pdfs[i]] for i in range(position + 1, len(ordered_pdfs)) if ordered_pdfs[i] in valid),
            None,
        )
        if previous is not None and following is not None and following > previous:
            return (previous + following) / 2, pdf_page
        if previous is not None:
            return float(previous) + 0.5, pdf_page
        if following is not None:
            return float(following) - 0.5, pdf_page
        return 0.0, pdf_page

    pages.sort(key=_sort_key)
    return pages


def _segment_run_dirs(root: Path, book: int = 1) -> list[str]:
    if normalize_book(book) == 1:
        return list(RUN_DIRS)
    base = root / "data" / "ocr-experiments"
    if not base.is_dir():
        return []
    return sorted(
        directory.name
        for directory in base.iterdir()
        if directory.is_dir() and (directory / "segments").is_dir()
    )


def index_segment_files(
    root: Path, *, book: int = 1, run_dirs: list[str] | None = None
) -> dict[int, tuple[str, Path]]:
    found: dict[int, tuple[str, Path]] = {}
    for run_id in (run_dirs if run_dirs is not None else _segment_run_dirs(root, book)):
        seg_dir = root / "data" / "ocr-experiments" / run_id / "segments"
        if not seg_dir.is_dir():
            continue
        for path in sorted(seg_dir.glob("PUV-P*-page.json")):
            match = re.search(r"PUV-P(\d+)-page", path.name)
            if not match:
                continue
            found[int(match.group(1))] = (run_id, path)
    return found


def _load_segment_file(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def content_segments(segments: list[dict[str, Any]]) -> list[dict[str, Any]]:
    return [
        s
        for s in segments
        if (s.get("raw_text") or "").strip() and s.get("kind") != "page_marker"
    ]


def _excerpt(text: str, limit: int = 260) -> str:
    text = text or ""
    return text[-limit:] if len(text) > limit else text


def _head_excerpt(text: str, limit: int = 260) -> str:
    text = text or ""
    return text[:limit] if len(text) > limit else text


def ocr_boundary(root: Path, left_pdf: int, right_pdf: int, ocr_run: str) -> dict[str, Any]:
    out: dict[str, Any] = {"left_last_line": None, "right_first_line": None}
    for side, pdf in (("left", left_pdf), ("right", right_pdf)):
        path = root / "data" / "ocr-runs" / ocr_run / "pages" / f"PUV-P{pdf:04d}.json"
        if not path.is_file():
            continue
        data = json.loads(path.read_text(encoding="utf-8"))
        text = data.get("reading_text") or data.get("text") or ""
        lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
        if side == "left":
            out["left_last_line"] = lines[-1] if lines else ""
        else:
            out["right_first_line"] = lines[0] if lines else ""
    return out


def _segment_call_id(chunk_id: str, segment: dict[str, Any]) -> str:
    return f"{chunk_id}__{segment.get('segment_id')}"


def _apply_manual_override(
    pair: tuple[int, int], classification: BoundaryClassification
) -> BoundaryClassification:
    override = MANUAL_OVERRIDES.get(pair)
    if not override:
        return classification
    return BoundaryClassification(
        decision=str(override["decision"]),
        split_kind=override.get("split_kind"),
        merge_rule=None,
        flags=classification.flags,
        reasons=classification.reasons + ("criterio de auditoría documentado (no revisión humana); se reprocesa con contexto de ambas páginas",),
        note=str(override.get("note") or "") or None,
    )


def audit(
    root: Path,
    ocr_run: str,
    *,
    book: int = 1,
    run_dirs: list[str] | None = None,
) -> dict[str, Any]:
    book = normalize_book(book)
    pages = page_map(root, book)
    index = index_segment_files(root, book=book, run_dirs=run_dirs)
    overrides = MANUAL_OVERRIDES if book == 1 else {}
    missing = [int(p["pdf_page"]) for p in pages if int(p["pdf_page"]) not in index]
    boundaries: list[dict[str, Any]] = []
    for left, right in zip(pages, pages[1:]):
        left_pdf = int(left["pdf_page"])
        right_pdf = int(right["pdf_page"])
        left_run, left_path = index.get(left_pdf, (None, None))
        right_run, right_path = index.get(right_pdf, (None, None))
        if left_path is None or right_path is None:
            boundaries.append(
                {
                    "left_pdf_page": left_pdf,
                    "right_pdf_page": right_pdf,
                    "left_printed_page": left.get("printed_page"),
                    "right_printed_page": right.get("printed_page"),
                    "chapters_left": left.get("chapters") or [],
                    "chapters_right": right.get("chapters") or [],
                    "decision": "missing_segments",
                    "status": "missing_segments",
                    "flags": [],
                    "reasons": ["no hay segmentos de pasada 1 para alguna de las páginas"],
                }
            )
            continue
        left_data = _load_segment_file(left_path)
        right_data = _load_segment_file(right_path)
        left_segs = content_segments(left_data.get("segments") or [])
        right_segs = content_segments(right_data.get("segments") or [])
        if not left_segs or not right_segs:
            boundaries.append(
                {
                    "left_pdf_page": left_pdf,
                    "right_pdf_page": right_pdf,
                    "left_printed_page": left.get("printed_page"),
                    "right_printed_page": right.get("printed_page"),
                    "left_run": left_run,
                    "right_run": right_run,
                    "decision": "empty_segments",
                    "status": "empty_segments",
                    "flags": [],
                    "reasons": ["alguna de las páginas no tiene segmentos con contenido"],
                }
            )
            continue
        lseg = left_segs[-1]
        rseg = right_segs[0]
        ltext = str(lseg.get("raw_text") or "").strip()
        rtext = str(rseg.get("raw_text") or "").strip()
        classification = classify_page_boundary(lseg, rseg, left, right)
        if overrides:
            classification = _apply_manual_override(
                (left_pdf, right_pdf), classification
            )
        override = overrides.get((left_pdf, right_pdf)) or {}
        extra_left_segment_ids = list(override.get("extra_left_segment_ids") or [])
        left_chunk = str(left_data.get("chunk_id") or left_path.stem)
        right_chunk = str(right_data.get("chunk_id") or right_path.stem)
        prev_seg = left_segs[-2] if len(left_segs) > 1 else None
        next_seg = right_segs[1] if len(right_segs) > 1 else None
        item: dict[str, Any] = {
            "boundary_id": f"PUV-B{left_pdf:04d}-P{right_pdf:04d}",
            "left_pdf_page": left_pdf,
            "right_pdf_page": right_pdf,
            "left_printed_page": left.get("printed_page"),
            "right_printed_page": right.get("printed_page"),
            "chapters_left": left.get("chapters") or [],
            "chapters_right": right.get("chapters") or [],
            "left_run": left_run,
            "right_run": right_run,
            "left_segment_id": lseg.get("segment_id"),
            "right_segment_id": rseg.get("segment_id"),
            "left_call_id": _segment_call_id(left_chunk, lseg),
            "right_call_id": _segment_call_id(right_chunk, rseg),
            "extra_left_segment_ids": extra_left_segment_ids,
            "context_strategy": (
                "left_previous_and_last_plus_right_first"
                if extra_left_segment_ids
                else "left_last_plus_right_first"
            ),
            "left_kind": lseg.get("kind"),
            "right_kind": rseg.get("kind"),
            "left_notes": list(lseg.get("notes") or []),
            "right_notes": list(rseg.get("notes") or []),
            **classification.as_dict(),
            "left_tail_excerpt": _excerpt(ltext),
            "right_head_excerpt": _head_excerpt(rtext),
            "left_previous_excerpt": _excerpt(str(prev_seg.get("raw_text") or ""), 360) if prev_seg else None,
            "right_next_excerpt": _head_excerpt(str(next_seg.get("raw_text") or ""), 360) if next_seg else None,
            "ocr_boundary": ocr_boundary(root, left_pdf, right_pdf, ocr_run),
        }
        decision = classification.decision
        if decision == "reprocess":
            item["status"] = "split_reprocess_candidate"
        elif decision == "unresolved_missing_scan_pages":
            item["status"] = "unresolved_missing_scan_pages"
        elif decision == "ambiguous_keep_pending":
            item["status"] = "ambiguous_keep_pending"
        elif decision == "separate_entries":
            item["status"] = "separate_entries"
        elif decision == "not_split":
            item["status"] = "no_split_detected"
        else:
            item["status"] = decision
        boundaries.append(item)

    decisions = {
        key: sum(1 for b in boundaries if b.get("decision") == key)
        for key in (
            "reprocess",
            "unresolved_missing_scan_pages",
            "ambiguous_keep_pending",
            "separate_entries",
            "not_split",
            "missing_segments",
            "empty_segments",
        )
    }
    review_required = decisions["reprocess"] + decisions["unresolved_missing_scan_pages"] + decisions["ambiguous_keep_pending"]
    pdf_order = sorted(int(p["pdf_page"]) for p in pages)
    logical_order = [int(p["pdf_page"]) for p in pages]
    scan_order_anomalies = []
    for index, (expected_pdf, actual_pdf) in enumerate(zip(pdf_order, logical_order)):
        if expected_pdf != actual_pdf:
            scan_order_anomalies.append(
                {
                    "logical_index": index,
                    "expected_pdf_page": expected_pdf,
                    "actual_pdf_page": actual_pdf,
                    "printed_page": pages[index].get("printed_page"),
                }
            )
    summary = {
        "kind": "puv_page_boundary_audit",
        "source_id": "PUV",
        "book": book,
        "status": "machine_audit_needs_review",
        "human_reviewed": False,
        "primary_pages": len(pages),
        "boundaries_total": len(boundaries),
        "missing_segment_pages": missing,
        "logical_page_order": logical_order,
        "scan_order_anomalies": scan_order_anomalies,
        "decision_counts": decisions,
        "split_type_counts": {
            key: sum(1 for b in boundaries if b.get("split_kind") == key)
            for key in (
                "split_variant",
                "split_commentary",
                "split_translation",
                "split_variant_commentary",
                "ambiguous_continuation",
            )
        },
        "review_required": review_required,
        "no_obvious_issue": len(boundaries) - review_required,
        "note": (
            "Detección mecánica por indicios y reglas documentadas; no confirma "
            "por sí sola unidades partidas ni reemplaza la revisión humana. Los "
            "artefactos originales no se modifican (Q-30)."
        ),
        "boundaries": boundaries,
    }
    return summary


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--book", type=int, default=1, help="Libro 1-4 (por defecto 1).")
    parser.add_argument("--ocr-run", default="20261228-book1-ocr-v1-01")
    parser.add_argument(
        "--output",
        default=None,
    )
    parser.add_argument("--run-dir", action="append", default=None)
    args = parser.parse_args()
    if args.output is None:
        args.output = f"manifests/audits/{audit_filename(args.book)}"
    summary = audit(
        ROOT,
        args.ocr_run,
        book=args.book,
        run_dirs=args.run_dir,
    )
    out = ROOT / args.output
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    counts = summary["decision_counts"]
    print(
        f"Fronteras auditadas: {summary['boundaries_total']} "
        f"(reprocesar: {counts['reprocess']}, "
        f"hueco de escaneo: {counts['unresolved_missing_scan_pages']}, "
        f"ambiguas: {counts['ambiguous_keep_pending']}, "
        f"entradas separadas: {counts['separate_entries']}, "
        f"sin corte: {counts['not_split']})"
    )
    print(f"Informe: {out.relative_to(ROOT).as_posix()}")
    for b in summary["boundaries"]:
        if b.get("decision") in {"reprocess", "unresolved_missing_scan_pages", "ambiguous_keep_pending"}:
            print(
                f"  {b['left_pdf_page']} -> {b['right_pdf_page']} "
                f"[{b['decision']}/{b.get('split_kind')}] "
                f"{','.join(b.get('flags') or [])}"
            )
            print(f"      fin: {b['left_tail_excerpt'][-140:]!r}")
            print(f"      ini: {b['right_head_excerpt'][:140]!r}")


if __name__ == "__main__":
    main()
