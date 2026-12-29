"""Amplía config/page-maps.yaml al Libro I completo (HIR, PUA y PUV).

- HIR: PDF 56-137 (texto 58-136; 137 en blanco; Libro II empieza en 138).
- PUA: PDF 71-162 (texto 73-161; 162 en blanco; Libro II empieza en 163).
- PUV: añade los primarios del aparato del Libro I en PDF 156-358
  (pp. impresas 68-178), excluyendo los escaneos duplicados. Se conservan las
  páginas ya mapeadas del piloto y la muestra de introducción.

El mapa sigue siendo `machine_prepared_pending_review` (human_reviewed: false).
Las páginas nuevas llevan `in_pilot_scope: false`; las del piloto se conservan.

Uso: uv run python scripts/build_book1_page_maps.py
"""

from __future__ import annotations

from collections import defaultdict
from difflib import SequenceMatcher
import json
from pathlib import Path
import re
from typing import Any

import pymupdf
import yaml

ROOT = Path(__file__).resolve().parents[1]
MAP_CONFIG = ROOT / "config" / "page-maps.yaml"

ROMAN = {
    "I": 1, "II": 2, "III": 3, "IV": 4, "V": 5, "VI": 6, "VII": 7,
    "VIII": 8, "IX": 9, "X": 10, "XI": 11, "XII": 12, "XIII": 13,
    "XIV": 14, "XV": 15, "XVI": 16, "XVII": 17, "XVIII": 18, "XIX": 19,
    "XX": 20, "XXI": 21, "XXII": 22, "XXIII": 23, "XXIV": 24, "XXV": 25,
}


def _source_path(source_id: str) -> Path:
    data = yaml.safe_load((ROOT / "config" / "sources.yaml").read_text(encoding="utf-8"))
    for src in data["sources"]:
        if src["source_id"] == source_id:
            return ROOT / src["file"]["path"]
    raise KeyError(source_id)


def _page_entry(
    pdf_page: int,
    printed_page: str | None,
    page_type: str,
    role: str,
    book: int | None,
    chapters: list[int],
    *,
    notes: list[str] | None = None,
) -> dict[str, Any]:
    return {
        "pdf_page": pdf_page,
        "printed_page": printed_page,
        "page_type": page_type,
        "role": role,
        "book": book,
        "chapters": chapters,
        "in_pilot_scope": False,
        "is_duplicate": False,
        "primary_pdf_page": None,
        "notes": notes or [],
    }


def _hir_pages(existing: dict[int, dict]) -> list[dict]:
    doc = pymupdf.open(_source_path("HIR"))
    pages: list[dict] = []
    last_ch = 0
    chapter_first_page: dict[int, int] = {}
    chapter_info: dict[int, tuple[int, str]] = {}
    for p in range(58, 137):
        txt = doc[p - 1].get_text("text") or ""
        m = re.search(r"Lib\s*\.?\s*I\s*\.?\s*Cap\s*\.?\s*([0-9]+|[IVXLC]+)", txt, re.I)
        if not m:
            m = re.search(r"Cap\s*\.?\s*([0-9]+|[IVXLC]+)", txt[:800], re.I)
        ch = None
        if m:
            token = m.group(1).upper()
            ch = int(token) if token.isdigit() else ROMAN.get(token)
        if ch is None:
            ch = last_ch
        if ch is None:
            ch = 1
        last_ch = ch
        if ch not in chapter_first_page:
            chapter_first_page[ch] = p
        chapter_info.setdefault(ch, (p, ""))
        pages.append((p, ch))
    doc.close()
    entries = []
    for idx, (p, ch) in enumerate(pages):
        printed = str(p - 55)  # PDF 58 = p. 3
        first = chapter_first_page.get(ch) == p
        next_ch = pages[idx + 1][1] if idx + 1 < len(pages) else None
        role = "chapter_opening" if first else "chapter_continuation"
        if next_ch is not None and next_ch != ch:
            role = "chapter_end" if not first else "chapter_opening"
        if p in existing:
            entries.append(existing[p])
        else:
            entries.append(_page_entry(p, printed, "text", role, 1, [ch]))
    # Portadilla, hoja en blanco y página final en blanco (p. 82)
    for p in (56, 57, 137):
        if p in existing:
            entries.append(existing[p])
        elif p == 137:
            entries.append(
                _page_entry(
                    137, "82", "blank", "blank_leaf", 1, [],
                    notes=["Página en blanco al final del Libro I; Libro II comienza en PDF 138."],
                )
            )
    return entries


def _pua_pages(existing: dict[int, dict]) -> list[dict]:
    doc = pymupdf.open(_source_path("PUA"))
    openings = {
        73: 1, 76: 2, 79: 3, 84: 4, 85: 5, 87: 6, 88: 7, 91: 8, 92: 9,
        94: 10, 96: 11, 100: 12, 102: 13, 107: 14, 109: 15, 111: 16,
        114: 17, 116: 18, 120: 19, 125: 20, 131: 21, 135: 22, 141: 23,
        147: 24, 153: 25,
    }
    entries = []
    for p in range(73, 162):
        current = max(ch for opening, ch in openings.items() if opening <= p)
        if p in openings:
            if p == 73:
                chapters = [1]
            else:
                txt = doc[p - 1].get_text("text") or ""
                # Si hay texto apreciable antes de la cabecera CAPUT, la página
                # cierra el capítulo anterior y abre el nuevo.
                m = re.search(r"CAPUT\s+[IVXLC]+", txt)
                before = txt[: m.start()] if m else ""
                chapters = [current - 1, current] if len(before.strip()) > 80 else [current]
            role = "chapter_opening"
        else:
            chapters = [current]
            next_open = openings.get(p + 1)
            role = "chapter_end" if next_open is not None else "chapter_continuation"
        if p in existing:
            entries.append(existing[p])
        else:
            entries.append(
                _page_entry(p, str(p - 72), "text", role, 1, chapters)
            )
    for p in (71, 72, 162):
        if p in existing:
            entries.append(existing[p])
        elif p == 162:
            entries.append(
                _page_entry(
                    162, "90", "blank", "blank_leaf", 1, [],
                    notes=["Página en blanco al final del Libro I; Libro II comienza en PDF 163."],
                )
            )
    doc.close()
    return entries


def _puv_primary_pages() -> tuple[list[int], dict[int, int]]:
    """Devuelve (primarios, duplicados→primario) para PDF 156-358."""
    doc = pymupdf.open(_source_path("PUV"))
    texts: dict[int, str] = {}
    nums: dict[int, int | None] = {}
    for p in range(156, 359):
        raw = re.sub(r"\s+", " ", doc[p - 1].get_text("text") or "").strip()
        texts[p] = re.sub(r"[^a-z0-9à-ÿ ]", "", raw.lower())[:600]
        m = re.match(r"[-–—]*\s*(\d{1,3})\b", raw)
        nums[p] = int(m.group(1)) if m else None
    doc.close()

    pm = yaml.safe_load(MAP_CONFIG.read_text(encoding="utf-8"))["maps"]["PUV"]["pages"]
    dup_map = {x["pdf_page"]: x["primary_pdf_page"] for x in pm if x["is_duplicate"]}
    root: dict[int, int] = {}
    for p in range(156, 359):
        if p in dup_map:
            root[p] = root.get(dup_map[p], dup_map[p])
            continue
        best = None
        best_score = 0.0
        for q in sorted(root):
            if q >= p:
                continue
            score = SequenceMatcher(None, texts[p], texts[q]).ratio()
            if score > best_score:
                best_score = score
                best = q
        same_num = (
            best is not None
            and nums[p] is not None
            and nums[best] is not None
            and nums[p] == nums[best]
        )
        if best is not None and (best_score > 0.90 or (same_num and best_score > 0.72)):
            root[p] = root[best]
        else:
            root[p] = p
    # Duplicados con capa de texto dañada pero imagen reconocida manualmente
    # (PDF 222 = p. 104 duplicada; 306 = p. 148 duplicada; 317 = p. 149).
    for p, primary in {222: 212, 306: 296, 317: 297, 339: 327, 340: 328}.items():
        if p in root:
            root[p] = root.get(primary, primary)
    primaries = sorted({root[p] for p in range(156, 359)})
    return primaries, {p: root[p] for p in range(156, 359) if root[p] != p}


def _puv_pages(existing: dict[int, dict]) -> list[dict]:
    primaries, _dups = _puv_primary_pages()
    doc = pymupdf.open(_source_path("PUV"))
    ocr_dir = ROOT / "data" / "ocr-runs" / "20261228-book1-ocr-v1-01" / "pages"

    def _puv_text(pdf_page: int) -> str:
        artifact = ocr_dir / f"PUV-P{pdf_page:04d}.json"
        if artifact.is_file():
            try:
                data = json.loads(artifact.read_text(encoding="utf-8"))
                text = data.get("reading_text") or data.get("text") or ""
                if text.strip():
                    return text
            except Exception:
                pass
        return doc[pdf_page - 1].get_text("text") or ""

    # Capítulo inicial en 198: el piloto mapa 197 como [3,4]; seguimos con 4.
    current = 4
    entries: list[dict] = []
    for p in primaries:
        if p in existing:
            entries.append(existing[p])
            continue
        txt = _puv_text(p)
        headings: list[tuple[int, int]] = []
        for m in re.finditer(r"\b(?:CAPUT|Caput|CAP\.?|Cap\.?)\s*([IVXLC]{1,5})\b", txt):
            token = m.group(1).upper()
            if token in ROMAN:
                ch = ROMAN[token]
                if 1 <= ch <= 25:
                    headings.append((m.start(), ch))
        if headings:
            pos, new_ch = headings[0]
            if new_ch > current:
                chapters = [current, new_ch] if pos > 80 else [new_ch]
                current = new_ch
            elif new_ch < current:
                # Referencia a un capítulo anterior en el comentario; no cambia.
                chapters = [current]
            else:
                chapters = [current]
        else:
            chapters = [current]
        # Número impreso: primera cifra de la capa de texto, con correcciones conocidas
        raw_page = re.sub(r"\s+", " ", doc[p - 1].get_text("text") or "").strip()
        printed_m = re.match(r"[-–—]*\s*(\d{1,3})\b", raw_page)
        printed = printed_m.group(1) if printed_m else None
        if p in {193, 294, 357}:
            printed = {193: "85", 294: "146", 357: "177"}[p]
        if p == 279 and printed == "133":
            # Verificado visualmente (Q-30): el PDF 279 está fuera de orden en
            # el escaneo; la secuencia impresa es 278 (130) -> 280 (132) ->
            # 279 (133). El único hueco real es 130->132 (falta el impreso 131).
            notes = ["PDF 279 (impreso 133) está fuera de orden en el escaneo; en la secuencia impresa sigue al PDF 280 (impreso 132); el único hueco real es 130→132 (falta el impreso 131)."]
        elif p == 280:
            notes = ["PDF 280 (impreso 132) está fuera de orden en el escaneo; en la secuencia impresa va antes del PDF 279 (impreso 133)."]
        else:
            notes = []
        entries.append(
            _page_entry(
                p,
                printed,
                "apparatus",
                "chapter_opening" if len(chapters) == 1 and chapters[0] == current and headings else "chapter_continuation",
                1,
                chapters,
                notes=notes,
            )
        )
    doc.close()
    return entries


def main() -> None:
    data = yaml.safe_load(MAP_CONFIG.read_text(encoding="utf-8"))
    for sid in ("HIR", "PUA", "PUV"):
        cfg = data["maps"][sid]
        existing = {p["pdf_page"]: p for p in cfg["pages"]}
        if sid == "HIR":
            # Conservar solo las entradas curadas del piloto (56-68); las
            # páginas 69-137 se regeneran mecanicamente.
            existing = {p: e for p, e in existing.items() if p <= 68}
            merged = _hir_pages(existing)
            cfg["scope"].update(
                {
                    "label": "Libro I completo (HIR) + piloto caps. 1-3",
                    "books": [1],
                    "chapters": list(range(1, 26)),
                    "complete": False,
                    "description": (
                        "Cubre todo el Libro I de HIR: PDF 56-137 (portadilla, hoja en blanco, "
                        "texto pp. 3-81 en PDF 58-136 y página en blanco p. 82 en PDF 137; "
                        "el Libro II comienza en PDF 138). Las pp. del piloto caps. 1-3 "
                        "conservan in_pilot_scope=true."
                    ),
                }
            )
        elif sid == "PUA":
            # Conservar solo las entradas curadas del piloto (71-84); las
            # páginas 85-162 se regeneran mecanicamente.
            existing = {p: e for p, e in existing.items() if p <= 84}
            merged = _pua_pages(existing)
            cfg["scope"].update(
                {
                    "label": "Libro I completo (PUA) + piloto caps. 1-3",
                    "books": [1],
                    "chapters": list(range(1, 26)),
                    "complete": False,
                    "description": (
                        "Cubre todo el Libro I de PUA: PDF 71-162 (portadilla, hoja en blanco, "
                        "texto pp. 1-89 en PDF 73-161 y página en blanco p. 90 en PDF 162; "
                        "el Libro II comienza en PDF 163). Las pp. del piloto caps. 1-3 "
                        "conservan in_pilot_scope=true."
                    ),
                }
            )
        else:
            # Las páginas 198-358 se regeneran siempre; fuera de ese rango se
            # conservan las entradas curadas (introducción y piloto).
            existing = {
                p: e for p, e in existing.items() if not (198 <= p <= 358)
            }
            merged = _puv_pages(existing)
            cfg["scope"].update(
                {
                    "label": "Libro I completo (aparato PUV) + piloto caps. 1-3",
                    "books": [1],
                    "chapters": list(range(1, 26)),
                    "complete": False,
                    "description": (
                        "Aparato del Libro I completo: pp. impresas 68-178 (PDF primarios "
                        "156-358, excluyendo 92 escaneos duplicados); se conservan las "
                        "páginas del piloto caps. 1-3 (PDF 156-171 y 192-197) y la muestra "
                        "de introducción pp. 1-5 (PDF 29-33). La asignación de capítulos "
                        "de las páginas nuevas es mecánica y está pendiente de revisión."
                    ),
                }
            )
        # Conservar las páginas existentes que no se hayan incluido en merged
        # (p. ej. introducción de PUV y sus duplicados).
        merged_map = {p["pdf_page"]: p for p in merged}
        for p, entry in existing.items():
            merged_map.setdefault(p, entry)
        cfg["pages"] = [merged_map[k] for k in sorted(merged_map)]
        # Añadir nota a la identificación sin alterar su estado.
        notes = cfg["identification"].get("notes", [])
        note = (
            "Ampliación mecánica al Libro I completo (2026-12-28): páginas nuevas "
            "con in_pilot_scope=false; capítulos y números impresos pendientes de "
            "revisión humana."
        )
        if note not in notes:
            notes.append(note)
        cfg["identification"]["notes"] = notes
        print(
            sid,
            "total mapped",
            len(cfg["pages"]),
            "pilot",
            sum(1 for p in cfg["pages"] if p.get("in_pilot_scope")),
        )
    data["updated"] = "2026-12-28"
    MAP_CONFIG.write_text(
        yaml.safe_dump(data, allow_unicode=True, sort_keys=False, width=120),
        encoding="utf-8",
    )
    print(f"Escrito {MAP_CONFIG}")


if __name__ == "__main__":
    main()
