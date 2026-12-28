"""OCR estructurado de páginas introductorias de PUV (siglas y documentos).

Por defecto es dry-run. Con --real:
- exige --authorized-by, --max-tokens y --max-usd;
- comprueba cupo y presupuesto antes de cada llamada;
- registra el consumo en logs/api_usage.jsonl;
- guarda peticiones, respuestas observables y salidas en
  data/ocr-experiments/<run-id>/.

Uso:
    uv run python scripts/ocr_puv_intro.py
    uv run python scripts/ocr_puv_intro.py --real --authorized-by "..." \
        --max-tokens 175000 --max-usd 1.50
"""

from __future__ import annotations

import argparse
from datetime import datetime, timezone
import json
import math
from pathlib import Path
import sys
from typing import Any

from jsonschema import Draft202012Validator

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from imitatio.api.base import ProviderError, VisionRequest  # noqa: E402
from imitatio.api.openai_responses import (  # noqa: E402
    OpenAIResponsesProvider,
    resolve_api_key,
)
from imitatio.core.config import load_models_config  # noqa: E402
from imitatio.core.pricing import get_model_pricing  # noqa: E402
from imitatio.core.quota import check_quota, record_usage  # noqa: E402
from imitatio.ocr.estimate import estimate_image_tokens  # noqa: E402
from imitatio.ocr.prompting import (  # noqa: E402
    USER_INSTRUCTION,
    api_response_schema,
    canonical_json,
    split_frontmatter,
)
import pymupdf  # noqa: E402

PAGES = [44, 45, 66, 67, 68, 69, 103, 104]
PROMPT_PATH = ROOT / "prompts" / "ocr" / "puv-intro-sigles-v1.md"
SCHEMA_PATH = ROOT / "schemas" / "puv-intro-sigles.schema.json"
RUN_ID = "puv-intro-sigles-20261228-02"
MAX_OUTPUT_TOKENS = 12000


def _json_write(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2, default=str) + "\n", encoding="utf-8")
    tmp.replace(path)


def _schema_errors(instance: Any, schema: dict[str, Any]) -> list[str]:
    out = []
    for err in Draft202012Validator(schema).iter_errors(instance):
        path = "/".join(str(p) for p in err.absolute_path) or "<root>"
        out.append(f"{path}: {err.message}")
    return sorted(out)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--real", action="store_true")
    parser.add_argument("--authorized-by", default=None)
    parser.add_argument("--max-tokens", type=int, default=None)
    parser.add_argument("--max-usd", type=float, default=None)
    args = parser.parse_args()

    meta, prompt_body = split_frontmatter(PROMPT_PATH.read_text(encoding="utf-8"))
    schema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
    prompt_chars = len(prompt_body) + len(USER_INSTRUCTION) + len(canonical_json(api_response_schema(schema)))
    text_tokens = -(-prompt_chars // 3) + 64
    models_cfg = load_models_config(ROOT)
    role = models_cfg["models"]["printed_ocr"]
    model_name = str(role["model"])
    provider_name = str(role["provider"])
    pricing = get_model_pricing(ROOT, provider_name, model_name)

    calls = []
    for pdf_page in PAGES:
        image_path = ROOT / "data" / "images" / "PUV" / "300dpi" / f"page-{pdf_page:04d}.png"
        if not image_path.is_file():
            raise SystemExit(f"Falta la imagen: {image_path}")
        with pymupdf.open(image_path) as doc:
            rect = doc[0].rect
            width, height = int(rect.width), int(rect.height)
        img = estimate_image_tokens(
            width,
            height,
            patch_px=int(role.get("vision_tokenization", {}).get("patch_px", 32)),
            multiplier=float(role.get("vision_tokenization", {}).get("multiplier", 1.2)),
            max_patches=int(role.get("vision_tokenization", {}).get("max_patches_per_image", 30000)),
            max_dimension_px=int(role.get("vision_tokenization", {}).get("max_dimension_px", 65535)),
        )
        input_tokens = int(img["image_tokens"]) + text_tokens
        worst_cost = pricing.estimate_cost(input_tokens=input_tokens, output_tokens=MAX_OUTPUT_TOKENS)
        calls.append(
            {
                "pdf_page": pdf_page,
                "image": image_path.relative_to(ROOT).as_posix(),
                "image_bytes": image_path.read_bytes(),
                "input_tokens": input_tokens,
                "worst_cost_usd": worst_cost,
            }
        )

    worst_tokens = sum(c["input_tokens"] + MAX_OUTPUT_TOKENS for c in calls)
    worst_cost = sum(c["worst_cost_usd"] for c in calls)
    print(f"PUV intro OCR: {len(calls)} páginas, techo {worst_tokens:,} tokens / ${worst_cost:.6f}")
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
    provider = OpenAIResponsesProvider(
        api_key,
        base_url=str((models_cfg.get("execution_policy") or {}).get("api_base_url") or "https://api.openai.com/v1/responses"),
        max_retries=int((models_cfg.get("execution_policy") or {}).get("max_retries", 3)),
        backoff_base=float((models_cfg.get("execution_policy") or {}).get("retry_backoff_base_seconds", 2.0)),
        timeout=float((models_cfg.get("execution_policy") or {}).get("request_timeout_seconds", 300)),
    )
    run_dir = ROOT / "data" / "ocr-experiments" / RUN_ID
    if run_dir.exists():
        raise SystemExit(f"Ya existe el directorio del experimento: {run_dir}")
    run_dir.mkdir(parents=True)
    manifest = {
        "kind": "ocr_experiment",
        "run_id": RUN_ID,
        "created_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "finished_at": None,
        "status": "running",
        "authorized_by": args.authorized_by,
        "limits": {"max_tokens": args.max_tokens, "max_usd": args.max_usd},
        "prompt": {"path": PROMPT_PATH.relative_to(ROOT).as_posix(), "version": meta.get("version")},
        "schema": SCHEMA_PATH.relative_to(ROOT).as_posix(),
        "pages": PAGES,
        "results": [],
        "usage": {"input_tokens": 0, "output_tokens": 0, "cached_tokens": 0, "total_tokens": 0, "cost_usd": 0.0},
        "errors": [],
    }
    _json_write(run_dir / "manifest.json", manifest)
    spent_tokens = 0
    spent_cost = 0.0
    for c in calls:
        pdf_page = c["pdf_page"]
        check_quota(ROOT, c["input_tokens"] + MAX_OUTPUT_TOKENS, provider=provider_name)
        if spent_tokens + c["input_tokens"] + MAX_OUTPUT_TOKENS > args.max_tokens:
            manifest["status"] = "stopped_on_error"
            manifest["errors"].append({"pdf_page": pdf_page, "error": "tope de tokens"})
            break
        if spent_cost + c["worst_cost_usd"] > args.max_usd + 1e-9:
            manifest["status"] = "stopped_on_error"
            manifest["errors"].append({"pdf_page": pdf_page, "error": "tope de USD"})
            break
        request = VisionRequest(
            model=model_name,
            system_prompt=prompt_body,
            user_text=USER_INSTRUCTION,
            image_bytes=c["image_bytes"],
            image_mime_type="image/png",
            image_sha256="",
            response_schema=api_response_schema(schema),
            schema_name="puv_intro_sigles",
            detail=str(role.get("detail", "original")),
            max_output_tokens=MAX_OUTPUT_TOKENS,
            reasoning_effort=role.get("reasoning_effort"),
            store=False,
        )
        print(f"  Llamando PUV PDF {pdf_page}…")
        try:
            result = provider.transcribe_vision(request)
        except ProviderError as exc:
            manifest["errors"].append({"pdf_page": pdf_page, "error": str(exc)})
            manifest["status"] = "stopped_on_error"
            break
        if result.total_tokens > 0:
            record_usage(
                ROOT,
                model=model_name,
                input_tokens=result.input_tokens,
                output_tokens=result.output_tokens,
                run_id=RUN_ID,
                provider=provider_name,
                extra={"experiment": "puv-intro-sigles", "pdf_page": pdf_page, "cached_tokens": result.cached_tokens},
            )
        cost = pricing.estimate_cost(
            input_tokens=result.input_tokens,
            output_tokens=result.output_tokens,
            cached_input_tokens=result.cached_tokens,
        )
        spent_tokens += result.total_tokens
        spent_cost += cost
        manifest["usage"]["input_tokens"] += result.input_tokens
        manifest["usage"]["output_tokens"] += result.output_tokens
        manifest["usage"]["cached_tokens"] += result.cached_tokens
        manifest["usage"]["total_tokens"] += result.total_tokens
        manifest["usage"]["cost_usd"] = round(spent_cost, 6)
        _json_write(run_dir / "requests" / f"PUV-P{pdf_page:04d}.json", {"pdf_page": pdf_page, "model": model_name, "prompt": meta})
        _json_write(
            run_dir / "responses" / f"PUV-P{pdf_page:04d}.json",
            {"status": result.status, "model": result.response_model, "usage": result.raw.get("usage") if isinstance(result.raw, dict) else None, "raw": result.raw},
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
        if parsed is not None:
            _json_write(run_dir / "outputs" / f"PUV-P{pdf_page:04d}.json", parsed)
        manifest["results"].append({"pdf_page": pdf_page, "status": result.status, "schema_errors": errors, "usage": {"input_tokens": result.input_tokens, "output_tokens": result.output_tokens, "total_tokens": result.total_tokens}, "cost_usd": round(cost, 6)})
        _json_write(run_dir / "manifest.json", manifest)
        print(f"    {result.status}: {result.total_tokens} tokens, ${cost:.6f}, errores esquema {len(errors)}")
        if result.status != "completed" or errors:
            manifest["status"] = "stopped_on_error"
            break
    if manifest["status"] == "running":
        manifest["status"] = "completed"
    manifest["finished_at"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
    _json_write(run_dir / "manifest.json", manifest)
    print(f"Fin: {manifest['status']} — {spent_tokens:,} tokens, ${spent_cost:.6f}")


if __name__ == "__main__":
    main()
