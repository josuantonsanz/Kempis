"""Ejecución del OCR visual por página: plan, caché, cupo, presupuesto y artefactos.

Modos:
- `dry_run` (por defecto): no escribe nada ni llama a la API; muestra el plan.
- `simulated`: usa `SimulatedProvider` (0 tokens, 0 coste) y escribe artefactos
  marcados como simulados en `data/ocr-runs/<run_id>/`.
- `real`: exige `--real`, autorización explícita, límites de tokens y USD,
  tarifas activas y clave API; comprueba cupo antes de cada llamada, registra
  consumo real en `logs/api_usage.jsonl` y guarda respuesta observable,
  transcripción validada y caché.
"""

from __future__ import annotations

import copy
import json
import re
import secrets
import time
from concurrent.futures import FIRST_COMPLETED, ThreadPoolExecutor, wait
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from jsonschema import Draft202012Validator

from imitatio.api.base import ProviderError, VisionProvider, VisionRequest
from imitatio.api.openai_responses import (
    DEFAULT_BASE_URL,
    OpenAIResponsesProvider,
    resolve_api_key,
)
from imitatio.api.simulated import SimulatedProvider
from imitatio.core.config import ConfigError, load_models_config
from imitatio.core.hashing import sha256_file, sha256_text
from imitatio.core.pricing import ModelPricing, PricingError, get_model_pricing
from imitatio.core.quota import QuotaExceeded, check_quota, quota_status, record_usage
from imitatio.ingest.page_maps import load_page_map
from imitatio.core.books import parse_ocr_scope
from imitatio.ocr.estimate import estimate_pilot
from imitatio.ocr.prompting import (
    USER_INSTRUCTION,
    PromptBundle,
    canonical_json,
    load_ocr_config,
    load_prompt_bundle,
)

RUN_ID_RE = re.compile(r"^[a-z0-9][a-z0-9-]{2,63}$")
CACHE_SCHEMA_VERSION = 1


class OcrRunError(ConfigError):
    """Error de planificación, autorización o ejecución del OCR."""


def _utc_now() -> datetime:
    return datetime.now(timezone.utc).replace(microsecond=0)


def _iso(instant: datetime) -> str:
    if instant.tzinfo is None:
        instant = instant.replace(tzinfo=timezone.utc)
    return instant.astimezone(timezone.utc).replace(microsecond=0).isoformat()


def _atomic_write_json(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(
        json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    tmp.replace(path)


def _normalize_sources(ocr_config: dict[str, Any], sources: list[str] | None) -> list[str]:
    pilot_sources = list((ocr_config.get("pilot") or {}).get("sources") or [])
    if not pilot_sources:
        raise OcrRunError("config/ocr.yaml: pilot.sources está vacío")
    if not sources:
        return pilot_sources
    cleaned: list[str] = []
    for item in sources:
        sid = str(item).strip().upper()
        if sid and sid not in cleaned:
            cleaned.append(sid)
    invalid = [sid for sid in cleaned if sid not in pilot_sources]
    if invalid:
        raise OcrRunError(
            f"Fuentes fuera del piloto configurado: {', '.join(invalid)}. "
            f"Permitidas: {', '.join(pilot_sources)}"
        )
    if not cleaned:
        raise OcrRunError("No se indicó ninguna fuente válida")
    return cleaned


def _user_text_for(
    previous_text: str | None,
    *,
    source_id: str | None = None,
    pdf_page: int | None = None,
) -> str:
    """Texto de usuario: instrucción normal o con transcripción previa de apoyo."""
    if previous_text is None:
        return USER_INSTRUCTION
    previous_payload = {
        "source_id": source_id,
        "pdf_page": pdf_page,
        "text": previous_text,
    }
    return (
        USER_INSTRUCTION
        + "\n\nTranscripción previa de esta misma página (solo como apoyo; la "
        "imagen es la autoridad):\n"
        + json.dumps(previous_payload, ensure_ascii=False)
    )


def _load_previous_text(
    root: Path, previous_run: str, source_id: str, pdf_page: int
) -> tuple[str, str]:
    """Devuelve (ruta relativa, texto) de la transcripción previa de una página."""
    rel = (
        Path("data")
        / "ocr-runs"
        / previous_run
        / "pages"
        / f"{source_id}-P{pdf_page:04d}.json"
    )
    path = root / rel
    if not path.is_file():
        raise OcrRunError(
            f"Falta la transcripción previa de {source_id} PDF {pdf_page}: "
            f"{rel.as_posix()}"
        )
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise OcrRunError(f"No se puede leer la transcripción previa {rel}: {exc}") from exc
    if not isinstance(data, dict) or not isinstance(data.get("text"), str):
        raise OcrRunError(f"Transcripción previa inválida en {rel}")
    return rel.as_posix(), data["text"]


def _model_role(root: Path, role_name: str = "printed_ocr") -> dict[str, Any]:
    models = load_models_config(root)
    try:
        role = models["models"][role_name]
    except KeyError as exc:
        raise OcrRunError(f"Rol de modelo no configurado: {role_name}") from exc
    if role.get("enabled") is False:
        raise OcrRunError(f"El rol de modelo {role_name} está deshabilitado")
    return role


def _cache_key_payload(
    page: dict[str, Any],
    *,
    model: str,
    role: dict[str, Any],
    bundle: PromptBundle,
    processing_version: str,
    user_text_sha256: str | None = None,
) -> dict[str, Any]:
    parameters = {
        "reasoning_effort": role.get("reasoning_effort"),
        "detail": role.get("detail", "original"),
        "max_output_tokens": int(role["max_output_tokens"]),
        "store": False,
        "include_image": bool(page.get("image_included", True)),
    }
    context = {
        "source_id": page["source_id"],
        "pdf_page": page["pdf_page"],
        "printed_page": page["printed_page"],
        "chapters": page.get("chapters", []),
    }
    return {
        "image_sha256": page["image_sha256"],
        "requested_model": model,
        "parameters": parameters,
        "prompt_id": bundle.prompt_id,
        "prompt_version": bundle.prompt_version,
        "prompt_sha256": bundle.prompt_sha256,
        "schema_sha256": bundle.response_schema_sha256,
        "processing_version": processing_version,
        "documentary_context": context,
        "user_text_sha256": user_text_sha256,
    }


def _cache_path(root: Path, cache_key: str) -> Path:
    return Path(root) / "data" / "ocr-cache" / f"{cache_key}.json"


def _read_cache(root: Path, cache_key: str) -> dict[str, Any] | None:
    path = _cache_path(root, cache_key)
    if not path.is_file():
        return None
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None
    if not isinstance(data, dict) or data.get("cache_key") != cache_key:
        return None
    if not isinstance(data.get("model_output"), dict):
        return None
    return data


def _write_cache(
    root: Path,
    *,
    cache_key: str,
    key_payload: dict[str, Any],
    model_output: dict[str, Any],
    response_model: str | None,
    response_id: str | None,
    usage: dict[str, int],
    run_id: str,
    created_at: str,
) -> None:
    entry = {
        "kind": "ocr_cache_entry",
        "schema_version": CACHE_SCHEMA_VERSION,
        "cache_key": cache_key,
        "created_at": created_at,
        "requested_model": key_payload["requested_model"],
        "response_model": response_model,
        "response_id": response_id,
        "usage": usage,
        "key": key_payload,
        "model_output": model_output,
        "provenance": {"run_id": run_id, "first_run_id": run_id},
    }
    _atomic_write_json(_cache_path(root, cache_key), entry)


def build_plan(
    root: Path,
    *,
    dpi: int = 300,
    sources: list[str] | None = None,
    sample_per_source: int | None = None,
    previous_run: str | None = None,
    text_only: bool = False,
    scope: str = "pilot",
    role_name: str = "printed_ocr",
    now: datetime | None = None,
) -> dict[str, Any]:
    """Construye el plan de ejecución sin llamar a la API ni escribir archivos."""
    root = Path(root)
    try:
        parse_ocr_scope(scope)
    except ValueError as exc:
        raise OcrRunError(str(exc)) from exc
    if sample_per_source is not None and sample_per_source < 1:
        raise OcrRunError("--sample debe ser un entero positivo")
    if text_only and previous_run is None:
        raise OcrRunError("--text-only exige --previous-run (segunda pasada sin imagen)")
    if previous_run is not None:
        if not RUN_ID_RE.fullmatch(str(previous_run)):
            raise OcrRunError(f"run anterior inválido: {previous_run!r}")
        if not (root / "data" / "ocr-runs" / previous_run / "run.json").is_file():
            raise OcrRunError(
                f"No existe el run anterior {previous_run!r} en data/ocr-runs/"
            )
    ocr_config = load_ocr_config(root)
    selected_sources = _normalize_sources(ocr_config, sources)
    role = _model_role(root, role_name)
    model_name = str(role["model"])
    estimate = estimate_pilot(root, dpi=dpi, now=now and _iso(now), scope=scope)
    pages_estimate = {s["source_id"]: s for s in estimate["sources"]}
    processing_version = str(ocr_config.get("processing_version") or "printed-diplomatic-v2")

    pricing: ModelPricing | None = None
    pricing_state: dict[str, Any] = {
        "status": "pending_authorization",
        "worst_case_cost_usd": None,
    }
    try:
        pricing = get_model_pricing(root, str(role["provider"]), model_name)
        pricing_state = {
            "status": pricing.status,
            "currency": pricing.currency,
            "effective_date": pricing.effective_date,
            "source_url": pricing.source_url,
        }
    except PricingError as exc:
        pricing_state["detail"] = str(exc)

    bundles: dict[str, PromptBundle] = {}
    pages_out: list[dict[str, Any]] = []
    previous_texts: dict[str, str] = {}
    for source_id in selected_sources:
        source_est = pages_estimate.get(source_id)
        if source_est is None:
            raise OcrRunError(f"No hay estimación para la fuente {source_id}")
        page_map = load_page_map(root, source_id)
        by_pdf = {p["pdf_page"]: p for p in page_map["pages"]}
        bundle = load_prompt_bundle(root, ocr_config, source_id)
        bundles[source_id] = bundle
        candidates = list(source_est["pages"])
        if sample_per_source is not None:
            candidates = candidates[:sample_per_source]
        for page in candidates:
            mapped = by_pdf[page["pdf_page"]]
            page_entry = {
                "source_id": source_id,
                "file_id": page_map.get("file_id") or mapped.get("file_id"),
                "pdf_page": page["pdf_page"],
                "printed_page": mapped.get("printed_page"),
                "chapters": mapped.get("chapters", []),
                "image": page["image"],
                "image_sha256": page["image_sha256"],
                "width_px": page["width_px"],
                "height_px": page["height_px"],
                "patches": page["patches"],
                "image_tokens": 0 if text_only else page["image_tokens"],
                "text_tokens_estimate": page["text_tokens_estimate"],
                "input_tokens": page["text_tokens_estimate"]
                if text_only
                else page["input_tokens"],
                "output_token_cap": page["output_token_cap"],
                "total_token_cap": (
                    page["text_tokens_estimate"] + page["output_token_cap"]
                    if text_only
                    else page["total_token_cap"]
                ),
                "image_included": not text_only,
            }
            stem = f"{source_id}-P{page['pdf_page']:04d}"
            previous_text: str | None = None
            if previous_run is not None:
                previous_rel, previous_text = _load_previous_text(
                    root, previous_run, source_id, page["pdf_page"]
                )
                previous_texts[stem] = previous_text
                full_user_text = _user_text_for(
                    previous_text,
                    source_id=source_id,
                    pdf_page=page["pdf_page"],
                )
                context_tokens = (
                    -(-len(full_user_text[len(USER_INSTRUCTION) :]) // 3) + 16
                )
                page_entry.update(
                    {
                        "previous_run": previous_run,
                        "previous_artifact": previous_rel,
                        "previous_text_sha256": sha256_text(previous_text),
                        "extra_input_tokens": context_tokens,
                        "input_tokens": page_entry["input_tokens"] + context_tokens,
                        "total_token_cap": page_entry["input_tokens"]
                        + context_tokens
                        + page_entry["output_token_cap"],
                    }
                )
            user_text = _user_text_for(
                previous_text,
                source_id=source_id,
                pdf_page=page["pdf_page"],
            )
            page_entry["user_text_sha256"] = sha256_text(user_text)
            key_payload = _cache_key_payload(
                page_entry,
                model=model_name,
                role=role,
                bundle=bundle,
                processing_version=processing_version,
                user_text_sha256=page_entry["user_text_sha256"],
            )
            cache_key = sha256_text(canonical_json(key_payload))
            cached = _read_cache(root, cache_key)
            page_entry["cache_key"] = cache_key
            page_entry["cache_hit"] = cached is not None
            page_entry["status"] = "cached" if cached is not None else "planned"
            if pricing is not None:
                page_entry["estimated_worst_case_cost_usd"] = round(
                    pricing.estimate_cost(
                        input_tokens=page_entry["input_tokens"],
                        output_tokens=page_entry["output_token_cap"],
                    ),
                    6,
                )
            else:
                page_entry["estimated_worst_case_cost_usd"] = None
            pages_out.append(page_entry)

    pending = [p for p in pages_out if not p["cache_hit"]]
    cached_pages = [p for p in pages_out if p["cache_hit"]]
    totals = {
        "pages": len(pages_out),
        "cache_hits": len(cached_pages),
        "pending_calls": len(pending),
        "image_tokens": sum(p["image_tokens"] for p in pages_out),
        "text_tokens": sum(p["text_tokens_estimate"] for p in pages_out),
        "input_tokens": sum(p["input_tokens"] for p in pages_out),
        "output_token_cap": sum(p["output_token_cap"] for p in pages_out),
        "total_token_cap": sum(p["total_token_cap"] for p in pages_out),
        "pending_input_tokens": sum(p["input_tokens"] for p in pending),
        "pending_output_token_cap": sum(p["output_token_cap"] for p in pending),
        "pending_total_token_cap": sum(p["total_token_cap"] for p in pending),
    }
    if pricing is not None:
        totals["worst_case_cost_usd"] = round(
            sum(p["estimated_worst_case_cost_usd"] for p in pages_out), 6
        )
        totals["pending_worst_case_cost_usd"] = round(
            sum(p["estimated_worst_case_cost_usd"] for p in pending), 6
        )
    else:
        totals["worst_case_cost_usd"] = None
        totals["pending_worst_case_cost_usd"] = None

    quota = quota_status(root, str(role["provider"]))
    return {
        "kind": "ocr_run_plan",
        "schema_version": 1,
        "generated_at": _iso(now or _utc_now()),
        "generated_by": "imitatio ocr run",
        "api_calls_made": 0,
        "pilot": estimate["pilot"],
        "model": {
            "provider": role["provider"],
            "model": model_name,
            "reasoning_effort": role.get("reasoning_effort"),
            "detail": role.get("detail", "original"),
            "max_output_tokens": int(role["max_output_tokens"]),
        },
        "selection": {
            "sources": selected_sources,
            "scope": scope,
            "sample_per_source": sample_per_source,
            "previous_run": previous_run,
            "pass": "correction" if previous_run else "transcription",
            "text_only": text_only,
            "image_included": not text_only,
            "dpi": dpi,
        },
        "pricing": pricing_state,
        "pages": pages_out,
        "totals": totals,
        "quota": quota.as_dict(),
        "_ocr_config": ocr_config,
        "_bundles": bundles,
        "_role": role,
        "_pricing": pricing,
        "_processing_version": processing_version,
        "_previous_run": previous_run,
        "_previous_texts": previous_texts,
        "_text_only": text_only,
    }


def _public_plan(plan: dict[str, Any]) -> dict[str, Any]:
    return {k: v for k, v in plan.items() if not k.startswith("_")}


def _schema_errors(instance: Any, schema: dict[str, Any], label: str) -> list[str]:
    validator = Draft202012Validator(schema)
    errors = sorted(
        validator.iter_errors(instance),
        key=lambda e: [str(part) for part in e.absolute_path],
    )
    out: list[str] = []
    for error in errors:
        path = "/".join(str(p) for p in error.absolute_path) or "<root>"
        out.append(f"{label}: {path}: {error.message}")
    return out


def _prune_optional_nulls(model_output: dict[str, Any]) -> dict[str, Any]:
    output = copy.deepcopy(model_output)
    for line in output.get("lines") or []:
        if isinstance(line, dict) and line.get("bbox") is None:
            line.pop("bbox", None)
    for item in output.get("illegible") or []:
        if isinstance(item, dict) and item.get("reason") is None:
            item.pop("reason", None)
    return output


def _semantic_warnings(transcription: dict[str, Any]) -> list[str]:
    warnings: list[str] = []
    text = transcription.get("text")
    if not isinstance(text, str):
        return ["text no es una cadena"]
    length = len(text)
    if text.strip() and not (transcription.get("lines") or []):
        # El esquema permite listas vacías; una página con texto visible debe
        # traer sus líneas físicas. Es un aviso para revisión, no se corrige.
        warnings.append("lines vacío aunque text contiene texto visible")
    if "\u017f" in text:
        warnings.append("s larga sin normalizar en text (EDR-005)")
    reading_text = transcription.get("reading_text")
    if isinstance(reading_text, str) and "\u017f" in reading_text:
        warnings.append("s larga sin normalizar en reading_text (EDR-005)")
    if (
        transcription.get("source_id") == "HIR"
        and isinstance(reading_text, str)
        and "[" in reading_text
    ):
        warnings.append(
            "corchete de continuación sin reordenar en reading_text (EDR-005)"
        )

    def _check_range(where: str, start: Any, end: Any) -> bool:
        if not isinstance(start, int) or not isinstance(end, int):
            warnings.append(f"{where}: intervalos no enteros")
            return False
        if start < 0 or end < start or end > length:
            warnings.append(
                f"{where}: intervalo {start}..{end} fuera de text (longitud {length})"
            )
            return False
        return True

    for index, line in enumerate(transcription.get("lines") or []):
        where = f"lines[{index}]"
        if _check_range(where, line.get("char_start"), line.get("char_end")):
            fragment = text[line["char_start"] : line["char_end"]]
            if fragment != line.get("text"):
                warnings.append(f"{where}: text no coincide con text[char_start:char_end]")
    for index, item in enumerate(transcription.get("illegible") or []):
        _check_range(f"illegible[{index}]", item.get("char_start"), item.get("char_end"))
    for index, item in enumerate(transcription.get("abbreviations") or []):
        if _check_range(
            f"abbreviations[{index}]", item.get("char_start"), item.get("char_end")
        ):
            if text[item["char_start"] : item["char_end"]] != item.get("visible"):
                warnings.append(
                    f"abbreviations[{index}]: visible no coincide con el texto en el intervalo"
                )
    punctuation = transcription.get("punctuation")
    if isinstance(punctuation, dict):
        signs = punctuation.get("signs") or []
        if text.strip() and not signs and any(ch in ".,;:!?" for ch in text):
            # El esquema admite signs vacío; si hay signos de puntuación
            # visibles en text, su ausencia es un aviso para revisión.
            warnings.append(
                "punctuation.signs vacío aunque text contiene signos de puntuación"
            )
        for index, sign in enumerate(signs):
            where = f"punctuation.signs[{index}]"
            if _check_range(where, sign.get("char_start"), sign.get("char_end")):
                if text[sign["char_start"] : sign["char_end"]] != sign.get("visible"):
                    warnings.append(
                        f"{where}: visible no coincide con text[char_start:char_end]"
                    )
    return warnings


def _build_transcription(
    *,
    page: dict[str, Any],
    model_output: dict[str, Any],
    bundle: PromptBundle,
    run_id: str,
    run_mode: str,
    response_model: str | None,
    requested_model: str,
    created_at: str,
    warnings: list[str],
) -> dict[str, Any]:
    body = _prune_optional_nulls(model_output)
    notes = list(body.get("notes") or [])
    review_status = "machine_processed"
    if run_mode == "simulated":
        review_status = "unprocessed"
        if not any("simulado" in n.lower() for n in notes):
            notes.append("Proveedor simulado: sin transcripción real.")
    if warnings:
        review_status = "needs_review" if run_mode != "simulated" else "unprocessed"
        for warning in warnings:
            notes.append(f"Aviso de validación automática: {warning}")
    body["notes"] = notes
    transcription: dict[str, Any] = {
        "transcription_id": f"TR-{page['source_id']}-P{page['pdf_page']:04d}-v1-{run_id}",
        "source_id": page["source_id"],
        "file_id": page["file_id"],
        "pdf_page": page["pdf_page"],
        "page_label": page.get("printed_page"),
        "version": 1,
        "type": "diplomatic",
        "engine": {
            "kind": "visual_model",
            "model": response_model or requested_model,
            "prompt_id": bundle.prompt_id,
            "prompt_version": bundle.prompt_version,
            "image_sha256": page["image_sha256"],
            "run_id": run_id,
        },
        "text": body.get("text", ""),
        "reading_text": body.get("reading_text", ""),
        "lines": body.get("lines", []),
        "marginalia": body.get("marginalia", []),
        "footnotes": body.get("footnotes", []),
        "illegible": body.get("illegible", []),
        "abbreviations": body.get("abbreviations", []),
        "punctuation": body.get("punctuation"),
        "notes": notes,
        "review_status": review_status,
        "created_at": created_at,
    }
    return transcription


def _default_run_id(now: datetime) -> str:
    stamp = now.astimezone(timezone.utc).strftime("%Y%m%dT%H%M%SZ").lower()
    return f"{stamp}-{secrets.token_hex(3)}"


def _validate_run_id(run_id: str) -> str:
    if not RUN_ID_RE.fullmatch(run_id):
        raise OcrRunError(
            "run_id inválido: usar minúsculas, dígitos y guiones (3-64 caracteres), "
            f"p. ej. 20261228t181500z-a1b2c3 (recibido: {run_id!r})"
        )
    return run_id


def _build_provider(root: Path) -> OpenAIResponsesProvider:
    models = load_models_config(root)
    try:
        provider_cfg = models["providers"]["openai"]
        policy = models.get("execution_policy") or {}
    except KeyError as exc:
        raise OcrRunError("Falta providers.openai en config/models.yaml") from exc
    env_var = str(provider_cfg.get("api_key_env") or "OPENAI_API_KEY")
    api_key = resolve_api_key(root, env_var)
    if not api_key:
        raise OcrRunError(
            f"Falta la clave API ({env_var}) en el entorno o en .env; "
            "no se puede ejecutar el modo --real."
        )
    return OpenAIResponsesProvider(
        api_key,
        base_url=str(policy.get("api_base_url") or DEFAULT_BASE_URL),
        max_retries=int(policy.get("max_retries", 3)),
        backoff_base=float(policy.get("retry_backoff_base_seconds", 2.0)),
        timeout=float(policy.get("request_timeout_seconds", 300)),
        stream=bool(policy.get("stream", True)),
    )


def execute_plan(
    root: Path,
    plan: dict[str, Any],
    *,
    mode: str,
    provider: VisionProvider | None = None,
    run_id: str | None = None,
    authorized_by: str | None = None,
    max_tokens: int | None = None,
    max_usd: float | None = None,
    concurrency: int = 1,
    page_retries: int | None = None,
    retry_pause_seconds: float | None = None,
    max_consecutive_page_errors: int | None = None,
    now: datetime | None = None,
) -> dict[str, Any]:
    """Ejecuta (o simula) un plan ya construido y devuelve el manifiesto del run."""
    root = Path(root)
    if mode not in {"real", "simulated"}:
        raise OcrRunError(f"Modo de ejecución inválido: {mode}")
    if not isinstance(concurrency, int) or concurrency < 1:
        raise OcrRunError("--concurrency debe ser un entero positivo")
    if concurrency > 8:
        raise OcrRunError("--concurrency máximo: 8 (la clave API es compartida, Q-07)")
    execution_policy = load_models_config(root).get("execution_policy") or {}
    if page_retries is None:
        page_retries = int(execution_policy.get("page_retries", 2))
    if retry_pause_seconds is None:
        retry_pause_seconds = float(
            execution_policy.get("page_retry_pause_seconds", 30.0)
        )
    if max_consecutive_page_errors is None:
        max_consecutive_page_errors = int(
            execution_policy.get("max_consecutive_page_errors", 3)
        )
    if not isinstance(page_retries, int) or page_retries < 0:
        raise OcrRunError("--page-retries debe ser un entero >= 0")
    if float(retry_pause_seconds) < 0:
        raise OcrRunError("--retry-pause-seconds debe ser >= 0")
    if (
        not isinstance(max_consecutive_page_errors, int)
        or max_consecutive_page_errors < 1
    ):
        raise OcrRunError("max_consecutive_page_errors debe ser un entero >= 1")
    retry_pause_seconds = float(retry_pause_seconds)
    instant = now or _utc_now()
    created_at = _iso(instant)
    run_id = _validate_run_id(run_id or _default_run_id(instant))
    run_dir = root / "data" / "ocr-runs" / run_id
    if run_dir.exists():
        raise OcrRunError(
            f"Ya existe el run {run_id} en {run_dir.relative_to(root).as_posix()}. "
            "No se sobrescriben resultados: usa otro run_id (la caché evita repetir llamadas)."
        )

    role = plan["_role"]
    pricing: ModelPricing | None = plan.get("_pricing")
    ocr_config = plan["_ocr_config"]
    bundles: dict[str, PromptBundle] = plan["_bundles"]
    processing_version = plan["_processing_version"]
    previous_texts: dict[str, str] = plan.get("_previous_texts") or {}
    previous_run = plan.get("_previous_run")
    text_only = bool(plan.get("_text_only", False))
    provider_name = str(role["provider"])
    requested_model = str(role["model"])
    pending = [p for p in plan["pages"] if not p["cache_hit"]]

    if mode == "real":
        if not authorized_by or not str(authorized_by).strip():
            raise OcrRunError("El modo --real exige --authorized-by con la autorización expresa")
        if not max_tokens or max_tokens <= 0:
            raise OcrRunError("El modo --real exige --max-tokens positivo")
        if max_usd is None or max_usd <= 0:
            raise OcrRunError("El modo --real exige --max-usd positivo")
        if pricing is None:
            pricing = get_model_pricing(root, provider_name, requested_model)
        pending_tokens = sum(p["total_token_cap"] for p in pending)
        pending_cost = pricing.estimate_cost(
            input_tokens=sum(p["input_tokens"] for p in pending),
            output_tokens=sum(p["output_token_cap"] for p in pending),
        )
        if pending_tokens > max_tokens:
            raise OcrRunError(
                f"El presupuesto autorizado ({max_tokens:,} tokens) no cubre el techo "
                f"estimado de las páginas pendientes ({pending_tokens:,} tokens)."
            )
        if pending_cost > max_usd + 1e-9:
            raise OcrRunError(
                f"El presupuesto autorizado (${max_usd:.4f}) no cubre el techo estimado "
                f"de las páginas pendientes (${pending_cost:.4f})."
            )
        check_quota(root, pending_tokens, provider=provider_name, now=now)
        if provider is None:
            provider = _build_provider(root)
    else:
        if provider is None:
            provider = SimulatedProvider()
        authorized_by = None

    run_dir.mkdir(parents=True, exist_ok=False)
    manifest: dict[str, Any] = {
        "kind": "ocr_run",
        "schema_version": 1,
        "run_id": run_id,
        "mode": mode,
        "status": "running",
        "created_at": created_at,
        "finished_at": None,
        "authorized_by": authorized_by,
        "limits": {
            "max_tokens": max_tokens if mode == "real" else None,
            "max_usd": max_usd if mode == "real" else None,
        },
        "concurrency": concurrency,
        "retry_policy": {
            "page_retries": page_retries,
            "retry_pause_seconds": retry_pause_seconds,
            "max_consecutive_page_errors": max_consecutive_page_errors,
        },
        "model": plan["model"],
        "pilot": plan["pilot"],
        "selection": plan["selection"],
        "previous_run": plan.get("_previous_run"),
        "text_only": bool(plan.get("_text_only", False)),
        "pricing": plan["pricing"],
        "plan_totals": plan["totals"],
        "cache_key_fields": [
            "image_sha256",
            "requested_model",
            "parameters",
            "prompt_id",
            "prompt_version",
            "prompt_sha256",
            "schema_sha256",
            "processing_version",
            "documentary_context",
            "user_text_sha256",
        ],
        "usage": {
            "input_tokens": 0,
            "output_tokens": 0,
            "cached_tokens": 0,
            "total_tokens": 0,
            "cost_usd": 0.0 if mode == "real" else None,
        },
        "summary": {
            "planned": len(plan["pages"]),
            "completed": 0,
            "cached": 0,
            "needs_review": 0,
            "failed": 0,
            "not_processed": len(plan["pages"]),
        },
        "pages": [],
        "errors": [],
    }
    _atomic_write_json(run_dir / "run.json", manifest)

    spent_tokens = 0
    spent_cost = 0.0
    stopped = False

    def _update_manifest() -> None:
        _atomic_write_json(run_dir / "run.json", manifest)

    def _base_page_record(page: dict[str, Any], cache_hit: bool) -> dict[str, Any]:
        record: dict[str, Any] = {
            "source_id": page["source_id"],
            "pdf_page": page["pdf_page"],
            "printed_page": page.get("printed_page"),
            "cache_hit": cache_hit,
            "cache_key": page["cache_key"],
            "status": "unknown",
            "response_id": None,
            "provider": None,
            "response_model": None,
            "usage": {
                "input_tokens": 0,
                "output_tokens": 0,
                "cached_tokens": 0,
                "total_tokens": 0,
            },
            "cost_usd": 0.0 if mode == "real" else None,
            "artifact": None,
            "warnings": [],
            "error": None,
        }
        if page.get("previous_run"):
            record["previous_run"] = page["previous_run"]
            record["previous_artifact"] = page.get("previous_artifact")
        return record

    def _process_page(page: dict[str, Any], allow_cache: bool) -> dict[str, Any]:
        """Procesa una página; devuelve su registro y el consumo real realizado."""
        stem = f"{page['source_id']}-P{page['pdf_page']:04d}"
        bundle = bundles[page["source_id"]]
        cache_hit = bool(page["cache_hit"]) and allow_cache
        page_record = _base_page_record(page, cache_hit)
        cached_entry: dict[str, Any] | None = None
        if cache_hit:
            cached_entry = _read_cache(root, page["cache_key"])
            if cached_entry is None:
                cache_hit = False
                page_record["cache_hit"] = False

        actual_tokens = 0
        actual_cost = 0.0
        if cached_entry is not None:
            model_output = cached_entry["model_output"]
            response_model = cached_entry.get("response_model")
            response_id = cached_entry.get("response_id")
        else:
            image_included = bool(page.get("image_included", True))
            image_path = root / page["image"]
            if image_included:
                try:
                    image_bytes = image_path.read_bytes()
                except OSError as exc:
                    raise OcrRunError(f"No se puede leer la imagen {image_path}: {exc}") from exc
                actual_sha = sha256_file(image_path)
                if actual_sha != page["image_sha256"]:
                    raise OcrRunError(
                        f"La imagen {page['image']} no coincide con el hash verificado del plan"
                    )
                mime = "image/png" if image_path.suffix.lower() == ".png" else "image/tiff"
            else:
                image_bytes = b""
                mime = "image/png"
            previous_text = previous_texts.get(stem)
            user_text = _user_text_for(
                previous_text,
                source_id=page["source_id"],
                pdf_page=page["pdf_page"],
            )
            request = VisionRequest(
                model=requested_model,
                system_prompt=bundle.system_prompt,
                user_text=user_text,
                image_bytes=image_bytes,
                image_mime_type=mime,
                image_sha256=page["image_sha256"],
                response_schema=bundle.response_schema_api,
                schema_name="ocr_transcription",
                detail=str(role.get("detail", "original")),
                max_output_tokens=int(role["max_output_tokens"]),
                reasoning_effort=role.get("reasoning_effort"),
                store=False,
                include_image=image_included,
            )
            request_meta = {
                "run_id": run_id,
                "source_id": page["source_id"],
                "pdf_page": page["pdf_page"],
                "printed_page": page.get("printed_page"),
                "model": requested_model,
                "reasoning_effort": role.get("reasoning_effort"),
                "detail": role.get("detail", "original"),
                "max_output_tokens": int(role["max_output_tokens"]),
                "prompt_id": bundle.prompt_id,
                "prompt_version": bundle.prompt_version,
                "prompt_sha256": bundle.prompt_sha256,
                "schema_sha256": bundle.response_schema_sha256,
                "image": page["image"],
                "image_sha256": page["image_sha256"],
                "image_included": image_included,
                "image_size_bytes": len(image_bytes),
                "cache_key": page["cache_key"],
                "user_text_sha256": sha256_text(user_text),
                "previous_run": previous_run,
                "previous_artifact": page.get("previous_artifact"),
            }
            _atomic_write_json(run_dir / "requests" / f"{stem}.json", request_meta)

            try:
                result = provider.transcribe_vision(request)  # type: ignore[union-attr]
            except ProviderError as exc:
                page_record["status"] = "provider_error"
                page_record["error"] = str(exc)
                page_record["attempts"] = exc.attempts
                _atomic_write_json(
                    run_dir / "errors" / f"{stem}.json",
                    {"source_id": page["source_id"], "pdf_page": page["pdf_page"], "error": str(exc)},
                )
                return {
                    "record": page_record,
                    "failed": True,
                    "actual_tokens": 0,
                    "actual_cost": 0.0,
                }

            response_model = result.response_model
            response_id = result.response_id
            page_record["provider"] = result.provider
            page_record["response_model"] = response_model
            page_record["response_id"] = response_id
            page_record["usage"] = {
                "input_tokens": result.input_tokens,
                "output_tokens": result.output_tokens,
                "cached_tokens": result.cached_tokens,
                "total_tokens": result.total_tokens,
            }
            page_record["attempts"] = result.attempts
            page_record["elapsed_ms"] = result.elapsed_ms

            response_payload = {
                "run_id": run_id,
                "source_id": page["source_id"],
                "pdf_page": page["pdf_page"],
                "provider": result.provider,
                "requested_model": result.requested_model,
                "response_model": result.response_model,
                "response_id": result.response_id,
                "status": result.status,
                "error": result.error,
                "attempts": result.attempts,
                "elapsed_ms": result.elapsed_ms,
                "usage": result.raw.get("usage") if isinstance(result.raw, dict) else None,
                "raw": result.raw,
            }
            _atomic_write_json(run_dir / "responses" / f"{stem}.json", response_payload)

            if mode == "real":
                if result.total_tokens > 0:
                    record_usage(
                        root,
                        model=requested_model,
                        input_tokens=result.input_tokens,
                        output_tokens=result.output_tokens,
                        run_id=run_id,
                        provider=provider_name,
                        now=now,
                        extra={
                            "response_model": response_model,
                            "source_id": page["source_id"],
                            "pdf_page": page["pdf_page"],
                            "cached_tokens": result.cached_tokens,
                            "authorized_by": authorized_by,
                        },
                    )
                cost = pricing.estimate_cost(  # type: ignore[union-attr]
                    input_tokens=result.input_tokens,
                    output_tokens=result.output_tokens,
                    cached_input_tokens=result.cached_tokens,
                )
                page_record["cost_usd"] = round(cost, 6)
                actual_tokens = result.total_tokens
                actual_cost = cost

            if result.status != "completed" or not result.output_text:
                page_record["status"] = result.status if result.status != "completed" else "empty_response"
                page_record["error"] = result.error or "Respuesta sin texto de salida"
                _atomic_write_json(
                    run_dir / "errors" / f"{stem}.json",
                    {"source_id": page["source_id"], "pdf_page": page["pdf_page"], "error": page_record["error"]},
                )
                return {
                    "record": page_record,
                    "failed": True,
                    "actual_tokens": actual_tokens,
                    "actual_cost": actual_cost,
                }
            try:
                model_output = json.loads(result.output_text)
            except json.JSONDecodeError as exc:
                page_record["status"] = "invalid_json"
                page_record["error"] = f"Salida no JSON: {exc}"
                return {
                    "record": page_record,
                    "failed": True,
                    "actual_tokens": actual_tokens,
                    "actual_cost": actual_cost,
                }

            errors = _schema_errors(model_output, bundle.response_schema, "respuesta")
            if not isinstance(model_output, dict) or errors:
                page_record["status"] = "response_schema_failed"
                page_record["error"] = "; ".join(errors) or "la respuesta no es un objeto"
                _atomic_write_json(
                    run_dir / "errors" / f"{stem}.json",
                    {
                        "source_id": page["source_id"],
                        "pdf_page": page["pdf_page"],
                        "error": page_record["error"],
                        "model_output": model_output,
                    },
                )
                return {
                    "record": page_record,
                    "failed": True,
                    "actual_tokens": actual_tokens,
                    "actual_cost": actual_cost,
                }

        warnings = _semantic_warnings(model_output) if isinstance(model_output, dict) else []
        transcription = _build_transcription(
            page=page,
            model_output=model_output,
            bundle=bundle,
            run_id=run_id,
            run_mode=mode,
            response_model=response_model,
            requested_model=requested_model,
            created_at=created_at,
            warnings=warnings,
        )
        internal_errors = _schema_errors(
            transcription, bundle.internal_schema, "transcripción"
        )
        if internal_errors:
            page_record["status"] = "transcription_schema_failed"
            page_record["error"] = "; ".join(internal_errors)
            return {
                "record": page_record,
                "failed": True,
                "actual_tokens": actual_tokens,
                "actual_cost": actual_cost,
            }

        artifact_rel = (
            Path("data") / "ocr-runs" / run_id / "pages" / f"{stem}.json"
        ).as_posix()
        _atomic_write_json(run_dir / "pages" / f"{stem}.json", transcription)
        (run_dir / "errors" / f"{stem}.json").unlink(missing_ok=True)
        page_record["artifact"] = artifact_rel
        page_record["warnings"] = warnings
        if cache_hit:
            page_record["status"] = "cached"
            reused_usage = cached_entry.get("usage") if cached_entry else None
            page_record["reused_usage"] = reused_usage
        else:
            page_record["status"] = "needs_review" if warnings else "completed"
            if mode == "real":
                key_payload = _cache_key_payload(
                    page,
                    model=requested_model,
                    role=role,
                    bundle=bundle,
                    processing_version=processing_version,
                    user_text_sha256=page.get("user_text_sha256"),
                )
                _write_cache(
                    root,
                    cache_key=page["cache_key"],
                    key_payload=key_payload,
                    model_output=model_output,
                    response_model=response_model,
                    response_id=response_id,
                    usage=page_record["usage"],
                    run_id=run_id,
                    created_at=created_at,
                )
        return {
            "record": page_record,
            "failed": False,
            "actual_tokens": actual_tokens,
            "actual_cost": actual_cost,
        }

    def _refresh_summary() -> None:
        statuses = [p.get("status") for p in manifest["pages"]]
        planned = len(plan["pages"])
        failed_statuses = {
            s
            for s in statuses
            if s not in {"completed", "needs_review", "cached", "not_processed"}
        }
        manifest["summary"] = {
            "planned": planned,
            "completed": statuses.count("completed"),
            "cached": statuses.count("cached"),
            "needs_review": statuses.count("needs_review"),
            "failed": sum(1 for s in statuses if s in failed_statuses),
            "not_processed": statuses.count("not_processed")
            + max(planned - len(manifest["pages"]), 0),
        }
        manifest["errors"] = sorted(
            (
                {
                    "source_id": p["source_id"],
                    "pdf_page": p["pdf_page"],
                    "error": p.get("error") or "error desconocido",
                }
                for p in manifest["pages"]
                if p.get("status") in failed_statuses
            ),
            key=lambda e: (e.get("source_id", ""), e.get("pdf_page", 0)),
        )

    def _append_record(record: dict[str, Any]) -> None:
        key = (record["source_id"], record["pdf_page"])
        for index, existing in enumerate(manifest["pages"]):
            if (existing.get("source_id"), existing.get("pdf_page")) == key:
                manifest["pages"][index] = record
                break
        else:
            manifest["pages"].append(record)
        manifest["pages"].sort(key=lambda p: (p["source_id"], p["pdf_page"]))
        _refresh_summary()
        _update_manifest()

    def _mark_budget_exhausted(page: dict[str, Any], message: str) -> None:
        nonlocal stopped
        record = _base_page_record(page, False)
        record["status"] = "budget_exhausted"
        record["error"] = message
        _append_record(record)
        stopped = True

    all_pages = list(plan["pages"])
    retry_pages: list[dict[str, Any]] = []
    round_index = 0
    while not stopped:
        round_pages = all_pages if round_index == 0 else retry_pages
        if not round_pages:
            break
        queue = list(enumerate(round_pages))
        futures: dict[Any, dict[str, Any]] = {}
        reserved_tokens = 0
        reserved_cost = 0.0
        round_failed: list[dict[str, Any]] = []
        consecutive_errors = 0
        consecutive_limit = max(max_consecutive_page_errors, concurrency * 2)

        def _submit_next(executor: Any) -> None:
            nonlocal reserved_tokens, reserved_cost
            while queue and not stopped and len(futures) < concurrency:
                idx, page = queue.pop(0)
                reserve_tokens = 0
                reserve_cost = 0.0
                will_call = mode == "real" and (not page["cache_hit"])
                if will_call and pricing is not None:
                    worst_total = page["total_token_cap"]
                    worst_cost = pricing.estimate_cost(
                        input_tokens=page["input_tokens"],
                        output_tokens=page["output_token_cap"],
                    )
                    if spent_tokens + reserved_tokens + worst_total > (max_tokens or 0) + 1e-9:
                        _mark_budget_exhausted(page, "Límite de tokens del run alcanzado")
                        break
                    if spent_cost + reserved_cost + worst_cost > (max_usd or 0.0) + 1e-9:
                        _mark_budget_exhausted(page, "Límite de USD del run alcanzado")
                        break
                    try:
                        check_quota(
                            root,
                            reserved_tokens + worst_total,
                            provider=provider_name,
                            now=now,
                        )
                    except QuotaExceeded as exc:
                        _mark_budget_exhausted(page, str(exc))
                        break
                    reserve_tokens = worst_total
                    reserve_cost = worst_cost
                    reserved_tokens += reserve_tokens
                    reserved_cost += reserve_cost
                future = executor.submit(_process_page, page, mode == "real")
                futures[future] = {
                    "index": idx,
                    "page": page,
                    "reserve_tokens": reserve_tokens,
                    "reserve_cost": reserve_cost,
                }

        def _collect(done: set[Any]) -> None:
            nonlocal stopped, spent_tokens, spent_cost, reserved_tokens, reserved_cost
            nonlocal consecutive_errors
            for future in done:
                info = futures.pop(future)
                page = info["page"]
                reserved_tokens -= info["reserve_tokens"]
                reserved_cost -= info["reserve_cost"]
                try:
                    outcome = future.result()
                except OcrRunError as exc:
                    record = _base_page_record(page, False)
                    record["status"] = "run_error"
                    record["error"] = str(exc)
                    outcome = {
                        "record": record,
                        "failed": True,
                        "actual_tokens": 0,
                        "actual_cost": 0.0,
                    }
                record = outcome["record"]
                record["attempt_round"] = round_index + 1
                if mode == "real":
                    if outcome["actual_tokens"]:
                        spent_tokens += outcome["actual_tokens"]
                        manifest["usage"]["input_tokens"] += record["usage"]["input_tokens"]
                        manifest["usage"]["output_tokens"] += record["usage"]["output_tokens"]
                        manifest["usage"]["cached_tokens"] += record["usage"]["cached_tokens"]
                        manifest["usage"]["total_tokens"] += outcome["actual_tokens"]
                    spent_cost += outcome["actual_cost"]
                    manifest["usage"]["cost_usd"] = round(spent_cost, 6)
                if outcome["failed"]:
                    round_failed.append(page)
                    consecutive_errors += 1
                    if consecutive_errors >= consecutive_limit:
                        stopped = True
                else:
                    consecutive_errors = 0
                _append_record(record)

        executor = ThreadPoolExecutor(
            max_workers=concurrency, thread_name_prefix="imitatio-ocr"
        )
        try:
            _submit_next(executor)
            while futures:
                done, _ = wait(list(futures.keys()), return_when=FIRST_COMPLETED)
                _collect(done)
                _submit_next(executor)
        finally:
            executor.shutdown(wait=True)

        retry_pages = round_failed
        if stopped or not retry_pages or round_index >= page_retries:
            break
        if retry_pause_seconds > 0:
            time.sleep(retry_pause_seconds)
        round_index += 1

    recorded = {(p["source_id"], p["pdf_page"]) for p in manifest["pages"]}
    for page in all_pages:
        key = (page["source_id"], page["pdf_page"])
        if key in recorded:
            continue
        manifest["pages"].append(
            {
                "source_id": page["source_id"],
                "pdf_page": page["pdf_page"],
                "printed_page": page.get("printed_page"),
                "status": "not_processed",
                "cache_hit": False,
            }
        )
    manifest["pages"].sort(key=lambda p: (p["source_id"], p["pdf_page"]))
    _refresh_summary()
    if stopped:
        manifest["status"] = "stopped_on_error"
    elif manifest["summary"]["failed"] or manifest["summary"]["not_processed"]:
        manifest["status"] = "completed_with_errors"
    else:
        manifest["status"] = "completed"
    manifest["finished_at"] = _iso(now or _utc_now())
    _update_manifest()
    return manifest

def run_ocr(
    root: Path,
    *,
    dpi: int = 300,
    sources: list[str] | None = None,
    sample_per_source: int | None = None,
    previous_run: str | None = None,
    text_only: bool = False,
    scope: str = "pilot",
    concurrency: int = 1,
    page_retries: int | None = None,
    retry_pause_seconds: float | None = None,
    max_consecutive_page_errors: int | None = None,
    real: bool = False,
    simulated: bool = False,
    provider: VisionProvider | None = None,
    run_id: str | None = None,
    authorized_by: str | None = None,
    max_tokens: int | None = None,
    max_usd: float | None = None,
    now: datetime | None = None,
) -> dict[str, Any]:
    """Orquesta dry-run (por defecto), simulado o real."""
    if real and simulated:
        raise OcrRunError("No se puede combinar --real con --simulated")
    plan = build_plan(
        root,
        dpi=dpi,
        sources=sources,
        sample_per_source=sample_per_source,
        previous_run=previous_run,
        text_only=text_only,
        scope=scope,
        now=now,
    )
    if not real and not simulated:
        public = _public_plan(plan)
        public["mode"] = "dry_run"
        public["write_side_effects"] = False
        return public
    mode = "real" if real else "simulated"
    manifest = execute_plan(
        root,
        plan,
        mode=mode,
        provider=provider,
        run_id=run_id,
        authorized_by=authorized_by,
        max_tokens=max_tokens,
        max_usd=max_usd,
        concurrency=concurrency,
        page_retries=page_retries,
        retry_pause_seconds=retry_pause_seconds,
        max_consecutive_page_errors=max_consecutive_page_errors,
        now=now,
    )
    return manifest
