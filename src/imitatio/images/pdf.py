"""Operaciones sobre PDF: inspección, rangos de páginas, renderizado y OCR preexistente.

Los derivados se escriben en data/; los originales nunca se modifican.
Los números de página externos son 1-based (índice de página del PDF). El
índice interno de PyMuPDF es 0-based y no sale de este módulo.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from imitatio.core.hashing import sha256_file, sha256_text


class PageRangeError(ValueError):
    """Rango de páginas mal formado o fuera de los límites del PDF."""


def parse_page_range(spec: str | None, page_count: int) -> list[int]:
    """Convierte '1-5,8,10-12' en una lista ordenada de páginas 1-based.

    `None` o cadena vacía significa todas las páginas.
    """
    if page_count < 1:
        raise PageRangeError("El PDF no tiene páginas")
    if spec is None or not str(spec).strip():
        return list(range(1, page_count + 1))

    pages: set[int] = set()
    for chunk in str(spec).replace(" ", "").split(","):
        if not chunk:
            raise PageRangeError(f"Rango de páginas inválido: {spec!r}")
        match = re.fullmatch(r"(\d+)(?:-(\d+))?", chunk)
        if not match:
            raise PageRangeError(f"Rango de páginas inválido: {chunk!r}")
        start = int(match.group(1))
        end = int(match.group(2) or start)
        if start < 1 or end < start:
            raise PageRangeError(f"Rango de páginas inválido: {chunk!r}")
        if end > page_count:
            raise PageRangeError(
                f"Página {end} fuera del PDF (tiene {page_count} páginas)"
            )
        pages.update(range(start, end + 1))
    return sorted(pages)


def page_label(page: int) -> str:
    return f"page-{page:04d}"


@dataclass
class PdfInspection:
    path: str
    page_count: int
    metadata: dict[str, Any]
    pages_with_embedded_text: int
    page_sizes: list[dict[str, float]] = field(default_factory=list)

    def as_dict(self) -> dict[str, Any]:
        return {
            "path": self.path,
            "page_count": self.page_count,
            "metadata": self.metadata,
            "pages_with_embedded_text": self.pages_with_embedded_text,
            "first_page_size": self.page_sizes[0] if self.page_sizes else None,
        }


def inspect_pdf(path: Path) -> PdfInspection:
    import pymupdf

    path = Path(path)
    with pymupdf.open(path) as doc:
        page_count = int(doc.page_count)
        metadata = {
            (k or "").strip(): v for k, v in (doc.metadata or {}).items() if v not in (None, "")
        }
        pages_with_text = 0
        sizes: list[dict[str, float]] = []
        for page in doc:
            if page.get_text("text").strip():
                pages_with_text += 1
            rect = page.rect
            sizes.append({"width_pt": round(rect.width, 2), "height_pt": round(rect.height, 2)})
    return PdfInspection(
        path=str(path),
        page_count=page_count,
        metadata=metadata,
        pages_with_embedded_text=pages_with_text,
        page_sizes=sizes,
    )


def _atomic_write_json(path: Path, data: Any) -> None:
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(
        json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    tmp.replace(path)


def _load_manifest(path: Path) -> dict[str, Any]:
    if path.is_file():
        try:
            return json.loads(path.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            return {}
    return {}


def render_pages(
    pdf_path: Path,
    pages: list[int],
    out_dir: Path,
    *,
    dpi: int = 300,
    image_format: str = "png",
) -> dict[str, Any]:
    """Renderiza páginas del PDF a imagen sin pérdida y escribe un manifiesto.

    Idempotente: si la imagen ya existe se conserva y se registra en el
    manifiesto sin volver a escribirla (misma configuración dpi/formato).
    """
    import pymupdf

    image_format = image_format.lower()
    if image_format not in {"png", "tif", "tiff"}:
        raise ValueError("Formato de imagen no soportado; usar png o tif")
    if dpi <= 0:
        raise ValueError("dpi debe ser positivo")

    pdf_path = Path(pdf_path)
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    manifest_path = out_dir / "manifest.json"
    manifest = _load_manifest(manifest_path)

    tensor_idx = 1 if image_format in {"tif", "tiff"} else 0
    entries: dict[str, Any] = {}
    with pymupdf.open(pdf_path) as doc:
        for page_number in pages:
            if page_number < 1 or page_number > doc.page_count:
                raise PageRangeError(f"Página {page_number} fuera del PDF ({doc.page_count})")
            page = doc[page_number - 1]
            target = out_dir / f"{page_label(page_number)}.{image_format}"
            if not target.is_file():
                pix = page.get_pixmap(dpi=dpi, alpha=False)
                if tensor_idx:
                    pix.save(str(target))
                else:
                    pix.save(str(target))
            entries[str(page_number)] = {
                "pdf_page": page_number,
                "file": target.name,
                "bytes": target.stat().st_size,
                "sha256": sha256_file(target),
            }

    previous = manifest.get("pages") if isinstance(manifest.get("pages"), dict) else {}
    merged_pages = {**previous, **entries}
    manifest = {
        "kind": "rendered_pages",
        "source_pdf": str(pdf_path.name),
        "source_sha256": sha256_file(pdf_path),
        "dpi": dpi,
        "image_format": image_format,
        "generated_at": manifest.get("generated_at") or _utc_now(),
        "updated_at": _utc_now(),
        "pages": dict(sorted(merged_pages.items(), key=lambda kv: int(kv[0]))),
    }
    _atomic_write_json(manifest_path, manifest)
    return manifest


def extract_embedded_text(
    pdf_path: Path, pages: list[int], out_dir: Path
) -> dict[str, Any]:
    """Extrae la capa de texto preexistente del PDF, separada del OCR visual.

    Se conserva en UTF-8 sin normalizar; un archivo por página más un
    manifiesto. Páginas sin texto producen un .txt vacío.
    """
    import pymupdf

    pdf_path = Path(pdf_path)
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    manifest_path = out_dir / "manifest.json"
    manifest = _load_manifest(manifest_path)
    entries: dict[str, Any] = {}

    with pymupdf.open(pdf_path) as doc:
        for page_number in pages:
            if page_number < 1 or page_number > doc.page_count:
                raise PageRangeError(f"Página {page_number} fuera del PDF ({doc.page_count})")
            text = doc[page_number - 1].get_text("text")
            target = out_dir / f"{page_label(page_number)}.txt"
            target.write_text(text, encoding="utf-8", newline="\n")
            entries[str(page_number)] = {
                "pdf_page": page_number,
                "file": target.name,
                "char_count": len(text),
                "has_text": bool(text.strip()),
                "sha256": sha256_text(text),
            }

    previous = manifest.get("pages") if isinstance(manifest.get("pages"), dict) else {}
    merged_pages = {**previous, **entries}
    manifest = {
        "kind": "embedded_pdf_text",
        "source_pdf": str(pdf_path.name),
        "source_sha256": sha256_file(pdf_path),
        "generated_at": manifest.get("generated_at") or _utc_now(),
        "updated_at": _utc_now(),
        "note": "Capa de texto preexistente del PDF. No usar como lectura visual independiente.",
        "pages": dict(sorted(merged_pages.items(), key=lambda kv: int(kv[0]))),
    }
    _atomic_write_json(manifest_path, manifest)
    return manifest


def _utc_now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()
