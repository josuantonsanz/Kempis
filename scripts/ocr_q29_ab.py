"""Experimento A/B Q-29: una pasada vs. segunda pasada correctora.

Compara, sobre tres páginas representativas (HIR PDF 64, PUA PDF 73 y PUV PDF
156), dos formas de aplicar las convenciones EDR-005 y resolver los guiones de
final de línea:

- Variante A (una pasada): el modelo recibe el prompt v3 completo y devuelve
  `text` (con guiones físicos) y `reading_text` (palabras partidas reunidas).
- Variante B (segunda pasada): el modelo recibe además la transcripción previa
  v2 del mismo piloto (ya pagada) como apoyo y aplica las convenciones y la
  corrección de guiones en esa segunda pasada, con la imagen como autoridad.

Por defecto es `dry-run`: no llama a la API ni escribe. Con `--real` exige
autorización expresa y límites de tokens y USD, comprueba cupo y presupuesto
antes de cada llamada y registra el consumo en `logs/api_usage.jsonl`.
"""

from __future__ import annotations

import argparse
from datetime import datetime, timezone
import json
import math
from pathlib import Path
import re
import sys
from typing import Any

from jsonschema import Draft202012Validator

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from imitatio.api.base import ProviderError, VisionRequest  # noqa: E402
from imitatio.core.quota import check_quota, record_usage  # noqa: E402
from imitatio.ocr.prompting import USER_INSTRUCTION, api_response_schema  # noqa: E402
from imitatio.ocr.runner import build_plan, _build_provider  # noqa: E402

PAGES = [("HIR", 64), ("PUA", 73), ("PUV", 156)]
VARIANT_A = "A_una_pasada"
VARIANT_B = "B_segunda_pasada"
PREVIOUS_RUN = "20261228-pilot-rest28-01"
EXPERIMENT_RUN_ID = "q29-ab-guiones-20261228"
MAX_OUTPUT_TOKENS = 10000


def _e(value: object) -> str:
    return json.dumps(value, ensure_ascii=False)


def _token_estimate(text: str) -> int:
    return -(-len(text) // 3)


def _previous_artifact(root: Path, source_id: str, pdf_page: int) -> dict[str, Any]:
    path = (
        root
        / "data"
        / "ocr-runs"
        / PREVIOUS_RUN
        / "pages"
        / f"{source_id}-P{pdf_page:04d}.json"
    )
    if not path.is_file():
        raise SystemExit(f"No existe la transcripción previa para la variante B: {path}")
    return json.loads(path.read_text(encoding="utf-8"))


def _user_text(variant: str, previous: dict[str, Any] | None) -> str:
    if variant == VARIANT_A:
        return USER_INSTRUCTION
    assert previous is not None
    previous_payload = {
        "source_id": previous.get("source_id"),
        "pdf_page": previous.get("pdf_page"),
        "text": previous.get("text", ""),
    }
    return (
        USER_INSTRUCTION
        + "\n\nTranscripción previa de esta misma página (variante antigua, solo "
        "como apoyo; la imagen es la autoridad):\n"
        + json.dumps(previous_payload, ensure_ascii=False)
    )


def _schema_errors(instance: Any, schema: dict[str, Any]) -> list[str]:
    errors = []
    for error in Draft202012Validator(schema).iter_errors(instance):
        path = "/".join(str(p) for p in error.absolute_path) or "<root>"
        errors.append(f"{path}: {error.message}")
    return sorted(errors)


def _metrics(output: dict[str, Any]) -> dict[str, Any]:
    text = output.get("text", "")
    reading = output.get("reading_text", "")
    return {
        "chars_text": len(text),
        "chars_reading_text": len(reading),
        "long_s_text": text.count("\u017f"),
        "long_s_reading_text": reading.count("\u017f"),
        "marca_text": text.count("⟨marca⟩"),
        "marca_reading_text": reading.count("⟨marca⟩"),
        "lines": len(output.get("lines") or []),
        "marginalia": len(output.get("marginalia") or []),
        "footnotes": len(output.get("footnotes") or []),
        "hyphen_linebreaks_text": len(re.findall(r"-\n", text)),
        "hyphen_linebreaks_reading_text": len(re.findall(r"-\n", reading)),
        "reading_differs_from_text": reading != text,
        "punctuation_signs": len((output.get("punctuation") or {}).get("signs") or []),
    }


def _atomic_write_json(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    tmp.replace(path)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--real", action="store_true", help="Ejecuta llamadas reales.")
    parser.add_argument("--authorized-by", default=None)
    parser.add_argument("--max-tokens", type=int, default=None)
    parser.add_argument("--max-usd", type=float, default=None)
    parser.add_argument(
        "--run-dir",
        default=str(ROOT / "data" / "ocr-experiments" / EXPERIMENT_RUN_ID),
    )
    args = parser.parse_args()

    plan = build_plan(ROOT)
    by_key = {(p["source_id"], p["pdf_page"]): p for p in plan["pages"]}
    selected = []
    for source_id, pdf_page in PAGES:
        key = (source_id, pdf_page)
        if key not in by_key:
            raise SystemExit(f"No está en el plan del piloto: {source_id} PDF {pdf_page}")
        selected.append(by_key[key])

    role = plan["_role"]
    bundles = plan["_bundles"]
    pricing = plan["_pricing"]
    if pricing is None:
        raise SystemExit("No hay tarifas activas; se rechaza el experimento real.")
    provider_name = str(role["provider"])
    model_name = str(role["model"])

    calls: list[dict[str, Any]] = []
    for variant in (VARIANT_A, VARIANT_B):
        for page in selected:
            source_id = page["source_id"]
            pdf_page = page["pdf_page"]
            bundle = bundles[source_id]
            previous = (
                _previous_artifact(ROOT, source_id, pdf_page)
                if variant == VARIANT_B
                else None
            )
            user_text = _user_text(variant, previous)
            extra_tokens = 0
            if variant == VARIANT_B:
                extra_tokens = _token_estimate(user_text[len(USER_INSTRUCTION) :]) + 16
            worst_input = page["input_tokens"] + extra_tokens
            worst_total = worst_input + MAX_OUTPUT_TOKENS
            worst_cost = pricing.estimate_cost(
                input_tokens=worst_input, output_tokens=MAX_OUTPUT_TOKENS
            )
            calls.append(
                {
                    "variant": variant,
                    "source_id": source_id,
                    "pdf_page": pdf_page,
                    "printed_page": page.get("printed_page"),
                    "image": page["image"],
                    "image_sha256": page["image_sha256"],
                    "image_size_bytes": (ROOT / page["image"]).stat().st_size,
                    "prompt_id": bundle.prompt_id,
                    "prompt_version": bundle.prompt_version,
                    "prompt_sha256": bundle.prompt_sha256,
                    "schema_sha256": bundle.response_schema_sha256,
                    "processing_version": plan["_processing_version"],
                    "user_text": user_text,
                    "max_output_tokens": MAX_OUTPUT_TOKENS,
                    "worst_input_tokens": worst_input,
                    "worst_total_tokens": worst_total,
                    "worst_cost_usd": round(worst_cost, 6),
                }
            )

    worst_tokens = sum(c["worst_total_tokens"] for c in calls)
    worst_cost = sum(c["worst_cost_usd"] for c in calls)
    print(f"Experimento Q-29 A/B — {len(selected)} páginas × 2 variantes = {len(calls)} llamadas")
    for c in calls:
        print(
            f"  {c['variant']:<18} {c['source_id']} PDF {c['pdf_page']:>3}: "
            f"techo {c['worst_total_tokens']:>6} tokens / ${c['worst_cost_usd']:.4f}"
        )
    print(f"Techo total: {worst_tokens:,} tokens / ${worst_cost:.6f} USD")

    if not args.real:
        print("Dry-run: no se llama a la API ni se escribe nada.")
        return

    if not args.authorized_by or not str(args.authorized_by).strip():
        raise SystemExit("--real exige --authorized-by")
    if not args.max_tokens or args.max_tokens <= 0:
        raise SystemExit("--real exige --max-tokens positivo")
    if args.max_usd is None or args.max_usd <= 0:
        raise SystemExit("--real exige --max-usd positivo")
    if worst_tokens > args.max_tokens:
        raise SystemExit(
            f"El techo estimado ({worst_tokens:,} tokens) supera --max-tokens {args.max_tokens:,}"
        )
    if worst_cost > args.max_usd + 1e-9:
        raise SystemExit(
            f"El techo estimado (${worst_cost:.6f}) supera --max-usd ${args.max_usd:.2f}"
        )

    check_quota(ROOT, worst_tokens, provider=provider_name)
    provider = _build_provider(ROOT)
    run_dir = Path(args.run_dir)
    if run_dir.exists():
        raise SystemExit(f"El directorio del experimento ya existe: {run_dir}")
    run_dir.mkdir(parents=True)

    allowed = {
        "run_id": EXPERIMENT_RUN_ID,
        "kind": "ocr_experiment",
        "created_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "finished_at": None,
        "experiment": "q29-ab-guiones",
        "authorized_by": args.authorized_by,
        "limits": {"max_tokens": args.max_tokens, "max_usd": args.max_usd},
        "pricing": plan["pricing"],
        "pages": [f"{s} PDF {p}" for s, p in PAGES],
        "calls": calls,
        "usage": {
            "input_tokens": 0,
            "output_tokens": 0,
            "cached_tokens": 0,
            "total_tokens": 0,
            "cost_usd": 0.0,
        },
        "results": [],
        "errors": [],
        "status": "running",
    }
    _atomic_write_json(run_dir / "manifest.json", allowed)
    spent_tokens = 0
    spent_cost = 0.0
    stopped = False

    for c in calls:
        if stopped:
            break
        source_id = c["source_id"]
        pdf_page = c["pdf_page"]
        bundle = bundles[source_id]
        stub = f"{c['variant']}__{source_id}-P{pdf_page:04d}"
        # Comprobación de presupuesto con el peor caso antes de cada llamada.
        if spent_tokens + c["worst_total_tokens"] > args.max_tokens:
            allowed["errors"].append({"stub": stub, "error": "tope de tokens del experimento"})
            stopped = True
            break
        if spent_cost + c["worst_cost_usd"] > args.max_usd + 1e-9:
            allowed["errors"].append({"stub": stub, "error": "tope de USD del experimento"})
            stopped = True
            break
        try:
            check_quota(ROOT, c["worst_total_tokens"], provider=provider_name)
        except Exception as exc:  # cupo agotado
            allowed["errors"].append({"stub": stub, "error": f"cupo: {exc}"})
            stopped = True
            break

        image_path = ROOT / c["image"]
        image_bytes = image_path.read_bytes()
        request = VisionRequest(
            model=model_name,
            system_prompt=bundle.system_prompt,
            user_text=c["user_text"],
            image_bytes=image_bytes,
            image_mime_type="image/png",
            image_sha256=c["image_sha256"],
            response_schema=api_response_schema(bundle.response_schema),
            schema_name="ocr_transcription",
            detail=str(role.get("detail", "original")),
            max_output_tokens=MAX_OUTPUT_TOKENS,
            reasoning_effort=role.get("reasoning_effort"),
            store=False,
        )
        print(f"  Llamando {c['variant']} {source_id} PDF {pdf_page}…")
        try:
            result = provider.transcribe_vision(request)
        except ProviderError as exc:
            allowed["errors"].append(
                {
                    "stub": stub,
                    "error": str(exc),
                    "attempts": exc.attempts,
                }
            )
            stopped = True
            _atomic_write_json(run_dir / "manifest.json", allowed)
            break

        if result.total_tokens > 0:
            record_usage(
                ROOT,
                model=model_name,
                input_tokens=result.input_tokens,
                output_tokens=result.output_tokens,
                run_id=EXPERIMENT_RUN_ID,
                provider=provider_name,
                extra={
                    "experiment": "q29-ab-guiones",
                    "variant": c["variant"],
                    "source_id": source_id,
                    "pdf_page": pdf_page,
                    "cached_tokens": result.cached_tokens,
                    "authorized_by": args.authorized_by,
                },
            )
        cost = pricing.estimate_cost(
            input_tokens=result.input_tokens,
            output_tokens=result.output_tokens,
            cached_input_tokens=result.cached_tokens,
        )
        spent_cost += cost
        spent_tokens += result.total_tokens
        allowed["usage"]["input_tokens"] += result.input_tokens
        allowed["usage"]["output_tokens"] += result.output_tokens
        allowed["usage"]["cached_tokens"] += result.cached_tokens
        allowed["usage"]["total_tokens"] += result.total_tokens
        allowed["usage"]["cost_usd"] = round(spent_cost, 6)
        _atomic_write_json(
            run_dir / "requests" / f"{stub}.json",
            {
                "run_id": EXPERIMENT_RUN_ID,
                **{k: c[k] for k in c if k not in {"user_text"}},
                "user_text": c["user_text"],
            },
        )
        _atomic_write_json(
            run_dir / "responses" / f"{stub}.json",
            {
                "provider": result.provider,
                "requested_model": result.requested_model,
                "response_model": result.response_model,
                "response_id": result.response_id,
                "status": result.status,
                "error": result.error,
                "attempts": result.attempts,
                "elapsed_ms": result.elapsed_ms,
                "usage": {
                    "input_tokens": result.input_tokens,
                    "output_tokens": result.output_tokens,
                    "cached_tokens": result.cached_tokens,
                    "total_tokens": result.total_tokens,
                },
                "raw": result.raw,
            },
        )
        parsed = None
        schema_errors: list[str] = []
        if result.status == "completed" and result.output_text:
            try:
                parsed = json.loads(result.output_text)
                schema_errors = _schema_errors(parsed, bundle.response_schema)
            except json.JSONDecodeError as exc:
                schema_errors = [f"JSON inválido: {exc}"]
        else:
            schema_errors = [f"estado {result.status}: {result.error or 'sin salida'}"]
        if parsed is not None:
            _atomic_write_json(run_dir / "outputs" / f"{stub}.json", parsed)
        record = {
            "variant": c["variant"],
            "source_id": source_id,
            "pdf_page": pdf_page,
            "status": result.status,
            "schema_errors": schema_errors,
            "usage": {
                "input_tokens": result.input_tokens,
                "output_tokens": result.output_tokens,
                "cached_tokens": result.cached_tokens,
                "total_tokens": result.total_tokens,
            },
            "cost_usd": round(cost, 6),
            "elapsed_ms": result.elapsed_ms,
            "attempts": result.attempts,
            "metrics": _metrics(parsed) if isinstance(parsed, dict) else None,
        }
        allowed["results"].append(record)
        _atomic_write_json(run_dir / "manifest.json", allowed)
        print(
            f"    {result.status}: in {result.input_tokens}, out {result.output_tokens}, "
            f"total {result.total_tokens}, cost ${cost:.6f}, "
            f"schema_errors {len(schema_errors)}"
        )
        if result.status != "completed" or schema_errors:
            stopped = True

    allowed["status"] = "stopped_on_error" if stopped else "completed"
    allowed["finished_at"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
    _atomic_write_json(run_dir / "manifest.json", allowed)
    print(f"Fin: {allowed['status']} — {spent_tokens:,} tokens, ${spent_cost:.6f} USD")
    if allowed["errors"]:
        for error in allowed["errors"]:
            print(f"  ERROR: {error}")


if __name__ == "__main__":
    main()
