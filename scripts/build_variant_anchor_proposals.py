"""Exporta propuestas de anclaje PUV a una cola de revisión (sin API).

Lee un run de `scripts/locate_unanchored_variants.py` y genera:
- `data/reviews/book-0N/variant_anchor_proposals.jsonl` (cola local, ignorada);
- `manifests/audits/book-0N-variant-anchor-proposals.json` (resumen versionado
  sin textos completos ni evidencia extensa).

No modifica variantes, fragmentos ni originales. Las propuestas quedan
`pending_verification` / `needs_review`; las banderas de prioridad son
mecánicas y no sustituyen la revisión humana.
"""

from __future__ import annotations

import argparse
from collections import Counter
from datetime import datetime, timezone
import json
from pathlib import Path
import sys
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from imitatio.core.books import book_slug, normalize_book  # noqa: E402


def _read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def build_proposals(
    root: Path, book: int, run_id: str, *, suffix: str = ""
) -> dict[str, Any]:
    root = Path(root)
    resolved_book = normalize_book(book)
    slug = book_slug(resolved_book)
    run_dir = root / "data" / "ocr-experiments" / run_id
    manifest_path = run_dir / "manifest.json"
    if not manifest_path.is_file():
        raise SystemExit(f"No existe el manifiesto del run: {manifest_path}")
    manifest = _read_json(manifest_path)
    results = manifest.get("results") or []
    proposals: list[dict[str, Any]] = []
    for result in results:
        variant_id = str(result.get("variant_id") or "")
        if not variant_id:
            continue
        request_path = run_dir / "requests" / f"{variant_id}.json"
        request = _read_json(request_path) if request_path.is_file() else {}
        variant = (request.get("payload") or {}).get("variant") or {}
        reference = variant.get("apparatus_reference") or {}
        parsed = result.get("parsed") or {}
        validation = result.get("validation") or {}
        status = str(parsed.get("status") or "missing")
        confidence = str(parsed.get("confidence") or "low")
        literal = bool(validation.get("matched_text_literal_in_verse"))
        overlap = list(validation.get("overlap_with_variant_terms") or [])
        changed = (
            parsed.get("proposed_chapter") != reference.get("chapter")
            or parsed.get("proposed_verse") != reference.get("verse")
        )
        flags: list[str] = []
        if status != "located":
            flags.append("not_found")
        if status == "located" and not literal:
            flags.append("quote_not_literal")
        if status == "located" and not overlap:
            flags.append("no_lexical_overlap")
        if status == "located" and changed:
            flags.append("changed_reference")
        if status == "located" and confidence != "high":
            flags.append("confidence_not_high")
        if status != "located" or (status == "located" and (not literal or not overlap)):
            priority = "P1"
        elif changed or confidence != "high":
            priority = "P2"
        else:
            priority = "P3"
        proposals.append(
            {
                "proposal_id": f"ANCHOR-{slug.upper()}-{variant_id}",
                "book": resolved_book,
                "variant_id": variant_id,
                "status": "pending_verification" if status == "located" else "unresolved",
                "review_status": "needs_review",
                "human_reviewed": False,
                "priority": priority,
                "flags": flags,
                "automated_anchor_status": variant.get("automated_anchor_status"),
                "locator": {
                    "pdf_page": (variant.get("apparatus_locator") or {}).get("pdf_page"),
                    "printed_page": (variant.get("apparatus_locator") or {}).get("printed_page"),
                    "entry_number": (variant.get("apparatus_locator") or {}).get("entry_number"),
                },
                "mechanical_reference": {
                    "chapter": reference.get("chapter"),
                    "kind": reference.get("kind"),
                    "verse": reference.get("verse"),
                    "inferred": reference.get("inferred"),
                },
                "proposal": {
                    "status": status,
                    "proposed_chapter": parsed.get("proposed_chapter"),
                    "proposed_verse": parsed.get("proposed_verse"),
                    "proposed_passage_id": parsed.get("proposed_passage_id"),
                    "matched_text": parsed.get("matched_text"),
                    "confidence": confidence,
                },
                "validation": {
                    "verse_found": bool(validation.get("verse_found")),
                    "proposed_passage_matches_context": bool(
                        validation.get("proposed_passage_matches_context")
                    ),
                    "matched_text_literal_in_verse": literal,
                    "matched_text_in_verse_normalized": bool(
                        validation.get("matched_text_in_verse_normalized")
                    ),
                    "overlap_with_variant_terms": overlap,
                },
                "source_run_id": run_id,
                "evidence_excerpt": str(parsed.get("evidence") or "")[:600],
                "notes": list(parsed.get("notes") or []),
            }
        )
    priority_counts = Counter(item["priority"] for item in proposals)
    flag_counts = Counter(flag for item in proposals for flag in item["flags"])
    summary = {
        "kind": "puv_variant_anchor_proposals",
        "book": resolved_book,
        "slug": slug,
        "source_run_id": run_id,
        "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "status": "machine_proposals_pending_review",
        "human_reviewed": False,
        "totals": {
            "proposals": len(proposals),
            "located": sum(1 for item in proposals if item["proposal"]["status"] == "located"),
            "not_found": sum(1 for item in proposals if item["proposal"]["status"] != "located"),
            "priority": dict(sorted(priority_counts.items())),
            "flags": dict(sorted(flag_counts.items())),
        },
        "proposals": [
            {key: value for key, value in item.items() if key not in {"evidence_excerpt", "notes"}}
            for item in proposals
        ],
        "notes": [
            "Propuestas mecánicas de anclaje; no modifican los originales ni se declaran revisadas.",
            "P1: no localizada, cita no literal o sin solapamiento léxico con la variante.",
            "P2: referencia mecánica distinta o confianza no alta.",
            "P3: localizada, literal, con solapamiento y misma referencia mecánica; sigue pendiente de revisión.",
        ],
    }
    data_dir = root / "data" / "reviews" / slug
    data_dir.mkdir(parents=True, exist_ok=True)
    clean_suffix = "".join(ch for ch in suffix.strip().lower() if ch.isalnum() or ch in "-_")
    proposals_name = "variant_anchor_proposals" + (f"_{clean_suffix}" if clean_suffix else "") + ".jsonl"
    proposals_path = data_dir / proposals_name
    proposals_path.write_text(
        "".join(json.dumps(item, ensure_ascii=False) + "\n" for item in proposals),
        encoding="utf-8",
        newline="\n",
    )
    manifest_name = f"{slug}-variant-anchor-proposals" + (f"-{clean_suffix}" if clean_suffix else "") + ".json"
    manifest_out = root / "manifests" / "audits" / manifest_name
    manifest_out.parent.mkdir(parents=True, exist_ok=True)
    manifest_out.write_text(
        json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n"
    )
    print(f"Propuestas: {len(proposals)} — prioridades {dict(sorted(priority_counts.items()))}")
    print(f"Banderas: {dict(sorted(flag_counts.items()))}")
    print(f"Cola local: {proposals_path}")
    print(f"Resumen versionado: {manifest_out}")
    return summary


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--book", type=int, default=1)
    parser.add_argument("--run-id", required=True)
    parser.add_argument("--suffix", default="", help="Sufijo opcional para no sobrescribir la cola principal.")
    args = parser.parse_args()
    build_proposals(ROOT, args.book, args.run_id, suffix=args.suffix)


if __name__ == "__main__":
    main()
