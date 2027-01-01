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

from imitatio.core.books import book_label, book_slug, normalize_book

MSK_PDF_REL = Path("corpus") / "manuscripts" / "MSK" / "original" / "C. brusselensis.pdf"
MSK_INDEX_PDF_PAGE = 30  # Index capitulorum del manuscrito
MSK_TEXT_START_PDF_PAGE = 31  # Libro I, cap. I: «Qui sequitur me…»
MSK_TEXT_END_PDF_PAGE = 260
MSK_BLANK_PDF_PAGES = [25, 26, 27, 28, 29, 261, 262, 263, 264, 265, 266, 267]

DEFAULT_RUNS = [
    # Los runs de cada libro van antes que los del piloto para que los runs del
    # piloto (posteriores) prevalezcan en sus páginas si están disponibles.
    "20261228-book1-ocr-v1-01",
    "20261230-book2-ocr-v1-06",
    "20270101-book4-ocr-hir-01",
    "20270101-book4-ocr-pua-01",
    "20270101-book4-ocr-puv-01",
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


def load_msk_chapters(root: Path) -> list[dict[str, Any]]:
    """Capítulos del Libro I identificados visualmente en el facsímil MSK."""
    path = Path(root) / "corpus" / "manuscripts" / "MSK" / "foliation.yaml"
    if not path.is_file():
        return []
    try:
        import yaml

        data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    except Exception:
        return []
    chapters = data.get("book_i_chapters") or []
    return [item for item in chapters if isinstance(item, dict)]


def get_msk_info(root: Path) -> dict[str, Any]:
    """Metadatos del visor MSK (offset inicial verificado visualmente; folios pendientes)."""
    root = Path(root)
    pdf_path = root / MSK_PDF_REL
    available = pdf_path.is_file()
    page_count = None
    if available:
        try:
            import pymupdf

            with pymupdf.open(pdf_path) as doc:
                page_count = int(doc.page_count)
        except Exception:
            available = False
    return {
        "source_id": "MSK",
        "available": available,
        "page_count": page_count,
        "index_pdf_page": MSK_INDEX_PDF_PAGE,
        "text_start_pdf_page": MSK_TEXT_START_PDF_PAGE,
        "text_end_pdf_page": MSK_TEXT_END_PDF_PAGE,
        "blank_pdf_pages": list(MSK_BLANK_PDF_PAGES),
        "default_pdf_page": MSK_TEXT_START_PDF_PAGE,
        "offset_status": "partial_offset_identified_pending_review",
        "chapters": load_msk_chapters(root),
        "note": (
            "Facsímil MSK (ed. Ruelens, 1885). El índice manuscrito está en PDF 30 y el "
            "Libro I, cap. I comienza en PDF 31 («Qui sequitur me…»); el Libro I llega "
            "hasta PDF 72 y el texto manuscrito hasta PDF 260. Capítulos del Libro I "
            "localizados visualmente como propuesta pendiente de revisión humana "
            "(Q-09, Q-14). Sin OCR ni colación automática del manuscrito (Q-18, Q-22)."
        ),
    }


def render_msk_page_png(root: Path, pdf_page: int, *, dpi: int = 220) -> bytes | None:
    """Renderiza una página del PDF MSK a PNG (sin OCR ni escritura de archivos)."""
    root = Path(root)
    pdf_path = root / MSK_PDF_REL
    if not pdf_path.is_file():
        return None
    try:
        import pymupdf

        with pymupdf.open(pdf_path) as doc:
            if pdf_page < 1 or pdf_page > doc.page_count:
                return None
            pix = doc[pdf_page - 1].get_pixmap(dpi=dpi, colorspace=pymupdf.csGRAY)
            return pix.tobytes("png")
    except Exception:
        return None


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
    msk_info = get_msk_info(root)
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
        "manuscript_available": bool(msk_info.get("available")),
        "manuscript_note": msk_info.get("note") if msk_info.get("available") else (
            "MSK no está disponible en la interfaz: no se encuentra el PDF del facsímil."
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


# ---------------------------------------------------------------------------
# Fragmentos y concordancia del Libro I (ADR-014; datos derivados en data/)
# ---------------------------------------------------------------------------


def _book_dir(root: Path, book: int = 1) -> Path:
    return Path(root) / "data" / "structured" / book_slug(book)


def _book1_dir(root: Path) -> Path:
    return _book_dir(root, 1)


def list_book_chapters(root: Path, book: int = 1) -> list[dict[str, Any]]:
    """Lista los capítulos con fragmentos y concordancia disponibles."""
    resolved_book = normalize_book(book)
    base = _book_dir(root, resolved_book) / "chapters"
    if not base.is_dir():
        return []
    out: list[dict[str, Any]] = []
    for path in sorted(base.glob("chapter-*.json")):
        try:
            meta = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            continue
        out.append(
            {
                "chapter": int(meta.get("chapter") or 0),
                "hir_title": meta.get("hir_title"),
                "pua_title": meta.get("pua_title"),
                "hir_fragment_count": meta.get("hir_fragment_count") or 0,
                "pua_fragment_count": meta.get("pua_fragment_count") or 0,
                "status": meta.get("status") or "machine_prepared_pending_review",
                "human_reviewed": bool(meta.get("human_reviewed")),
            }
        )
    return out


def list_book1_chapters(root: Path) -> list[dict[str, Any]]:
    """Compatibilidad: capítulos del Libro I."""
    return list_book_chapters(root, 1)


def list_books(root: Path) -> list[dict[str, Any]]:
    """Libros con capítulos estructurados disponibles (para el selector)."""
    out: list[dict[str, Any]] = []
    for book in (1, 2, 3, 4):
        chapters = list_book_chapters(root, book)
        if not chapters:
            continue
        out.append(
            {
                "book": book,
                "slug": book_slug(book),
                "label": book_label(book),
                "chapters": len(chapters),
                "chapter_numbers": [int(chapter["chapter"]) for chapter in chapters],
            }
        )
    return out


def _read_jsonl(path: Path) -> list[dict[str, Any]]:
    if not path.is_file():
        return []
    rows: list[dict[str, Any]] = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.strip():
            try:
                rows.append(json.loads(line))
            except json.JSONDecodeError:
                continue
    return rows


def get_book_chapter(root: Path, book: int, chapter: int) -> dict[str, Any] | None:
    """Detalle de un capítulo: fragmentos HIR, versículos PUA y concordancia."""
    resolved_book = normalize_book(book)
    base = _book_dir(root, resolved_book)
    number = int(chapter)
    meta_path = base / "chapters" / f"chapter-{number:03d}.json"
    if not meta_path.is_file():
        return None
    try:
        meta = json.loads(meta_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None
    hir_rows = _read_jsonl(base / "fragments" / "HIR" / f"chapter-{number:03d}.jsonl")
    pua_rows = _read_jsonl(base / "fragments" / "PUA" / f"chapter-{number:03d}.jsonl")
    conc_path = base / "concordance" / f"chapter-{number:03d}.json"
    concordance: dict[str, Any] = {}
    if conc_path.is_file():
        try:
            concordance = json.loads(conc_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            concordance = {}

    pua_by_seq = {int(row.get("seq") or 0): row for row in pua_rows}
    hir_by_id = {str(row.get("passage_id")): row for row in hir_rows}

    def _marker(record: dict[str, Any]) -> str | None:
        for note in record.get("notes") or []:
            if isinstance(note, str) and note.startswith("section_marker="):
                return note.split("=", 1)[1]
        return None

    matches_out: list[dict[str, Any]] = []
    for match in concordance.get("matches") or []:
        pid = str(match.get("passage_id"))
        hir = hir_by_id.get(pid)
        if hir is None:
            continue
        hir_pages = list(match.get("hir_pages") or [])
        pua_fragments: list[dict[str, Any]] = []
        for seq in match.get("pua_fragment_seqs") or []:
            row = pua_by_seq.get(int(seq))
            if not row:
                continue
            pages = [int(p) for p in (row.get("pdf_pages") or [])]
            pua_fragments.append(
                {
                    "seq": int(seq),
                    "verse": row.get("verse"),
                    "section_marker": row.get("section_marker"),
                    "text": row.get("text") or "",
                    "pages": pages,
                    "image_urls": [
                        f"/media/page/PUA/{page}" for page in pages if _image_rel("PUA", page)
                    ],
                }
            )
        pua_pages: list[int] = []
        for frag in pua_fragments:
            for page in frag["pages"]:
                if page not in pua_pages:
                    pua_pages.append(page)
        matches_out.append(
            {
                "passage_id": pid,
                "unit": hir.get("unit"),
                "section_marker": _marker(hir),
                "hir_text": hir.get("base_text") or "",
                "hir_pages": hir_pages,
                "hir_image_urls": [
                    f"/media/page/HIR/{page}" for page in hir_pages if _image_rel("HIR", page)
                ],
                "pua_fragments": pua_fragments,
                "pua_pages": pua_pages,
                "pua_image_urls": [
                    f"/media/page/PUA/{page}" for page in pua_pages if _image_rel("PUA", page)
                ],
                "relation": match.get("relation"),
                "similarity": match.get("similarity"),
            }
        )
    matches_out.sort(key=lambda item: int(item.get("unit") or 0))
    return {
        "book": resolved_book,
        "chapter": number,
        "hir_title": meta.get("hir_title"),
        "pua_title": meta.get("pua_title"),
        "status": meta.get("status") or "machine_prepared_pending_review",
        "human_reviewed": bool(meta.get("human_reviewed")),
        "hir_fragment_count": meta.get("hir_fragment_count") or len(hir_rows),
        "pua_fragment_count": meta.get("pua_fragment_count") or len(pua_rows),
        "matches": matches_out,
        "hir_apparatus": meta.get("hir_apparatus") or [],
        "notes": (meta.get("hir_notes") or []) + (meta.get("pua_notes") or []),
    }


def get_book1_chapter(root: Path, chapter: int) -> dict[str, Any] | None:
    """Compatibilidad: detalle de un capítulo del Libro I."""
    return get_book_chapter(root, 1, chapter)
