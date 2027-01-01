"""Conversión de salidas experimentales de PUV a variantes, atestaciones y comentarios.

Toma la salida de la pasada 2 (unidades `variant_unit`/comentario ya
estructuradas) y la convierte a los esquemas definitivos:

- `schemas/variant.schema.json`
- `schemas/attestation.schema.json`
- `schemas/commentary.schema.json`

Reglas de fidelidad:
- No se inventan lecturas, testigos ni `passage_id`.
- Las siglas explícitas se resuelven contra `config/witnesses.yaml`; si una
  sigla no está en el catálogo se conserva como atestación con `witness_id:
  null` y nota de revisión.
- Las expresiones colectivas (`ceteri`, `Les autres mss.`, etc.) no se
  expanden: se conservan literales y generan una atestación colectiva.
- Las lecturas de tipo `omission` tienen `text: null` y `presence: omitted`.
- Los lemas se mapean al `passage_id` de HIR solo si la coincidencia supera un
  umbral y no es ambigua; si no, la entrada queda pendiente en `pending.jsonl`
  (no se le asigna un `passage_id` falso).
- Todo queda `review_status: needs_review`.
"""

from __future__ import annotations

from collections import Counter
import json
from pathlib import Path
import re
from typing import Any
import unicodedata

from imitatio.alignment.apparatus import (
    build_pua_verse_index,
    discover_run_ids,
    resolve_puv_apparatus,
)
from imitatio.core.books import (
    book_chapters,
    book_slug,
    chapter_count,
    normalize_book,
    roman_to_int,
)
from imitatio.alignment.segments import normalize_comparison

_PUNCT_RE = re.compile(r"[^a-z0-9 ]+")


def load_witness_index(root: Path) -> dict[str, Any]:
    """Índice de siglas y nombres de testigos de Puyol -> witness_id."""
    import yaml

    cfg = yaml.safe_load((Path(root) / "config" / "witnesses.yaml").read_text(encoding="utf-8"))
    sigla_to_witness: dict[str, str] = {}
    name_to_witness: dict[str, str] = {}
    for witness in cfg.get("witnesses") or []:
        wid = str(witness.get("witness_id"))
        sigla_list = list(witness.get("puyol_sigla") or [])
        if witness.get("puyol_siglum") and witness["puyol_siglum"] not in sigla_list:
            sigla_list.insert(0, witness["puyol_siglum"])
        for siglum in sigla_list:
            sigla_to_witness[str(siglum)] = wid
        name = witness.get("abbreviated_name")
        if name:
            name_to_witness[str(name)] = wid
        editorial = witness.get("editorial_name")
        if editorial:
            name_to_witness.setdefault(str(editorial), wid)
    return {
        "sigla": sigla_to_witness,
        "names": name_to_witness,
    }


def normalize_name_key(value: str) -> str:
    text = unicodedata.normalize("NFKD", str(value)).lower()
    text = "".join(ch for ch in text if not unicodedata.combining(ch))
    text = re.sub(r"[^a-z0-9]+", " ", text).strip()
    return text


def _dice(a: list[str], b: list[str]) -> float:
    if not a or not b:
        return 0.0
    ca, cb = Counter(a), Counter(b)
    overlap = sum(min(count, cb[token]) for token, count in ca.items())
    return 2.0 * overlap / (len(a) + len(b))


def _contains_subsequence(haystack: list[str], needle: list[str]) -> bool:
    if not needle or len(needle) > len(haystack):
        return False
    n = len(needle)
    for i in range(len(haystack) - n + 1):
        if haystack[i:i + n] == needle:
            return True
    return False


def find_passage_mapping(
    lemma: str | None,
    candidates: list[dict[str, Any]],
    *,
    threshold: float = 0.55,
) -> dict[str, Any]:
    """Mapea un lema al `passage_id` de HIR más probable, o lo deja pendiente.

    `candidates` es una lista de diccionarios con `passage_id` y `text`.
    Devuelve `{"status": "mapped"|"ambiguous"|"unmapped", "passage_id",
    "score", "candidates": [...]}`.
    """
    lemma_tokens = normalize_comparison(str(lemma or ""))
    if not lemma_tokens:
        return {"status": "unmapped", "passage_id": None, "score": 0.0, "candidates": []}
    scored: list[dict[str, Any]] = []
    n = len(lemma_tokens)
    # Lemas muy cortos necesitan más evidencia para no mapear por una palabra
    # común suelta (p. ej. «si» dentro de «si volumus»).
    effective_threshold = max(threshold, 0.75) if n <= 3 else threshold
    for candidate in candidates:
        text_tokens = normalize_comparison(str(candidate.get("text") or ""))
        if not text_tokens:
            continue
        if _contains_subsequence(text_tokens, lemma_tokens):
            score = 1.0
        else:
            best = 0.0
            for size in range(max(1, n - 1), min(len(text_tokens), n + 1) + 1):
                for start in range(0, len(text_tokens) - size + 1):
                    value = _dice(lemma_tokens, text_tokens[start:start + size])
                    if value > best:
                        best = value
            score = best
        scored.append(
            {
                "passage_id": str(candidate.get("passage_id")),
                "score": round(score, 4),
            }
        )
    if not scored:
        return {"status": "unmapped", "passage_id": None, "score": 0.0, "candidates": []}
    scored.sort(key=lambda item: item["score"], reverse=True)
    best = scored[0]
    second = scored[1] if len(scored) > 1 else None
    if best["score"] < effective_threshold:
        return {
            "status": "unmapped",
            "passage_id": None,
            "score": best["score"],
            "candidates": scored[:3],
        }
    if (
        second is not None
        and second["score"] >= best["score"] - 0.03
        and second["passage_id"] != best["passage_id"]
    ):
        return {
            "status": "ambiguous",
            "passage_id": None,
            "score": best["score"],
            "candidates": scored[:3],
        }
    return {
        "status": "mapped",
        "passage_id": best["passage_id"],
        "score": best["score"],
        "candidates": scored[:3],
    }


def _safe_uid(call_id: str) -> str:
    return re.sub(r"[^A-Za-z0-9_-]+", "-", call_id).replace("__", "-")


def _commentary_kind(value: str | None) -> str:
    mapping = {
        "philological_note": "philological_note",
        "critical_judgement": "critical_judgement",
        "family_classification": "family_classification",
        "external_reference": "external_reference",
        "historical_translation": "historical_translation",
        "correction_proposal": "correction_proposal",
        "example": "example",
        "cross_reference": "cross_reference",
        "gloss": "gloss",
        "other": "other",
    }
    return mapping.get(str(value or ""), "other")


def resolve_marker_verse(local_marker: Any, verse_to_passage: dict[int, set[str]]) -> dict[str, Any]:
    """Resuelve un marcador local numérico (`2)`, `9)`) al pasaje de su versículo."""
    match = re.match(r"^\s*(\d{1,3})\s*[\).]?\s*$", str(local_marker or ""))
    if not match:
        return {"status": "none", "passage_id": None, "verse": None}
    verse = int(match.group(1))
    passages = verse_to_passage.get(verse) or set()
    if len(passages) == 1:
        return {"status": "mapped", "passage_id": next(iter(passages)), "verse": verse}
    if len(passages) > 1:
        return {"status": "ambiguous", "passage_id": None, "verse": verse}
    return {"status": "unmapped", "passage_id": None, "verse": verse}


def convert_entry(
    output: dict[str, Any],
    *,
    call_id: str,
    page_meta: dict[str, Any],
    witness_index: dict[str, Any],
    passage_candidates: list[dict[str, Any]],
    source_ref: dict[str, Any],
    mapping_threshold: float = 0.55,
    verse_to_passage: dict[int, set[str]] | None = None,
    resolved_reference: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Convierte una salida de pasada 2 en registros `variant`/`attestation`/`commentary`.

    Devuelve un diccionario con listas `variants`, `attestations`,
    `commentaries`, `pending` y `notes`.
    """
    uid = _safe_uid(call_id)
    sigla_index: dict[str, str] = witness_index["sigla"]
    name_index: dict[str, str] = {
        normalize_name_key(name): wid for name, wid in witness_index["names"].items()
    }
    variants: list[dict[str, Any]] = []
    attestations: list[dict[str, Any]] = []
    commentaries: list[dict[str, Any]] = []
    pending: list[dict[str, Any]] = []
    notes: list[str] = []

    lemma = output.get("lemma")
    readings = [r for r in (output.get("readings") or []) if isinstance(r, dict)]
    # Los ejemplos de traducción y los comentarios no son variantes aunque el
    # modelo haya rellenado lecturas de omisión en su interior.
    if str(output.get("kind") or "") in {"commentary_only", "translation_example"}:
        variant_readings: list[dict[str, Any]] = []
    else:
        variant_readings = readings
    lemma_mapping = find_passage_mapping(lemma, passage_candidates, threshold=mapping_threshold)
    marker_mapping = resolve_marker_verse(
        output.get("local_marker"), verse_to_passage or {}
    )
    mapping = lemma_mapping
    if marker_mapping["status"] == "mapped":
        marker_pid = marker_mapping["passage_id"]
        if lemma_mapping["status"] == "mapped" and lemma_mapping["passage_id"] != marker_pid:
            mapping = {
                **lemma_mapping,
                "status": "conflict",
                "passage_id": None,
                "marker_passage_id": marker_pid,
                "note": "El marcador local y el lema apuntan a pasajes distintos.",
            }
        else:
            mapping = {
                "status": "mapped",
                "passage_id": marker_pid,
                "score": lemma_mapping.get("score", 0.0),
                "candidates": lemma_mapping.get("candidates", []),
                "resolution": f"marcador_local_versiculo_{marker_mapping['verse']}",
            }
    context_used = bool(
        resolved_reference
        and resolved_reference.get("kind") in {"title", "verse"}
    )
    if context_used and resolved_reference.get("passage_id"):
        context_passage = str(resolved_reference["passage_id"])
        mapping = {
            "status": "mapped",
            "passage_id": context_passage,
            "score": lemma_mapping.get("score", 0.0),
            "candidates": lemma_mapping.get("candidates", []),
            "resolution": (
                "contexto_aparato_"
                + str(resolved_reference.get("resolution") or "referencia")
            ),
        }
    if mapping["status"] != "mapped":
        notes.append(
            f"Mapeo de lema a pasaje no confirmado ({mapping['status']}, "
            f"mejor similitud {mapping['score']}); no se asigna passage_id."
        )
    passage_id = mapping.get("passage_id") if mapping["status"] == "mapped" else None
    apparatus_reference: dict[str, Any] | None = None
    if resolved_reference and resolved_reference.get("kind") in {"title", "verse"}:
        apparatus_reference = {
            "chapter": resolved_reference.get("chapter"),
            "kind": resolved_reference.get("kind"),
            "verse": resolved_reference.get("verse"),
            "inferred": bool(resolved_reference.get("inferred")),
            "resolution": str(resolved_reference.get("resolution") or "contexto_aparato"),
            "order": resolved_reference.get("order"),
        }

    variant_id: str | None = None
    if variant_readings:
        if passage_id is None:
            pending.append(
                {
                    "entry_uid": uid,
                    "call_id": call_id,
                    "pdf_page": page_meta.get("pdf_page"),
                    "kind": output.get("kind"),
                    "lemma": lemma,
                    "readings": reading_count_label(readings),
                    "mapping": mapping,
                    "apparatus_reference": apparatus_reference,
                    "reason": "lemma_no_mapeado_a_passage_id",
                    "output": output,
                }
            )
        else:
            variant_id = f"VAR-{uid}"
            all_attestation_ids: list[str] = []
            out_readings: list[dict[str, Any]] = []
            for r_index, reading in enumerate(variant_readings, 1):
                r_uid = f"{uid}-R{r_index:02d}"
                reading_id = f"RD-{r_uid}"
                kind = str(reading.get("kind") or "uncertain")
                text = reading.get("text")
                explicit_sigla = [str(s) for s in (reading.get("explicit_sigla") or [])]
                explicit_names = [str(n) for n in (reading.get("explicit_names") or [])]
                collectives = [str(c) for c in (reading.get("collective_expressions") or [])]
                exceptions = [str(e) for e in (reading.get("exception_expressions") or [])]
                presence = "omitted" if kind == "omission" else "present"
                witness_ids: list[str] = []
                reading_att_ids: list[str] = []

                def add_attestation(
                    *,
                    witness_id: str | None,
                    siglum: str | None,
                    collective: str | None,
                    attribution_type: str,
                    presence_value: str,
                ) -> None:
                    att_id = f"ATT-{r_uid}-A{len(reading_att_ids) + 1:02d}"
                    att_note: list[str] = [
                        "Extraído de PUV por modelo; pendiente de revisión humana."
                    ]
                    if witness_id is None and siglum is not None:
                        att_note.append(
                            f"Sigla {siglum!r} no presente en config/witnesses.yaml."
                        )
                    att_source_ref = {
                        key: value
                        for key, value in source_ref.items()
                        if key != "printed_page"
                    }
                    attestations.append(
                        {
                            "attestation_id": att_id,
                            "reading_id": reading_id,
                            "witness_id": witness_id,
                            "siglum": siglum,
                            "siglum_system": "puyol_1898" if siglum else None,
                            "collective_expression": collective,
                            "attribution_type": attribution_type,
                            "presence": presence_value,
                            "evidence_type": "editorial_report",
                            "source_ref": att_source_ref,
                            "review_status": "needs_review",
                            "notes": att_note,
                        }
                    )
                    reading_att_ids.append(att_id)
                    all_attestation_ids.append(att_id)

                for siglum in explicit_sigla:
                    wid = sigla_index.get(siglum)
                    if wid and wid not in witness_ids:
                        witness_ids.append(wid)
                    add_attestation(
                        witness_id=wid,
                        siglum=siglum,
                        collective=None,
                        attribution_type="explicit",
                        presence_value=presence,
                    )
                for name in explicit_names:
                    wid = name_index.get(normalize_name_key(name))
                    if wid and wid not in witness_ids:
                        witness_ids.append(wid)
                    add_attestation(
                        witness_id=wid,
                        siglum=name,
                        collective=None,
                        attribution_type="explicit",
                        presence_value=presence,
                    )
                for collective in collectives:
                    add_attestation(
                        witness_id=None,
                        siglum=None,
                        collective=collective,
                        attribution_type="collective",
                        presence_value=presence,
                    )
                for exception in exceptions:
                    add_attestation(
                        witness_id=None,
                        siglum=None,
                        collective=exception,
                        attribution_type="exception",
                        presence_value="uncertain",
                    )
                    attestations[-1]["notes"].append(
                        "Expresión de excepción literal; presencia no determinada."
                    )
                reading_record: dict[str, Any] = {
                    "reading_id": reading_id,
                    "text": text,
                    "attestation_ids": reading_att_ids,
                }
                if kind == "base":
                    reading_record["is_base_reading"] = True
                if witness_ids:
                    reading_record["witness_ids_explicit"] = witness_ids
                if collectives:
                    reading_record["collective_expressions"] = collectives
                out_readings.append(reading_record)
                if reading.get("evidence_quote"):
                    # La cita literal de evidencia se conserva en notas de la
                    # lectura mediante el comentario de la entrada o notas.
                    pass
            categories = [str(c) for c in (output.get("categories") or [])]
            if not categories:
                categories = ["UNC"]
                notes.append("Categoría vacía en la salida; se asigna UNC por prudencia.")
            if context_used and resolved_reference:
                ref_chapter = resolved_reference.get("chapter")
                ref_kind = resolved_reference.get("kind")
                ref_inferred = " (inferida)" if resolved_reference.get("inferred") else ""
                if ref_kind == "title":
                    ref_note = (
                        f"Referencia PUV: título del capítulo {ref_chapter} "
                        f"({resolved_reference.get('resolution')})"
                        f"{ref_inferred}; anclaje {passage_id} de capítulo, no de versículo; revisar."
                    )
                else:
                    anchor_note = ""
                    if resolved_reference.get("passage_anchor") in {
                        "versiculos_adyacentes",
                        "versiculo_anterior",
                    }:
                        anchor_note = (
                            " [anclaje de sección por versículos contiguos]"
                        )
                    ref_note = (
                        f"Referencia PUV: capítulo {ref_chapter}, versículo "
                        f"{resolved_reference.get('verse')} "
                        f"({resolved_reference.get('resolution')})"
                        f"{ref_inferred}; mapeo a {passage_id}{anchor_note}; revisar."
                    )
            else:
                ref_note = (
                    f"Mapeo a {passage_id} por {mapping.get('resolution', 'lema')} "
                    f"(similitud de lema {mapping['score']}); revisar."
                )
            variant_notes = [
                "Extracción mecánica de PUV; pendiente de revisión humana.",
                ref_note,
            ]
            if output.get("notes"):
                variant_notes.extend(str(n) for n in output["notes"])
            if lemma is None:
                variant_notes.append(
                    "La salida no trae lemma; base_reading.text se deja vacío y el "
                    "pasaje se resolvió por marcador local u otra evidencia."
                )
            variant_record: dict[str, Any] = {
                    "variant_id": variant_id,
                    "passage_id": passage_id,
                    "source_id": "PUV",
                    "apparatus_locator": {
                        "source_id": "PUV",
                        "pdf_page": page_meta.get("pdf_page"),
                        "printed_page": page_meta.get("printed_page"),
                        "entry_number": output.get("local_marker") or call_id,
                        "transcription_id": source_ref.get("transcription_id"),
                        "char_start": source_ref.get("char_start"),
                        "char_end": source_ref.get("char_end"),
                    },
                    "base_reading": {
                        "text": str(lemma) if lemma is not None else "",
                        "edition": "HIR",
                        "char_start": None,
                        "char_end": None,
                    },
                    "categories": categories,
                    "readings": out_readings,
                    "commentary_ids": [],
                    "cross_references": [
                        str(x) for x in (output.get("cross_references") or [])
                    ],
                    "discrepancy_ids": [],
                    "review_status": "needs_review",
                    "notes": variant_notes,
                }
            if apparatus_reference is not None:
                variant_record["apparatus_reference"] = apparatus_reference
            variants.append(variant_record)

    commentary_text = output.get("commentary")
    if isinstance(commentary_text, str) and commentary_text.strip():
        com_id = f"COM-{uid}-C01"
        com_notes = [
            "Comentario extraído de PUV; pendiente de revisión humana."
        ]
        if not passage_id:
            com_notes.append(
                f"Lema sin pasaje mapeado ({mapping['status']}); related_passage_ids vacío."
            )
        commentaries.append(
            {
                "commentary_id": com_id,
                "kind": _commentary_kind(output.get("commentary_kind")),
                "text": commentary_text,
                "language": None,
                "source_ref": dict(source_ref),
                "related_variant_ids": [variant_id] if variant_id else [],
                "related_passage_ids": [passage_id] if passage_id else [],
                "truncated": False,
                "review_status": "needs_review",
                "notes": com_notes,
            }
        )
        if variant_id:
            # Enlazar el comentario en la variante recién creada.
            for variant in variants:
                if variant["variant_id"] == variant_id:
                    variant["commentary_ids"].append(com_id)
    elif not variant_readings:
        # Entrada sin lecturas ni comentario: se conserva como pendiente.
        pending.append(
            {
                "entry_uid": uid,
                "call_id": call_id,
                "pdf_page": page_meta.get("pdf_page"),
                "kind": output.get("kind"),
                "lemma": lemma,
                "reason": "sin_lecturas_ni_comentario",
                "output": output,
            }
        )
    return {
        "variants": variants,
        "attestations": attestations,
        "commentaries": commentaries,
        "pending": pending,
        "notes": notes,
    }


def reading_count_label(readings: list[dict[str, Any]]) -> int:
    return len(readings)


def _load_conversion_context(
    root: Path, ocr_run: str, *, book: int = 1
) -> dict[str, Any]:
    """Carga catálogo, mapas de página, OCR y candidatos HIR/PUA compartidos."""
    root = Path(root)
    book = normalize_book(book)
    witness_index = load_witness_index(root)
    page_map = json.loads(
        (root / "manifests" / "page-maps" / "PUV.json").read_text(encoding="utf-8")
    )
    pages_by_num = {
        int(p["pdf_page"]): p
        for p in page_map.get("pages") or []
        if p.get("book") in (None, book) and not p.get("is_duplicate")
    }
    file_id = page_map.get("file_id") or "PUV-F001"

    ocr_manifest = json.loads(
        (root / "data" / "ocr-runs" / ocr_run / "run.json").read_text(encoding="utf-8")
    )
    ocr_pages: dict[int, dict[str, Any]] = {}
    for entry in ocr_manifest.get("pages") or []:
        if entry.get("source_id") != "PUV":
            continue
        artifact_path = root / entry["artifact"]
        if not artifact_path.is_file():
            continue
        artifact = json.loads(artifact_path.read_text(encoding="utf-8"))
        ocr_pages[int(entry["pdf_page"])] = {
            "text": str(artifact.get("reading_text") or artifact.get("text") or ""),
            "transcription_id": artifact.get("transcription_id"),
        }

    hir_by_chapter: dict[int, list[dict[str, Any]]] = {}
    for chapter in book_chapters(book):
        path = (
            root
            / "data"
            / "structured"
            / book_slug(book)
            / "fragments"
            / "HIR"
            / f"chapter-{chapter:03d}.jsonl"
        )
        if not path.is_file():
            continue
        rows = [
            json.loads(line)
            for line in path.read_text(encoding="utf-8").splitlines()
            if line.strip()
        ]
        hir_by_chapter[chapter] = [
            {"passage_id": row["passage_id"], "text": row.get("base_text") or ""}
            for row in rows
        ]

    verse_passages_by_chapter: dict[int, dict[int, set[str]]] = {}
    for chapter in book_chapters(book):
        index = build_pua_verse_index(root, chapter, book=book)
        verse_map = {
            int(verse): set(passages)
            for verse, passages in index["verse_to_passages"].items()
        }
        if not verse_map:
            fine_dir = root / "data" / "structured" / book_slug(book) / "fine"
            path = fine_dir / f"chapter-{chapter:03d}.json"
            if path.is_file():
                fine = json.loads(path.read_text(encoding="utf-8"))
                for section in fine.get("sections") or []:
                    pid = str(section.get("passage_id"))
                    for row in section.get("rows") or []:
                        verse = (row.get("pua") or {}).get("verse")
                        if verse is None:
                            continue
                        verse_map.setdefault(int(verse), set()).add(pid)
        verse_passages_by_chapter[chapter] = verse_map

    return {
        "witness_index": witness_index,
        "pages_by_num": pages_by_num,
        "file_id": file_id,
        "ocr_pages": ocr_pages,
        "hir_by_chapter": hir_by_chapter,
        "verse_passages_by_chapter": verse_passages_by_chapter,
    }


def convert_experiment_run(
    root: Path,
    run_id: str,
    *,
    output_dir: Path | None = None,
    ocr_run: str = "20261228-book1-ocr-v1-01",
    mapping_threshold: float = 0.55,
    apparatus_context: dict[str, dict[str, Any]] | None = None,
    book: int = 1,
) -> dict[str, Any]:
    """Convierte un run experimental de dos pasadas a los esquemas definitivos."""
    root = Path(root)
    book = normalize_book(book)
    exp_dir = root / "data" / "ocr-experiments" / run_id
    if not (exp_dir / "variants").is_dir():
        raise SystemExit(f"No hay salida de pasada 2 en {exp_dir / 'variants'}")
    out_root = output_dir or (root / "data" / "variants" / book_slug(book) / run_id)
    if not out_root.is_absolute():
        out_root = root / out_root
    out_root = out_root.resolve()
    out_root.mkdir(parents=True, exist_ok=True)

    ctx = _load_conversion_context(root, ocr_run, book=book)
    witness_index = ctx["witness_index"]
    pages_by_num = ctx["pages_by_num"]
    file_id = ctx["file_id"]
    ocr_pages = ctx["ocr_pages"]
    hir_by_chapter = ctx["hir_by_chapter"]
    verse_passages_by_chapter = ctx["verse_passages_by_chapter"]
    if apparatus_context is None:
        apparatus_context = resolve_puv_apparatus(
            root,
            discover_run_ids(root, include=run_id, book=book),
            ocr_run=ocr_run,
            book=book,
        )

    manifest = json.loads((exp_dir / "manifest.json").read_text(encoding="utf-8"))
    # Mapa call_id -> metadatos de la pasada 1 (página y raw_text)
    segment_meta: dict[str, dict[str, Any]] = {}
    segments_dir = exp_dir / "segments"
    if segments_dir.is_dir():
        for path in sorted(segments_dir.glob("*.json")):
            chunk_id = path.stem
            seg_output = json.loads(path.read_text(encoding="utf-8"))
            for seg in seg_output.get("segments") or []:
                uid = f"{chunk_id}__{seg.get('segment_id')}"
                segment_meta[uid] = {
                    "chunk_id": chunk_id,
                    "segment": seg,
                }

    # Datos de página por call_id desde manifiesto
    call_page: dict[str, int] = {}
    for call in manifest.get("calls") or []:
        if call.get("stage") == "variants":
            call_page[call["call_id"]] = int(call.get("metadata", {}).get("pdf_page"))

    # Salidas de pasada 2
    all_variants: list[dict[str, Any]] = []
    all_attestations: list[dict[str, Any]] = []
    all_commentaries: list[dict[str, Any]] = []
    all_pending: list[dict[str, Any]] = []
    per_entry: list[dict[str, Any]] = []
    skipped_calls: list[dict[str, Any]] = []

    for path in sorted((exp_dir / "variants").glob("*.json")):
        call_id = path.stem
        output = json.loads(path.read_text(encoding="utf-8"))
        page_num = call_page.get(call_id)
        if page_num is None:
            meta = segment_meta.get(call_id) or {}
            chunk_id = str(meta.get("chunk_id") or "")
            match = re.search(r"P(\d{4})", chunk_id)
            page_num = int(match.group(1)) if match else None
        if page_num is None:
            all_pending.append(
                {
                    "call_id": call_id,
                    "reason": "pagina_desconocida",
                    "output": output,
                }
            )
            continue
        if int(page_num) not in pages_by_num:
            skipped_calls.append(
                {
                    "call_id": call_id,
                    "pdf_page": int(page_num),
                    "reason": "pagina_duplicada_o_fuera_del_mapa_del_libro",
                }
            )
            continue
        page_entry = pages_by_num.get(int(page_num), {})
        max_chapters = chapter_count(book)
        chapters = [
            int(c)
            for c in (page_entry.get("chapters") or [])
            if 1 <= int(c) <= max_chapters
        ]
        if not chapters:
            # Páginas de título sin capítulo; usar contexto del marcador si es explícito.
            marker = str(output.get("chapter_marker") or "")
            parsed_marker = roman_to_int(
                marker.upper().replace("CAPUT", "").strip(" .")
            )
            if parsed_marker and 1 <= parsed_marker <= max_chapters:
                chapters = [parsed_marker]
            else:
                chapters = []
        candidates: list[dict[str, Any]] = []
        for ch in chapters:
            candidates.extend(hir_by_chapter.get(ch, []))
        if not chapters:
            # Si no hay capítulo conocido, no se inventa: candidatos vacíos -> pendiente.
            candidates = []

        segment = (segment_meta.get(call_id) or {}).get("segment") or {}
        source_span = str(output.get("source_span") or segment.get("raw_text") or "")
        page_ocr = ocr_pages.get(int(page_num), {})
        page_text = str(page_ocr.get("text") or "")
        char_start = None
        char_end = None
        if source_span and page_text:
            pos = page_text.find(source_span.strip())
            if pos >= 0:
                char_start = pos
                char_end = pos + len(source_span.strip())
        page_meta = {
            "pdf_page": int(page_num),
            "printed_page": page_entry.get("printed_page"),
            "chapters": chapters,
        }
        source_ref = {
            "source_id": "PUV",
            "file_id": file_id,
            "pdf_page": int(page_num),
            "printed_page": page_entry.get("printed_page"),
            "transcription_id": page_ocr.get("transcription_id"),
            "char_start": char_start,
            "char_end": char_end,
            "line_id": None,
        }
        verse_map: dict[int, set[str]] = {}
        if len(chapters) == 1:
            verse_map = verse_passages_by_chapter.get(chapters[0], {})
        elif chapters:
            for ch in chapters:
                for verse, pids in verse_passages_by_chapter.get(ch, {}).items():
                    verse_map.setdefault(verse, set()).update(pids)
        reference = apparatus_context.get(call_id)
        resolved_reference = None
        if (
            reference
            and reference.get("kind") in {"title", "verse"}
            and output.get("kind") in {"variant_entry", "uncertain", "heading"}
        ):
            resolved_reference = reference
        converted = convert_entry(
            output,
            call_id=call_id,
            page_meta=page_meta,
            witness_index=witness_index,
            passage_candidates=candidates,
            source_ref=source_ref,
            mapping_threshold=mapping_threshold,
            verse_to_passage=verse_map,
            resolved_reference=resolved_reference,
        )
        all_variants.extend(converted["variants"])
        all_attestations.extend(converted["attestations"])
        all_commentaries.extend(converted["commentaries"])
        all_pending.extend(converted["pending"])
        per_entry.append(
            {
                "call_id": call_id,
                "pdf_page": int(page_num),
                "kind": output.get("kind"),
                "variants": len(converted["variants"]),
                "attestations": len(converted["attestations"]),
                "commentaries": len(converted["commentaries"]),
                "pending": len(converted["pending"]),
                "notes": converted["notes"],
            }
        )

    def write_jsonl(name: str, rows: list[dict[str, Any]]) -> None:
        (out_root / name).write_text(
            "".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows),
            encoding="utf-8",
        )

    # Validación contra los esquemas definitivos antes de escribir.
    from jsonschema import Draft202012Validator

    schema_errors: list[str] = []
    for label, rows, schema_name in (
        ("variant", all_variants, "variant.schema.json"),
        ("attestation", all_attestations, "attestation.schema.json"),
        ("commentary", all_commentaries, "commentary.schema.json"),
    ):
        schema = json.loads((root / "schemas" / schema_name).read_text(encoding="utf-8"))
        validator = Draft202012Validator(schema)
        for index, row in enumerate(rows):
            errors = list(validator.iter_errors(row))
            for error in errors[:1]:
                schema_errors.append(
                    f"{label}[{index}] {error.message} en /{'/'.join(str(p) for p in error.absolute_path)}"
                )
    if schema_errors:
        raise SystemExit(
            "La conversión produjo objetos inválidos: " + "; ".join(schema_errors[:5])
        )

    write_jsonl("variants.jsonl", all_variants)
    write_jsonl("attestations.jsonl", all_attestations)
    write_jsonl("commentaries.jsonl", all_commentaries)
    write_jsonl("pending.jsonl", all_pending)
    summary = {
        "run_id": run_id,
        "ocr_run": ocr_run,
        "status": "machine_processed_needs_review",
        "human_reviewed": False,
        "output_dir": str(out_root),
        "counts": {
            "variants": len(all_variants),
            "readings": sum(len(v["readings"]) for v in all_variants),
            "attestations": len(all_attestations),
            "commentaries": len(all_commentaries),
            "pending": len(all_pending),
        },
        "entries": per_entry,
        "skipped_calls": skipped_calls,
        "notes": [
            "Conversión mecánica; todas las variantes, atestaciones y comentarios "
            "están en review_status needs_review.",
            "Los lemas sin mapeo seguro a passage_id HIR quedan en pending.jsonl.",
            "Las siglas desconocidas no se convierten en witness_id inventados.",
            "Las llamadas de páginas duplicadas o ajenas al mapa del libro se omiten y se listan en skipped_calls.",
        ],
    }
    (out_root / "manifest.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    return summary


def _boundary_chapters(
    *,
    left_page: dict[str, Any],
    right_page: dict[str, Any],
    output: dict[str, Any],
    max_chapters: int = 25,
) -> list[int]:
    chapters: set[int] = set()
    for entry in (left_page, right_page):
        for chapter in entry.get("chapters") or []:
            try:
                value = int(chapter)
            except (TypeError, ValueError):
                continue
            if 1 <= value <= max_chapters:
                chapters.add(value)
    if not chapters:
        marker = str(output.get("chapter_marker") or "")
        parsed = roman_to_int(marker.upper().replace("CAPUT", "").strip(" ."))
        if parsed and 1 <= parsed <= max_chapters:
            chapters.add(parsed)
    return sorted(chapters)


def _boundary_provenance_note(
    *,
    unit: dict[str, Any],
    left_pdf: int,
    right_pdf: int,
    left_printed: Any,
    right_printed: Any,
) -> str:
    components = ", ".join(str(x) for x in unit.get("component_call_ids") or [])
    rules = ", ".join(str(x) for x in unit.get("merge_rules") or []) or "ninguna"
    return (
        "Corrección Q-30 de frontera de página (criterio de auditoría, no revisión "
        f"humana): unidad {unit.get('call_id')}; páginas PUV PDF {left_pdf} "
        f"(impresa {left_printed}) y PDF {right_pdf} (impresa {right_printed}); "
        f"componentes sustituidos: {components}; reglas de unión: {rules}; "
        "texto literal unido y trazabilidad completos en boundary_units.json del run "
        "de corrección."
    )


def convert_boundary_run(
    root: Path,
    run_id: str,
    *,
    output_dir: Path | None = None,
    ocr_run: str = "20261228-book1-ocr-v1-01",
    mapping_threshold: float = 0.55,
    apparatus_context: dict[str, dict[str, Any]] | None = None,
    book: int = 1,
) -> dict[str, Any]:
    """Convierte un run Q-30 de corrección de fronteras de página de PUV.

    Produce los mismos esquemas definitivos que `convert_experiment_run`, más
    un manifiesto que declara los `call_id` originales sustituidos. Las
    fronteras sin solución (p. ej. hueco de escaneo) se conservan como
    pendientes explícitos y no sustituyen a las entradas originales.
    """
    root = Path(root)
    book = normalize_book(book)
    max_chapters = chapter_count(book)
    exp_dir = root / "data" / "ocr-experiments" / run_id
    units_path = exp_dir / "boundary_units.json"
    if not units_path.is_file():
        raise SystemExit(f"No hay unidades de frontera en {units_path}")
    if not (exp_dir / "variants").is_dir():
        raise SystemExit(f"No hay salida de pasada 2 en {exp_dir / 'variants'}")
    out_root = output_dir or (root / "data" / "variants" / book_slug(book) / run_id)
    if not out_root.is_absolute():
        out_root = root / out_root
    out_root = out_root.resolve()
    out_root.mkdir(parents=True, exist_ok=True)

    ctx = _load_conversion_context(root, ocr_run, book=book)
    witness_index = ctx["witness_index"]
    pages_by_num = ctx["pages_by_num"]
    file_id = ctx["file_id"]
    ocr_pages = ctx["ocr_pages"]
    hir_by_chapter = ctx["hir_by_chapter"]
    verse_passages_by_chapter = ctx["verse_passages_by_chapter"]
    if apparatus_context is None:
        apparatus_context = resolve_puv_apparatus(
            root,
            discover_run_ids(root, include=run_id, book=book),
            ocr_run=ocr_run,
            book=book,
        )

    manifest = json.loads((exp_dir / "manifest.json").read_text(encoding="utf-8"))
    units_doc = json.loads(units_path.read_text(encoding="utf-8"))
    units = [u for u in units_doc.get("units") or [] if isinstance(u, dict)]

    all_variants: list[dict[str, Any]] = []
    all_attestations: list[dict[str, Any]] = []
    all_commentaries: list[dict[str, Any]] = []
    all_pending: list[dict[str, Any]] = []
    superseded_call_ids: list[str] = []
    superseded_uids: list[str] = []
    boundary_corrections: list[dict[str, Any]] = []

    for unit in units:
        call_id = str(unit.get("call_id"))
        variant_path = exp_dir / "variants" / f"{call_id}.json"
        left_pdf = int(unit["left_pdf_page"])
        right_pdf = int(unit["right_pdf_page"])
        correction_row: dict[str, Any] = {
            "boundary_id": unit.get("boundary_id"),
            "call_id": call_id,
            "left_pdf_page": left_pdf,
            "right_pdf_page": right_pdf,
            "left_printed_page": unit.get("left_printed_page"),
            "right_printed_page": unit.get("right_printed_page"),
            "component_call_ids": list(unit.get("component_call_ids") or []),
            "converted": False,
        }
        if not variant_path.is_file():
            correction_row["reason"] = "sin_salida_pasada2"
            boundary_corrections.append(correction_row)
            continue
        output = json.loads(variant_path.read_text(encoding="utf-8"))
        if left_pdf not in pages_by_num or right_pdf not in pages_by_num:
            correction_row["reason"] = "pagina_duplicada_o_fuera_del_mapa_del_libro"
            boundary_corrections.append(correction_row)
            continue
        left_page = pages_by_num.get(left_pdf, {})
        right_page = pages_by_num.get(right_pdf, {})
        chapters = _boundary_chapters(
            left_page=left_page,
            right_page=right_page,
            output=output,
            max_chapters=max_chapters,
        )
        candidates: list[dict[str, Any]] = []
        for ch in chapters:
            candidates.extend(hir_by_chapter.get(ch, []))
        verse_map: dict[int, set[str]] = {}
        if len(chapters) == 1:
            verse_map = verse_passages_by_chapter.get(chapters[0], {})
        elif chapters:
            for ch in chapters:
                for verse, pids in verse_passages_by_chapter.get(ch, {}).items():
                    verse_map.setdefault(verse, set()).update(pids)
        left_ocr = ocr_pages.get(left_pdf, {})
        page_meta = {
            "pdf_page": left_pdf,
            "printed_page": unit.get("left_printed_page"),
            "chapters": chapters,
        }
        source_ref = {
            "source_id": "PUV",
            "file_id": file_id,
            "pdf_page": left_pdf,
            "printed_page": unit.get("left_printed_page"),
            "transcription_id": left_ocr.get("transcription_id"),
            "char_start": None,
            "char_end": None,
            "line_id": None,
        }
        reference = apparatus_context.get(call_id)
        resolved_reference = None
        if (
            reference
            and reference.get("kind") in {"title", "verse"}
            and output.get("kind") in {"variant_entry", "uncertain", "heading"}
        ):
            resolved_reference = reference
        converted = convert_entry(
            output,
            call_id=call_id,
            page_meta=page_meta,
            witness_index=witness_index,
            passage_candidates=candidates,
            source_ref=source_ref,
            mapping_threshold=mapping_threshold,
            verse_to_passage=verse_map,
            resolved_reference=resolved_reference,
        )
        provenance_note = _boundary_provenance_note(
            unit=unit,
            left_pdf=left_pdf,
            right_pdf=right_pdf,
            left_printed=unit.get("left_printed_page"),
            right_printed=unit.get("right_printed_page"),
        )
        for variant in converted["variants"]:
            variant.setdefault("notes", []).append(provenance_note)
        for attestation in converted["attestations"]:
            attestation.setdefault("notes", []).append(provenance_note)
        for commentary in converted["commentaries"]:
            commentary.setdefault("notes", []).append(provenance_note)
        for pending in converted["pending"]:
            pending["boundary_id"] = unit.get("boundary_id")
            pending["right_pdf_page"] = right_pdf
            pending["right_printed_page"] = unit.get("right_printed_page")
            pending["boundary_provenance"] = provenance_note
            pending["supersedes_call_ids"] = list(
                unit.get("component_call_ids") or []
            )
        all_variants.extend(converted["variants"])
        all_attestations.extend(converted["attestations"])
        all_commentaries.extend(converted["commentaries"])
        all_pending.extend(converted["pending"])

        component_ids = [str(x) for x in unit.get("component_call_ids") or []]
        superseded_call_ids.extend(component_ids)
        superseded_uids.extend(_safe_uid(cid) for cid in component_ids)
        correction_row.update(
            {
                "converted": True,
                "variants": len(converted["variants"]),
                "readings": sum(len(v["readings"]) for v in converted["variants"]),
                "attestations": len(converted["attestations"]),
                "commentaries": len(converted["commentaries"]),
                "pending": len(converted["pending"]),
                "supersedes_call_ids": component_ids,
            }
        )
        boundary_corrections.append(correction_row)

    # Fronteras no resueltas: se conservan como pendientes explícitos y no se
    # sustituye ninguna entrada original.
    audit_rel = str(
        manifest.get("audit")
        or (
            "manifests/audits/puv-book1-page-boundaries.json"
            if book == 1
            else f"manifests/audits/puv-{book_slug(book)}-page-boundaries.json"
        )
    )
    audit_path = root / audit_rel
    unresolved_boundaries: list[dict[str, Any]] = []
    audit_decisions: dict[str, int] = {}
    if audit_path.is_file():
        audit_data = json.loads(audit_path.read_text(encoding="utf-8"))
        audit_decisions = dict(audit_data.get("decision_counts") or {})
        for boundary in audit_data.get("boundaries") or []:
            decision = str(boundary.get("decision") or "")
            if decision not in {
                "unresolved_missing_scan_pages",
                "ambiguous_keep_pending",
            }:
                continue
            boundary_id = str(boundary.get("boundary_id"))
            row = {
                "entry_uid": boundary_id,
                "call_id": boundary_id,
                "boundary_id": boundary_id,
                "kind": "page_boundary_unresolved",
                "pdf_page": boundary.get("left_pdf_page"),
                "printed_page": boundary.get("left_printed_page"),
                "right_pdf_page": boundary.get("right_pdf_page"),
                "right_printed_page": boundary.get("right_printed_page"),
                "left_call_id": boundary.get("left_call_id"),
                "right_call_id": boundary.get("right_call_id"),
                "decision": decision,
                "status": "pending_verification",
                "reason": decision,
                "flags": list(boundary.get("flags") or []),
                "reasons": list(boundary.get("reasons") or []),
                "note": boundary.get("note"),
                "left_tail_excerpt": boundary.get("left_tail_excerpt"),
                "right_head_excerpt": boundary.get("right_head_excerpt"),
                "human_reviewed": False,
            }
            all_pending.append(row)
            unresolved_boundaries.append(row)

    def write_jsonl(name: str, rows: list[dict[str, Any]]) -> None:
        (out_root / name).write_text(
            "".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows),
            encoding="utf-8",
        )

    from jsonschema import Draft202012Validator

    schema_errors: list[str] = []
    for label, rows, schema_name in (
        ("variant", all_variants, "variant.schema.json"),
        ("attestation", all_attestations, "attestation.schema.json"),
        ("commentary", all_commentaries, "commentary.schema.json"),
    ):
        schema = json.loads((root / "schemas" / schema_name).read_text(encoding="utf-8"))
        validator = Draft202012Validator(schema)
        for index, row in enumerate(rows):
            errors = list(validator.iter_errors(row))
            for error in errors[:1]:
                schema_errors.append(
                    f"{label}[{index}] {error.message} en /{'/'.join(str(p) for p in error.absolute_path)}"
                )
    if schema_errors:
        raise SystemExit(
            "La conversión de fronteras produjo objetos inválidos: "
            + "; ".join(schema_errors[:5])
        )

    write_jsonl("variants.jsonl", all_variants)
    write_jsonl("attestations.jsonl", all_attestations)
    write_jsonl("commentaries.jsonl", all_commentaries)
    write_jsonl("pending.jsonl", all_pending)
    summary = {
        "run_id": run_id,
        "kind": "puv_page_boundary_corrections_converted",
        "ocr_run": ocr_run,
        "status": "machine_processed_needs_review",
        "human_reviewed": False,
        "output_dir": str(out_root),
        "audit": audit_rel,
        "audit_decision_counts": audit_decisions,
        "supersedes_call_ids": sorted(set(superseded_call_ids)),
        "boundary_corrections": boundary_corrections,
        "unresolved_boundaries": unresolved_boundaries,
        "counts": {
            "variants": len(all_variants),
            "readings": sum(len(v["readings"]) for v in all_variants),
            "attestations": len(all_attestations),
            "commentaries": len(all_commentaries),
            "pending": len(all_pending),
            "superseded_call_ids": len(set(superseded_call_ids)),
        },
        "notes": [
            "Corrección mecánica Q-30; todas las variantes, atestaciones y "
            "comentarios quedan en review_status needs_review.",
            "Cada entrada corregida sustituye a las entradas originales de las dos "
            "páginas enlazadas; los artefactos originales no se modifican.",
            "Las fronteras sin solución se conservan como pendientes explícitos.",
        ],
    }
    (out_root / "manifest.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    return summary


def _variant_uid(variant_id: str) -> str:
    return variant_id[4:] if variant_id.startswith("VAR-") else variant_id


def _commentary_uid(commentary_id: str) -> str:
    match = re.match(r"^COM-(.+)-C\d+$", commentary_id)
    return match.group(1) if match else commentary_id


def _attestation_uid(attestation_id: str) -> str:
    match = re.match(r"^ATT-(.+)-R\d+-A\d+$", attestation_id)
    return match.group(1) if match else attestation_id


def load_converted_variants(base_dir: Path) -> dict[str, Any]:
    """Carga directorios convertidos aplicando sustituciones Q-30 explícitas.

    Los manifiestos de corrección de frontera declaran `supersedes_call_ids`.
    Sus entradas corregidas (y las de otros runs) se cargan, pero se omiten
    las variantes, atestaciones, comentarios y pendientes originales cuyos
    `call_id` quedan sustituidos, evitando duplicados.
    """
    base = Path(base_dir)
    variants: dict[str, dict[str, Any]] = {}
    attestations: dict[str, dict[str, Any]] = {}
    commentaries: dict[str, dict[str, Any]] = {}
    pending: list[dict[str, Any]] = []
    if not base.is_dir():
        return {
            "variants": [],
            "attestations": attestations,
            "commentaries": commentaries,
            "pending": pending,
            "superseded_call_ids": [],
        }
    run_dirs = [
        run_dir
        for run_dir in sorted(base.iterdir())
        if run_dir.is_dir() and (run_dir / "variants.jsonl").is_file()
    ]
    superseded_call_ids: set[str] = set()
    for run_dir in run_dirs:
        manifest_path = run_dir / "manifest.json"
        if not manifest_path.is_file():
            continue
        try:
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            continue
        for call_id in manifest.get("supersedes_call_ids") or []:
            superseded_call_ids.add(str(call_id))
    superseded_uids = {_safe_uid(call_id) for call_id in superseded_call_ids}

    def read_jsonl(path: Path) -> list[dict[str, Any]]:
        if not path.is_file():
            return []
        return [
            json.loads(line)
            for line in path.read_text(encoding="utf-8").splitlines()
            if line.strip()
        ]

    for run_dir in run_dirs:
        for row in read_jsonl(run_dir / "variants.jsonl"):
            key = str(row.get("variant_id"))
            if _variant_uid(key) in superseded_uids:
                continue
            if key not in variants:
                variants[key] = row
        for row in read_jsonl(run_dir / "attestations.jsonl"):
            key = str(row.get("attestation_id"))
            if _attestation_uid(key) in superseded_uids:
                continue
            if key not in attestations:
                attestations[key] = row
        for row in read_jsonl(run_dir / "commentaries.jsonl"):
            key = str(row.get("commentary_id"))
            if _commentary_uid(key) in superseded_uids:
                continue
            if key not in commentaries:
                commentaries[key] = row
        for row in read_jsonl(run_dir / "pending.jsonl"):
            if str(row.get("call_id") or "") in superseded_call_ids:
                continue
            pending.append(row)
    return {
        "variants": list(variants.values()),
        "attestations": attestations,
        "commentaries": commentaries,
        "pending": pending,
        "superseded_call_ids": sorted(superseded_call_ids),
    }
