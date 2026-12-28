"""Mapas de página curados (página impresa ↔ página PDF).

Los mapas se definen a mano en `config/page-maps.yaml` a partir de la capa de
texto preexistente y de la comprobación visual de miniaturas, y se expanden a
`manifests/page-maps/<SOURCE_ID>.json` con los hechos verificados del archivo
(tamaño, SHA-256 y número de páginas).

La preparación es asistida/mecánica y queda pendiente de revisión humana: el
generador no declara revisión que no conste en la configuración.
"""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from imitatio.core.config import ConfigError, load_yaml
from imitatio.core.hashing import sha256_file
from imitatio.ingest.registry import get_source, verify_source
from imitatio.models.source import SourcesRegistry

PAGE_TYPES = {
    "title",
    "frontmatter",
    "introduction",
    "text",
    "apparatus",
    "notes",
    "index",
    "blank",
    "plate",
    "facsimile",
    "unknown",
}
IDENTIFICATION_STATUSES = {
    "machine_prepared_pending_review",
    "human_reviewed",
    "human_verified",
}
PAGE_MAP_CONFIG = Path("config") / "page-maps.yaml"
PAGE_MAP_OUTPUT_DIR = Path("manifests") / "page-maps"


class PageMapError(ConfigError):
    """Error en la configuración o generación de un mapa de página."""


def _utc_now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def _atomic_write_json(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(
        json.dumps(data, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    tmp.replace(path)


def load_page_map_config(root: Path) -> dict[str, Any]:
    path = Path(root) / PAGE_MAP_CONFIG
    data = load_yaml(path)
    if not isinstance(data, dict) or not isinstance(data.get("maps"), dict):
        raise PageMapError("config/page-maps.yaml debe contener un mapeo 'maps'")
    return data


def _require(condition: bool, message: str) -> None:
    if not condition:
        raise PageMapError(message)


def _validate_scope(source_id: str, scope: Any) -> dict[str, Any]:
    _require(isinstance(scope, dict), f"{source_id}: scope debe ser un mapeo")
    for key in ("label", "books", "chapters", "complete", "description"):
        _require(key in scope, f"{source_id}: falta scope.{key}")
    _require(isinstance(scope["label"], str) and scope["label"], f"{source_id}: scope.label vacío")
    _require(isinstance(scope["description"], str), f"{source_id}: scope.description inválido")
    _require(isinstance(scope["complete"], bool), f"{source_id}: scope.complete debe ser booleano")
    for key in ("books", "chapters"):
        values = scope[key]
        _require(
            isinstance(values, list) and all(isinstance(v, int) and v >= 1 for v in values),
            f"{source_id}: scope.{key} debe ser una lista de enteros positivos",
        )
    return {
        "label": scope["label"],
        "books": list(scope["books"]),
        "chapters": list(scope["chapters"]),
        "complete": scope["complete"],
        "description": scope["description"],
    }


def _validate_identification(source_id: str, identification: Any) -> dict[str, Any]:
    _require(isinstance(identification, dict), f"{source_id}: identification debe ser un mapeo")
    _require("status" in identification, f"{source_id}: falta identification.status")
    status = identification["status"]
    _require(status in IDENTIFICATION_STATUSES, f"{source_id}: identification.status inválido")
    raw_reviewed = identification.get("human_reviewed")
    _require(isinstance(raw_reviewed, bool), f"{source_id}: identification.human_reviewed debe ser booleano")
    _require(
        raw_reviewed == (status != "machine_prepared_pending_review"),
        f"{source_id}: human_reviewed no es coherente con status={status}",
    )
    method = identification.get("method", [])
    notes = identification.get("notes", [])
    _require(
        isinstance(method, list) and all(isinstance(x, str) for x in method),
        f"{source_id}: identification.method debe ser una lista de cadenas",
    )
    _require(
        isinstance(notes, list) and all(isinstance(x, str) for x in notes),
        f"{source_id}: identification.notes debe ser una lista de cadenas",
    )
    return {
        "status": status,
        "method": list(method),
        "human_reviewed": raw_reviewed,
        "notes": list(notes),
    }


def _validate_pages(source_id: str, raw_pages: Any, page_count: int) -> list[dict[str, Any]]:
    _require(isinstance(raw_pages, list) and raw_pages, f"{source_id}: pages debe ser una lista no vacía")
    pages: list[dict[str, Any]] = []
    seen: set[int] = set()
    for index, raw in enumerate(raw_pages):
        where = f"{source_id}: pages[{index}]"
        _require(isinstance(raw, dict), f"{where} debe ser un mapeo")
        for key in (
            "pdf_page",
            "printed_page",
            "page_type",
            "role",
            "in_pilot_scope",
            "is_duplicate",
            "primary_pdf_page",
        ):
            _require(key in raw, f"{where}: falta {key}")
        pdf_page = raw["pdf_page"]
        _require(
            isinstance(pdf_page, int) and not isinstance(pdf_page, bool),
            f"{where}: pdf_page debe ser entero",
        )
        _require(1 <= pdf_page <= page_count, f"{where}: pdf_page {pdf_page} fuera de 1..{page_count}")
        _require(pdf_page not in seen, f"{where}: pdf_page duplicada {pdf_page}")
        seen.add(pdf_page)

        printed_page = raw["printed_page"]
        _require(
            printed_page is None or isinstance(printed_page, str),
            f"{where}: printed_page debe ser cadena o null",
        )
        page_type = raw["page_type"]
        _require(page_type in PAGE_TYPES, f"{where}: page_type inválido {page_type!r}")
        role = raw["role"]
        _require(isinstance(role, str) and role, f"{where}: role vacío")
        book = raw.get("book")
        _require(
            book is None or (isinstance(book, int) and not isinstance(book, bool) and book >= 1),
            f"{where}: book inválido",
        )
        chapters = raw.get("chapters", [])
        _require(
            isinstance(chapters, list)
            and all(isinstance(c, int) and not isinstance(c, bool) and c >= 1 for c in chapters),
            f"{where}: chapters inválido",
        )
        in_pilot_scope = raw["in_pilot_scope"]
        is_duplicate = raw["is_duplicate"]
        _require(isinstance(in_pilot_scope, bool), f"{where}: in_pilot_scope debe ser booleano")
        _require(isinstance(is_duplicate, bool), f"{where}: is_duplicate debe ser booleano")
        primary_pdf_page = raw["primary_pdf_page"]
        if is_duplicate:
            _require(
                isinstance(primary_pdf_page, int) and not isinstance(primary_pdf_page, bool),
                f"{where}: un duplicado debe indicar primary_pdf_page entero",
            )
            _require(primary_pdf_page != pdf_page, f"{where}: primary_pdf_page no puede ser la propia página")
            _require(not in_pilot_scope, f"{where}: una página duplicada no puede entrar en el piloto")
        else:
            _require(
                primary_pdf_page is None,
                f"{where}: primary_pdf_page debe ser null si is_duplicate=false",
            )
        notes = raw.get("notes", [])
        _require(
            isinstance(notes, list) and all(isinstance(n, str) for n in notes),
            f"{where}: notes debe ser una lista de cadenas",
        )
        pages.append(
            {
                "pdf_page": pdf_page,
                "printed_page": printed_page,
                "page_type": page_type,
                "role": role,
                "book": book,
                "chapters": list(chapters),
                "in_pilot_scope": in_pilot_scope,
                "is_duplicate": is_duplicate,
                "primary_pdf_page": primary_pdf_page,
                "notes": list(notes),
            }
        )
    pages.sort(key=lambda p: p["pdf_page"])
    by_page = {p["pdf_page"]: p for p in pages}
    for page in pages:
        primary = page["primary_pdf_page"]
        if primary is None:
            continue
        _require(primary in by_page, f"{source_id}: primary_pdf_page {primary} no está en el mapa")
        _require(
            not by_page[primary]["is_duplicate"],
            f"{source_id}: primary_pdf_page {primary} es a su vez duplicada",
        )
    return pages


def build_page_map(
    root: Path,
    registry: SourcesRegistry,
    source_id: str,
    definition: dict[str, Any],
    *,
    now: str | None = None,
) -> dict[str, Any]:
    """Construye y valida el mapa de página de una fuente."""
    try:
        source = get_source(registry, source_id)
    except KeyError as exc:
        raise PageMapError(f"Fuente no registrada en config/sources.yaml: {source_id}") from exc
    verification = verify_source(Path(root), source)
    if not verification.ok:
        detail = "; ".join(verification.problems) or "verificación fallida"
        raise PageMapError(f"{source_id}: la fuente no supera la verificación ({detail})")
    actual_sha = sha256_file(Path(root) / source.file.path)
    page_count = verification.actual_page_count or source.file.page_count
    _require(page_count is not None and page_count >= 1, f"{source_id}: número de páginas desconocido")
    _require(
        actual_sha == source.file.sha256,
        f"{source_id}: el SHA-256 actual no coincide con el registrado",
    )
    _require(isinstance(definition, dict), f"{source_id}: definición debe ser un mapeo")
    for key in ("scope", "identification", "pages"):
        _require(key in definition, f"{source_id}: falta {key}")

    scope = _validate_scope(source_id, definition["scope"])
    identification = _validate_identification(source_id, definition["identification"])
    pages = _validate_pages(source_id, definition["pages"], page_count)
    if scope["complete"]:
        mapped = {p["pdf_page"] for p in pages}
        _require(
            mapped == set(range(1, page_count + 1)),
            f"{source_id}: scope.complete=true exige todas las páginas 1..{page_count}",
        )

    pilot_pages = [p for p in pages if p["in_pilot_scope"]]
    duplicates = [p for p in pages if p["is_duplicate"]]
    payload: dict[str, Any] = {
        "kind": "page_map",
        "schema_version": 1,
        "source_id": source.source_id,
        "file_id": source.file.file_id,
        "source_path": source.file.path,
        "source_sha256": source.file.sha256,
        "source_page_count": page_count,
        "generated_at": now or _utc_now(),
        "generated_by": "imitatio page-map build",
        "scope": scope,
        "identification": identification,
        "summary": {
            "pages_mapped": len(pages),
            "pilot_transcription_pages": len(pilot_pages),
            "pilot_transcription_pdf_pages": [p["pdf_page"] for p in pilot_pages],
            "duplicate_scans": len(duplicates),
        },
        "pages": pages,
    }
    return payload


def build_page_maps(
    root: Path,
    registry: SourcesRegistry,
    *,
    source_id: str | None = None,
    now: str | None = None,
) -> dict[str, Path]:
    """Genera los mapas configurados y devuelve las rutas escritas."""
    root = Path(root)
    config = load_page_map_config(root)
    maps: dict[str, Any] = config["maps"]
    selected = [source_id] if source_id else list(maps)
    if source_id and source_id not in maps:
        raise PageMapError(
            f"No hay mapa configurado para {source_id}. Disponibles: {', '.join(maps)}"
        )
    generated_at = now or _utc_now()
    written: dict[str, Path] = {}
    for sid in selected:
        payload = build_page_map(root, registry, sid, maps[sid], now=generated_at)
        target = root / PAGE_MAP_OUTPUT_DIR / f"{sid}.json"
        _atomic_write_json(target, payload)
        written[sid] = target
    return written


def load_page_map(root: Path, source_id: str) -> dict[str, Any]:
    """Lee un mapa de página ya generado."""
    path = Path(root) / PAGE_MAP_OUTPUT_DIR / f"{source_id}.json"
    if not path.is_file():
        raise PageMapError(
            f"No existe el mapa de {source_id} ({path.relative_to(Path(root)).as_posix()}). "
            "Ejecuta `imitatio page-map build`."
        )
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise PageMapError(f"Mapa de página inválido {path}: {exc}") from exc
    _require(isinstance(data, dict), f"Mapa de página inválido {path}")
    return data
