"""Reprocesa en la pasada 2 las unidades PUV partidas entre páginas (Q-30).

Lee la auditoría de fronteras (`manifests/audits/puv-book1-page-boundaries.json`,
regenerada por este script), construye para cada frontera marcada `reprocess`
una unidad literal formada por los segmentos de ambas páginas (con las reglas
EDR-005 de unión de guion y conservación del salto de línea), y ejecuta la
pasada 2 (prompt v3) con contexto de ambas páginas.

Salvaguardas:
- dry-run por defecto; `--real` exige `--authorized-by`, `--max-tokens`,
  `--max-usd`;
- caché por hash de prompt/esquema/modelo/parámetros/texto de usuario;
- cupo diario duro y registro en `logs/api_usage.jsonl`;
- no modifica los artefactos originales de extracción; la corrección se
  guarda en un run nuevo con manifiesto y trazabilidad a ambas páginas;
- las fronteras sin solución (`unresolved_missing_scan_pages` y
  `separate_entries`) no se reprocesan.

Uso:
    uv run python scripts/reprocess_puv_page_boundaries.py
    uv run python scripts/reprocess_puv_page_boundaries.py --real \
        --authorized-by "Josua Anton Sanz (responsable) - autorizacion marco 2026-12-28, Q-30" \
        --max-tokens 1000000 --max-usd 10.0 \
        --run-id puv-boundary-corrections-20261229-01 --concurrency 6
"""

from __future__ import annotations

import argparse
from datetime import datetime, timezone
import hashlib
import json
import math
from pathlib import Path
import sys
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
SCRIPTS_DIR = Path(__file__).resolve().parent
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from imitatio.api.base import ProviderError, VisionRequest  # noqa: E402
from imitatio.api.openai_responses import (  # noqa: E402
    OpenAIResponsesProvider,
    resolve_api_key,
)
from imitatio.core.books import book_slug, normalize_book  # noqa: E402
from imitatio.core.config import load_models_config  # noqa: E402
from imitatio.core.hashing import sha256_text  # noqa: E402
from imitatio.core.pricing import get_model_pricing  # noqa: E402
from imitatio.core.quota import check_quota, record_usage  # noqa: E402
from imitatio.extraction.boundaries import merge_boundary_components  # noqa: E402
from imitatio.ocr.prompting import (  # noqa: E402
    api_response_schema,
    canonical_json,
    split_frontmatter,
)

from audit_puv_page_boundaries import audit, audit_filename  # noqa: E402
from extract_puv_variants_experiment import (  # noqa: E402
    _analyze_output,
    _chapter_context,
    _json_write,
    _load_catalog,
    _read_cache,
    _schema_errors,
    _write_cache,
)

UNIT_PROMPT = ROOT / "prompts" / "extraction" / "puyol-variant-unit-v3.md"
UNIT_SCHEMA = ROOT / "schemas" / "puv-variant-unit.schema.json"
AUDIT_PATH = ROOT / "manifests" / "audits" / "puv-book1-page-boundaries.json"
DEFAULT_RUN_ID = "puv-boundary-corrections-20261229-01"


def audit_path_for_book(book: int = 1) -> Path:
    return ROOT / "manifests" / "audits" / audit_filename(book)


def _make_call(
    *,
    call_id: str,
    system_prompt: str,
    user_text: str,
    schema: dict[str, Any],
    api_schema: dict[str, Any],
    model_name: str,
    reasoning_effort: str | None,
    max_output_tokens: int,
    pricing: Any,
    chunk_text: str,
) -> dict[str, Any]:
    prompt_chars = len(system_prompt) + len(user_text) + len(canonical_json(api_schema))
    input_tokens = math.ceil(prompt_chars / 3) + 64
    cache_payload = {
        "kind": "puv_boundary_reprocess",
        "model": model_name,
        "reasoning_effort": reasoning_effort,
        "max_output_tokens": max_output_tokens,
        "prompt_sha256": sha256_text(system_prompt),
        "schema_sha256": sha256_text(canonical_json(api_schema)),
        "user_text": user_text,
    }
    cache_key = sha256_text(canonical_json(cache_payload))
    cached = _read_cache(ROOT, cache_key)
    return {
        "stage": "variants",
        "call_id": call_id,
        "system_prompt": system_prompt,
        "user_text": user_text,
        "schema": schema,
        "api_schema": api_schema,
        "cache_key": cache_key,
        "cache_hit": cached is not None,
        "cached_output": cached.get("output") if cached else None,
        "input_tokens_est": input_tokens,
        "worst_cost_usd": pricing.estimate_cost(
            input_tokens=input_tokens, output_tokens=max_output_tokens
        ),
        "chunk_text": chunk_text,
        "metadata": {},
    }


def _load_segments(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def build_boundary_units(
    root: Path,
    ocr_run: str,
    *,
    book: int = 1,
    run_dirs: list[str] | None = None,
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    audit_data = audit(root, ocr_run, book=book, run_dirs=run_dirs)
    units: list[dict[str, Any]] = []
    for boundary in audit_data["boundaries"]:
        if boundary.get("decision") != "reprocess":
            continue
        left_run = boundary["left_run"]
        right_run = boundary["right_run"]
        left_pdf = int(boundary["left_pdf_page"])
        right_pdf = int(boundary["right_pdf_page"])
        left_path = root / "data" / "ocr-experiments" / left_run / "segments" / f"PUV-P{left_pdf:04d}-page.json"
        right_path = root / "data" / "ocr-experiments" / right_run / "segments" / f"PUV-P{right_pdf:04d}-page.json"
        left_data = _load_segments(left_path)
        right_data = _load_segments(right_path)
        left_chunk = str(left_data.get("chunk_id") or f"PUV-P{left_pdf:04d}-page")
        right_chunk = str(right_data.get("chunk_id") or f"PUV-P{right_pdf:04d}-page")
        left_by_id = {str(s["segment_id"]): s for s in left_data.get("segments") or []}
        right_by_id = {str(s["segment_id"]): s for s in right_data.get("segments") or []}
        extra_ids = [str(x) for x in (boundary.get("extra_left_segment_ids") or [])]
        left_ids = extra_ids + [str(boundary["left_segment_id"])]
        # Mantener el orden físico de la página izquierda.
        left_order = [
            str(s["segment_id"])
            for s in left_data.get("segments") or []
            if str(s["segment_id"]) in set(left_ids)
        ]
        missing_ids = [sid for sid in left_ids if sid not in left_by_id]
        if missing_ids:
            raise SystemExit(f"Faltan segmentos izquierdos {missing_ids} en {left_path}")
        right_id = str(boundary["right_segment_id"])
        if right_id not in right_by_id:
            raise SystemExit(f"Falta segmento derecho {right_id} en {right_path}")
        components: list[dict[str, Any]] = []
        for sid in left_order:
            seg = left_by_id[sid]
            components.append(
                {
                    "side": "left",
                    "pdf_page": left_pdf,
                    "printed_page": boundary.get("left_printed_page"),
                    "run_id": left_run,
                    "chunk_id": left_chunk,
                    "segment_id": sid,
                    "kind": seg.get("kind"),
                    "marker": seg.get("marker"),
                    "raw_text": str(seg.get("raw_text") or ""),
                    "call_id": f"{left_chunk}__{sid}",
                }
            )
        rseg = right_by_id[right_id]
        components.append(
            {
                "side": "right",
                "pdf_page": right_pdf,
                "printed_page": boundary.get("right_printed_page"),
                "run_id": right_run,
                "chunk_id": right_chunk,
                "segment_id": right_id,
                "kind": rseg.get("kind"),
                "marker": rseg.get("marker"),
                "raw_text": str(rseg.get("raw_text") or ""),
                "call_id": f"{right_chunk}__{right_id}",
            }
        )
        merged = merge_boundary_components(components)
        boundary_id = str(boundary["boundary_id"])
        call_id = f"PUV-B{left_pdf:04d}-P{right_pdf:04d}"
        chapter_left = _chapter_context(root, left_pdf)
        chapter_right = _chapter_context(root, right_pdf)
        units.append(
            {
                "boundary_id": boundary_id,
                "call_id": call_id,
                "left_pdf_page": left_pdf,
                "right_pdf_page": right_pdf,
                "left_printed_page": boundary.get("left_printed_page"),
                "right_printed_page": boundary.get("right_printed_page"),
                "split_kind": boundary.get("split_kind"),
                "context_strategy": boundary.get("context_strategy"),
                "component_call_ids": [c["call_id"] for c in components],
                "components": [
                    {
                        "side": c["side"],
                        "pdf_page": c["pdf_page"],
                        "printed_page": c["printed_page"],
                        "segment_id": c["segment_id"],
                        "kind": c["kind"],
                        "marker": c["marker"],
                        "call_id": c["call_id"],
                    }
                    for c in components
                ],
                "merge_rules": merged["merge_rules"],
                "merge_steps": merged["steps"],
                "raw_text": merged["text"],
                "raw_text_sha256": hashlib.sha256(merged["text"].encode("utf-8")).hexdigest(),
                "chapter_context_left": chapter_left,
                "chapter_context_right": chapter_right,
            }
        )
    return units, audit_data


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--real", action="store_true")
    parser.add_argument("--authorized-by", default=None)
    parser.add_argument("--max-tokens", type=int, default=None)
    parser.add_argument("--max-usd", type=float, default=None)
    parser.add_argument("--book", type=int, default=1, help="Libro 1-4 (por defecto 1).")
    parser.add_argument("--run-id", default=None)
    parser.add_argument("--ocr-run", default="20261228-book1-ocr-v1-01")
    parser.add_argument("--audit-path", default=None)
    parser.add_argument("--run-dir", action="append", default=None)
    parser.add_argument("--unit-prompt", default=str(UNIT_PROMPT.relative_to(ROOT)).replace("\\", "/"))
    parser.add_argument("--max-output-tokens", type=int, default=5000)
    parser.add_argument("--concurrency", type=int, default=1)
    parser.add_argument("--write-audit", action="store_true", help="Regenera el informe de auditoría.")
    args = parser.parse_args()
    book = normalize_book(args.book)
    if args.run_id is None:
        args.run_id = (
            DEFAULT_RUN_ID
            if book == 1
            else f"puv-{book_slug(book)}-boundary-corrections"
        )
    audit_path = (
        Path(args.audit_path)
        if args.audit_path
        else audit_path_for_book(book)
    )
    if not audit_path.is_absolute():
        audit_path = ROOT / audit_path

    units, audit_data = build_boundary_units(
        ROOT, args.ocr_run, book=book, run_dirs=args.run_dir
    )
    if args.write_audit:
        _json_write(audit_path, audit_data)

    unit_prompt_path = ROOT / args.unit_prompt
    meta_unit, prompt_unit = split_frontmatter(unit_prompt_path.read_text(encoding="utf-8"))
    schema_unit = json.loads(UNIT_SCHEMA.read_text(encoding="utf-8"))
    api_unit = api_response_schema(schema_unit)
    catalog, known_sigla, _known_names = _load_catalog(ROOT)
    models_cfg = load_models_config(ROOT)
    role = (models_cfg.get("models") or {})["variant_extraction"]
    model_name = str(role["model"])
    provider_name = str(role["provider"])
    reasoning_effort = role.get("reasoning_effort")
    pricing = get_model_pricing(ROOT, provider_name, model_name)

    system_prompt = prompt_unit + "\n\n## Catálogo de testigos\n\n" + catalog
    calls: list[dict[str, Any]] = []
    for unit in units:
        user_payload = {
            "segment_id": unit["call_id"],
            "source_chunk_id": unit["boundary_id"],
            "page": {
                "source_id": "PUV",
                "pdf_page": unit["left_pdf_page"],
                "printed_page": unit["left_printed_page"],
                "boundary_right_pdf_page": unit["right_pdf_page"],
                "boundary_right_printed_page": unit["right_printed_page"],
                "chapter_context": unit["chapter_context_left"],
                "boundary_right_chapter_context": unit["chapter_context_right"],
            },
            "pass1_kind": unit["components"][0].get("kind"),
            "marker": unit["components"][0].get("marker"),
            "boundary_context": {
                "boundary_id": unit["boundary_id"],
                "left_pdf_page": unit["left_pdf_page"],
                "right_pdf_page": unit["right_pdf_page"],
                "merge_rules": unit["merge_rules"],
                "components": unit["components"],
                "note": (
                    "Texto unido mecánicamente a través de una frontera de página "
                    "(Q-30). No se ha añadido ni corregido texto; solo se aplicó la "
                    "unión de guion de partición EDR-005 cuando corresponde."
                ),
            },
            "raw_text": unit["raw_text"],
            "instruction": (
                "Transforma esta unidad de variante unida entre dos páginas según "
                "el esquema. Conserva el texto literal, no completes cortes y "
                "devuelve solo el JSON."
            ),
        }
        user_text = json.dumps(user_payload, ensure_ascii=False, indent=2)
        call = _make_call(
            call_id=unit["call_id"],
            system_prompt=system_prompt,
            user_text=user_text,
            schema=schema_unit,
            api_schema=api_unit,
            model_name=model_name,
            reasoning_effort=reasoning_effort,
            max_output_tokens=args.max_output_tokens,
            pricing=pricing,
            chunk_text=unit["raw_text"],
        )
        call["metadata"] = {
            "boundary_id": unit["boundary_id"],
            "pdf_page": unit["left_pdf_page"],
            "right_pdf_page": unit["right_pdf_page"],
            "left_printed_page": unit["left_printed_page"],
            "right_printed_page": unit["right_printed_page"],
            "component_call_ids": unit["component_call_ids"],
        }
        calls.append(call)

    worst_tokens = sum(
        (0 if c["cache_hit"] else c["input_tokens_est"] + args.max_output_tokens)
        for c in calls
    )
    worst_cost = sum(0 if c["cache_hit"] else c["worst_cost_usd"] for c in calls)
    print(
        f"Correcciones de frontera PUV: {len(calls)} unidad(es) a reprocesar; "
        f"techo {worst_tokens:,} tokens / ${worst_cost:.6f}"
    )
    print(
        f"Fronteras auditadas: {audit_data['boundaries_total']} "
        f"(reprocesar: {audit_data['decision_counts'].get('reprocess', 0)}, "
        f"hueco: {audit_data['decision_counts'].get('unresolved_missing_scan_pages', 0)}, "
        f"separadas: {audit_data['decision_counts'].get('separate_entries', 0)})"
    )
    for c in calls:
        print(
            f"  {c['call_id']}: {len(c['chunk_text'])} chars, ~{c['input_tokens_est']:,} tok, "
            f"techo ${c['worst_cost_usd']:.6f}"
            + (" [caché]" if c["cache_hit"] else "")
        )
    if not args.real:
        print("Dry-run: no se llama a la API ni se escribe nada.")
        return
    if not args.authorized_by or not args.authorized_by.strip():
        raise SystemExit("--real exige --authorized-by")
    if not args.max_tokens or args.max_tokens <= 0:
        raise SystemExit("--real exige --max-tokens positivo")
    if args.max_usd is None or args.max_usd <= 0:
        raise SystemExit("--real exige --max-usd positivo")
    if worst_tokens > args.max_tokens:
        raise SystemExit(f"El techo ({worst_tokens:,}) supera --max-tokens {args.max_tokens:,}")
    if worst_cost > args.max_usd + 1e-9:
        raise SystemExit(f"El techo (${worst_cost:.6f}) supera --max-usd ${args.max_usd:.2f}")
    check_quota(ROOT, worst_tokens, provider=provider_name)
    api_key = resolve_api_key(ROOT, "OPENAI_API_KEY")
    if not api_key:
        raise SystemExit("Falta OPENAI_API_KEY")

    execution = models_cfg.get("execution_policy") or {}
    provider = OpenAIResponsesProvider(
        api_key,
        base_url=str(execution.get("api_base_url") or "https://api.openai.com/v1/responses"),
        max_retries=int(execution.get("max_retries", 3)),
        backoff_base=float(execution.get("retry_backoff_base_seconds", 2.0)),
        timeout=float(execution.get("request_timeout_seconds", 300)),
    )
    run_dir = ROOT / "data" / "ocr-experiments" / args.run_id
    if run_dir.exists() and (run_dir / "manifest.json").is_file():
        manifest = json.loads((run_dir / "manifest.json").read_text(encoding="utf-8"))
        manifest["authorized_by"] = args.authorized_by
        manifest["limits"] = {"max_tokens": args.max_tokens, "max_usd": args.max_usd}
        manifest["status"] = "running"
        manifest["finished_at"] = None
    else:
        if run_dir.exists():
            raise SystemExit(f"Directorio existente sin manifiesto: {run_dir}")
        run_dir.mkdir(parents=True)
        manifest = {
            "kind": "puv_page_boundary_corrections",
            "approach": "boundary_two_pass_overlay",
            "book": book,
            "run_id": args.run_id,
            "created_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "finished_at": None,
            "status": "running",
            "authorized_by": args.authorized_by,
            "limits": {"max_tokens": args.max_tokens, "max_usd": args.max_usd},
            "model": {
                "provider": provider_name,
                "model": model_name,
                "role": "variant_extraction",
                "reasoning_effort": reasoning_effort,
            },
            "prompts": {
                "variants": {
                    "path": unit_prompt_path.relative_to(ROOT).as_posix(),
                    "version": meta_unit.get("version"),
                    "prompt_id": meta_unit.get("prompt_id"),
                }
            },
            "schemas": {"variants": UNIT_SCHEMA.relative_to(ROOT).as_posix()},
            "ocr_run": args.ocr_run,
            "audit": audit_path.relative_to(ROOT).as_posix(),
            "boundary_units_file": "boundary_units.json",
            "max_output_tokens": args.max_output_tokens,
            "concurrency": args.concurrency,
            "calls": [],
            "usage": {
                "input_tokens": 0,
                "output_tokens": 0,
                "cached_tokens": 0,
                "total_tokens": 0,
                "cost_usd": 0.0,
            },
            "errors": [],
            "analysis": {},
        }
        _json_write(run_dir / "boundary_units.json", {"kind": "puv_boundary_units", "ocr_run": args.ocr_run, "audit": audit_path.relative_to(ROOT).as_posix(), "units": units})
    _json_write(run_dir / "manifest.json", manifest)
    if not (run_dir / "boundary_units.json").is_file():
        _json_write(run_dir / "boundary_units.json", {"kind": "puv_boundary_units", "ocr_run": args.ocr_run, "audit": audit_path.relative_to(ROOT).as_posix(), "units": units})

    spent_tokens = int(manifest["usage"].get("total_tokens", 0))
    spent_cost = float(manifest["usage"].get("cost_usd", 0.0))

    def analyze_single(output: dict[str, Any], text: str, errors: list[str]) -> dict[str, Any]:
        wrapper = {
            "chunk_id": output.get("segment_id"),
            "entries": [output],
            "orphan_fragments": [],
            "warnings": [],
        }
        return _analyze_output(wrapper, text, known_sigla, schema_errors=errors)

    def write_request(call: dict[str, Any]) -> None:
        _json_write(
            run_dir / "requests" / "variants" / f"{call['call_id']}.json",
            {
                "stage": "variants",
                "call_id": call["call_id"],
                "metadata": call["metadata"],
                "model": model_name,
                "prompts": manifest["prompts"],
                "schemas": manifest["schemas"],
                "user_text": call["user_text"],
            },
        )

    def finalize(call: dict[str, Any], record: dict[str, Any], parsed: dict[str, Any] | None, errors: list[str]) -> None:
        if parsed is None or errors:
            return
        if not call["cache_hit"]:
            _write_cache(
                ROOT,
                call["cache_key"],
                {
                    "created_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                    "model": model_name,
                    "call_id": call["call_id"],
                    "output": parsed,
                },
            )
        _json_write(run_dir / "variants" / f"{call['call_id']}.json", parsed)
        record["analysis"] = analyze_single(parsed, call["chunk_text"], errors)

    def base_record(call: dict[str, Any]) -> dict[str, Any]:
        return {
            "stage": "variants",
            "call_id": call["call_id"],
            "metadata": call["metadata"],
            "cache_key": call["cache_key"],
            "cache_hit": call["cache_hit"],
            "status": None,
            "usage": None,
            "cost_usd": 0.0,
            "schema_errors": [],
            "analysis": None,
        }

    def cached_record(call: dict[str, Any]) -> dict[str, Any]:
        record = base_record(call)
        parsed = call["cached_output"]
        errors = _schema_errors(parsed, call["schema"]) if parsed is not None else ["caché sin salida"]
        record.update({"status": "cached", "schema_errors": errors})
        finalize(call, record, parsed, errors)
        return record

    def api_call(call: dict[str, Any]) -> Any:
        request = VisionRequest(
            model=model_name,
            system_prompt=call["system_prompt"],
            user_text=call["user_text"],
            image_bytes=b"",
            image_mime_type="image/png",
            image_sha256=sha256_text(call["chunk_text"]),
            response_schema=call["api_schema"],
            schema_name="puv_variant_unit",
            detail="original",
            max_output_tokens=args.max_output_tokens,
            reasoning_effort=reasoning_effort,
            store=False,
            include_image=False,
        )
        return provider.transcribe_vision(request)

    def result_record(call: dict[str, Any], result: Any) -> dict[str, Any]:
        nonlocal spent_tokens, spent_cost
        record = base_record(call)
        cost = pricing.estimate_cost(
            input_tokens=result.input_tokens,
            output_tokens=result.output_tokens,
            cached_input_tokens=result.cached_tokens,
        )
        spent_tokens += result.total_tokens
        spent_cost += cost
        if result.total_tokens > 0:
            record_usage(
                ROOT,
                model=model_name,
                input_tokens=result.input_tokens,
                output_tokens=result.output_tokens,
                run_id=args.run_id,
                provider=provider_name,
                extra={
                    "experiment": "puv-boundary-reprocess",
                    "stage": "variants",
                    "call_id": call["call_id"],
                    "pdf_page": call["metadata"].get("pdf_page"),
                    "right_pdf_page": call["metadata"].get("right_pdf_page"),
                    "boundary_id": call["metadata"].get("boundary_id"),
                    "cached_tokens": result.cached_tokens,
                    "response_id": result.response_id,
                    "prompt_id": manifest["prompts"]["variants"].get("prompt_id"),
                    "prompt_version": manifest["prompts"]["variants"].get("version"),
                },
            )
        manifest["usage"]["input_tokens"] += result.input_tokens
        manifest["usage"]["output_tokens"] += result.output_tokens
        manifest["usage"]["cached_tokens"] += result.cached_tokens
        manifest["usage"]["total_tokens"] += result.total_tokens
        manifest["usage"]["cost_usd"] = round(spent_cost, 6)
        _json_write(
            run_dir / "responses" / "variants" / f"{call['call_id']}.json",
            {
                "status": result.status,
                "response_id": result.response_id,
                "model": result.response_model,
                "usage": result.raw.get("usage") if isinstance(result.raw, dict) else None,
                "raw": result.raw,
            },
        )
        parsed = None
        errors: list[str] = []
        if result.status == "completed" and result.output_text:
            try:
                parsed = json.loads(result.output_text)
                errors = _schema_errors(parsed, call["schema"])
            except json.JSONDecodeError as exc:
                errors = [str(exc)]
        else:
            errors = [f"{result.status}: {result.error}"]
        record.update(
            {
                "status": result.status,
                "usage": {
                    "input_tokens": result.input_tokens,
                    "output_tokens": result.output_tokens,
                    "cached_tokens": result.cached_tokens,
                    "total_tokens": result.total_tokens,
                },
                "cost_usd": round(cost, 6),
                "schema_errors": errors,
            }
        )
        if errors:
            manifest["errors"].append(
                {"stage": "variants", "call_id": call["call_id"], "schema_errors": errors}
            )
        finalize(call, record, parsed, errors)
        return record

    from concurrent.futures import FIRST_COMPLETED, ThreadPoolExecutor, wait

    reserved_tokens = 0
    reserved_cost = 0.0
    stop_status: str | None = None
    index = 0
    with ThreadPoolExecutor(max_workers=max(1, args.concurrency)) as pool:
        inflight: dict[Any, tuple[dict[str, Any], int, float]] = {}
        while index < len(calls) or inflight:
            while (
                stop_status is None
                and index < len(calls)
                and len(inflight) < max(1, args.concurrency)
            ):
                call = calls[index]
                index += 1
                write_request(call)
                if call["cache_hit"]:
                    record = cached_record(call)
                    manifest["calls"].append(record)
                    _json_write(run_dir / "manifest.json", manifest)
                    analysis = record.get("analysis") or {}
                    print(f"  [variants] {call['call_id']}: cached, lecturas {analysis.get('readings')}")
                    continue
                call_tokens = call["input_tokens_est"] + args.max_output_tokens
                if spent_tokens + reserved_tokens + call_tokens > args.max_tokens:
                    manifest["errors"].append({"stage": "variants", "call_id": call["call_id"], "error": "tope de tokens"})
                    stop_status = "stopped_on_limit"
                    break
                if spent_cost + reserved_cost + call["worst_cost_usd"] > args.max_usd + 1e-9:
                    manifest["errors"].append({"stage": "variants", "call_id": call["call_id"], "error": "tope de USD"})
                    stop_status = "stopped_on_limit"
                    break
                try:
                    check_quota(ROOT, call_tokens + reserved_tokens, provider=provider_name)
                except Exception as exc:
                    manifest["errors"].append({"stage": "variants", "call_id": call["call_id"], "error": str(exc)})
                    stop_status = "stopped_on_quota"
                    break
                reserved_tokens += call_tokens
                reserved_cost += call["worst_cost_usd"]
                print(f"  [variants] {call['call_id']} ({len(call['chunk_text'])} chars)…")
                inflight[pool.submit(api_call, call)] = (call, call_tokens, call["worst_cost_usd"])
            if not inflight:
                if stop_status is not None:
                    break
                continue
            done, _ = wait(inflight, return_when=FIRST_COMPLETED)
            for future in done:
                call, call_tokens, worst_cost = inflight.pop(future)
                reserved_tokens -= call_tokens
                reserved_cost -= worst_cost
                try:
                    result = future.result()
                except ProviderError as exc:
                    manifest["errors"].append({"stage": "variants", "call_id": call["call_id"], "error": str(exc)})
                    record = base_record(call)
                    record["status"] = "provider_error"
                    manifest["calls"].append(record)
                    stop_status = "stopped_on_error"
                    _json_write(run_dir / "manifest.json", manifest)
                    print(f"    [variants] {call['call_id']}: error de proveedor")
                    continue
                record = result_record(call, result)
                manifest["calls"].append(record)
                if result.status == "completed":
                    pass
                else:
                    stop_status = "stopped_on_error"
                _json_write(run_dir / "manifest.json", manifest)
                analysis = record.get("analysis") or {}
                print(
                    f"    [variants] {call['call_id']}: {record['status']}: "
                    + (f"{record['usage']['total_tokens']:,} tokens, " if record.get("usage") else "")
                    + f"errores esquema {len(record.get('schema_errors') or [])}"
                    + f", lecturas {analysis.get('readings')}"
                )
            if stop_status is not None:
                while inflight:
                    done2, _ = wait(inflight, return_when=FIRST_COMPLETED)
                    for future in done2:
                        call, call_tokens, worst_cost = inflight.pop(future)
                        reserved_tokens -= call_tokens
                        reserved_cost -= worst_cost
                        try:
                            result = future.result()
                        except ProviderError as exc:
                            manifest["errors"].append({"stage": "variants", "call_id": call["call_id"], "error": str(exc)})
                            record = base_record(call)
                            record["status"] = "provider_error"
                            manifest["calls"].append(record)
                            continue
                        record = result_record(call, result)
                        manifest["calls"].append(record)
                        _json_write(run_dir / "manifest.json", manifest)
    if stop_status is not None:
        manifest["status"] = stop_status
    elif manifest["status"] == "running":
        manifest["status"] = "completed_with_errors" if manifest["errors"] else "completed"
    manifest["finished_at"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
    analyses = {
        f"variants:{call['call_id']}": call.get("analysis")
        for call in manifest["calls"]
        if call.get("analysis") is not None
    }
    manifest["analysis"] = analyses
    _json_write(run_dir / "manifest.json", manifest)
    _json_write(run_dir / "analysis.json", analyses)
    print(
        f"Fin: {manifest['status']} — {spent_tokens:,} tokens acumulados, "
        f"${spent_cost:.6f}; directorio {run_dir}"
    )
    if manifest["status"] not in {"completed"}:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
