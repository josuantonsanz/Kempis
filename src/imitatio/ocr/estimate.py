"""Estimación previa de tokens para el OCR visual del piloto.

No realiza llamadas a la API ni calcula dólares (las tarifas viven en
`COSTS.md` y `config/pricing.yaml`). Produce una estimación técnica de cupo
para presentar al responsable antes de autorizar cualquier ejecución real.

Fórmulas y supuestos (documentación oficial de OpenAI consultada el
2026-12-28; ver `COSTS.md`):

- Imagen con `detail: original`: la imagen no se reescala salvo que supere la
  dimensión máxima de 65 535 px. Se cubre con parches de 32×32 px:
  `parches = ceil(ancho/32) × ceil(alto/32)`. Los tokens facturables son
  `ceil(parches × multiplicador)` (multiplicador 1.2 para gpt-5.6-terra).
  Más de 30 000 parches haría rechazar la petición.
- Texto (prompt + instrucción + esquema de respuesta): estimación conservadora
  de 1 token por cada 3 caracteres, más una reserva fija por mensaje. El
  tokenizador real puede variar; se usa un margen amplio a propósito.
- Salida: se usa el límite `max_output_tokens` configurado para cada página
  como techo de planificación; la salida real suele ser menor.
"""

from __future__ import annotations

import json
import math
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from PIL import Image

from imitatio.core.books import book_chapters, book_label, parse_ocr_scope
from imitatio.core.config import ConfigError, load_models_config
from imitatio.core.hashing import sha256_file
from imitatio.ingest.page_maps import load_page_map
from imitatio.ocr.prompting import (
    PromptError,
    canonical_json,
    load_ocr_config,
    load_prompt_bundle,
    split_frontmatter,
)

TEXT_CHARS_PER_TOKEN = 3
MESSAGE_OVERHEAD_TOKENS = 64

# Se mantiene el nombre público usado por la CLI y las pruebas.
EstimationError = PromptError


def _utc_now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def estimate_image_tokens(
    width: int,
    height: int,
    *,
    patch_px: int = 32,
    multiplier: float = 1.2,
    max_patches: int = 30000,
    max_dimension_px: int = 65535,
) -> dict[str, int]:
    """Estima tokens de una imagen con `detail: original` (fórmula por parches)."""
    if width < 1 or height < 1:
        raise EstimationError("Dimensiones de imagen inválidas")
    scale = 1.0
    longest = max(width, height)
    if longest > max_dimension_px:
        scale = max_dimension_px / longest
    scaled_w = max(1, int(width * scale))
    scaled_h = max(1, int(height * scale))
    patches_w = math.ceil(scaled_w / patch_px)
    patches_h = math.ceil(scaled_h / patch_px)
    patches = patches_w * patches_h
    if patches > max_patches:
        raise EstimationError(
            f"La imagen {width}×{height} requiere {patches} parches y supera el "
            f"límite de {max_patches}; habría que reducirla antes de enviarla."
        )
    return {
        "scaled_width_px": scaled_w,
        "scaled_height_px": scaled_h,
        "patches": patches,
        "image_tokens": math.ceil(patches * multiplier),
    }


def _prompt_summary(bundle: Any) -> dict[str, Any]:
    chars = (
        len(bundle.system_prompt)
        + len(canonical_json(bundle.response_schema_api))
        + MESSAGE_OVERHEAD_TOKENS
    )
    return {
        "prompt_id": bundle.prompt_id,
        "prompt_version": bundle.prompt_version,
        "base_prompt": bundle.base_prompt,
        "extension_prompt": bundle.extension_prompt,
        "schema": bundle.response_schema_path,
        "response_schema_sha256": bundle.response_schema_sha256,
        "chars": chars,
        "text_tokens_estimate": bundle.text_tokens_estimate(
            TEXT_CHARS_PER_TOKEN, MESSAGE_OVERHEAD_TOKENS
        ),
    }


def estimate_pilot(
    root: Path,
    *,
    dpi: int = 300,
    now: str | None = None,
    scope: str = "pilot",
) -> dict[str, Any]:
    """Estima tokens del OCR a partir de mapas e imágenes reales.

    `scope="pilot"` usa las páginas marcadas `in_pilot_scope` en el resumen;
    `scope="book1"`..`scope="book4"` usan las páginas de ese libro (tipo
    text/apparatus, sin duplicados) del mapa de página.
    """
    try:
        selected_book = parse_ocr_scope(scope)
    except ValueError as exc:
        raise EstimationError(str(exc)) from exc
    root = Path(root)
    ocr_config = load_ocr_config(root)
    models_config = load_models_config(root)
    try:
        pilot = ocr_config["pilot"]
        pilot_sources = list(pilot["sources"])
        role = models_config["models"]["printed_ocr"]
        provider_name = role["provider"]
        provider = models_config["providers"][provider_name]
        quota = provider["quota"]
        tokenization = role["vision_tokenization"]
        model_name = role["model"]
        output_cap = int(role["max_output_tokens"])
        detail = role.get("detail", "original")
    except (KeyError, TypeError, ValueError) as exc:
        raise EstimationError(f"Configuración de OCR/modelos incompleta: {exc}") from exc

    sources_out: list[dict[str, Any]] = []
    total = {
        "pages": 0,
        "image_tokens": 0,
        "text_tokens": 0,
        "input_tokens": 0,
        "output_token_cap": 0,
        "total_token_cap": 0,
    }
    for source_id in pilot_sources:
        page_map = load_page_map(root, source_id)
        image_dir = root / "data" / "images" / source_id / f"{dpi}dpi"
        manifest_path = image_dir / "manifest.json"
        if not manifest_path.is_file():
            raise EstimationError(
                f"Faltan las imágenes de {source_id} a {dpi} ppp: {manifest_path}. "
                f"Ejecuta `imitatio images extract {source_id} ... --dpi {dpi}`."
            )
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        bundle = load_prompt_bundle(root, ocr_config, source_id)
        prompt = _prompt_summary(bundle)
        pages_by_number = {p["pdf_page"]: p for p in page_map["pages"]}
        pages_out: list[dict[str, Any]] = []
        source_summary = {
            "pages": 0,
            "image_tokens": 0,
            "text_tokens": 0,
            "input_tokens": 0,
            "output_token_cap": 0,
            "total_token_cap": 0,
        }
        if scope == "pilot":
            selected_pages = list(page_map["summary"]["pilot_transcription_pdf_pages"])
        else:
            selected_pages = [
                p["pdf_page"]
                for p in page_map["pages"]
                if p.get("book") == selected_book
                and p.get("page_type") in {"text", "apparatus"}
                and not p.get("is_duplicate")
            ]
        for pdf_page in selected_pages:
            entry = manifest.get("pages", {}).get(str(pdf_page))
            if not isinstance(entry, dict):
                raise EstimationError(
                    f"{source_id}: falta la imagen renderizada de la página PDF {pdf_page}"
                )
            image_path = image_dir / entry["file"]
            if not image_path.is_file():
                raise EstimationError(
                    f"{source_id}: no existe el archivo de imagen {image_path}"
                )
            actual_sha = sha256_file(image_path)
            if entry.get("sha256") and actual_sha != entry["sha256"]:
                raise EstimationError(
                    f"{source_id}: la imagen de PDF {pdf_page} no coincide con su manifiesto"
                )
            with Image.open(image_path) as image:
                width, height = image.size
            tokens = estimate_image_tokens(
                width,
                height,
                patch_px=int(tokenization["patch_px"]),
                multiplier=float(tokenization["multiplier"]),
                max_patches=int(tokenization["max_patches_per_image"]),
                max_dimension_px=int(tokenization["max_dimension_px"]),
            )
            input_tokens = tokens["image_tokens"] + prompt["text_tokens_estimate"]
            page_total = input_tokens + output_cap
            mapped = pages_by_number[pdf_page]
            pages_out.append(
                {
                    "pdf_page": pdf_page,
                    "printed_page": mapped["printed_page"],
                    "chapters": mapped["chapters"],
                    "image": (Path("data") / "images" / source_id / f"{dpi}dpi" / entry["file"]).as_posix(),
                    "image_sha256": actual_sha,
                    "width_px": width,
                    "height_px": height,
                    **tokens,
                    "text_tokens_estimate": prompt["text_tokens_estimate"],
                    "input_tokens": input_tokens,
                    "output_token_cap": output_cap,
                    "total_token_cap": page_total,
                }
            )
            source_summary["pages"] += 1
            source_summary["image_tokens"] += tokens["image_tokens"]
            source_summary["text_tokens"] += prompt["text_tokens_estimate"]
            source_summary["input_tokens"] += input_tokens
            source_summary["output_token_cap"] += output_cap
            source_summary["total_token_cap"] += page_total
        sources_out.append(
            {
                "source_id": source_id,
                "prompt": prompt,
                "pages": pages_out,
                "summary": source_summary,
            }
        )
        for key in total:
            total[key] += source_summary[key]

    limit = int(quota["limit"])
    return {
        "kind": "ocr_estimate",
        "schema_version": 1,
        "generated_at": now or _utc_now(),
        "generated_by": "imitatio ocr estimate",
        "api_calls_made": 0,
        "note": (
            "Estimación técnica de cupo; no es una autorización de gasto ni una "
            "llamada a la API. Los importes en USD se calculan en COSTS.md con "
            "las tarifas oficiales vigentes."
        ),
        "pilot": {
            "scope": (
                pilot.get("scope")
                if scope == "pilot"
                else f"{book_label(selected_book or 1)} completo"
            ),
            "scope_key": scope,
            "books": pilot.get("books") if scope == "pilot" else [selected_book],
            "chapters": (
                pilot.get("chapters")
                if scope == "pilot"
                else book_chapters(selected_book or 1)
            ),
            "sources": pilot_sources,
        },
        "model": {
            "provider": provider_name,
            "model": model_name,
            "role": "printed_ocr",
            "reasoning_effort": role.get("reasoning_effort"),
            "detail": detail,
            "max_output_tokens": output_cap,
            "vision_tokenization": tokenization,
        },
        "assumptions": {
            "dpi": dpi,
            "image_dimensions": "leídas de las imágenes renderizadas reales",
            "image_tokens": "ceil(ceil(w/32)*ceil(h/32) * multiplier), detail=original",
            "text_tokens": f"ceil(caracteres_prompt_instrucción_esquema / {TEXT_CHARS_PER_TOKEN}) + {MESSAGE_OVERHEAD_TOKENS} por petición (conservador)",
            "output_tokens": "techo = max_output_tokens por página",
            "usd": "no calculado aquí; consultar COSTS.md y config/pricing.yaml",
            "api_calls_planned": 1,
            "calls_per_page": 1,
        },
        "sources": sources_out,
        "totals": total,
        "quota": {
            "limit": limit,
            "window": quota.get("window"),
            "unit": quota.get("unit"),
            "timezone": quota.get("timezone"),
            "percent_of_daily_limit": round(total["total_token_cap"] / limit * 100, 2),
            "fits_within_daily_limit": total["total_token_cap"] <= limit,
        },
    }
