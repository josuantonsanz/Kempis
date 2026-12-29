"""Alineación fina HIR↔PUA: divisiones de PUA trasladadas al texto de HIR.

La división principal de cada capítulo sigue siendo la sección de HIR
(`IC-B01-CNNN-UUU`, 2–4 bloques por capítulo). Dentro de cada sección se
proyectan las divisiones más finas de PUA (versículos/unidades numeradas) sobre
el texto de HIR para obtener filas de comparación casi verso a verso.

Es una operación **mecánica y provisional** (`machine_prepared_pending_review`):
no modifica ni reescribe el texto de HIR ni el de PUA. Las filas se obtienen
partiendo el texto literal de HIR en cortes contiguos; la concatenación de las
filas de una sección reproduce exactamente el texto original de la sección.
"""

from __future__ import annotations

from difflib import SequenceMatcher
import re
from typing import Any

from imitatio.alignment.segments import normalize_comparison

RAW_TOKEN_RE = re.compile(r"[A-Za-zÀ-ÖØ-öø-ÿÆæŒœ]+")
_MARCA = "⟨marca⟩"


def tokenize_with_spans(text: str) -> list[dict[str, Any]]:
    """Tokens normalizados para comparación con su posición en el texto crudo."""
    marker_spans: list[tuple[int, int]] = []
    start = 0
    while True:
        pos = text.find(_MARCA, start)
        if pos < 0:
            break
        marker_spans.append((pos, pos + len(_MARCA)))
        start = pos + len(_MARCA)

    def inside_marker(pos: int) -> bool:
        return any(a <= pos < b for a, b in marker_spans)

    tokens: list[dict[str, Any]] = []
    for match in RAW_TOKEN_RE.finditer(text):
        if inside_marker(match.start()):
            continue
        raw = match.group(0)
        normalized = normalize_comparison(raw)
        if not normalized:
            continue
        for token in normalized:
            tokens.append(
                {
                    "token": token,
                    "start": match.start(),
                    "end": match.end(),
                    "raw": raw,
                }
            )
    return tokens


def _dice(a: list[str], b: list[str]) -> float:
    if not a or not b:
        return 0.0
    from collections import Counter

    ca, cb = Counter(a), Counter(b)
    overlap = sum(min(count, cb[token]) for token, count in ca.items())
    return 2.0 * overlap / (len(a) + len(b))


def align_section_to_verses(
    hir_text: str,
    pua_fragments: list[dict[str, Any]],
    *,
    passage_id: str,
    section_marker: str | None = None,
    hir_pages: list[int] | None = None,
) -> dict[str, Any]:
    """Proyecta los fragmentos PUA sobre un fragmento/sección de HIR.

    `pua_fragments` es una lista ordenada de diccionarios con al menos `seq`,
    `text`; opcionalmente `verse`, `section_marker`, `pages`.

    Devuelve un diccionario con `rows`: una fila por fragmento PUA, con el corte
    literal correspondiente de `hir_text`. La unión de `hir_text` de las filas
    es exactamente el `hir_text` original.
    """
    h_tokens = tokenize_with_spans(hir_text)
    h_token_values = [t["token"] for t in h_tokens]
    frag_tokens: list[list[str]] = []
    p_values: list[str] = []
    token_to_frag: list[int] = []
    for index, fragment in enumerate(pua_fragments):
        values = [t["token"] for t in tokenize_with_spans(str(fragment.get("text") or ""))]
        frag_tokens.append(values)
        for token in values:
            p_values.append(token)
            token_to_frag.append(index)

    matcher = SequenceMatcher(None, h_token_values, p_values, autojunk=False)
    p_to_h: dict[int, int] = {}
    for tag, i1, i2, j1, j2 in matcher.get_opcodes():
        if tag == "equal":
            for offset in range(j2 - j1):
                p_to_h[j1 + offset] = i1 + offset
        elif tag == "replace":
            # En bloques de sustitución de igual longitud se puede conservar
            # una correspondencia aproximada; si no, se deja sin mapear.
            if (i2 - i1) == (j2 - j1):
                for offset in range(j2 - j1):
                    p_to_h[j1 + offset] = i1 + offset

    # Primer token PUA mapeado de cada fragmento, y su token HIR.
    frag_first_mapped: list[int | None] = [None] * len(pua_fragments)
    p_cursor = 0
    for index, values in enumerate(frag_tokens):
        for local in range(len(values)):
            p_index = p_cursor + local
            if p_index in p_to_h:
                frag_first_mapped[index] = p_to_h[p_index]
                break
        p_cursor += len(values)

    # Resolver el token HIR de inicio de cada fila. Si un fragmento PUA no
    # tiene ningún token mapeado, se le asigna el siguiente límite resuelto
    # (queda como fila vacía en HIR) o el final del texto si es el último.
    boundary_h: list[int | None] = list(frag_first_mapped)
    next_value: int | None = None
    for index in range(len(boundary_h) - 1, -1, -1):
        if boundary_h[index] is not None:
            next_value = boundary_h[index]
        else:
            boundary_h[index] = next_value
    for index in range(len(boundary_h)):
        if boundary_h[index] is None:
            boundary_h[index] = len(h_tokens)

    # Cortes en caracteres: inicio de fila i; la primera empieza en 0 y la
    # última termina en len(hir_text).
    char_starts: list[int] = [0]
    prev = 0
    for index in range(1, len(pua_fragments)):
        h_index = int(boundary_h[index] or 0)
        if not h_tokens or h_index >= len(h_tokens):
            boundary = len(hir_text)
        else:
            boundary = int(h_tokens[h_index]["start"])
            # Incluir espacios en blanco previos en la fila anterior para que
            # la fila siguiente empiece en la palabra (sin perder caracteres).
            while boundary > prev and hir_text[boundary - 1].isspace():
                boundary -= 1
            if boundary < prev:
                boundary = prev
        char_starts.append(boundary)
        prev = boundary

    rows: list[dict[str, Any]] = []
    for index, fragment in enumerate(pua_fragments):
        start = char_starts[index]
        end = char_starts[index + 1] if index + 1 < len(char_starts) else len(hir_text)
        slice_text = hir_text[start:end]
        pua_text = str(fragment.get("text") or "")
        pua_tokens = frag_tokens[index]
        slice_tokens = [t["token"] for t in tokenize_with_spans(slice_text)]
        row_number = index + 1
        rows.append(
            {
                "fine_id": f"{passage_id}-F{row_number:03d}",
                "passage_id": passage_id,
                "section_marker": section_marker,
                "row_number": row_number,
                "hir_text": slice_text,
                "hir_pages": list(hir_pages or []),
                "hir_char_start": start,
                "hir_char_end": end,
                "hir_token_count": len(slice_tokens),
                "pua": {
                    "seq": fragment.get("seq"),
                    "verse": fragment.get("verse"),
                    "section_marker": fragment.get("section_marker"),
                    "text": pua_text,
                    "pages": list(fragment.get("pages") or []),
                },
                "similarity": round(_dice(slice_tokens, pua_tokens), 4),
                "empty_hir": not slice_text.strip(),
            }
        )
    return {
        "passage_id": passage_id,
        "section_marker": section_marker,
        "hir_text": hir_text,
        "hir_pages": list(hir_pages or []),
        "rows": rows,
        "hir_tokens": len(h_tokens),
        "pua_tokens": len(p_values),
        "concat_matches_original": "".join(row["hir_text"] for row in rows) == hir_text,
        "status": "machine_prepared_pending_review",
        "human_reviewed": False,
    }
