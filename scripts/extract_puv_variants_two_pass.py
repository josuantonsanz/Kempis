"""Experimento de extracción de variantes de PUV en dos pasadas (Puyol).

Pasada 1 (`segments`): aísla unidades textuales literales del OCR de PUV
(encabezados, unidades de variante, comentarios, traducciones, números de
página) con `schemas/puv-segments.schema.json`.

Pasada 2 (`variants`): transforma cada unidad `variant_unit` aislada en lema,
lecturas, siglas/nombres explícitos, colectivas y comentario con
`schemas/puv-variant-unit.schema.json`.

Por defecto es dry-run. Con `--real` exige `--authorized-by`, `--max-tokens` y
`--max-usd`; comprueba cupo, registra consumo en `logs/api_usage.jsonl` y guarda
peticiones, respuestas y salidas en `data/ocr-experiments/<run-id>/`.

Uso:
    uv run python scripts/extract_puv_variants_two_pass.py --stage segments
    uv run python scripts/extract_puv_variants_two_pass.py --stage both --real \
        --authorized-by "..." --max-tokens 180000 --max-usd 1.80 \
        --run-id puv-variants-2pass-20261229-01
"""

from __future__ import annotations

import argparse
from collections import Counter
from datetime import datetime, timezone
import json
import math
from pathlib import Path
import re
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
from imitatio.core.config import load_models_config  # noqa: E402
from imitatio.core.hashing import sha256_text  # noqa: E402
from imitatio.core.pricing import get_model_pricing  # noqa: E402
from imitatio.core.quota import check_quota, record_usage  # noqa: E402
from imitatio.ocr.prompting import (  # noqa: E402
    api_response_schema,
    canonical_json,
    split_frontmatter,
)

from extract_puv_variants_experiment import (  # noqa: E402
    _analyze_output,
    _chapter_context,
    _json_write,
    _load_catalog,
    _load_ocr_pages,
    _read_cache,
    _schema_errors,
    _write_cache,
)

SEGMENTS_PROMPT = ROOT / "prompts" / "extraction" / "puyol-segments-v2.md"
SEGMENTS_SCHEMA = ROOT / "schemas" / "puv-segments.schema.json"
UNIT_PROMPT = ROOT / "prompts" / "extraction" / "puyol-variant-unit-v2.md"
UNIT_SCHEMA = ROOT / "schemas" / "puv-variant-unit.schema.json"
DEFAULT_PASS2_KINDS = "variant_unit,commentary,translation_example,other"


def _make_call(
    *,
    stage: str,
    call_id: str,
    system_prompt: str,
    user_text: str,
    schema: dict[str, Any],
    api_schema: dict[str, Any],
    model_name: str,
    reasoning_effort: str | None,
    max_output_tokens: int,
    pricing: Any,
    root: Path,
    chunk_text: str,
) -> dict[str, Any]:
    prompt_chars = len(system_prompt) + len(user_text) + len(canonical_json(api_schema))
    input_tokens = math.ceil(prompt_chars / 3) + 64
    cache_payload = {
        "kind": f"puv_apparatus_2pass_{stage}",
        "model": model_name,
        "reasoning_effort": reasoning_effort,
        "max_output_tokens": max_output_tokens,
        "prompt_sha256": sha256_text(system_prompt),
        "schema_sha256": sha256_text(canonical_json(api_schema)),
        "user_text": user_text,
    }
    cache_key = sha256_text(canonical_json(cache_payload))
    cached = _read_cache(root, cache_key)
    return {
        "stage": stage,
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


def _normalize_ws(value: str) -> str:
    return re.sub(r"\s+", " ", value).strip()


def _segments_analysis(output: dict[str, Any] | None, text: str) -> dict[str, Any]:
    data = _analyze_output({"entries": [], "warnings": []}, text, set(), schema_errors=[])
    if not isinstance(output, dict):
        return data
    segments = output.get("segments") or []
    cursor = 0
    found = 0
    not_found: list[str] = []
    covered = 0
    covered_norm = 0
    kinds: Counter[str] = Counter()
    norm_text = _normalize_ws(text)
    norm_cursor = 0
    norm_not_found: list[str] = []
    for seg in segments:
        if not isinstance(seg, dict):
            continue
        kinds[str(seg.get("kind"))] += 1
        raw = str(seg.get("raw_text") or "")
        pos = text.find(raw, cursor) if raw else -1
        if pos < 0:
            not_found.append(str(seg.get("segment_id")))
        else:
            found += 1
            covered += len(raw)
            cursor = pos + len(raw)
        norm_raw = _normalize_ws(raw)
        if norm_raw:
            npos = norm_text.find(norm_raw, norm_cursor)
            if npos < 0:
                norm_not_found.append(str(seg.get("segment_id")))
            else:
                covered_norm += len(norm_raw)
                norm_cursor = npos + len(norm_raw)
    data.update(
        {
            "entries": len(segments),
            "segment_kinds": dict(kinds),
            "segments_found_in_order": found,
            "segments_not_found": not_found,
            "segments_not_found_normalized": norm_not_found,
            "coverage_chars": covered,
            "text_chars": len(text),
            "coverage_ratio": round(covered / max(len(text), 1), 3),
            "coverage_ratio_normalized": round(
                covered_norm / max(len(norm_text), 1), 3
            ),
            "warnings": len(output.get("warnings") or []),
        }
    )
    return data


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--real", action="store_true")
    parser.add_argument("--authorized-by", default=None)
    parser.add_argument("--max-tokens", type=int, default=None)
    parser.add_argument("--max-usd", type=float, default=None)
    parser.add_argument("--run-id", default="puv-variants-2pass-20261229-02")
    parser.add_argument("--ocr-run", default="20261228-book1-ocr-v1-01")
    parser.add_argument("--pages", default="158,160")
    parser.add_argument("--max-output-tokens", type=int, default=6000)
    parser.add_argument("--concurrency", type=int, default=1, help="Llamadas en paralelo (1-8).")
    parser.add_argument("--stage", choices=["segments", "variants", "both"], default="segments")
    parser.add_argument(
        "--segments-prompt",
        default="prompts/extraction/puyol-segments-v2.md",
    )
    parser.add_argument(
        "--unit-prompt",
        default="prompts/extraction/puyol-variant-unit-v2.md",
    )
    parser.add_argument(
        "--pass2-kinds",
        default=DEFAULT_PASS2_KINDS,
        help="Tipos de segmento de la pasada 1 que se transforman en la pasada 2 (coma separada).",
    )
    args = parser.parse_args()
    pages = [int(p.strip()) for p in args.pages.split(",") if p.strip()]
    pass2_kinds = {k.strip() for k in args.pass2_kinds.split(",") if k.strip()}
    run_dir = ROOT / "data" / "ocr-experiments" / args.run_id

    segments_prompt_path = ROOT / args.segments_prompt
    unit_prompt_path = ROOT / args.unit_prompt
    meta_seg, prompt_seg = split_frontmatter(segments_prompt_path.read_text(encoding="utf-8"))
    schema_seg = json.loads(SEGMENTS_SCHEMA.read_text(encoding="utf-8"))
    api_seg = api_response_schema(schema_seg)
    meta_unit, prompt_unit = split_frontmatter(unit_prompt_path.read_text(encoding="utf-8"))
    schema_unit = json.loads(UNIT_SCHEMA.read_text(encoding="utf-8"))
    api_unit = api_response_schema(schema_unit)
    catalog, known_sigla, known_names = _load_catalog(ROOT)
    models_cfg = load_models_config(ROOT)
    role = (models_cfg.get("models") or {})["variant_extraction"]
    model_name = str(role["model"])
    provider_name = str(role["provider"])
    reasoning_effort = role.get("reasoning_effort")
    pricing = get_model_pricing(ROOT, provider_name, model_name)
    ocr_pages = _load_ocr_pages(ROOT, args.ocr_run, pages)

    def page_meta(page: int) -> dict[str, Any]:
        item = ocr_pages[page]
        return {
            "source_id": "PUV",
            "pdf_page": page,
            "printed_page": item.get("printed_page"),
            "chapter_context": _chapter_context(ROOT, page),
        }

    # Planificación de la pasada 1 (segmentos)
    seg_calls: list[dict[str, Any]] = []
    if args.stage in {"segments", "both"}:
        for page in pages:
            chunk_id = f"PUV-P{page:04d}-page"
            user_payload = {
                "chunk_id": chunk_id,
                "page": page_meta(page),
                "chunk_text": ocr_pages[page]["text"],
                "instruction": "Segmenta el tramo en unidades literales según el esquema. Devuelve solo el JSON.",
            }
            user_text = json.dumps(user_payload, ensure_ascii=False, indent=2)
            call = _make_call(
                stage="segments",
                call_id=chunk_id,
                system_prompt=prompt_seg,
                user_text=user_text,
                schema=schema_seg,
                api_schema=api_seg,
                model_name=model_name,
                reasoning_effort=reasoning_effort,
                max_output_tokens=args.max_output_tokens,
                pricing=pricing,
                root=ROOT,
                chunk_text=ocr_pages[page]["text"],
            )
            call["metadata"] = {"pdf_page": page}
            seg_calls.append(call)

    # Planificación de la pasada 2: requiere segmentos ya ejecutados/guardados
    unit_calls: list[dict[str, Any]] = []
    segments_by_page: dict[int, dict[str, Any]] = {}
    if args.stage in {"variants", "both"}:
        # Si es 'both' y estamos en dry-run, usamos los segmentos simulados del plan?
        # No: sin salida real de la pasada 1 no se pueden planificar las unidades;
        # se muestra solo el plan de la pasada 1 y se indica ejecutar primero segments.
        segment_files = {
            page: run_dir / "segments" / f"PUV-P{page:04d}-page.json" for page in pages
        }
        missing = [str(path) for path in segment_files.values() if not path.is_file()]
        if missing:
            if args.stage == "variants":
                raise SystemExit(
                    "Faltan segmentos de la pasada 1; ejecuta antes --stage segments. "
                    f"Faltan: {missing}"
                )
        else:
            for page, path in segment_files.items():
                segments_by_page[page] = json.loads(path.read_text(encoding="utf-8"))
            for page, output in segments_by_page.items():
                chunk_id = f"PUV-P{page:04d}-page"
                for seg in output.get("segments") or []:
                    if seg.get("kind") not in pass2_kinds:
                        continue
                    uid = f"{chunk_id}__{seg.get('segment_id')}"
                    raw = str(seg.get("raw_text") or "")
                    if not raw.strip():
                        continue
                    user_payload = {
                        "segment_id": uid,
                        "source_chunk_id": chunk_id,
                        "page": page_meta(page),
                        "pass1_kind": seg.get("kind"),
                        "marker": seg.get("marker"),
                        "raw_text": raw,
                        "instruction": (
                            "Transforma esta unidad aislada de variante según el esquema. "
                            "Devuelve solo el JSON; conserva el texto literal y no completes cortes."
                        ),
                    }
                    user_text = json.dumps(user_payload, ensure_ascii=False, indent=2)
                    call = _make_call(
                        stage="variants",
                        call_id=uid,
                        system_prompt=prompt_unit + "\n\n## Catálogo de testigos\n\n" + catalog,
                        user_text=user_text,
                        schema=schema_unit,
                        api_schema=api_unit,
                        model_name=model_name,
                        reasoning_effort=reasoning_effort,
                        max_output_tokens=args.max_output_tokens,
                        pricing=pricing,
                        root=ROOT,
                        chunk_text=raw,
                    )
                    call["metadata"] = {
                        "pdf_page": page,
                        "segment_id": seg.get("segment_id"),
                        "source_chunk_id": chunk_id,
                    }
                    unit_calls.append(call)

    all_planned = seg_calls + unit_calls
    worst_tokens = sum(
        (0 if c["cache_hit"] else c["input_tokens_est"] + args.max_output_tokens)
        for c in all_planned
    )
    worst_cost = sum(0 if c["cache_hit"] else c["worst_cost_usd"] for c in all_planned)
    print(
        f"Dos pasadas PUV: {len(seg_calls)} segmentación + {len(unit_calls)} unidades = "
        f"{len(all_planned)} llamada(s) planificadas; techo {worst_tokens:,} tokens / ${worst_cost:.6f}"
    )
    if args.stage in {"variants", "both"} and not unit_calls:
        print("  (La pasada 2 se planificará cuando existan segmentos de la pasada 1.)")
    for c in all_planned[:30]:
        print(
            f"  [{c['stage']}] {c['call_id']}: {len(c['chunk_text'])} chars, "
            f"~{c['input_tokens_est']:,} tok, techo ${c['worst_cost_usd']:.6f}"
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
    if args.stage == "both" and not unit_calls:
        print("Aviso: no hay unidades de la pasada 2 todavía (primera ejecución); se ejecutará solo la pasada 1. Vuelve a lanzar --stage variants tras revisar los segmentos.")
    if worst_tokens > args.max_tokens:
        raise SystemExit(f"El techo ({worst_tokens:,}) supera --max-tokens {args.max_tokens:,}")
    if worst_cost > args.max_usd + 1e-9:
        raise SystemExit(f"El techo (${worst_cost:.6f}) supera --max-usd {args.max_usd:.2f}")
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
    if run_dir.exists() and (run_dir / "manifest.json").is_file():
        manifest = json.loads((run_dir / "manifest.json").read_text(encoding="utf-8"))
        manifest["authorized_by"] = args.authorized_by
        manifest["limits"] = {"max_tokens": args.max_tokens, "max_usd": args.max_usd}
        manifest["prompts"] = {
            "segments": {"path": segments_prompt_path.relative_to(ROOT).as_posix(), "version": meta_seg.get("version"), "prompt_id": meta_seg.get("prompt_id")},
            "variants": {"path": unit_prompt_path.relative_to(ROOT).as_posix(), "version": meta_unit.get("version"), "prompt_id": meta_unit.get("prompt_id")},
        }
        manifest["status"] = "running"
        manifest["finished_at"] = None
    else:
        if run_dir.exists():
            raise SystemExit(f"Directorio existente sin manifiesto: {run_dir}")
        run_dir.mkdir(parents=True)
        manifest = {
            "kind": "variant_extraction_experiment",
            "approach": "two_pass",
            "run_id": args.run_id,
            "created_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "finished_at": None,
            "status": "running",
            "authorized_by": args.authorized_by,
            "limits": {"max_tokens": args.max_tokens, "max_usd": args.max_usd},
            "model": {"provider": provider_name, "model": model_name, "role": "variant_extraction", "reasoning_effort": reasoning_effort},
            "prompts": {
                "segments": {"path": segments_prompt_path.relative_to(ROOT).as_posix(), "version": meta_seg.get("version"), "prompt_id": meta_seg.get("prompt_id")},
                "variants": {"path": unit_prompt_path.relative_to(ROOT).as_posix(), "version": meta_unit.get("version"), "prompt_id": meta_unit.get("prompt_id")},
            },
            "schemas": {"segments": SEGMENTS_SCHEMA.relative_to(ROOT).as_posix(), "variants": UNIT_SCHEMA.relative_to(ROOT).as_posix()},
            "ocr_run": args.ocr_run,
            "pages": pages,
            "max_output_tokens": args.max_output_tokens,
            "concurrency": args.concurrency,
            "calls": [],
            "usage": {"input_tokens": 0, "output_tokens": 0, "cached_tokens": 0, "total_tokens": 0, "cost_usd": 0.0},
            "errors": [],
            "analysis": {},
        }
    spent_tokens = int(manifest["usage"].get("total_tokens", 0))
    spent_cost = float(manifest["usage"].get("cost_usd", 0.0))
    _json_write(run_dir / "manifest.json", manifest)

    def _analyze_single(output: dict[str, Any], text: str, sigla: set[str], errors: list[str]) -> dict[str, Any]:
        wrapper = {
            "chunk_id": output.get("segment_id"),
            "entries": [output],
            "orphan_fragments": [],
            "warnings": [],
        }
        return _analyze_output(wrapper, text, sigla, schema_errors=errors)

    def run_calls(calls: list[dict[str, Any]]) -> bool:
        nonlocal spent_tokens, spent_cost, manifest
        from concurrent.futures import FIRST_COMPLETED, ThreadPoolExecutor, wait

        reserved_tokens = 0
        reserved_cost = 0.0
        stop_status: str | None = None

        def write_request(call: dict[str, Any]) -> None:
            stage = call["stage"]
            call_id = call["call_id"]
            _json_write(
                run_dir / "requests" / stage / f"{call_id}.json",
                {
                    "stage": stage,
                    "call_id": call_id,
                    "metadata": call["metadata"],
                    "model": model_name,
                    "prompts": manifest["prompts"],
                    "schemas": manifest["schemas"],
                    "user_text": call["user_text"],
                },
            )

        def base_record(call: dict[str, Any]) -> dict[str, Any]:
            return {
                "stage": call["stage"],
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

        def finalize_output(
            call: dict[str, Any],
            record: dict[str, Any],
            parsed: dict[str, Any] | None,
            errors: list[str],
        ) -> None:
            if parsed is None or errors:
                return
            stage = call["stage"]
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
            subdir = "segments" if stage == "segments" else "variants"
            _json_write(run_dir / subdir / f"{call['call_id']}.json", parsed)
            if stage == "segments":
                record["analysis"] = _segments_analysis(parsed, call["chunk_text"])
            else:
                record["analysis"] = _analyze_single(
                    parsed, call["chunk_text"], known_sigla, errors
                )

        def cached_record(call: dict[str, Any]) -> dict[str, Any]:
            record = base_record(call)
            parsed = call["cached_output"]
            errors = (
                _schema_errors(parsed, call["schema"])
                if parsed is not None
                else ["caché sin salida"]
            )
            record.update({"status": "cached", "schema_errors": errors})
            finalize_output(call, record, parsed, errors)
            return record

        def api_call(call: dict[str, Any]) -> Any:
            stage = call["stage"]
            request = VisionRequest(
                model=model_name,
                system_prompt=call["system_prompt"],
                user_text=call["user_text"],
                image_bytes=b"",
                image_mime_type="image/png",
                image_sha256=sha256_text(call["chunk_text"]),
                response_schema=call["api_schema"],
                schema_name="puv_segments" if stage == "segments" else "puv_variant_unit",
                detail="original",
                max_output_tokens=args.max_output_tokens,
                reasoning_effort=reasoning_effort,
                store=False,
                include_image=False,
            )
            return provider.transcribe_vision(request)

        def result_record(call: dict[str, Any], result: Any) -> dict[str, Any]:
            nonlocal spent_tokens, spent_cost
            stage = call["stage"]
            call_id = call["call_id"]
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
                        "experiment": "puv-apparatus-2pass",
                        "stage": stage,
                        "call_id": call_id,
                        "pdf_page": call["metadata"].get("pdf_page"),
                        "cached_tokens": result.cached_tokens,
                        "response_id": result.response_id,
                        "prompt_id": manifest["prompts"][stage].get("prompt_id"),
                        "prompt_version": manifest["prompts"][stage].get("version"),
                    },
                )
            manifest["usage"]["input_tokens"] += result.input_tokens
            manifest["usage"]["output_tokens"] += result.output_tokens
            manifest["usage"]["cached_tokens"] += result.cached_tokens
            manifest["usage"]["total_tokens"] += result.total_tokens
            manifest["usage"]["cost_usd"] = round(spent_cost, 6)
            _json_write(
                run_dir / "responses" / stage / f"{call_id}.json",
                {
                    "status": result.status,
                    "response_id": result.response_id,
                    "model": result.response_model,
                    "usage": result.raw.get("usage") if isinstance(result.raw, dict) else None,
                    "raw": result.raw,
                },
            )
            parsed: dict[str, Any] | None = None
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
                    {"stage": stage, "call_id": call_id, "schema_errors": errors}
                )
            finalize_output(call, record, parsed, errors)
            return record

        with ThreadPoolExecutor(max_workers=max(1, args.concurrency)) as pool:
            inflight: dict[Any, tuple[dict[str, Any], int, float]] = {}
            index = 0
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
                        print(
                            f"  [{call['stage']}] {call['call_id']}: cached"
                            + (f", unidades {analysis.get('entries')}" if call["stage"] == "segments" and analysis else "")
                            + (f", lecturas {analysis.get('readings')}" if call["stage"] == "variants" and analysis else "")
                        )
                        continue
                    call_tokens = call["input_tokens_est"] + args.max_output_tokens
                    if spent_tokens + reserved_tokens + call_tokens > args.max_tokens:
                        manifest["errors"].append(
                            {"stage": call["stage"], "call_id": call["call_id"], "error": "tope de tokens"}
                        )
                        stop_status = "stopped_on_limit"
                        break
                    if spent_cost + reserved_cost + call["worst_cost_usd"] > args.max_usd + 1e-9:
                        manifest["errors"].append(
                            {"stage": call["stage"], "call_id": call["call_id"], "error": "tope de USD"}
                        )
                        stop_status = "stopped_on_limit"
                        break
                    try:
                        check_quota(ROOT, call_tokens + reserved_tokens, provider=provider_name)
                    except Exception as exc:
                        manifest["errors"].append(
                            {"stage": call["stage"], "call_id": call["call_id"], "error": str(exc)}
                        )
                        stop_status = "stopped_on_quota"
                        break
                    reserved_tokens += call_tokens
                    reserved_cost += call["worst_cost_usd"]
                    print(f"  [{call['stage']}] {call['call_id']} ({len(call['chunk_text'])} chars)…")
                    future = pool.submit(api_call, call)
                    inflight[future] = (call, call_tokens, call["worst_cost_usd"])

                if not inflight:
                    if stop_status is not None:
                        break
                    continue
                done, _ = wait(inflight, return_when=FIRST_COMPLETED)
                for future in done:
                    call, call_tokens, worst_cost = inflight.pop(future)
                    reserved_tokens -= call_tokens
                    reserved_cost -= worst_cost
                    record = base_record(call)
                    try:
                        result = future.result()
                    except ProviderError as exc:
                        manifest["errors"].append(
                            {"stage": call["stage"], "call_id": call["call_id"], "error": str(exc)}
                        )
                        record["status"] = "provider_error"
                        manifest["calls"].append(record)
                        _json_write(run_dir / "manifest.json", manifest)
                        stop_status = "stopped_on_error"
                        print(f"    [{call['stage']}] {call['call_id']}: error de proveedor")
                        continue
                    record = result_record(call, result)
                    manifest["calls"].append(record)
                    if result.status != "completed":
                        stop_status = "stopped_on_error"
                    _json_write(run_dir / "manifest.json", manifest)
                    analysis = record.get("analysis") or {}
                    print(
                        f"    [{call['stage']}] {call['call_id']}: {record['status']}: "
                        + (f"{record['usage']['total_tokens']:,} tokens, " if record.get("usage") else "")
                        + f"errores esquema {len(record.get('schema_errors') or [])}"
                        + (f", unidades {analysis.get('entries')}" if call["stage"] == "segments" and analysis else "")
                        + (f", lecturas {analysis.get('readings')}" if call["stage"] == "variants" and analysis else "")
                    )
                if stop_status is not None:
                    # Dejar terminar las llamadas ya en vuelo y registrarlas.
                    while inflight:
                        done2, _ = wait(inflight, return_when=FIRST_COMPLETED)
                        for future in done2:
                            call, call_tokens, worst_cost = inflight.pop(future)
                            reserved_tokens -= call_tokens
                            reserved_cost -= worst_cost
                            try:
                                result = future.result()
                            except ProviderError as exc:
                                manifest["errors"].append(
                                    {"stage": call["stage"], "call_id": call["call_id"], "error": str(exc)}
                                )
                                record = base_record(call)
                                record["status"] = "provider_error"
                                manifest["calls"].append(record)
                                continue
                            record = result_record(call, result)
                            manifest["calls"].append(record)
                            _json_write(run_dir / "manifest.json", manifest)
                    break
        if stop_status is not None:
            manifest["status"] = stop_status
            return False
        return True

    ok = True
    if seg_calls:
        ok = run_calls(seg_calls)
    if ok and args.stage in {"variants", "both"}:
        if not unit_calls and args.stage == "variants":
            print("No hay unidades variant_unit en los segmentos de la pasada 1.")
        elif unit_calls:
            ok = run_calls(unit_calls)
    if manifest["status"] == "running":
        manifest["status"] = "completed_with_errors" if manifest["errors"] else "completed"
    manifest["finished_at"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
    analyses = {
        f"{call['stage']}:{call['call_id']}": call.get("analysis")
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


if __name__ == "__main__":
    main()
