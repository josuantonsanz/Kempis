"""Utilidades para auditar y unir unidades de PUV partidas entre páginas (Q-30).

La extracción inicial de variantes de Puyol se hizo página a página. Este
módulo no llama a la API ni modifica artefactos: solo clasifica mecánicamente
cada frontera de página a partir de los segmentos ya extraídos y prepara el
texto de la unidad unida para su reproceso trazable.

Reglas de fidelidad:
- No se completa ni se inventa texto ausente.
- Los saltos de página se resuelven con las convenciones ya documentadas:
  un guion final de palabra se une en la capa derivada (EDR-005) y, en otro
  caso, se conserva un salto de línea literal entre ambas partes.
- Las fronteras ambiguas o con páginas impresas ausentes en el escaneo no se
  unen automáticamente: quedan como pendientes de revisión.
"""

from __future__ import annotations

from dataclasses import dataclass
import re
from typing import Any

TERMINAL_CHARS = frozenset(".!?…:;»”\"')]}’'")
HYPHEN_CHARS = frozenset("-\u2010\u2011\u00ad")
HEADING_KINDS = frozenset({"chapter_heading", "book_heading", "page_marker"})

# `d3 Explicit liber primus...`, `Vatican., d3. Incipit...`, etc.
_EXPLICIT_LIST_RE = re.compile(
    r"^\s*(?:[A-Za-z0-9]{1,6}[.,]?\s+)?(?:Explicit|Incipit)\b",
    re.IGNORECASE,
)
_UNIT_MARKER_RE = re.compile(r"^\s*(?:[—–\-•*]|\d{1,3}\s*[\).]|\(\d{1,3}\)|CAP(?:UT)?\b|Liber\b)")


@dataclass(frozen=True)
class BoundaryClassification:
    decision: str
    split_kind: str | None
    merge_rule: str | None
    flags: tuple[str, ...]
    reasons: tuple[str, ...]
    note: str | None = None

    def as_dict(self) -> dict[str, Any]:
        return {
            "decision": self.decision,
            "split_kind": self.split_kind,
            "merge_rule": self.merge_rule,
            "flags": list(self.flags),
            "reasons": list(self.reasons),
            "note": self.note,
        }


def _printed_page_number(page: dict[str, Any] | None) -> int | None:
    value = (page or {}).get("printed_page")
    if value is None:
        return None
    match = re.search(r"\d+", str(value))
    return int(match.group(0)) if match else None


def _left_right_text(left_seg: dict[str, Any], right_seg: dict[str, Any]) -> tuple[str, str]:
    return (
        str(left_seg.get("raw_text") or "").strip(),
        str(right_seg.get("raw_text") or "").strip(),
    )


def classify_page_boundary(
    left_seg: dict[str, Any],
    right_seg: dict[str, Any],
    left_page: dict[str, Any] | None,
    right_page: dict[str, Any] | None,
    *,
    override_decision: str | None = None,
    override_note: str | None = None,
    override_split_kind: str | None = None,
) -> BoundaryClassification:
    """Clasifica una frontera entre dos segmentos consecutivos de PUV.

    Devuelve una decisión estable y explicable. La revisión humana puede
    corregirla mediante `override_decision` / `override_note`.
    """

    left_text, right_text = _left_right_text(left_seg, right_seg)
    left_kind = str(left_seg.get("kind") or "unknown")
    right_kind = str(right_seg.get("kind") or "unknown")

    if override_decision is not None:
        return BoundaryClassification(
            decision=override_decision,
            split_kind=override_split_kind,
            merge_rule=None,
            flags=(),
            reasons=("decisión manual de auditoría",),
            note=override_note,
        )

    if not left_text or not right_text:
        return BoundaryClassification(
            decision="missing_segments",
            split_kind=None,
            merge_rule=None,
            flags=("empty_segment",),
            reasons=("falta texto en alguno de los segmentos de frontera",),
        )

    left_num = _printed_page_number(left_page)
    right_num = _printed_page_number(right_page)
    if left_num is not None and right_num is not None and right_num - left_num > 1:
        missing = list(range(left_num + 1, right_num))
        return BoundaryClassification(
            decision="unresolved_missing_scan_pages",
            split_kind=None,
            merge_rule=None,
            flags=("printed_page_gap",),
            reasons=(
                "faltan páginas impresas en el escaneo entre ambas páginas "
                f"({missing!r}); no se une texto a través del hueco",
            ),
        )

    last_char = left_text[-1]
    first_char = right_text[0]
    flags: list[str] = []
    hyphen = last_char in HYPHEN_CHARS
    if hyphen:
        flags.append("left_ends_hyphen")
    no_terminal = last_char not in TERMINAL_CHARS
    if no_terminal:
        flags.append("left_no_terminal_punctuation")
    right_lower = first_char.islower()
    if right_lower:
        flags.append("right_starts_lowercase")
    marker = bool(_UNIT_MARKER_RE.match(right_text))
    if marker:
        flags.append("right_starts_unit_marker")
    if right_kind in HEADING_KINDS:
        flags.append("right_is_heading")

    if _EXPLICIT_LIST_RE.match(right_text) and last_char in TERMINAL_CHARS:
        return BoundaryClassification(
            decision="separate_entries",
            split_kind=None,
            merge_rule=None,
            flags=tuple(flags + ["explicit_entry_list"]),
            reasons=(
                "la página derecha comienza una entrada independiente "
                "(lista de Explicit/Incipit); no hay continuación sintáctica",
            ),
        )

    if hyphen or no_terminal or (
        right_lower and not marker and right_kind not in HEADING_KINDS
    ):
        if left_kind == "translation_example" and right_kind == "translation_example":
            split_kind = "split_translation"
        elif left_kind == "variant_unit" and right_kind in {"variant_unit", "uncertain"}:
            split_kind = "split_variant"
        elif left_kind == "variant_unit" and right_kind == "commentary":
            split_kind = "split_variant_commentary"
        else:
            split_kind = "split_commentary"

        merge_rule = (
            "edr005_hyphen_join"
            if hyphen and right_text[:1].isalpha()
            else "line_join"
        )
        reasons: list[str] = []
        if hyphen:
            reasons.append("la página izquierda termina en guion de partición")
        if no_terminal:
            reasons.append("la página izquierda no cierra con puntuación terminal")
        if right_lower and not marker:
            reasons.append("la página derecha empieza en minúscula sin marcador de unidad")
        if left_kind != right_kind:
            reasons.append(
                f"tipos de segmento distintos en la frontera ({left_kind} → {right_kind})"
            )
        return BoundaryClassification(
            decision="reprocess",
            split_kind=split_kind,
            merge_rule=merge_rule,
            flags=tuple(flags),
            reasons=tuple(reasons),
        )

    return BoundaryClassification(
        decision="not_split",
        split_kind=None,
        merge_rule=None,
        flags=tuple(flags),
        reasons=("la página izquierda cierra y la derecha abre una unidad nueva o encabezado",),
    )


def merge_boundary_text(left_text: str, right_text: str) -> dict[str, str]:
    """Une dos fragmentos literales de una unidad partida entre páginas.

    - Guion final de partición + letra inicial: se une sin guion ni salto,
      siguiendo la capa `reading_text` de EDR-005.
    - Resto: se conserva un salto de línea entre ambos fragmentos.
    """

    left = str(left_text or "").rstrip()
    right = str(right_text or "").lstrip()
    if not left or not right:
        raise ValueError("Ambos fragmentos deben contener texto")
    if left[-1] in HYPHEN_CHARS and right[:1].isalpha():
        return {
            "text": left[:-1] + right,
            "rule": "edr005_hyphen_join",
            "left_excerpt": left,
            "right_excerpt": right,
        }
    return {
        "text": left + "\n" + right,
        "rule": "line_join",
        "left_excerpt": left,
        "right_excerpt": right,
    }


def is_unit_marker(text: str) -> bool:
    """Indica si un texto comienza con un marcador de unidad reconocible."""

    return bool(_UNIT_MARKER_RE.match(str(text or "")))


def merge_boundary_components(components: list[dict[str, Any]]) -> dict[str, Any]:
    """Une en orden una lista de componentes de una unidad partida.

    Cada componente debe traer `raw_text`; los dem?s metadatos se ignoran.
    Devuelve el texto unido, las reglas aplicadas en cada uni?n y la lista de
    hashes SHA-256 de cada fragmento de origen no se calcula aqu? para no
    duplicar utilidades: el llamador conserva su trazabilidad.
    """

    if not components:
        raise ValueError("Se requiere al menos un componente")
    texts = [str(item.get("raw_text") or "").strip() for item in components]
    if any(not text for text in texts):
        raise ValueError("Ning?n componente puede tener texto vac?o")
    current = texts[0]
    rules: list[str] = []
    steps: list[dict[str, str]] = []
    for right in texts[1:]:
        merged = merge_boundary_text(current, right)
        rules.append(merged["rule"])
        steps.append(
            {
                "rule": merged["rule"],
                "left_excerpt": merged["left_excerpt"][-120:],
                "right_excerpt": merged["right_excerpt"][:120],
            }
        )
        current = merged["text"]
    return {
        "text": current,
        "merge_rules": rules,
        "steps": steps,
    }
