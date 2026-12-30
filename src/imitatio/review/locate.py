"""Localización de fragmentos y variantes en la capa de texto de los PDFs.

Los PDFs de HIR, PUA y PUV conservan una capa de texto con coordenadas de
palabra. Este módulo compara los tokens normalizados solo para localización
(no altera los textos originales) y devuelve rectángulos normalizados respecto
a la página (0..1), que la mesa de trabajo superpone a la imagen renderizada.

La localización es auxiliar y heurística: si un OCR difiere demasiado de la
capa de texto del PDF o no hay coincidencia suficiente, se devuelve una lista
vacía y el visor muestra la página completa como antes. No se inventan
coordenadas ni se corrige texto.
"""

from __future__ import annotations

from difflib import SequenceMatcher
from functools import lru_cache
from pathlib import Path
import re
import unicodedata
from typing import Any

import yaml

from imitatio.alignment.segments import SUPERSCRIPT_CHARS

try:  # PyMuPDF ≥ 1.24 expone el paquete como `pymupdf`.
    import pymupdf
except ImportError:  # compatibilidad con versiones que solo exponen `fitz`
    import fitz as pymupdf  # type: ignore[no-redef]


@lru_cache(maxsize=16)
def _source_pdf_paths_cached(root_text: str, mtime_ns: int) -> dict[str, Path]:
    root = Path(root_text)
    config_path = root / "config" / "sources.yaml"
    try:
        config = yaml.safe_load(config_path.read_text(encoding="utf-8")) or {}
    except Exception:
        return {}
    paths: dict[str, Path] = {}
    for source in config.get("sources") or []:
        if not isinstance(source, dict):
            continue
        source_id = str(source.get("source_id") or "")
        file_info = source.get("file") or {}
        rel = file_info.get("path") if isinstance(file_info, dict) else None
        if source_id and rel:
            candidate = root / str(rel)
            if candidate.is_file():
                paths[source_id] = candidate
    return paths


def _source_pdf_paths(root: Path) -> dict[str, Path]:
    root = Path(root).resolve()
    config_path = root / "config" / "sources.yaml"
    if not config_path.is_file():
        return {}
    try:
        mtime_ns = config_path.stat().st_mtime_ns
    except OSError:
        return {}
    return _source_pdf_paths_cached(str(root), mtime_ns)


def match_tokens(text: str | None) -> list[str]:
    """Tokens normalizados solo para comparar texto OCR con la capa del PDF."""
    value = str(text or "")
    value = value.replace("⟨marca⟩", " ")
    # En la capa de texto de los PDFs la s alta aparece como ſ (U+017F) y a
    # veces como f (p. ej. «fequitur», «ftudium»). Se normalizan ambas formas,
    # en mayúscula y minúscula, a s solo para localizar la zona; esto también
    # es simétrico para las f auténticas y no altera ningún texto visible.
    value = (
        value.replace("ſ", "s")
        .replace("f", "s")
        .replace("F", "S")
        .replace("æ", "ae")
        .replace("Æ", "Ae")
        .replace("œ", "oe")
        .replace("Œ", "Oe")
    )
    filtered = "".join(
        ch
        for ch in value
        if ch not in SUPERSCRIPT_CHARS and unicodedata.category(ch) != "Lm"
    )
    normalized = unicodedata.normalize("NFKD", filtered)
    chars: list[str] = []
    for ch in normalized:
        category = unicodedata.category(ch)
        if category.startswith("M"):
            continue
        if ch.isalpha() or ch.isdigit():
            chars.append(ch.lower())
        else:
            chars.append(" ")
    return re.findall(r"[a-z0-9]+", "".join(chars))


@lru_cache(maxsize=256)
def _page_layout(
    pdf_path: str, mtime_ns: int, page_number: int
) -> tuple[float, float, tuple[dict[str, Any], ...]]:
    """Devuelve la anchura/altura y los tokens con coordenadas normalizadas."""
    doc = pymupdf.open(pdf_path)
    try:
        if page_number < 1 or page_number > doc.page_count:
            return 0.0, 0.0, ()
        page = doc[page_number - 1]
        width = float(page.rect.width or 1.0)
        height = float(page.rect.height or 1.0)
        raw_words = page.get_text("words")
    finally:
        doc.close()

    tokens: list[dict[str, Any]] = []
    for word in raw_words:
        if len(word) < 5:
            continue
        x0, y0, x1, y1 = (float(value) for value in word[:4])
        text = str(word[4] or "")
        block_no = int(word[5]) if len(word) > 5 else 0
        line_no = int(word[6]) if len(word) > 6 else 0
        norm_tokens = match_tokens(text)
        if not norm_tokens:
            continue
        rect = [
            max(0.0, min(1.0, x0 / width)),
            max(0.0, min(1.0, y0 / height)),
            max(0.0, min(1.0, x1 / width)),
            max(0.0, min(1.0, y1 / height)),
        ]
        for token in norm_tokens:
            tokens.append(
                {
                    "token": token,
                    "rect": rect,
                    "line": (block_no, line_no),
                }
            )
    return width, height, tuple(tokens)


@lru_cache(maxsize=512)
def _pua_visual_lines(
    pdf_path: str, mtime_ns: int, page_number: int
) -> tuple[tuple[str, float, float, float, float], ...]:
    """Reconstruye líneas visuales del cuerpo PUA (columna central) por y."""
    _, _, page_tokens = _page_layout(pdf_path, mtime_ns, page_number)
    candidates = [
        token
        for token in page_tokens
        if token["rect"][0] >= 0.145 and token["rect"][2] <= 0.885
    ]
    ordered = sorted(
        candidates,
        key=lambda token: (token["rect"][1] + token["rect"][3]) / 2,
    )
    groups: list[dict[str, Any]] = []
    for token in ordered:
        y0, y1 = token["rect"][1], token["rect"][3]
        placed = False
        for group in groups:
            overlap = min(y1, group["y1"]) - max(y0, group["y0"])
            min_height = min(y1 - y0, group["y1"] - group["y0"])
            if min_height > 0 and overlap >= min_height * 0.4:
                group["tokens"].append(token)
                group["y0"] = min(group["y0"], y0)
                group["y1"] = max(group["y1"], y1)
                placed = True
                break
        if not placed:
            groups.append({"y0": y0, "y1": y1, "tokens": [token]})
    lines: list[tuple[str, float, float, float, float]] = []
    for group in groups:
        tokens = sorted(group["tokens"], key=lambda item: item["rect"][0])
        rects = [item["rect"] for item in tokens]
        text = "".join(item["token"] for item in tokens)
        lines.append(
            (
                text,
                min(rect[0] for rect in rects),
                min(rect[1] for rect in rects),
                max(rect[2] for rect in rects),
                max(rect[3] for rect in rects),
            )
        )
    lines.sort(key=lambda item: (item[2], item[1]))
    return tuple(lines)


@lru_cache(maxsize=1024)
def _locate_pua_cached(
    pdf_path: str,
    mtime_ns: int,
    page_number: int,
    text: str,
) -> tuple[dict[str, float], ...]:
    lines = _pua_visual_lines(pdf_path, mtime_ns, page_number)
    if not lines:
        return ()
    target_lines = [
        line.strip() for line in str(text or "").splitlines() if line.strip()
    ]
    matched: list[tuple[float, float, float, float]] = []
    cursor = 0
    for target_line in target_lines:
        target_string = "".join(match_tokens(target_line))
        if not target_string:
            continue
        best_score = 0.0
        best_start = 0
        best_span = 1
        for start in range(cursor, len(lines)):
            max_span = min(5, len(lines) - start)
            for span in range(1, max_span + 1):
                candidate = "".join(
                    lines[index][0] for index in range(start, start + span)
                )
                score = SequenceMatcher(
                    None, target_string, candidate, autojunk=False
                ).ratio()
                if score > best_score:
                    best_score = score
                    best_start = start
                    best_span = span
        if best_score >= 0.55:
            for index in range(best_start, best_start + best_span):
                _, x0, y0, x1, y1 = lines[index]
                matched.append((x0, y0, x1, y1))
            cursor = best_start + best_span
    if not matched:
        return ()
    boxes: list[dict[str, float]] = []
    for x0, y0, x1, y1 in matched:
        boxes.append(
            {
                "x": round(max(0.0, x0), 5),
                "y": round(max(0.0, y0), 5),
                "w": round(max(0.0, x1 - x0), 5),
                "h": round(max(0.0, y1 - y0), 5),
            }
        )
    return tuple(boxes)


def _rects_from_indices(
    page_tokens: tuple[dict[str, Any], ...],
    indices: list[int],
) -> list[dict[str, float]]:
    by_line: dict[tuple[int, int], list[list[float]]] = {}
    for index in indices:
        if index < 0 or index >= len(page_tokens):
            continue
        token = page_tokens[index]
        rect = token["rect"]
        by_line.setdefault(token["line"], []).append(rect)
    boxes: list[dict[str, float]] = []
    for rects in by_line.values():
        x0 = min(rect[0] for rect in rects)
        y0 = min(rect[1] for rect in rects)
        x1 = max(rect[2] for rect in rects)
        y1 = max(rect[3] for rect in rects)
        boxes.append(
            {
                "x": round(x0, 5),
                "y": round(y0, 5),
                "w": round(max(0.0, x1 - x0), 5),
                "h": round(max(0.0, y1 - y0), 5),
            }
        )
    boxes.sort(key=lambda box: (box["y"], box["x"]))
    # Unir cajas de la misma línea que se solapen o sean contiguas.
    merged: list[dict[str, float]] = []
    for box in boxes:
        if merged:
            previous = merged[-1]
            same_band = abs(previous["y"] - box["y"]) < 0.012
            if same_band and box["x"] <= previous["x"] + previous["w"] + 0.02:
                right = max(previous["x"] + previous["w"], box["x"] + box["w"])
                bottom = max(previous["y"] + previous["h"], box["y"] + box["h"])
                left = min(previous["x"], box["x"])
                top = min(previous["y"], box["y"])
                previous.update(
                    {"x": round(left, 5), "y": round(top, 5), "w": round(right - left, 5), "h": round(bottom - top, 5)}
                )
                continue
        merged.append(box)
    return merged


def _union_boxes(boxes: list[dict[str, float]]) -> dict[str, float]:
    x0 = min(float(box["x"]) for box in boxes)
    y0 = min(float(box["y"]) for box in boxes)
    x1 = max(float(box["x"]) + float(box["w"]) for box in boxes)
    y1 = max(float(box["y"]) + float(box["h"]) for box in boxes)
    return {
        "x": round(max(0.0, x0), 5),
        "y": round(max(0.0, y0), 5),
        "w": round(max(0.0, x1 - x0), 5),
        "h": round(max(0.0, y1 - y0), 5),
    }


def merge_highlight_boxes(boxes: list[dict[str, float]]) -> list[dict[str, float]]:
    """Une varias cajas en un único rectángulo envolvente (área aproximada)."""
    if not boxes:
        return []
    return [_union_boxes(boxes)]


def merge_paragraph_boxes(boxes: list[dict[str, float]]) -> list[dict[str, float]]:
    """Agrupa cajas de línea en bloques aproximados de párrafo.

    Primero une cajas que comparten línea base y después separa bloques según
    el hueco vertical entre líneas (un hueco mayor que el interlineado normal
    inicia un párrafo nuevo). Es una aproximación para un resaltado discreto,
    no una segmentación editorial.
    """
    if not boxes:
        return []
    ordered = sorted(boxes, key=lambda box: (float(box["y"]), float(box["x"])))
    lines: list[dict[str, float]] = []
    for box in ordered:
        if lines:
            last = lines[-1]
            overlap = min(
                float(last["y"]) + float(last["h"]),
                float(box["y"]) + float(box["h"]),
            ) - max(float(last["y"]), float(box["y"]))
            min_height = min(float(last["h"]), float(box["h"]))
            if min_height > 0 and overlap >= min_height * 0.5:
                lines[-1] = _union_boxes([last, box])
                continue
        lines.append(dict(box))
    lines.sort(key=lambda box: float(box["y"]))
    heights = sorted(float(box["h"]) for box in lines)
    median_height = heights[len(heights) // 2] if heights else 0.02
    gap_threshold = max(0.016, median_height * 0.9)
    paragraphs: list[dict[str, float]] = []
    current: list[dict[str, float]] = [lines[0]]
    for box in lines[1:]:
        previous = current[-1]
        gap = float(box["y"]) - (
            float(previous["y"]) + float(previous["h"])
        )
        if gap > gap_threshold:
            paragraphs.append(_union_boxes(current))
            current = [box]
        else:
            current.append(box)
    if current:
        paragraphs.append(_union_boxes(current))
    return paragraphs


def _pick_by_hint(
    page_tokens: tuple[dict[str, Any], ...],
    occurrences: list[list[int]],
    hint_fraction: float | None,
) -> list[int]:
    if not occurrences:
        return []
    if not hint_fraction or len(occurrences) == 1:
        return occurrences[0]
    def distance(indices: list[int]) -> float:
        y = sum(page_tokens[i]["rect"][1] for i in indices) / len(indices)
        return abs(y - hint_fraction)
    return min(occurrences, key=distance)


@lru_cache(maxsize=2048)
def _locate_cached(
    pdf_path: str,
    mtime_ns: int,
    page_number: int,
    text: str,
    hint_fraction: float | None,
) -> tuple[dict[str, float], ...]:
    _, _, page_tokens = _page_layout(pdf_path, mtime_ns, page_number)
    target_tokens = match_tokens(text)
    if not target_tokens or not page_tokens:
        return ()
    page_token_list = [item["token"] for item in page_tokens]

    matched_indices: list[int] = []
    if len(target_tokens) <= 3:
        size = len(target_tokens)
        occurrences: list[list[int]] = []
        for start in range(0, len(page_token_list) - size + 1):
            if page_token_list[start:start + size] == target_tokens:
                occurrences.append(list(range(start, start + size)))
        matched_indices = _pick_by_hint(page_tokens, occurrences, hint_fraction)
        if not matched_indices:
            matcher = SequenceMatcher(None, target_tokens, page_token_list, autojunk=False)
            blocks = [block for block in matcher.get_matching_blocks() if block.size]
            best = max(blocks, key=lambda block: block.size, default=None)
            if best is not None and best.size == max(1, min(len(target_tokens), 2)):
                matched_indices = list(range(best.b, best.b + best.size))
    else:
        matcher = SequenceMatcher(None, target_tokens, page_token_list, autojunk=False)
        blocks = [block for block in matcher.get_matching_blocks() if block.size]
        if blocks:
            max_size = max(block.size for block in blocks)
            if max_size >= 2:
                threshold = 2 if max_size < 4 else 3
                selected = [block for block in blocks if block.size >= threshold]
                matched_total = sum(block.size for block in selected)
                if matched_total < 2:
                    selected = []
                for block in selected:
                    matched_indices.extend(range(block.b, block.b + block.size))
            elif len(target_tokens) <= 8:
                # Texto corto con una errata OCR: conservar las coincidencias
                # sueltas si están cerca y suman al menos la mitad aproximada.
                if sum(block.size for block in blocks) >= max(1, len(target_tokens) // 3):
                    first = blocks[0]
                    matched_indices = list(range(first.b, first.b + first.size))
                    if len(blocks) > 1:
                        last = blocks[-1]
                        if abs(last.b - first.b) <= 8:
                            matched_indices = list(range(first.b, last.b + last.size))
    if not matched_indices:
        return ()
    return tuple(_rects_from_indices(page_tokens, sorted(set(matched_indices))))


def locate_in_page(
    root: Path,
    source_id: str,
    page_number: int,
    text: str | None,
    *,
    hint_fraction: float | None = None,
) -> list[dict[str, float]]:
    """Localiza `text` en una página del PDF de la fuente como cajas 0..1."""
    pdf_paths = _source_pdf_paths(Path(root))
    pdf_path = pdf_paths.get(str(source_id).upper())
    if pdf_path is None:
        return []
    try:
        mtime_ns = pdf_path.stat().st_mtime_ns
    except OSError:
        return []
    if str(source_id).upper() == "PUA":
        fuzzy_boxes = _locate_pua_cached(
            str(pdf_path), mtime_ns, int(page_number), str(text or "")
        )
        if fuzzy_boxes:
            return [dict(box) for box in fuzzy_boxes]
    boxes = _locate_cached(
        str(pdf_path),
        mtime_ns,
        int(page_number),
        str(text or ""),
        hint_fraction,
    )
    return [dict(box) for box in boxes]
