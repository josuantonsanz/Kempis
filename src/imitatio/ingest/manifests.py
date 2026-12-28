"""Generación de manifiestos inventariables (TASK-0002).

Los manifiestos son derivados reproducibles de `config/sources.yaml` y
`config/witnesses.yaml` más la verificación real de los archivos:

- `manifests/sources/inventory.json`
- `manifests/rights/rights.json`
- `manifests/witnesses/witnesses.json`
- `manifests/bibliography/bibliography.json`

No contienen datos inventados: los campos desconocidos se conservan como
`null`. Los originales no se modifican.
"""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from imitatio.core.config import load_yaml
from imitatio.ingest.registry import verify_source
from imitatio.models.source import SourcesRegistry


def _utc_now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def _atomic_write_json(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    tmp.replace(path)


def load_witnesses(root: Path) -> dict[str, Any]:
    data = load_yaml(Path(root) / "config" / "witnesses.yaml")
    if not isinstance(data, dict) or not isinstance(data.get("witnesses"), list):
        raise ValueError("config/witnesses.yaml debe contener una lista 'witnesses'")
    return data


def build_inventory(root: Path, registry: SourcesRegistry, *, now: str | None = None) -> dict[str, Any]:
    generated_at = now or _utc_now()
    sources: list[dict[str, Any]] = []
    for source in registry.sources:
        verification = verify_source(root, source)
        sources.append(
            {
                "source_id": source.source_id,
                "category": source.category,
                "type": source.type,
                "priority": source.priority,
                "role": source.role,
                "related_witnesses": source.related_witnesses,
                "file": source.file.model_dump(),
                "verification": {
                    "ok": verification.ok,
                    "exists": verification.exists,
                    "bytes_ok": verification.bytes_ok,
                    "sha256_ok": verification.sha256_ok,
                    "page_count_ok": verification.page_count_ok,
                    "actual_bytes": verification.actual_bytes,
                    "actual_sha256": verification.actual_sha256,
                    "actual_page_count": verification.actual_page_count,
                    "problems": verification.problems,
                },
                "rights": source.rights.model_dump(),
            }
        )
    return {
        "kind": "source_inventory",
        "schema_version": 1,
        "generated_at": generated_at,
        "intake_root": registry.intake_root,
        "registry": "config/sources.yaml",
        "note": (
            "Instantánea generada por `imitatio manifests build`. Los hechos de "
            "archivo se verificaron en el momento de la generación."
        ),
        "sources": sources,
        "not_available": [item.model_dump() for item in registry.not_available],
    }


def build_rights(registry: SourcesRegistry, *, now: str | None = None) -> dict[str, Any]:
    generated_at = now or _utc_now()
    matrix: dict[str, dict[str, str]] = {}
    rows: list[dict[str, Any]] = []
    for source in registry.sources:
        rights = source.rights.model_dump()
        matrix[source.source_id] = rights
        rows.append({"source_id": source.source_id, "category": source.category, **rights})
    dimension_names = [
        "local_storage",
        "local_processing",
        "external_api_processing",
        "public_metadata",
        "public_transcription",
        "public_facsimile",
    ]
    dimensions = {
        name: {
            "pending": sum(1 for r in rows if r[name] == "pending"),
            "allowed": sum(1 for r in rows if r[name] == "allowed"),
            "other": sum(1 for r in rows if r[name] not in {"pending", "allowed"}),
        }
        for name in dimension_names
    }
    return {
        "kind": "rights_matrix",
        "schema_version": 1,
        "generated_at": generated_at,
        "registry": "config/sources.yaml",
        "note": (
            "La posesión local no implica autorización de redistribución ni de envío "
            "a APIs externas (PROJECT_SPEC.md §38)."
        ),
        "dimensions": dimensions,
        "sources": rows,
    }


def build_witnesses(root: Path, *, now: str | None = None) -> dict[str, Any]:
    generated_at = now or _utc_now()
    data = load_witnesses(root)
    return {
        "kind": "witness_catalogue",
        "schema_version": 1,
        "generated_at": generated_at,
        "registry": "config/witnesses.yaml",
        "status": "pending_verification",
        "witnesses": data["witnesses"],
    }


def build_bibliography(registry: SourcesRegistry, *, now: str | None = None) -> dict[str, Any]:
    generated_at = now or _utc_now()
    entries: list[dict[str, Any]] = []
    for source in registry.sources:
        entries.append(
            {
                "source_id": source.source_id,
                "title": source.title,
                "creator": source.creator,
                "contributor": source.contributor,
                "editor": source.editor,
                "edition_statement": source.edition_statement,
                "imprint": source.imprint.model_dump(),
                "languages": source.languages,
                "bibliographic_status": source.bibliographic_status,
            }
        )
    return {
        "kind": "bibliography_observed",
        "schema_version": 1,
        "generated_at": generated_at,
        "registry": "config/sources.yaml",
        "note": (
            "Datos tomados de las portadas visibles del ejemplar. Pendientes de "
            "verificación bibliográfica con catálogos (Q-23)."
        ),
        "entries": entries,
    }


def build_manifests(
    root: Path, registry: SourcesRegistry, *, now: str | None = None
) -> dict[str, Path]:
    """Genera los manifiestos inventariables y devuelve sus rutas."""
    root = Path(root)
    generated_at = now or _utc_now()
    targets: dict[str, tuple[Path, dict[str, Any]]] = {
        "sources": (
            root / "manifests" / "sources" / "inventory.json",
            build_inventory(root, registry, now=generated_at),
        ),
        "rights": (
            root / "manifests" / "rights" / "rights.json",
            build_rights(registry, now=generated_at),
        ),
        "witnesses": (
            root / "manifests" / "witnesses" / "witnesses.json",
            build_witnesses(root, now=generated_at),
        ),
        "bibliography": (
            root / "manifests" / "bibliography" / "bibliography.json",
            build_bibliography(registry, now=generated_at),
        ),
    }
    written: dict[str, Path] = {}
    for key, (path, payload) in targets.items():
        _atomic_write_json(path, payload)
        written[key] = path
    return written
