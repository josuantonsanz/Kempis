"""Carga local de páginas y transcripciones para la interfaz de revisión.

El prototipo de escritorio es una aplicación local (servidor HTTP en Python y
página servida en el navegador). Lee los artefactos de `data/ocr-runs/` y las
imágenes de página de `data/images/` sin modificar nada y sin llamar a la API.

La composición por defecto usa la mejor versión disponible del piloto:
`20261228-pilot-v3-pass2-01` (PUA/PUV) y `20261228-hir-v31-textonly-01` (HIR).
Los fragmentos que se muestran son **provisionales**: se obtienen de los bloques
de lectura y se irán sustituyendo por los fragmentos TEI numerados.
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

DEFAULT_RUNS = [
    "20261228-pilot-v3-pass2-01",
    "20261228-hir-v31-textonly-01",
]
SOURCE_ORDER = ["HIR", "PUA", "PUV"]
PILOT_SOURCES = ["HIR", "PUA", "PUV"]

# Línea que inicia una unidad numerada en PUA (p. ej. «I  1 Qui...», «3 Summum...»).
_PUA_UNIT_RE = re.compile(r"(?m)(?=^(?:[IVX]+\s+)?\d{1,3}\s+\S)")


def _discover_runs(root: Path) -> list[str]:
    runs_dir = root / "data" / "ocr-runs"
    if not runs_dir.is_dir():
        return []
    found = []
    for child in runs_dir.iterdir():
        if child.is_dir() and (child / "run.json").is_file():
            found.append(child.name)
    # Orden por fecha de modificación del manifiesto: el más reciente sobrescribe.
    found.sort(key=lambda name: (runs_dir / name / "run.json").stat().st_mtime)
    return found


def resolve_runs(root: Path, run_ids: list[str] | None = None) -> list[str]:
    """Devuelve los runs a componer.

    Si `run_ids` se indica, se respeta el orden (los posteriores sobrescriben).
    Si no, se usan los runs por defecto que existan; si no existe ninguno, se
    descubren todos los runs locales ordenados por fecha.
    """
    if run_ids:
        missing = [
            rid for rid in run_ids if not (root / "data" / "ocr-runs" / rid / "run.json").is_file()
        ]
        if missing:
            raise FileNotFoundError(
                "No existe el manifiesto de los runs: " + ", ".join(missing)
            )
        return list(run_ids)
    existing = [
        rid for rid in DEFAULT_RUNS if (root / "data" / "ocr-runs" / rid / "run.json").is_file()
    ]
    return existing if existing else _discover_runs(root)


def _image_rel(source_id: str, pdf_page: int) -> str | None:
    for dpi in ("300dpi", "150dpi"):
        rel = Path("data") / "images" / source_id / dpi / f"page-{pdf_page:04d}.png"
        if rel.is_file():
            return rel.as_posix()
    return None


def _split_fragments(source_id: str, pdf_page: int, reading: str) -> list[dict[str, Any]]:
    """Fragmentos provisionales a partir de los bloques de lectura de la página."""
    blocks = [b.strip("\n") for b in re.split(r"\n\s*\n", reading) if b.strip()]
    fragments: list[dict[str, Any]] = []
    for block in blocks:
        chunks = [block]
        if source_id == "PUA":
            split = [c.strip("\n") for c in _PUA_UNIT_RE.split(block) if c.strip()]
            if len(split) > 1:
                chunks = split
        for chunk in chunks:
            number = len(fragments) + 1
            fragments.append(
                {
                    "fragment_id": f"{source_id}-P{pdf_page:04d}-F{number:03d}",
                    "ordinal": number,
                    "text": chunk,
                    "provisional": True,
                }
            )
    return fragments


def _load_artifacts(root: Path, run_ids: list[str]) -> dict[tuple[str, int], dict[str, Any]]:
    pages: dict[tuple[str, int], dict[str, Any]] = {}
    for run_id in run_ids:
        manifest_path = root / "data" / "ocr-runs" / run_id / "run.json"
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        for page in manifest.get("pages") or []:
            source_id = str(page.get("source_id"))
            pdf_page = int(page.get("pdf_page"))
            artifact_path = root / page["artifact"]
            if not artifact_path.is_file():
                continue
            artifact = json.loads(artifact_path.read_text(encoding="utf-8"))
            pages[(source_id, pdf_page)] = {
                "source_id": source_id,
                "pdf_page": pdf_page,
                "printed_page": page.get("printed_page"),
                "artifact": artifact,
                "artifact_path": page["artifact"],
                "run_id": run_id,
                "status": page.get("status"),
                "warnings": page.get("warnings") or [],
            }
    order = {sid: i for i, sid in enumerate(SOURCE_ORDER)}
    return dict(
        sorted(
            pages.items(),
            key=lambda item: (order.get(item[0][0], len(order)), item[0][1]),
        )
    )


def list_pages(root: Path, run_ids: list[str] | None = None) -> list[dict[str, Any]]:
    """Lista resumida de páginas disponibles para la interfaz."""
    root = Path(root)
    runs = resolve_runs(root, run_ids)
    artifacts = _load_artifacts(root, runs)
    out: list[dict[str, Any]] = []
    for (source_id, pdf_page), page in artifacts.items():
        artifact = page["artifact"]
        reading = artifact.get("reading_text") or artifact.get("text") or ""
        fragments = _split_fragments(source_id, pdf_page, reading)
        image_rel = _image_rel(source_id, pdf_page)
        out.append(
            {
                "source_id": source_id,
                "pdf_page": pdf_page,
                "printed_page": page.get("printed_page"),
                "run_id": page["run_id"],
                "status": artifact.get("review_status") or page.get("status"),
                "image_url": f"/media/page/{source_id}/{pdf_page}" if image_rel else None,
                "has_image": image_rel is not None,
                "fragments_count": len(fragments),
                "chars": len(reading),
                "has_marginalia": bool(artifact.get("marginalia")),
                "has_footnotes": bool(artifact.get("footnotes")),
            }
        )
    return out


def get_page(root: Path, source_id: str, pdf_page: int, run_ids: list[str] | None = None) -> dict[str, Any] | None:
    """Devuelve el detalle de una página, con texto, notas y fragmentos provisionales."""
    root = Path(root)
    source_id = source_id.upper()
    runs = resolve_runs(root, run_ids)
    artifacts = _load_artifacts(root, runs)
    page = artifacts.get((source_id, int(pdf_page)))
    if page is None:
        return None
    artifact = page["artifact"]
    reading = artifact.get("reading_text") or artifact.get("text") or ""
    text = artifact.get("text") or ""
    fragments = _split_fragments(source_id, int(pdf_page), reading)
    image_rel = _image_rel(source_id, int(pdf_page))
    return {
        "source_id": source_id,
        "pdf_page": int(pdf_page),
        "printed_page": page.get("printed_page"),
        "run_id": page["run_id"],
        "status": artifact.get("review_status") or page.get("status"),
        "image_url": f"/media/page/{source_id}/{pdf_page}" if image_rel else None,
        "has_image": image_rel is not None,
        "reading_text": reading,
        "diplomatic_text": text,
        "marginalia": artifact.get("marginalia") or [],
        "footnotes": artifact.get("footnotes") or [],
        "fragments": fragments,
        "warnings": page.get("warnings") or [],
        "artifact_path": page["artifact_path"],
        "lines_count": len(artifact.get("lines") or []),
        "punctuation_signs": len((artifact.get("punctuation") or {}).get("signs") or []),
        "manuscript_available": False,
        "manuscript_note": (
            "MSK no está disponible en la interfaz: su mapa de páginas sigue pendiente "
            "y el manuscrito no se toca ni se colaciona ahora (Q-09, Q-18)."
        ),
    }


def page_image_path(root: Path, source_id: str, pdf_page: int) -> Path | None:
    """Ruta local de la imagen de página (solo fuentes del piloto)."""
    source_id = source_id.upper()
    if source_id not in PILOT_SOURCES:
        return None
    if pdf_page < 1:
        return None
    root = Path(root)
    rel = _image_rel(source_id, int(pdf_page))
    return root / rel if rel else None
