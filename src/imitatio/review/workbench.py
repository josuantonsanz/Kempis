"""Mesa de trabajo local del Libro I: texto editable + capa de cambios.

La interfaz local no modifica los artefactos originales (OCR, fragmentos,
variantes ni PDFs). Las ediciones, marcas de rol y reordenaciones se guardan
como eventos append-only en una capa de trabajo ignorada por Git:

    data/reviews/book-01/workbench_events.jsonl

Cada capítulo se sirve reconstruyendo el estado efectivo a partir de los datos
originales y de esos eventos. Todo es local, sin API y sin coste.
"""

from __future__ import annotations

import copy
from datetime import datetime, timezone
import json
from pathlib import Path
import threading
from typing import Any
from uuid import uuid4

from imitatio.extraction.variants import load_converted_variants
from imitatio.review.library import (
    _image_rel,
    _load_artifacts,
    get_book1_chapter,
    get_msk_info,
    page_image_path,
    resolve_runs,
)

WORKBENCH_REL = Path("data") / "reviews" / "book-01"
EVENTS_FILENAME = "workbench_events.jsonl"

ALLOWED_ROLES = ("main_text", "note", "page_number", "heading", "other", "excluded")
ALLOWED_ACTIONS = (
    "set_text",
    "set_role",
    "set_field",
    "set_witnesses",
    "set_review_status",
    "reorder",
    "restore",
)
REVIEW_STATUSES = (
    "unprocessed",
    "machine_processed",
    "machine_checked",
    "needs_review",
    "human_reviewed",
    "human_verified",
    "approved",
    "superseded",
    "disputed",
)

_EVENT_LOCK = threading.Lock()


def events_path(root: Path) -> Path:
    return Path(root) / WORKBENCH_REL / EVENTS_FILENAME


def chapter_prefix(chapter: int) -> str:
    return f"IC-B01-C{int(chapter):03d}"


def _page_links(root: Path, source_id: str, pages: list[int]) -> list[dict[str, Any]]:
    links: list[dict[str, Any]] = []
    for page in pages:
        image = page_image_path(root, source_id, int(page))
        links.append(
            {
                "pdf_page": int(page),
                "image_url": f"/media/page/{source_id}/{int(page)}" if image else None,
            }
        )
    return links


def _read_events(root: Path) -> list[dict[str, Any]]:
    path = events_path(root)
    if not path.is_file():
        return []
    events: list[dict[str, Any]] = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        try:
            event = json.loads(line)
        except json.JSONDecodeError:
            continue
        if isinstance(event, dict):
            events.append(event)
    return events


def _base_chapter(
    root: Path,
    chapter: int,
    run_ids: list[str] | None = None,
) -> dict[str, Any] | None:
    """Construye el capítulo base (sin eventos) a partir de los datos actuales."""
    root = Path(root)
    legacy = get_book1_chapter(root, chapter)
    if legacy is None:
        return None
    prefix = chapter_prefix(chapter)

    hir_fragments: list[dict[str, Any]] = []
    pua_fragments: list[dict[str, Any]] = []
    pua_page_numbers: list[int] = []
    for match in legacy.get("matches") or []:
        passage_id = str(match.get("passage_id"))
        hir_pages = [int(p) for p in (match.get("hir_pages") or [])]
        hir_fragments.append(
            {
                "id": f"HIR:{passage_id}",
                "target_type": "fragment",
                "source_id": "HIR",
                "kind": "hir_section",
                "passage_id": passage_id,
                "section_marker": match.get("section_marker"),
                "text": match.get("hir_text") or "",
                "original_text": match.get("hir_text") or "",
                "role": "main_text",
                "original_role": "main_text",
                "review_status": "needs_review",
                "pages": hir_pages,
                "page_links": _page_links(root, "HIR", hir_pages),
            }
        )
        for pua in match.get("pua_fragments") or []:
            seq = int(pua.get("seq") or 0)
            pages = [int(p) for p in (pua.get("pages") or [])]
            for page in pages:
                if page not in pua_page_numbers:
                    pua_page_numbers.append(page)
            pua_fragments.append(
                {
                    "id": f"PUA:{prefix}-S{seq:03d}",
                    "target_type": "fragment",
                    "source_id": "PUA",
                    "kind": "pua_fragment",
                    "passage_id": passage_id,
                    "seq": seq,
                    "verse": pua.get("verse"),
                    "section_marker": pua.get("section_marker"),
                    "text": pua.get("text") or "",
                    "original_text": pua.get("text") or "",
                    "role": "main_text",
                    "original_role": "main_text",
                    "review_status": "needs_review",
                    "pages": pages,
                    "page_links": _page_links(root, "PUA", pages),
                }
            )
    hir_fragments.sort(key=lambda item: item["id"])
    pua_fragments.sort(key=lambda item: item["seq"])

    notes: list[dict[str, Any]] = []
    for index, block in enumerate(legacy.get("hir_apparatus") or [], 1):
        pdf_page = block.get("pdf_page")
        pages = [int(pdf_page)] if pdf_page else []
        notes.append(
            {
                "id": f"NOTE:HIR:{prefix}-A{index:02d}",
                "target_type": "note",
                "source_id": "HIR",
                "kind": "hir_apparatus",
                "label": f"Aparato HIR PDF {pdf_page}" if pdf_page else "Aparato HIR",
                "text": block.get("text") or "",
                "original_text": block.get("text") or "",
                "role": "note",
                "original_role": "note",
                "review_status": "needs_review",
                "pages": pages,
                "page_links": _page_links(root, "HIR", pages),
            }
        )

    # Notas marginales/a pie de PUA de las páginas usadas por el capítulo.
    artifacts = _load_artifacts(root, resolve_runs(root, run_ids))
    for page_number in sorted(pua_page_numbers):
        entry = artifacts.get(("PUA", int(page_number)))
        if entry is None:
            continue
        artifact = entry.get("artifact") or {}
        image_url = (
            f"/media/page/PUA/{int(page_number)}"
            if _image_rel("PUA", int(page_number))
            else None
        )
        page_links = [
            {
                "pdf_page": int(page_number),
                "image_url": image_url,
            }
        ]
        for index, item in enumerate(artifact.get("marginalia") or [], 1):
            text = str(item.get("text") or "")
            if not text.strip():
                continue
            notes.append(
                {
                    "id": f"NOTE:PUA:{prefix}-P{int(page_number):04d}-M{index:02d}",
                    "target_type": "note",
                    "source_id": "PUA",
                    "kind": "pua_marginalia",
                    "label": (
                        f"Nota marginal PUA PDF {page_number}"
                        + (f" ({item.get('side')})" if item.get("side") else "")
                    ),
                    "text": text,
                    "original_text": text,
                    "side": item.get("side"),
                    "anchor": item.get("anchor"),
                    "role": "note",
                    "original_role": "note",
                    "review_status": "needs_review",
                    "pages": [int(page_number)],
                    "page_links": page_links,
                }
            )
        for index, item in enumerate(artifact.get("footnotes") or [], 1):
            text = str(item.get("text") or "")
            if not text.strip():
                continue
            notes.append(
                {
                    "id": f"NOTE:PUA:{prefix}-P{int(page_number):04d}-F{index:02d}",
                    "target_type": "note",
                    "source_id": "PUA",
                    "kind": "pua_footnote",
                    "label": (
                        f"Nota a pie PUA PDF {page_number}"
                        + (f" · {item.get('label')}" if item.get("label") else "")
                    ),
                    "text": text,
                    "original_text": text,
                    "footnote_label": item.get("label"),
                    "role": "note",
                    "original_role": "note",
                    "review_status": "needs_review",
                    "pages": [int(page_number)],
                    "page_links": page_links,
                }
            )

    variants = _base_variants(root, prefix)
    msk_info = get_msk_info(root)
    msk_chapter = next(
        (
            ch
            for ch in msk_info.get("chapters") or []
            if int(ch.get("chapter") or 0) == int(chapter)
        ),
        None,
    )
    return {
        "chapter": int(chapter),
        "prefix": prefix,
        "hir_title": legacy.get("hir_title"),
        "pua_title": legacy.get("pua_title"),
        "status": legacy.get("status") or "machine_prepared_pending_review",
        "human_reviewed": False,
        "hir_fragments": hir_fragments,
        "pua_fragments": pua_fragments,
        "notes": notes,
        "variants": variants,
        "msk_chapter": msk_chapter,
        "msk_start_page": (
            int(msk_chapter.get("pdf_page"))
            if msk_chapter and msk_chapter.get("pdf_page")
            else None
        ),
    }


def list_witness_catalog(root: Path) -> list[dict[str, Any]]:
    """Catálogo local de testigos de Puyol para los selectores de la interfaz."""
    path = Path(root) / "config" / "witnesses.yaml"
    if not path.is_file():
        return []
    try:
        import yaml

        config = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    except Exception:
        return []
    out: list[dict[str, Any]] = []
    for witness in config.get("witnesses") or []:
        if not isinstance(witness, dict):
            continue
        sigla = witness.get("puyol_sigla") or []
        siglum = witness.get("puyol_siglum") or (sigla[0] if sigla else None)
        out.append(
            {
                "witness_id": str(witness.get("witness_id") or ""),
                "siglum": str(siglum) if siglum else None,
                "sigla": [str(item) for item in sigla],
                "name": witness.get("abbreviated_name"),
                "editorial_name": witness.get("editorial_name"),
                "status": witness.get("status"),
            }
        )
    out.sort(key=lambda item: (str(item.get("siglum") or ""), str(item.get("witness_id") or "")))
    return out


def _witness_labels(root: Path) -> dict[str, str]:
    labels: dict[str, str] = {}
    for item in list_witness_catalog(root):
        wid = item.get("witness_id")
        if wid:
            labels[wid] = str(item.get("siglum") or wid)
    return labels


def _base_variants(root: Path, prefix: str) -> list[dict[str, Any]]:
    bundle = load_converted_variants(Path(root) / "data" / "variants" / "book-01")
    commentaries = bundle.get("commentaries") or {}
    attestations = bundle.get("attestations") or {}
    labels_by_reading: dict[str, list[str]] = {}
    for attestation in attestations.values():
        reading_id = str(attestation.get("reading_id") or "")
        label = (
            attestation.get("collective_expression")
            or attestation.get("siglum")
            or attestation.get("witness_id")
        )
        if reading_id and label and label not in labels_by_reading.setdefault(reading_id, []):
            labels_by_reading[reading_id].append(str(label))

    out: list[dict[str, Any]] = []
    for variant in bundle.get("variants") or []:
        passage_id = str(variant.get("passage_id") or "")
        if not passage_id.startswith(prefix + "-"):
            continue
        locator = variant.get("apparatus_locator") or {}
        pdf_page = locator.get("pdf_page")
        pages = [int(pdf_page)] if pdf_page else []
        readings: list[dict[str, Any]] = []
        for reading in variant.get("readings") or []:
            reading_id = reading.get("reading_id")
            text = reading.get("text")
            readings.append(
                {
                    "reading_id": reading_id,
                    "text": text,
                    "original_text": text,
                    "is_base_reading": bool(reading.get("is_base_reading")),
                    "witness_ids_explicit": list(reading.get("witness_ids_explicit") or []),
                    "original_witness_ids_explicit": list(reading.get("witness_ids_explicit") or []),
                    "collective_expressions": list(reading.get("collective_expressions") or []),
                    "attribution_labels": labels_by_reading.get(str(reading_id), []),
                    "original_attribution_labels": labels_by_reading.get(str(reading_id), []),
                }
            )
        commentary_items = []
        for commentary_id in variant.get("commentary_ids") or []:
            commentary = commentaries.get(commentary_id)
            if commentary:
                commentary_items.append(
                    {
                        "commentary_id": commentary_id,
                        "kind": commentary.get("kind"),
                        "text": commentary.get("text"),
                    }
                )
        out.append(
            {
                "id": str(variant.get("variant_id")),
                "variant_id": str(variant.get("variant_id")),
                "target_type": "variant",
                "source_id": "PUV",
                "passage_id": passage_id,
                "locator": locator,
                "pdf_page": int(pdf_page) if pdf_page else None,
                "printed_page": locator.get("printed_page"),
                "entry_number": locator.get("entry_number"),
                "base_text": (variant.get("base_reading") or {}).get("text") or "",
                "original_base_text": (variant.get("base_reading") or {}).get("text") or "",
                "categories": list(variant.get("categories") or []),
                "readings": readings,
                "commentaries": commentary_items,
                "notes": list(variant.get("notes") or []),
                "review_status": variant.get("review_status") or "needs_review",
                "original_review_status": variant.get("review_status") or "needs_review",
                "pages": pages,
                "page_links": _page_links(root, "PUV", pages),
            }
        )
    out.sort(
        key=lambda item: (
            str(item.get("passage_id") or ""),
            int(item.get("pdf_page") or 0),
            str(item.get("variant_id") or ""),
        )
    )
    return out


def _chapter_events(events: list[dict[str, Any]], chapter: int) -> list[dict[str, Any]]:
    return [event for event in events if int(event.get("chapter") or 0) == int(chapter)]


def _apply_events(
    base: dict[str, Any],
    events: list[dict[str, Any]],
    witness_labels: dict[str, str] | None = None,
) -> dict[str, Any]:
    witness_labels = witness_labels or {}
    text_overrides: dict[str, str] = {}
    role_overrides: dict[str, str] = {}
    status_overrides: dict[str, str] = {}
    field_overrides: dict[str, dict[str, str]] = {}
    witness_overrides: dict[str, dict[str, list[str]]] = {}
    orders: dict[str, list[str]] = {}

    for event in events:
        action = str(event.get("action") or "")
        target_type = str(event.get("target_type") or "")
        target_id = str(event.get("target_id") or "")
        if action == "set_text":
            text_overrides[target_id] = str(event.get("value") or "")
        elif action == "set_role":
            role_overrides[target_id] = str(event.get("value") or "")
        elif action == "set_review_status":
            status_overrides[target_id] = str(event.get("value") or "")
        elif action == "set_field":
            field = str(event.get("field") or "")
            if target_type == "variant" and field:
                field_overrides.setdefault(target_id, {})[field] = str(event.get("value") or "")
        elif action == "set_witnesses":
            field = str(event.get("field") or "")
            value = event.get("value")
            if target_type == "variant" and field.startswith("reading:") and isinstance(value, list):
                reading_id = field[len("reading:") :]
                witness_overrides.setdefault(target_id, {})[reading_id] = [str(item) for item in value]
        elif action == "reorder":
            value = event.get("value")
            if isinstance(value, list):
                orders[target_id] = [str(item) for item in value]
        elif action == "restore":
            text_overrides.pop(target_id, None)
            role_overrides.pop(target_id, None)
            status_overrides.pop(target_id, None)
            field_overrides.pop(target_id, None)
            witness_overrides.pop(target_id, None)

    result = copy.deepcopy(base)

    def finalize_item(item: dict[str, Any]) -> dict[str, Any]:
        target_id = str(item.get("id"))
        base_role = item.get("original_role", "note" if item.get("target_type") == "note" else "main_text")
        text = text_overrides.get(str(target_id), item.get("original_text", item.get("text", "")))
        role = role_overrides.get(str(target_id), base_role)
        review_status = status_overrides.get(str(target_id), item.get("original_review_status", "needs_review"))
        edited_fields: list[str] = []
        if str(target_id) in text_overrides:
            edited_fields.append("text")
        if str(target_id) in role_overrides and role != base_role:
            edited_fields.append("role")
        if str(target_id) in status_overrides and review_status != item.get("original_review_status", "needs_review"):
            edited_fields.append("review_status")
        item["text"] = text
        item["original_text"] = item.get("original_text", text)
        item["role"] = role
        item["original_role"] = base_role
        item["review_status"] = review_status
        item["original_review_status"] = item.get("original_review_status", "needs_review")
        item["edited_fields"] = edited_fields
        item["edited"] = bool(edited_fields)
        item["is_main_text"] = role == "main_text"
        return item

    for key in ("hir_fragments", "pua_fragments", "notes"):
        group_id = {
            "hir_fragments": "hir",
            "pua_fragments": "pua",
            "notes": "notes",
        }[key] + ":" + base["prefix"]
        items = [finalize_item(item) for item in result.get(key) or []]
        order = orders.get(group_id)
        if order:
            index = {str(item["id"]): item for item in items}
            ordered = [index[item_id] for item_id in order if item_id in index]
            ordered_ids = {str(item["id"]) for item in ordered}
            ordered.extend(item for item in items if str(item["id"]) not in ordered_ids)
            items = ordered
        result[key] = items

    variant_items: list[dict[str, Any]] = []
    for item in result.get("variants") or []:
        target_id = str(item.get("variant_id"))
        overrides = field_overrides.get(target_id, {})
        witness_for_variant = witness_overrides.get(target_id, {})
        edited_fields: list[str] = []
        if "base_text" in overrides:
            item["base_text"] = overrides["base_text"]
            edited_fields.append("base_text")
        for reading in item.get("readings") or []:
            reading_id = str(reading.get("reading_id"))
            field = f"reading:{reading_id}"
            if field in overrides:
                reading["text"] = overrides[field]
                edited_fields.append(field)
            if reading_id in witness_for_variant:
                witness_ids = list(witness_for_variant[reading_id])
                reading["witness_ids_explicit"] = witness_ids
                reading["attribution_labels"] = [
                    witness_labels.get(witness_id, witness_id) for witness_id in witness_ids
                ]
                edited_fields.append(f"witnesses:{reading_id}")
            reading["edited"] = field in overrides or reading_id in witness_for_variant
        review_status = status_overrides.get(target_id, item.get("original_review_status", "needs_review"))
        if target_id in status_overrides and review_status != item.get("original_review_status", "needs_review"):
            edited_fields.append("review_status")
        item["review_status"] = review_status
        item["edited_fields"] = edited_fields
        item["edited"] = bool(edited_fields)
        variant_items.append(item)
    group_id = "variants:" + base["prefix"]
    order = orders.get(group_id)
    if order:
        index = {str(item["variant_id"]): item for item in variant_items}
        ordered = [index[item_id] for item_id in order if item_id in index]
        ordered_ids = {str(item["variant_id"]) for item in ordered}
        ordered.extend(item for item in variant_items if str(item["variant_id"]) not in ordered_ids)
        variant_items = ordered
    result["variants"] = variant_items
    return result


def build_workbench_chapter(
    root: Path,
    chapter: int,
    run_ids: list[str] | None = None,
) -> dict[str, Any] | None:
    """Devuelve el capítulo con el estado efectivo de la capa de trabajo local."""
    root = Path(root)
    base = _base_chapter(root, chapter, run_ids)
    if base is None:
        return None
    events = _chapter_events(_read_events(root), int(chapter))
    chapter_data = _apply_events(base, events, _witness_labels(root))
    chapter_data["editing"] = {
        "working_layer": True,
        "originals_untouched": True,
        "events_file": (WORKBENCH_REL / EVENTS_FILENAME).as_posix(),
        "events_count": len(events),
        "last_event_at": events[-1].get("created_at") if events else None,
        "note": (
            "Las ediciones, marcas de rol y reordenaciones se guardan solo en "
            "la capa local de trabajo; los artefactos originales no se modifican."
        ),
    }
    chapter_data["counts"] = {
        "hir_fragments": len(chapter_data["hir_fragments"]),
        "pua_fragments": len(chapter_data["pua_fragments"]),
        "notes": len(chapter_data["notes"]),
        "variants": len(chapter_data["variants"]),
        "edited": sum(
            1
            for key in ("hir_fragments", "pua_fragments", "notes", "variants")
            for item in chapter_data.get(key) or []
            if item.get("edited")
        ),
    }
    return chapter_data


def _ids_for_group(base: dict[str, Any], group_id: str) -> list[str]:
    if group_id == "hir:" + base["prefix"]:
        return [str(item["id"]) for item in base.get("hir_fragments") or []]
    if group_id == "pua:" + base["prefix"]:
        return [str(item["id"]) for item in base.get("pua_fragments") or []]
    if group_id == "notes:" + base["prefix"]:
        return [str(item["id"]) for item in base.get("notes") or []]
    if group_id == "variants:" + base["prefix"]:
        return [str(item["variant_id"]) for item in base.get("variants") or []]
    return []


def _validate_event(base: dict[str, Any], event: dict[str, Any], root: Path) -> None:
    action = str(event.get("action") or "")
    target_type = str(event.get("target_type") or "")
    target_id = str(event.get("target_id") or "")
    if action not in ALLOWED_ACTIONS:
        raise ValueError(f"Acción no permitida: {action!r}")
    if target_type not in {"fragment", "note", "variant", "order"}:
        raise ValueError(f"Tipo de destino no permitido: {target_type!r}")

    fragment_ids = {str(item["id"]) for item in base.get("hir_fragments") or []} | {
        str(item["id"]) for item in base.get("pua_fragments") or []
    }
    note_ids = {str(item["id"]) for item in base.get("notes") or []}
    variant_ids = {str(item["variant_id"]) for item in base.get("variants") or []}

    if target_type == "order":
        if action != "reorder":
            raise ValueError("El tipo order solo admite reorder")
        group_ids = _ids_for_group(base, target_id)
        if not group_ids:
            raise ValueError("Grupo de orden desconocido")
        value = event.get("value")
        if not isinstance(value, list):
            raise ValueError("El orden debe ser una lista")
        ordered_ids = [str(item) for item in value]
        if len(ordered_ids) != len(set(ordered_ids)):
            raise ValueError("El orden debe ser una lista sin duplicados")
        if len(ordered_ids) != len(group_ids) or set(ordered_ids) != set(group_ids):
            raise ValueError("El nuevo orden no coincide con los elementos del grupo")
        return

    if target_type == "fragment" and target_id not in fragment_ids:
        raise ValueError("Fragmento desconocido")
    if target_type == "note" and target_id not in note_ids:
        raise ValueError("Nota desconocida")
    if target_type == "variant" and target_id not in variant_ids:
        raise ValueError("Variante desconocida")

    if action == "set_text":
        if target_type == "variant":
            raise ValueError("Las variantes se editan con set_field")
        if not isinstance(event.get("value"), str):
            raise ValueError("set_text requiere texto")
        return
    if action == "set_role":
        if target_type == "variant":
            raise ValueError("Las variantes no tienen rol de texto")
        if str(event.get("value") or "") not in ALLOWED_ROLES:
            raise ValueError("Rol no permitido")
        return
    if action == "set_field":
        if target_type != "variant":
            raise ValueError("set_field solo se aplica a variantes")
        field = str(event.get("field") or "")
        variant = next(
            item for item in base.get("variants") or [] if str(item["variant_id"]) == target_id
        )
        allowed_fields = {"base_text"} | {
            f"reading:{reading.get('reading_id')}" for reading in variant.get("readings") or []
        }
        if field not in allowed_fields:
            raise ValueError("Campo de variante no permitido")
        if not isinstance(event.get("value"), str):
            raise ValueError("set_field requiere texto")
        return
    if action == "set_witnesses":
        if target_type != "variant":
            raise ValueError("set_witnesses solo se aplica a variantes")
        field = str(event.get("field") or "")
        variant = next(
            item for item in base.get("variants") or [] if str(item["variant_id"]) == target_id
        )
        allowed_fields = {
            f"reading:{reading.get('reading_id')}" for reading in variant.get("readings") or []
        }
        if field not in allowed_fields:
            raise ValueError("Lectura de variante no permitida")
        value = event.get("value")
        if not isinstance(value, list):
            raise ValueError("set_witnesses requiere una lista de testigos")
        witness_ids = [str(item) for item in value]
        if len(witness_ids) != len(set(witness_ids)):
            raise ValueError("La lista de testigos contiene duplicados")
        valid_ids = {item["witness_id"] for item in list_witness_catalog(root) if item.get("witness_id")}
        unknown = [item for item in witness_ids if item not in valid_ids]
        if unknown:
            raise ValueError("Testigo(s) fuera del catálogo: " + ", ".join(unknown))
        return
    if action == "set_review_status":
        if str(event.get("value") or "") not in REVIEW_STATUSES:
            raise ValueError("Estado de revisión no permitido")
        return
    if action == "restore":
        return
    raise ValueError("Evento no válido")


def list_workbench_events(root: Path, chapter: int | None = None) -> list[dict[str, Any]]:
    events = _read_events(root)
    if chapter is None:
        return events
    return _chapter_events(events, int(chapter))


def record_workbench_event(root: Path, payload: dict[str, Any]) -> dict[str, Any]:
    """Valida y añade un evento a la capa local de trabajo (append-only)."""
    root = Path(root)
    if not isinstance(payload, dict):
        raise ValueError("Evento vacío o inválido")
    try:
        chapter = int(payload.get("chapter"))
    except (TypeError, ValueError) as exc:
        raise ValueError("Capítulo no válido") from exc
    base = _base_chapter(root, chapter)
    if base is None:
        raise ValueError("Capítulo sin fragmentos estructurados")
    event = {
        "event_id": f"EV-{uuid4().hex[:12]}",
        "created_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "chapter": chapter,
        "target_type": str(payload.get("target_type") or ""),
        "target_id": str(payload.get("target_id") or ""),
        "action": str(payload.get("action") or ""),
        "reviewer": str(payload.get("reviewer") or "local"),
    }
    if payload.get("field") is not None:
        event["field"] = str(payload.get("field"))
    if "value" in payload:
        event["value"] = payload.get("value")
    if payload.get("note"):
        event["note"] = str(payload.get("note"))[:500]
    _validate_event(base, event, root)
    with _EVENT_LOCK:
        path = events_path(root)
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("a", encoding="utf-8", newline="\n") as handle:
            handle.write(json.dumps(event, ensure_ascii=False) + "\n")
    return event
