"""Experimento de extracción estructurada de variantes de PUV (Puyol).

Prueba a transformar «por tramitos» el OCR del aparato de PUV en entradas
estructuradas mediante GPT-5.6 Terra y el esquema
`schemas/puv-apparatus-chunk.schema.json`. Por defecto es un dry-run: no llama
a la API ni escribe nada. Con `--real` (y autorización marco del responsable)
respeta presupuesto, cupo diario, caché y registro en `logs/api_usage.jsonl`.

Uso:
    uv run python scripts/extract_puv_variants_experiment.py
    uv run python scripts/extract_puv_variants_experiment.py --real \
        --authorized-by "Josua Antón Sanz (responsable) - experimento variantes PUV" \
        --max-tokens 120000 --max-usd 2.00
"""

from __future__ import annotations

import argparse
from collections import Counter
from datetime import datetime, timezone
import json
import math
from pathlib import Path
import sys
from typing import Any

from jsonschema import Draft202012Validator
import yaml

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from imitatio.api.base import ProviderError, VisionRequest  # noqa: E402
from imitatio.api.openai_responses import (  # noqa: E402
    OpenAIResponsesProvider,
    resolve_api_key,
)
from imitatio.core.config import load_models_config  # noqa: E402
from imitatio.core.hashing import sha256_text  # noqa: E402
from imitatio.core.pricing import get_model_pricing  # noqa: E402
from imitatio.core.quota import check_quota, record_usage  # noqa: E402
from imitatio.ingest.page_maps import load_page_map  # noqa: E402
from imitatio.ocr.prompting import (  # noqa: E402
    api_response_schema,
    canonical_json,
    split_frontmatter,
)

PROMPT_PATH = ROOT / "prompts" / "extraction" / "puyol-apparatus-chunk-v1.md"
SCHEMA_PATH = ROOT / "schemas" / "puv-apparatus-chunk.schema.json"
DEFAULT_OCR_RUN = "20261228-book1-ocr-v1-01"
DEFAULT_RUN_ID = "puv-variants-exp-20261229-01"
MAX_OUTPUT_TOKENS = 8000


def _json_write(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(
        json.dumps(data, ensure_ascii=False, indent=2, default=str) + "\n",
        encoding="utf-8",
    )
    tmp.replace(path)


def _schema_errors(instance: Any, schema: dict[str, Any]) -> list[str]:
    out: list[str] = []
    for err in Draft202012Validator(schema).iter_errors(instance):
        path = "/".join(str(p) for p in err.absolute_path) or "<root>"
        out.append(f"{path}: {err.message}")
    return sorted(out)


def _load_catalog(root: Path) -> tuple[str, set[str], set[str]]:
    cfg = yaml.safe_load((root / "config" / "witnesses.yaml").read_text(encoding="utf-8"))
    lines: list[str] = []
    sigla: set[str] = set()
    names: set[str] = set()
    for witness in cfg.get("witnesses") or []:
        all_sigla = list(witness.get("puyol_sigla") or [])
        if witness.get("puyol_siglum") and witness["puyol_siglum"] not in all_sigla:
            all_sigla.insert(0, witness["puyol_siglum"])
        for item in all_sigla:
            sigla.add(str(item))
        name = witness.get("abbreviated_name")
        if name:
            names.add(str(name))
        line = (
            f"- {witness.get('witness_id')} | siglas: {', '.join(all_sigla) or '—'}"
            f" | nombre: {name or '—'}"
        )
        if witness.get("editorial_name"):
            line += f" | latín: {witness['editorial_name']}"
        lines.append(line)
    catalog = "\n".join(lines)
    return catalog, sigla, names


def _load_ocr_pages(
    root: Path, ocr_run: str, pages: list[int]
) -> dict[int, dict[str, Any]]:
    manifest_path = root / "data" / "ocr-runs" / ocr_run / "run.json"
    if not manifest_path.is_file():
        raise SystemExit(f"No existe el manifiesto OCR: {manifest_path}")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    by_page: dict[int, dict[str, Any]] = {}
    for entry in manifest.get("pages") or []:
        if entry.get("source_id") != "PUV":
            continue
        page = int(entry["pdf_page"])
        if page not in pages:
            continue
        artifact_path = root / entry["artifact"]
        if not artifact_path.is_file():
            continue
        artifact = json.loads(artifact_path.read_text(encoding="utf-8"))
        text = artifact.get("reading_text") or artifact.get("text") or ""
        by_page[page] = {
            "pdf_page": page,
            "printed_page": entry.get("printed_page"),
            "text": text,
            "transcription_id": artifact.get("transcription_id"),
            "artifact_path": entry["artifact"],
        }
    missing = [p for p in pages if p not in by_page]
    if missing:
        raise SystemExit(f"Faltan páginas PUV en el run OCR: {missing}")
    return by_page


def _chapter_context(root: Path, page: int) -> str | None:
    try:
        page_map = load_page_map(root, "PUV")
    except Exception:
        return None
    for entry in page_map.get("pages") or []:
        if int(entry.get("pdf_page", -1)) == page:
            chapters = entry.get("chapters") or []
            return ",".join(str(c) for c in chapters) if chapters else None
    return None


def _split_chunks(text: str, chunk_size: int) -> list[str]:
    lines = text.splitlines()
    chunks: list[str] = []
    current: list[str] = []
    current_len = 0
    for line in lines:
        if current and current_len + len(line) + 1 > chunk_size:
            chunks.append("\n".join(current))
            current = []
            current_len = 0
        current.append(line)
        current_len += len(line) + 1
    if current:
        chunks.append("\n".join(current))
    return chunks or [text]


def _build_chunks(
    root: Path,
    ocr_pages: dict[int, dict[str, Any]],
    *,
    pages: list[int],
    chunk_pages: list[int],
    variant: str,
    chunk_size: int,
) -> list[dict[str, Any]]:
    chunks: list[dict[str, Any]] = []
    if variant in {"page", "both"}:
        for page in pages:
            item = ocr_pages[page]
            chunks.append(
                {
                    "chunk_id": f"PUV-P{page:04d}-page",
                    "mode": "page",
                    "pdf_page": page,
                    "printed_page": item.get("printed_page"),
                    "chapter_context": _chapter_context(root, page),
                    "chunk_index": 1,
                    "chunk_count": 1,
                    "text": item["text"],
                    "transcription_id": item.get("transcription_id"),
                }
            )
    if variant in {"chunks", "both"}:
        for page in chunk_pages:
            item = ocr_pages[page]
            parts = _split_chunks(item["text"], chunk_size)
            for idx, part in enumerate(parts, 1):
                chunks.append(
                    {
                        "chunk_id": f"PUV-P{page:04d}-chunk{idx:02d}",
                        "mode": "chunks",
                        "pdf_page": page,
                        "printed_page": item.get("printed_page"),
                        "chapter_context": _chapter_context(root, page),
                        "chunk_index": idx,
                        "chunk_count": len(parts),
                        "text": part,
                        "transcription_id": item.get("transcription_id"),
                    }
                )
    return chunks


def _build_prompt(
    prompt_body: str,
    catalog: str,
    chunk: dict[str, Any],
) -> tuple[str, str]:
    system_prompt = (
        prompt_body
        + "\n\n## Catálogo de testigos (solo siglas/nombres; estado pendiente de verificación)\n\n"
        + catalog
    )
    user_payload = {
        "chunk_id": chunk["chunk_id"],
        "page": {
            "source_id": "PUV",
            "pdf_page": chunk["pdf_page"],
            "printed_page": chunk["printed_page"],
            "chapter_context": chunk["chapter_context"],
        },
        "chunk_index": chunk["chunk_index"],
        "chunk_count": chunk["chunk_count"],
        "mode": chunk["mode"],
        "chunk_text": chunk["text"],
        "instruction": (
            "Extrae las entradas del aparato de este tramo según el esquema. "
            "Devuelve solo el JSON; conserva el texto literal y no completes cortes."
        ),
    }
    user_text = json.dumps(user_payload, ensure_ascii=False, indent=2)
    return system_prompt, user_text


def _analyze_output(
    output: dict[str, Any] | None,
    chunk_text: str,
    known_sigla: set[str],
    *,
    schema_errors: list[str],
) -> dict[str, Any]:
    analysis: dict[str, Any] = {
        "schema_errors": schema_errors,
        "entries": 0,
        "readings": 0,
        "entry_kinds": {},
        "reading_kinds": {},
        "categories": {},
        "unknown_sigla": [],
        "source_span_not_found": 0,
        "evidence_quote_not_found": 0,
        "orphan_fragments": 0,
        "warnings": 0,
        "commentary_entries": 0,
    }
    if not isinstance(output, dict):
        return analysis
    entries = output.get("entries") or []
    analysis["entries"] = len(entries)
    entry_kinds: Counter[str] = Counter()
    reading_kinds: Counter[str] = Counter()
    categories: Counter[str] = Counter()
    unknown: set[str] = set()
    for entry in entries:
        if not isinstance(entry, dict):
            continue
        entry_kinds[str(entry.get("kind"))] += 1
        if entry.get("commentary"):
            analysis["commentary_entries"] += 1
        for cat in entry.get("categories") or []:
            categories[str(cat)] += 1
        span = str(entry.get("source_span") or "").strip()
        if span and span not in chunk_text:
            analysis["source_span_not_found"] += 1
        for reading in entry.get("readings") or []:
            if not isinstance(reading, dict):
                continue
            analysis["readings"] += 1
            reading_kinds[str(reading.get("kind"))] += 1
            for sig in reading.get("explicit_sigla") or []:
                token = str(sig)
                if token not in known_sigla:
                    unknown.add(token)
            quote = str(reading.get("evidence_quote") or "").strip()
            if quote and quote not in chunk_text:
                analysis["evidence_quote_not_found"] += 1
    analysis["entry_kinds"] = dict(entry_kinds)
    analysis["reading_kinds"] = dict(reading_kinds)
    analysis["categories"] = dict(categories)
    analysis["unknown_sigla"] = sorted(unknown)
    analysis["orphan_fragments"] = len(output.get("orphan_fragments") or [])
    analysis["warnings"] = len(output.get("warnings") or [])
    return analysis


def _read_cache(root: Path, key: str) -> dict[str, Any] | None:
    path = root / "data" / "ocr-cache" / "variants" / f"{key}.json"
    if not path.is_file():
        return None
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None
    return data if isinstance(data, dict) and data.get("cache_key") == key else None


def _write_cache(root: Path, key: str, payload: dict[str, Any]) -> None:
    path = root / "data" / "ocr-cache" / "variants" / f"{key}.json"
    _json_write(path, {"cache_key": key, **payload})


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--real", action="store_true", help="Ejecuta llamadas reales (por defecto dry-run).")
    parser.add_argument("--authorized-by", default=None)
    parser.add_argument("--max-tokens", type=int, default=None)
    parser.add_argument("--max-usd", type=float, default=None)
    parser.add_argument("--run-id", default=DEFAULT_RUN_ID)
    parser.add_argument("--ocr-run", default=DEFAULT_OCR_RUN)
    parser.add_argument("--pages", default="158,160", help="Páginas PUV para modo página (coma separada).")
    parser.add_argument("--chunk-pages", default="160", help="Páginas PUV para modo tramos.")
    parser.add_argument("--chunk-size", type=int, default=1000)
    parser.add_argument("--variant", choices=["page", "chunks", "both"], default="both")
    parser.add_argument("--max-output-tokens", type=int, default=MAX_OUTPUT_TOKENS)
    args = parser.parse_args()

    pages = [int(p.strip()) for p in args.pages.split(",") if p.strip()]
    chunk_pages = [int(p.strip()) for p in args.chunk_pages.split(",") if p.strip()]
    ocr_pages = _load_ocr_pages(ROOT, args.ocr_run, sorted(set(pages + chunk_pages)))
    chunks = _build_chunks(
        ROOT,
        ocr_pages,
        pages=pages,
        chunk_pages=chunk_pages,
        variant=args.variant,
        chunk_size=args.chunk_size,
    )

    meta, prompt_body = split_frontmatter(PROMPT_PATH.read_text(encoding="utf-8"))
    schema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
    api_schema = api_response_schema(schema)
    catalog, known_sigla, known_names = _load_catalog(ROOT)
    models_cfg = load_models_config(ROOT)
    role = (models_cfg.get("models") or {})["variant_extraction"]
    model_name = str(role["model"])
    provider_name = str(role["provider"])
    pricing = get_model_pricing(ROOT, provider_name, model_name)
    max_output_tokens = int(args.max_output_tokens)

    planned_calls: list[dict[str, Any]] = []
    for chunk in chunks:
        system_prompt, user_text = _build_prompt(prompt_body, catalog, chunk)
        prompt_chars = len(system_prompt) + len(user_text) + len(canonical_json(api_schema))
        input_tokens = math.ceil(prompt_chars / 3) + 64
        worst_cost = pricing.estimate_cost(
            input_tokens=input_tokens, output_tokens=max_output_tokens
        )
        cache_payload = {
            "kind": "puv_apparatus_chunk_experiment",
            "model": model_name,
            "reasoning_effort": role.get("reasoning_effort"),
            "max_output_tokens": max_output_tokens,
            "prompt_sha256": sha256_text(system_prompt),
            "schema_sha256": sha256_text(canonical_json(api_schema)),
            "user_text": user_text,
        }
        cache_key = sha256_text(canonical_json(cache_payload))
        cached = _read_cache(ROOT, cache_key)
        planned_calls.append(
            {
                "chunk": chunk,
                "system_prompt": system_prompt,
                "user_text": user_text,
                "system_prompt_sha256": sha256_text(system_prompt),
                "user_text_sha256": sha256_text(user_text),
                "cache_key": cache_key,
                "cache_hit": cached is not None,
                "cached_output": cached.get("output") if cached else None,
                "input_tokens_est": input_tokens,
                "worst_cost_usd": worst_cost,
            }
        )

    worst_tokens = sum(
        (0 if c["cache_hit"] else c["input_tokens_est"] + max_output_tokens)
        for c in planned_calls
    )
    worst_cost = sum(0 if c["cache_hit"] else c["worst_cost_usd"] for c in planned_calls)
    print(
        f"Experimento variantes PUV: {len(planned_calls)} llamada(s) planificada(s) "
        f"({sum(1 for c in planned_calls if c['cache_hit'])} en caché), "
        f"techo {worst_tokens:,} tokens / ${worst_cost:.6f}"
    )
    for c in planned_calls:
        ch = c["chunk"]
        print(
            f"  {ch['chunk_id']}: {len(ch['text'])} chars, "
            f"~{c['input_tokens_est']:,} tokens entrada, "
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
    run_dir = ROOT / "data" / "ocr-experiments" / args.run_id
    if run_dir.exists():
        raise SystemExit(f"Ya existe el directorio del experimento: {run_dir}")
    run_dir.mkdir(parents=True)
    manifest: dict[str, Any] = {
        "kind": "variant_extraction_experiment",
        "run_id": args.run_id,
        "created_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "finished_at": None,
        "status": "running",
        "authorized_by": args.authorized_by,
        "limits": {"max_tokens": args.max_tokens, "max_usd": args.max_usd},
        "model": {"provider": provider_name, "model": model_name, "role": "variant_extraction", "reasoning_effort": role.get("reasoning_effort")},
        "prompt": {"path": PROMPT_PATH.relative_to(ROOT).as_posix(), "version": meta.get("version"), "prompt_id": meta.get("prompt_id")},
        "schema": SCHEMA_PATH.relative_to(ROOT).as_posix(),
        "ocr_run": args.ocr_run,
        "config": {"variant": args.variant, "pages": pages, "chunk_pages": chunk_pages, "chunk_size": args.chunk_size, "max_output_tokens": max_output_tokens},
        "calls": [],
        "usage": {"input_tokens": 0, "output_tokens": 0, "cached_tokens": 0, "total_tokens": 0, "cost_usd": 0.0},
        "errors": [],
        "analysis": {},
    }
    _json_write(run_dir / "manifest.json", manifest)

    spent_tokens = 0
    spent_cost = 0.0
    all_analyses: dict[str, Any] = {}
    for call in planned_calls:
        chunk = call["chunk"]
        chunk_id = chunk["chunk_id"]
        record: dict[str, Any] = {
            "chunk_id": chunk_id,
            "mode": chunk["mode"],
            "pdf_page": chunk["pdf_page"],
            "chunk_chars": len(chunk["text"]),
            "cache_key": call["cache_key"],
            "cache_hit": call["cache_hit"],
            "status": None,
            "usage": None,
            "cost_usd": 0.0,
            "schema_errors": [],
            "analysis": None,
        }
        _json_write(
            run_dir / "requests" / f"{chunk_id}.json",
            {
                "chunk_id": chunk_id,
                "chunk": chunk,
                "model": model_name,
                "prompt": {
                    "path": PROMPT_PATH.relative_to(ROOT).as_posix(),
                    "version": meta.get("version"),
                    "prompt_id": meta.get("prompt_id"),
                },
                "schema": SCHEMA_PATH.relative_to(ROOT).as_posix(),
                "system_prompt_sha256": call["system_prompt_sha256"],
                "user_text": call["user_text"],
            },
        )
        if call["cache_hit"]:
            output = call["cached_output"]
            errors = _schema_errors(output, schema) if output is not None else ["caché sin salida"]
            record["status"] = "cached"
            record["schema_errors"] = errors
            analysis = _analyze_output(output, chunk["text"], known_sigla, schema_errors=errors)
            record["analysis"] = analysis
            all_analyses[chunk_id] = analysis
            if output is not None:
                _json_write(run_dir / "outputs" / f"{chunk_id}.json", output)
            manifest["calls"].append(record)
            _json_write(run_dir / "manifest.json", manifest)
            print(f"  {chunk_id}: caché, errores esquema {len(errors)}")
            continue

        call_tokens = call["input_tokens_est"] + max_output_tokens
        if spent_tokens + call_tokens > args.max_tokens:
            manifest["errors"].append({"chunk_id": chunk_id, "error": "tope de tokens"})
            manifest["status"] = "stopped_on_limit"
            break
        if spent_cost + call["worst_cost_usd"] > args.max_usd + 1e-9:
            manifest["errors"].append({"chunk_id": chunk_id, "error": "tope de USD"})
            manifest["status"] = "stopped_on_limit"
            break
        try:
            check_quota(ROOT, call_tokens, provider=provider_name)
        except Exception as exc:
            manifest["errors"].append({"chunk_id": chunk_id, "error": str(exc)})
            manifest["status"] = "stopped_on_quota"
            break
        request = VisionRequest(
            model=model_name,
            system_prompt=call["system_prompt"],
            user_text=call["user_text"],
            image_bytes=b"",
            image_mime_type="image/png",
            image_sha256=sha256_text(chunk["text"]),
            response_schema=api_schema,
            schema_name="puv_apparatus_chunk",
            detail="original",
            max_output_tokens=max_output_tokens,
            reasoning_effort=role.get("reasoning_effort"),
            store=False,
            include_image=False,
        )
        print(f"  Llamando {chunk_id} ({len(chunk['text'])} chars)…")
        try:
            result = provider.transcribe_vision(request)
        except ProviderError as exc:
            manifest["errors"].append({"chunk_id": chunk_id, "error": str(exc)})
            manifest["status"] = "stopped_on_error"
            record["status"] = "provider_error"
            manifest["calls"].append(record)
            _json_write(run_dir / "manifest.json", manifest)
            break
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
                    "experiment": "puv-apparatus-chunk",
                    "chunk_id": chunk_id,
                    "pdf_page": chunk["pdf_page"],
                    "cached_tokens": result.cached_tokens,
                    "response_id": result.response_id,
                    "prompt_id": meta.get("prompt_id"),
                    "prompt_version": meta.get("version"),
                },
            )
        manifest["usage"]["input_tokens"] += result.input_tokens
        manifest["usage"]["output_tokens"] += result.output_tokens
        manifest["usage"]["cached_tokens"] += result.cached_tokens
        manifest["usage"]["total_tokens"] += result.total_tokens
        manifest["usage"]["cost_usd"] = round(spent_cost, 6)
        _json_write(
            run_dir / "responses" / f"{chunk_id}.json",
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
                errors = _schema_errors(parsed, schema)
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
        analysis = _analyze_output(parsed, chunk["text"], known_sigla, schema_errors=errors)
        record["analysis"] = analysis
        all_analyses[chunk_id] = analysis
        if parsed is not None:
            _json_write(run_dir / "outputs" / f"{chunk_id}.json", parsed)
            if not errors:
                _write_cache(
                    ROOT,
                    call["cache_key"],
                    {
                        "created_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                        "model": model_name,
                        "chunk_id": chunk_id,
                        "output": parsed,
                    },
                )
        manifest["calls"].append(record)
        _json_write(run_dir / "manifest.json", manifest)
        print(
            f"    {result.status}: {result.total_tokens:,} tokens, ${cost:.6f}, "
            f"errores esquema {len(errors)}, entradas {analysis['entries']}, "
            f"lecturas {analysis['readings']}"
        )
        if errors:
            manifest["errors"].append({"chunk_id": chunk_id, "schema_errors": errors})
        if result.status != "completed":
            manifest["status"] = "stopped_on_error"
            break

    if manifest["status"] == "running":
        manifest["status"] = "completed_with_errors" if manifest["errors"] else "completed"
    manifest["finished_at"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
    manifest["analysis"] = all_analyses
    _json_write(run_dir / "manifest.json", manifest)
    _json_write(run_dir / "analysis.json", all_analyses)
    totals = Counter()
    for item in all_analyses.values():
        totals["entries"] += item.get("entries", 0)
        totals["readings"] += item.get("readings", 0)
        totals["unknown_sigla"] += len(item.get("unknown_sigla") or [])
        totals["source_span_not_found"] += item.get("source_span_not_found", 0)
        totals["evidence_quote_not_found"] += item.get("evidence_quote_not_found", 0)
    print(
        f"Fin: {manifest['status']} — {spent_tokens:,} tokens, ${spent_cost:.6f}; "
        f"entradas {totals['entries']}, lecturas {totals['readings']}, "
        f"siglas desconocidas {totals['unknown_sigla']}, "
        f"source_span no hallados {totals['source_span_not_found']}, "
        f"evidence_quote no hallados {totals['evidence_quote_not_found']}"
    )
    print(f"Directorio: {run_dir}")


if __name__ == "__main__":
    main()
