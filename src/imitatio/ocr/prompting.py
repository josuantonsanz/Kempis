"""Carga de prompts y esquemas para el OCR visual de impresos.

El prompt base se envía íntegro y después el bloque de extensión de la fuente
(Hirsche o Puyol). El esquema estricto de respuesta (`ocr-response.schema.json`)
es el que se comunica al proveedor; el esquema interno de transcripción se usa
para validar el artefacto completo una vez añadidos los metadatos.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml

from imitatio.core.config import ConfigError, load_yaml
from imitatio.core.hashing import sha256_text

USER_INSTRUCTION = (
    "Transcribe la página visible de la imagen según las instrucciones del "
    "sistema. Devuelve únicamente el objeto JSON conforme al esquema proporcionado."
)


class PromptError(ConfigError):
    """Falta un prompt o esquema configurado, o su formato es inválido."""


def split_frontmatter(text: str) -> tuple[dict[str, Any], str]:
    """Separa el frontmatter YAML del cuerpo de un prompt."""
    if not text.startswith("---"):
        raise PromptError("El prompt no empieza por frontmatter YAML")
    parts = text.split("---", 2)
    if len(parts) != 3:
        raise PromptError("Frontmatter del prompt mal delimitado")
    meta = yaml.safe_load(parts[1]) or {}
    body = parts[2].strip()
    if not isinstance(meta, dict) or not body:
        raise PromptError("Frontmatter o cuerpo del prompt inválidos")
    return meta, body


def canonical_json(data: Any) -> str:
    """JSON canónico (claves ordenadas, sin espacios) para hashes y claves."""
    return json.dumps(data, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def _load_json(path: Path, label: str) -> tuple[dict[str, Any], str]:
    if not path.is_file():
        raise PromptError(f"No existe el {label}: {path}")
    text = path.read_text(encoding="utf-8")
    try:
        data = json.loads(text)
    except json.JSONDecodeError as exc:
        raise PromptError(f"{label} no es JSON válido ({path}): {exc}") from exc
    if not isinstance(data, dict):
        raise PromptError(f"{label} debe ser un objeto JSON ({path})")
    return data, canonical_json(data)


@dataclass(frozen=True)
class PromptBundle:
    prompt_id: str
    prompt_version: str
    base_prompt: str
    extension_prompt: str
    system_prompt: str
    prompt_sha256: str
    internal_schema_path: str
    internal_schema: dict[str, Any]
    internal_schema_sha256: str
    response_schema_path: str
    response_schema: dict[str, Any]
    response_schema_api: dict[str, Any]
    response_schema_sha256: str

    def text_tokens_estimate(self, chars_per_token: int = 3, overhead: int = 64) -> int:
        """Estimación conservadora de tokens de texto por petición."""
        chars = (
            len(self.system_prompt)
            + len(USER_INSTRUCTION)
            + len(canonical_json(self.response_schema_api))
        )
        return -(-chars // chars_per_token) + overhead


def extension_key_for_source(source_id: str) -> str:
    if source_id == "HIR":
        return "printed_diplomatic_hirsche"
    if source_id in {"PUA", "PUV"}:
        return "printed_diplomatic_puyol"
    raise PromptError(
        f"No hay extensión de prompt configurada para la fuente {source_id!r} "
        "(el piloto impreso admite HIR, PUA y PUV)."
    )


def api_response_schema(schema: dict[str, Any]) -> dict[str, Any]:
    """Quita metadatos de documento que no se envían como esquema de salida."""
    return {
        key: value
        for key, value in schema.items()
        if key not in {"$schema", "$id", "title"}
    }


def load_ocr_config(root: Path) -> dict[str, Any]:
    data = load_yaml(Path(root) / "config" / "ocr.yaml")
    if not isinstance(data, dict):
        raise PromptError("config/ocr.yaml debe contener un mapeo YAML")
    return data


def load_prompt_bundle(
    root: Path, ocr_config: dict[str, Any], source_id: str
) -> PromptBundle:
    """Carga el prompt combinado y los esquemas de una fuente."""
    root = Path(root)
    prompts = ocr_config.get("prompts") or {}
    extension_key = extension_key_for_source(source_id)
    try:
        base_path = root / prompts["printed_diplomatic"]["path"]
        ext_path = root / prompts[extension_key]["path"]
    except (KeyError, TypeError) as exc:
        raise PromptError(f"config/ocr.yaml: falta definición de prompt ({exc})") from exc
    if not base_path.is_file() or not ext_path.is_file():
        raise PromptError("No existe alguno de los prompts configurados para el OCR")
    base_meta, base_body = split_frontmatter(base_path.read_text(encoding="utf-8"))
    ext_meta, ext_body = split_frontmatter(ext_path.read_text(encoding="utf-8"))

    internal_rel = base_meta.get("schema")
    if not isinstance(internal_rel, str):
        raise PromptError("El prompt base no declara 'schema'")
    internal_schema, internal_canonical = _load_json(
        root / internal_rel, "esquema interno de transcripción"
    )

    response_schema_cfg = ocr_config.get("response_schema") or {}
    response_rel = response_schema_cfg.get("path")
    if not isinstance(response_rel, str):
        raise PromptError("config/ocr.yaml: falta response_schema.path")
    response_schema, response_canonical = _load_json(
        root / response_rel, "esquema de respuesta para el modelo"
    )

    system_prompt = f"{base_body}\n\n{ext_body}"
    return PromptBundle(
        prompt_id=str(ext_meta.get("prompt_id")),
        prompt_version=str(ext_meta.get("version")),
        base_prompt=prompts["printed_diplomatic"]["path"],
        extension_prompt=prompts[extension_key]["path"],
        system_prompt=system_prompt,
        prompt_sha256=sha256_text(system_prompt),
        internal_schema_path=internal_rel,
        internal_schema=internal_schema,
        internal_schema_sha256=sha256_text(internal_canonical),
        response_schema_path=response_rel,
        response_schema=response_schema,
        response_schema_api=api_response_schema(response_schema),
        response_schema_sha256=sha256_text(response_canonical),
    )
