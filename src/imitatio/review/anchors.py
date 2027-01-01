"""Cola local de propuestas de anclaje PUV y decisiones de revisión.

Lee `data/reviews/book-0N/variant_anchor_proposals.jsonl` (generada por
`scripts/build_variant_anchor_proposals.py`) y mantiene decisiones append-only
en `variant_anchor_decisions.jsonl`. No modifica variantes ni originales.
"""

from __future__ import annotations

from datetime import datetime, timezone
import json
from pathlib import Path
import threading
from typing import Any
from uuid import uuid4

from imitatio.alignment.apparatus import build_pua_verse_index
from imitatio.core.books import book_slug, normalize_book

ALLOWED_ANCHOR_DECISIONS = ("accept", "reject", "defer", "note")
_DECISION_LOCK = threading.Lock()


def proposals_path(root: Path, book: int = 1) -> Path:
    return Path(root) / "data" / "reviews" / book_slug(book) / "variant_anchor_proposals.jsonl"


def decisions_path(root: Path, book: int = 1) -> Path:
    return Path(root) / "data" / "reviews" / book_slug(book) / "variant_anchor_decisions.jsonl"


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


def _image_url(root: Path, source_id: str, pdf_page: int | None) -> str | None:
    if not pdf_page:
        return None
    for dpi in ("300dpi", "150dpi"):
        rel = (
            Path(root)
            / "data"
            / "images"
            / source_id
            / dpi
            / f"page-{int(pdf_page):04d}.png"
        )
        if rel.is_file():
            return f"/media/page/{source_id}/{int(pdf_page)}"
    return None


def _pua_pages_for_verse(
    root: Path,
    book: int,
    chapter: int | None,
    verse: int | None,
    cache: dict[int, dict[int, dict[str, Any]]],
) -> list[int]:
    if chapter is None or verse is None:
        return []
    chapter_number = int(chapter)
    if chapter_number not in cache:
        index = build_pua_verse_index(root, chapter_number, book=book)
        cache[chapter_number] = index.get("by_verse") or {}
    chunk = cache[chapter_number].get(int(verse))
    return [int(page) for page in (chunk.get("pages") or [])] if chunk else []


def _latest_decisions(root: Path, book: int) -> dict[str, dict[str, Any]]:
    decisions: dict[str, dict[str, Any]] = {}
    for row in _read_jsonl(decisions_path(root, book)):
        proposal_id = str(row.get("proposal_id") or "")
        if proposal_id:
            decisions[proposal_id] = row
    return decisions


def list_anchor_proposals(root: Path, book: int = 1) -> list[dict[str, Any]]:
    root = Path(root)
    resolved_book = normalize_book(book)
    rows = _read_jsonl(proposals_path(root, resolved_book))
    latest = _latest_decisions(root, resolved_book)
    verse_cache: dict[int, dict[int, dict[str, Any]]] = {}
    out: list[dict[str, Any]] = []
    for item in rows:
        enriched = dict(item)
        proposal = enriched.get("proposal") or {}
        reference = enriched.get("mechanical_reference") or {}
        chapter = proposal.get("proposed_chapter") or reference.get("chapter")
        verse = proposal.get("proposed_verse")
        locator = enriched.get("locator") or {}
        links: list[dict[str, Any]] = []
        puv_page = locator.get("pdf_page")
        if puv_page:
            links.append(
                {
                    "source_id": "PUV",
                    "label": f"PUV PDF {int(puv_page)}",
                    "pdf_page": int(puv_page),
                    "printed_page": locator.get("printed_page"),
                    "image_url": _image_url(root, "PUV", int(puv_page)),
                }
            )
        for page in _pua_pages_for_verse(
            root, resolved_book, chapter, verse, verse_cache
        ):
            links.append(
                {
                    "source_id": "PUA",
                    "label": f"PUA PDF {page}",
                    "pdf_page": page,
                    "printed_page": None,
                    "image_url": _image_url(root, "PUA", page),
                }
            )
        enriched["page_links"] = links
        proposal_id = str(enriched.get("proposal_id") or "")
        decision = latest.get(proposal_id)
        enriched["decision"] = (
            {
                "decision_id": decision.get("decision_id"),
                "action": decision.get("action"),
                "note": decision.get("note"),
                "reviewer": decision.get("reviewer"),
                "created_at": decision.get("created_at"),
            }
            if decision
            else None
        )
        out.append(enriched)
    return out


def record_anchor_decision(
    root: Path, book: int, proposal_id: str, payload: dict[str, Any]
) -> dict[str, Any]:
    root = Path(root)
    resolved_book = normalize_book(book)
    proposal_id = str(proposal_id or "").strip()
    if not proposal_id:
        raise ValueError("Propuesta vacía")
    proposals = {
        str(item.get("proposal_id")): item
        for item in _read_jsonl(proposals_path(root, resolved_book))
    }
    proposal = proposals.get(proposal_id)
    if proposal is None:
        raise ValueError("Propuesta desconocida")
    if not isinstance(payload, dict):
        raise ValueError("Decisión inválida")
    action = str(payload.get("action") or "").strip()
    if action not in ALLOWED_ANCHOR_DECISIONS:
        raise ValueError(f"Acción de anclaje no permitida: {action!r}")
    note = str(payload.get("note") or "").strip()
    if action == "note" and not note:
        raise ValueError("La acción note requiere texto")
    decision = {
        "decision_id": f"AD-{uuid4().hex[:12]}",
        "created_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "book": resolved_book,
        "proposal_id": proposal_id,
        "variant_id": proposal.get("variant_id"),
        "action": action,
        "note": note[:2000],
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
