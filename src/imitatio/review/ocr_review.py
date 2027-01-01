"""Capa local de revisión OCR palabra a palabra (cola y decisiones).

Lee `data/reviews/book-0N/ocr_review_cases.jsonl` y guarda decisiones
append-only en `ocr_review_decisions.jsonl`. No modifica textos ni originales.
"""

from __future__ import annotations

from datetime import datetime, timezone
import json
from pathlib import Path
import threading
from typing import Any
from uuid import uuid4

from imitatio.core.books import book_slug, normalize_book

OCR_REVIEW_CATEGORIES = (
    "ocr_error_hir",
    "ocr_error_pua",
    "orthographic_edition",
    "variant_puv",
    "hir_external_reading",
    "puyol_specific_reading",
    "alignment_artifact",
    "no_change",
    "unresolved",
)
_DECISION_LOCK = threading.Lock()


def cases_path(root: Path, book: int = 1) -> Path:
    return Path(root) / "data" / "reviews" / book_slug(book) / "ocr_review_cases.jsonl"


def decisions_path(root: Path, book: int = 1) -> Path:
    return Path(root) / "data" / "reviews" / book_slug(book) / "ocr_review_decisions.jsonl"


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


def list_ocr_review_cases(root: Path, book: int = 1) -> list[dict[str, Any]]:
    root = Path(root)
    resolved_book = normalize_book(book)
    latest: dict[str, dict[str, Any]] = {}
    for row in _read_jsonl(decisions_path(root, resolved_book)):
        case_id = str(row.get("case_id") or "")
        if case_id:
            latest[case_id] = row
    out: list[dict[str, Any]] = []
    for item in _read_jsonl(cases_path(root, resolved_book)):
        enriched = dict(item)
        case_id = str(enriched.get("case_id") or "")
        decision = latest.get(case_id)
        enriched["decision"] = (
            {
                "decision_id": decision.get("decision_id"),
                "category": decision.get("category"),
                "corrected_text": decision.get("corrected_text"),
                "note": decision.get("note"),
                "evidence_refs": decision.get("evidence_refs") or [],
                "reviewer": decision.get("reviewer"),
                "created_at": decision.get("created_at"),
            }
            if decision
            else None
        )
        out.append(enriched)
    return out


def record_ocr_review_decision(
    root: Path, book: int, case_id: str, payload: dict[str, Any]
) -> dict[str, Any]:
    root = Path(root)
    resolved_book = normalize_book(book)
    case_id = str(case_id or "").strip()
    if not case_id:
        raise ValueError("Caso vacío")
    cases = {
        str(item.get("case_id")): item
        for item in _read_jsonl(cases_path(root, resolved_book))
    }
    case = cases.get(case_id)
    if case is None:
        raise ValueError("Caso desconocido")
    if not isinstance(payload, dict):
        raise ValueError("Decisión inválida")
    category = str(payload.get("category") or "").strip()
    if category not in OCR_REVIEW_CATEGORIES:
        raise ValueError(f"Categoría OCR no permitida: {category!r}")
    note = str(payload.get("note") or "").strip()
    corrected = payload.get("corrected_text")
    if corrected is not None:
        corrected = str(corrected)
    if category in {"ocr_error_hir", "ocr_error_pua"} and not (corrected or "").strip():
        raise ValueError("Una corrección OCR exige corrected_text")
    evidence_refs = payload.get("evidence_refs") or []
    if not isinstance(evidence_refs, list):
        raise ValueError("evidence_refs debe ser una lista")
    decision = {
        "decision_id": f"OR-{uuid4().hex[:12]}",
        "created_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "book": resolved_book,
        "case_id": case_id,
        "category": category,
        "corrected_text": corrected,
        "note": note[:2000],
        "evidence_refs": [str(item)[:300] for item in evidence_refs][:20],
        "reviewer": str(payload.get("reviewer") or "local")[:120],
        "review_status": "decision_recorded",
        "human_reviewed": False,
    }
    with _DECISION_LOCK:
        path = decisions_path(root, resolved_book)
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("a", encoding="utf-8", newline="\n") as handle:
            handle.write(json.dumps(decision, ensure_ascii=False) + "\n")
    return decision
