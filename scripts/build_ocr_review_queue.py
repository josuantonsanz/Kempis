"""Genera la cola de revisión OCR de un libro a partir de la auditoría cruzada.

Trabaja sin API: lee el informe `manifests/audits/book-0N-hir-pua-puv-cross-audit.json`,
selecciona los casos `unreported_variant` (diferencias no explicadas por PUV),
los clasifica en prioridades mecánicas y genera recortes de las páginas HIR/PUA
en `data/crops/book-0N/ocr_review/<case_id>/`.

No corrige textos ni modifica originales: solo prepara evidencia para revisión
visual humana/asistida.
"""

from __future__ import annotations

import argparse
from collections import Counter, defaultdict
from difflib import SequenceMatcher
import json
from pathlib import Path
import sys
from typing import Any

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from imitatio.core.books import book_slug, normalize_book  # noqa: E402
from imitatio.review.locate import locate_in_page  # noqa: E402


def _levenshtein(a: str, b: str) -> int:
    if a == b:
        return 0
    if not a:
        return len(b)
    if not b:
        return len(a)
    previous = list(range(len(b) + 1))
    for i, char_a in enumerate(a, 1):
        current = [i]
        for j, char_b in enumerate(b, 1):
            current.append(
                min(
                    previous[j] + 1,
                    current[j - 1] + 1,
                    previous[j - 1] + (char_a != char_b),
                )
            )
        previous = current
    return previous[-1]


def _classification(case: dict[str, Any]) -> tuple[str, str]:
    hir = list(case.get("hir_tokens") or [])
    pua = list(case.get("pua_tokens") or [])
    if not hir or not pua:
        return "alignment_or_empty", "P2"
    left = "".join(hir)
    right = "".join(pua)
    if left == right:
        return "ocr_segmentation_or_join", "P2"
    score = SequenceMatcher(None, left, right).ratio()
    if _levenshtein(left, right) <= 2 or score >= 0.72:
        return "ocr_or_orthography_candidate", "P3"
    if len(hir) == 1 and len(pua) == 1 and min(len(left), len(right)) <= 5:
        return "short_lexical_candidate", "P1"
    return "substantive_candidate", "P1"


def _image_path(root: Path, source_id: str, pdf_page: int) -> Path | None:
    for dpi in ("300dpi", "150dpi"):
        path = root / "data" / "images" / source_id / dpi / f"page-{pdf_page:04d}.png"
        if path.is_file():
            return path
    return None


def _crop_for_page(
    root: Path,
    source_id: str,
    pdf_page: int,
    excerpt: str,
    output_path: Path,
) -> list[dict[str, float]]:
    image_path = _image_path(root, source_id, pdf_page)
    if image_path is None:
        return []
    text = str(excerpt or "").replace("…", " ").strip()
    if not text:
        return []
    boxes = locate_in_page(root, source_id, pdf_page, text)
    if not boxes:
        # Reintento con el fragmento sin palabras muy cortas o con el texto
        # completo; locate_in_page falla de forma segura si no hay coincidencia.
        words = [word for word in text.split() if len(word) >= 3]
        if words:
            boxes = locate_in_page(root, source_id, pdf_page, " ".join(words))
    if not boxes:
        return []
    with Image.open(image_path) as image:
        width, height = image.size
        # Recorte de la línea completa en la columna de texto (con margen
        # vertical amplio) para que la palabra sospechosa se lea en contexto.
        left = min(box["x"] for box in boxes)
        right = max(box["x"] + box["w"] for box in boxes)
        x0 = max(0, int((min(left - 0.14, 0.10)) * width))
        x1 = min(width, int((max(right + 0.14, 0.90)) * width))
        y0 = max(0, int((min(box["y"] for box in boxes) - 0.025) * height))
        y1 = min(height, int((max(box["y"] + box["h"] for box in boxes) + 0.025) * height))
        if x1 - x0 < 20 or y1 - y0 < 12:
            return []
        output_path.parent.mkdir(parents=True, exist_ok=True)
        image.crop((x0, y0, x1, y1)).save(output_path)
    return boxes


def build_queue(root: Path, book: int = 1) -> dict[str, Any]:
    root = Path(root)
    slug = book_slug(normalize_book(book))
    audit_path = root / "manifests" / "audits" / f"{slug}-hir-pua-puv-cross-audit.json"
    if not audit_path.is_file():
        raise SystemExit(f"No existe la auditoría cruzada: {audit_path}")
    audit = json.loads(audit_path.read_text(encoding="utf-8"))
    cases = [
        case
        for case in audit.get("cases") or []
        if case.get("classification") == "unreported_variant"
    ]
    queue: list[dict[str, Any]] = []
    categories: Counter[str] = Counter()
    priorities: Counter[str] = Counter()
    crop_count = 0
    for case in cases:
        category, priority = _classification(case)
        categories[category] += 1
        priorities[priority] += 1
        case_id = str(case.get("case_id") or "")
        crop_dir = root / "data" / "crops" / slug / "ocr_review" / case_id
        crops: list[dict[str, Any]] = []
        for source_id, pages, excerpt_key in (
            ("HIR", case.get("hir_pages") or [], "hir_excerpt"),
            ("PUA", case.get("pua_pages") or [], "pua_excerpt"),
        ):
            excerpt = str(case.get(excerpt_key) or "")
            found_on_page = False
            for raw_page in pages:
                try:
                    page = int(raw_page)
                except (TypeError, ValueError):
                    continue
                crop_path = crop_dir / f"{source_id}-P{page:04d}.png"
                boxes = _crop_for_page(root, source_id, page, excerpt, crop_path)
                if boxes:
                    crop_count += 1
                    crops.append(
                        {
                            "source_id": source_id,
                            "pdf_page": page,
                            "crop_file": crop_path.relative_to(root).as_posix(),
                            "boxes": boxes,
                        }
                    )
                    found_on_page = True
                    break
            if not found_on_page and pages:
                # Sin recorte localizable: conservar referencia a la página.
                for raw_page in pages:
                    try:
                        page = int(raw_page)
                    except (TypeError, ValueError):
                        continue
                    crops.append(
                        {
                            "source_id": source_id,
                            "pdf_page": page,
                            "crop_file": None,
                            "boxes": [],
                        }
                    )
        entry = {
            "case_id": case_id,
            "book": normalize_book(book),
            "category": category,
            "priority": priority,
            "review_status": "needs_review",
            "human_reviewed": False,
            "chapter": case.get("chapter"),
            "passage_id": case.get("passage_id"),
            "relation": case.get("relation"),
            "hir_tokens": case.get("hir_tokens") or [],
            "pua_tokens": case.get("pua_tokens") or [],
            "hir_excerpt": case.get("hir_excerpt"),
            "pua_excerpt": case.get("pua_excerpt"),
            "hir_pages": case.get("hir_pages") or [],
            "pua_pages": case.get("pua_pages") or [],
            "flags": case.get("flags") or [],
            "crops": crops,
            "decision": None,
        }
        queue.append(entry)
    queue.sort(key=lambda item: ({"P1": 0, "P2": 1, "P3": 2}.get(item["priority"], 9), item["case_id"]))
    review_dir = root / "data" / "reviews" / slug
    review_dir.mkdir(parents=True, exist_ok=True)
    queue_path = review_dir / "ocr_review_cases.jsonl"
    queue_path.write_text(
        "".join(json.dumps(item, ensure_ascii=False) + "\n" for item in queue),
        encoding="utf-8",
        newline="\n",
    )
    summary = {
        "kind": "ocr_review_queue",
        "book": normalize_book(book),
        "slug": slug,
        "source_audit": audit_path.relative_to(root).as_posix(),
        "status": "machine_prepared_pending_review",
        "human_reviewed": False,
        "totals": {
            "cases": len(queue),
            "categories": dict(sorted(categories.items())),
            "priorities": dict(sorted(priorities.items())),
            "crops": crop_count,
        },
        "cases": queue,
        "notes": [
            "Cola mecánica de revisión visual; no corrige ni modifica originales.",
            "Los recortes se generan en data/crops/ y la cola completa en data/reviews/ (ignorados por Git).",
            "Este resumen versionado conserva la trazabilidad de categorías y prioridades.",
        ],
    }
    manifest_path = root / "manifests" / "audits" / f"{slug}-ocr-review.json"
    manifest_path.parent.mkdir(parents=True, exist_ok=True)
    manifest_path.write_text(
        json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n"
    )
    print(
        f"Cola OCR {slug}: {len(queue)} casos; categorías {dict(sorted(categories.items()))}; "
        f"prioridades {dict(sorted(priorities.items()))}; recortes {crop_count}"
    )
    print(f"Cola local: {queue_path}")
    print(f"Resumen: {manifest_path}")
    return summary


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--book", type=int, default=1)
    args = parser.parse_args()
    build_queue(ROOT, args.book)


if __name__ == "__main__":
    main()
