"""Auditoría cruzada HIR ↔ PUA + variantes PUV (Libro I).

Compara el texto HIR con el texto PUA (alineación por capítulo sobre tokens
normalizados solo para comparación) y contrasta cada diferencia con el aparato
PUV activo (variantes convertidas con superposición Q-30). El objetivo es
comprobar mecánicamente la hipótesis «HIR = PUA + variantes PUV» a nivel de
palabras, sin modificar los textos ni declarar revisión humana.

Reglas:
- La normalización de comparación es reversible y no altera los originales:
  minúsculas, diacríticos y æ/œ normalizados, sin puntuación, cifras,
  superíndices ni `⟨marca⟩`; se unen guiones de partición; se excluyen los
  marcadores romanos estructurales y las letras sueltas de nota OCR de PUA.
- Cada lado no vacío de una diferencia se busca en los lemas/bases y lecturas
  de las variantes PUV activas mapeadas al mismo `passage_id`, exigiendo al
  menos un token de contexto adyacente (o coincidencia exacta con la lectura
  o base). Las coincidencias solo contextuales de un lado no bastan para el
  lado opuesto.
- Las entradas PUV pendientes de mapeo se buscan aparte en el mismo capítulo y
  se reportan como candidatos, nunca como cobertura confirmada.
- Los comentarios PUV se consultan como mención documental separada, no como
  lectura de aparato.
- Todo el resultado es `machine_audit_needs_review`, `human_reviewed: false`.
"""

from __future__ import annotations

from collections import Counter, defaultdict
from datetime import datetime, timezone
from difflib import SequenceMatcher
import json
import re
from pathlib import Path
from typing import Any
import unicodedata

from imitatio.alignment.segments import (
    SUPERSCRIPT_CHARS,
    _pua_leading_markers,
    normalize_comparison,
)
from imitatio.core.books import chapter_count, book_slug, normalize_book
from imitatio.extraction.variants import load_converted_variants

MARKER = "\u27e8marca\u27e9"
ROMAN_START = re.compile(r"^\s*(?:[0-9]{1,3}\s+)?([IVXLC]+)\.\s+", re.U)
RUNNING_PUA_LINE = re.compile(
    r"^(?:LIBER\s+PRIM(?:VS|US)\b.*|.*\bCaput\s+[IVXLC0-9]+\b.*)$"
)
WORD_RE = re.compile(r"(?:[^\W\d_]|[\u0300-\u036f])+", re.UNICODE)
ROMAN_TOKEN_RE = re.compile(r"^[IVXLCDM]+$")
PARATEXT_WORDS = {
    "amen",
    "deo",
    "explicit",
    "finis",
    "gratias",
    "incipit",
    "libellus",
    "liber",
    "libri",
    "primi",
    "primus",
}

CASE_TYPE_ORDER = [
    "puv_both_sides",
    "puv_hir_side_only",
    "puv_pua_side_only",
    "pending_puv_candidate",
    "puv_commentary_mention",
    "unreported_variant",
    "ocr_join_split",
    "pua_duplicate_fragment",
    "pua_footnote_marker",
    "paratext",
]

PUV_COVERED_TYPES = {"puv_both_sides", "puv_hir_side_only", "puv_pua_side_only"}
MECHANICAL_TYPES = {"ocr_join_split", "pua_duplicate_fragment", "pua_footnote_marker", "paratext"}

NOTES_BY_CLASS = {
    "ocr_join_split": (
        "Las letras de ambos lados coinciden al unirlas: misma secuencia "
        "troceada o unida de distinto modo (artefacto tipográfico/OCR)."
    ),
    "puv_both_sides": (
        "Ambos lados de la diferencia se hallan en el aparato PUV activo del "
        "pasaje (coincidencia contextual o lectura exacta)."
    ),
    "puv_hir_side_only": (
        "Solo el lado HIR se halla en el aparato PUV activo; el lado PUA no "
        "coincide (posible OCR/ortografía o lectura no registrada)."
    ),
    "puv_pua_side_only": (
        "Solo el lado PUA se halla en el aparato PUV activo; la lectura de HIR "
        "no consta en las variantes activas del pasaje."
    ),
    "pending_puv_candidate": (
        "Sin coincidencia en variantes activas; coincide con una entrada PUV "
        "pendiente de mapeo del mismo capítulo (candidato, no confirmado)."
    ),
    "puv_commentary_mention": (
        "Sin variante estructurada coincidente; mención en comentario PUV "
        "(no equivale a lectura de aparato)."
    ),
    "unreported_variant": (
        "Diferencia no hallada en variantes PUV activas ni pendientes del "
        "capítulo; posible variante no reportada, ortografía o error OCR."
    ),
    "pua_duplicate_fragment": (
        "Secuencia PUA repetida en otra fila del capítulo: artefacto de "
        "segmentación/OCR."
    ),
    "pua_footnote_marker": (
        "Letra volada de nota de Puyol (a-e) pegada por el OCR al final de una "
        "palabra; no es una variante textual."
    ),
    "paratext": (
        "Fórmula paratextual (explicit/incipit/fin) ajena al cuerpo textual."
    ),
}


def read_jsonl(path: Path) -> list[dict[str, Any]]:
    """Lee un JSONL ignorando líneas vacías."""
    if not path.is_file():
        return []
    return [
        json.loads(line)
        for line in path.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]


def clean_hir_section_text(text: str) -> str:
    """Quita el marcador romano inicial de sección HIR solo para comparar."""
    return ROMAN_START.sub("", str(text or "").lstrip(), count=1)


def clean_pua_row_text(text: str) -> tuple[str, list[str]]:
    """Quita marcador/versículo inicial y encabezados corridos de una fila PUA.

    Devuelve el texto listo para tokenizar y la lista de líneas descartadas como
    encabezado corrido (no texto del capítulo).
    """
    lines = str(text or "").splitlines()
    dropped: list[str] = []
    kept: list[str] = []
    for index, raw_line in enumerate(lines):
        line = raw_line.strip()
        if index == 0:
            _roman, _verse, consumed = _pua_leading_markers(line)
            line = line[consumed:].lstrip()
        if line and RUNNING_PUA_LINE.match(line):
            dropped.append(line)
            continue
        kept.append(line)
    return "\n".join(kept), dropped


def tokenize_comparison(
    text: str,
    *,
    pua: bool = False,
) -> tuple[list[dict[str, Any]], Counter[str]]:
    """Tokeniza para comparación (N1/N2 mínimo) con posiciones en el texto.

    No modifica el texto original. Devuelve tokens `{token, raw, start, end}` y
    un contador de ruido estructural excluido (marcadores romanos, letras de
    nota OCR sueltas en PUA).
    """
    # Enmascarar ⟨marca⟩ conservando longitudes para no perder posiciones.
    masked = str(text or "").replace(MARKER, " " * len(MARKER))
    cleaned = "".join(
        " "
        if (ch in SUPERSCRIPT_CHARS or unicodedata.category(ch) == "Lm")
        else ch
        for ch in masked
    )

    raw_tokens: list[dict[str, Any]] = []
    for match in WORD_RE.finditer(cleaned):
        raw = match.group(0)
        if not any(ch.isalpha() for ch in raw):
            continue
        start, end = match.start(), match.end()
        # Unir palabra partida con guion (de línea o tipográfico).
        if raw_tokens and re.fullmatch(
            r"\s*-\s*", cleaned[raw_tokens[-1]["end"]:start]
        ):
            previous = raw_tokens.pop()
            raw = cleaned[previous["start"]:end]
            start = previous["start"]
        raw_tokens.append({"raw": raw, "start": start, "end": end})

    tokens: list[dict[str, Any]] = []
    noise: Counter[str] = Counter()
    for item in raw_tokens:
        raw = item["raw"]
        raw_without_hyphen = raw.replace("-", "")
        normalized = normalize_comparison(raw_without_hyphen)
        if not normalized:
            continue
        stripped = raw.strip(".")
        if (
            stripped.isupper()
            and ROMAN_TOKEN_RE.match(stripped)
            and len(normalized) == 1
        ):
            noise["roman_marker"] += 1
            continue
        if pua and len(raw) == 1 and raw.islower() and raw.isalpha():
            before = cleaned[:item["start"]]
            if raw == "a":
                # La «a» preposicional se conserva; solo se descarta si va
                # pegada a puntuación como letra de nota OCR (p. ej. «,a»).
                if before and before[-1] in ".,;:!?)]":
                    noise["footnote_marker"] += 1
                    continue
            else:
                noise["footnote_marker"] += 1
                continue
        for token in normalized:
            tokens.append(
                {
                    "token": token,
                    "raw": raw,
                    "start": item["start"],
                    "end": item["end"],
                }
            )
    return tokens, noise


def contains_sequence(haystack: list[str], needle: list[str]) -> bool:
    """Indica si `needle` aparece como subsecuencia contigua de `haystack`."""
    if not needle or len(needle) > len(haystack):
        return False
    size = len(needle)
    return any(
        haystack[index:index + size] == needle
        for index in range(len(haystack) - size + 1)
    )


def levenshtein_distance(a: str, b: str) -> int:
    """Distancia de edición de caracteres (solo para indicador de superficie)."""
    if a == b:
        return 0
    if not a:
        return len(b)
    if not b:
        return len(a)
    previous = list(range(len(b) + 1))
    for i, char_a in enumerate(a, 1):
        current = [i]
        for j, char_b in enumerate(b, 1):
            current.append(
                min(
                    previous[j] + 1,
                    current[j - 1] + 1,
                    previous[j - 1] + (char_a != char_b),
                )
            )
        previous = current
    return previous[-1]


def token_text(text: str) -> list[str]:
    """Tokens normalizados de un texto breve (lema, lectura o comentario)."""
    tokens, _noise = tokenize_comparison(text)
    return [item["token"] for item in tokens]


def build_puv_sources(variants: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Convierte variantes PUV activas en fuentes tokenizadas para búsqueda."""
    sources: list[dict[str, Any]] = []
    for variant in variants:
        variant_id = str(variant.get("variant_id"))
        raw_readings = variant.get("readings") or []
        base_text = (variant.get("base_reading") or {}).get("text") or ""
        if str(base_text).strip():
            sources.append(
                {
                    "kind": "base",
                    "ref_id": variant_id,
                    "reading_id": None,
                    "tokens": token_text(str(base_text)),
                    "text": str(base_text),
                }
            )
        for reading in raw_readings:
            text = reading.get("text")
            if text is None or not str(text).strip():
                continue
            sources.append(
                {
                    "kind": "reading",
                    "ref_id": variant_id,
                    "reading_id": reading.get("reading_id"),
                    "tokens": token_text(str(text)),
                    "text": str(text),
                }
            )
    return sources


def build_pending_sources(pending_rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Fuentes tokenizadas de entradas PUV pendientes (lema y lecturas)."""
    sources: list[dict[str, Any]] = []
    for row in pending_rows:
        call_id = str(row.get("call_id") or row.get("entry_uid") or "")
        output = row.get("output") or {}
        lemma = output.get("lemma")
        if lemma and str(lemma).strip():
            sources.append(
                {
                    "kind": "pending_lemma",
                    "ref_id": call_id,
                    "reading_id": None,
                    "tokens": token_text(str(lemma)),
                    "text": str(lemma),
                }
            )
        for reading in output.get("readings") or []:
            text = reading.get("text")
            if text is None or not str(text).strip():
                continue
            sources.append(
                {
                    "kind": "pending_reading",
                    "ref_id": call_id,
                    "reading_id": reading.get("reading_id"),
                    "tokens": token_text(str(text)),
                    "text": str(text),
                }
            )
    return sources


def build_commentary_sources(commentaries: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Fuentes tokenizadas de comentarios PUV activos."""
    sources: list[dict[str, Any]] = []
    for commentary in commentaries:
        text = commentary.get("text") or ""
        if not str(text).strip():
            continue
        sources.append(
            {
                "kind": "commentary",
                "ref_id": commentary.get("commentary_id"),
                "reading_id": None,
                "tokens": token_text(str(text)),
                "text": str(text),
            }
        )
    return sources


def find_context_matches(
    sources: list[dict[str, Any]],
    hunk: list[str],
    left_context: list[str],
    right_context: list[str],
    *,
    max_results: int = 4,
) -> list[dict[str, Any]]:
    """Busca un lado no vacío de la diferencia en fuentes tokenizadas.

    Se acepta una aparición de `hunk` en la fuente si coincide exactamente con
    la fuente completa o si comparte al menos un token de contexto adyacente
    (hasta dos por lado). Una coincidencia de una palabra suelta sin contexto
    no se considera evidencia. Devuelve hasta `max_results` coincidencias.
    """
    if not hunk:
        return []
    size = len(hunk)
    matches: list[dict[str, Any]] = []
    for source in sources:
        tokens = source.get("tokens") or []
        if not tokens or size > len(tokens):
            continue
        best: tuple[tuple[int, int], dict[str, Any]] | None = None
        for start in range(len(tokens) - size + 1):
            if tokens[start:start + size] != hunk:
                continue
            left_matched = 0
            for expected, actual in zip(reversed(left_context), reversed(tokens[:start])):
                if expected == actual:
                    left_matched += 1
                    if left_matched >= 2:
                        break
                else:
                    break
            right_matched = 0
            for expected, actual in zip(right_context, tokens[start + size:]):
                if expected == actual:
                    right_matched += 1
                    if right_matched >= 2:
                        break
                else:
                    break
            exact = len(tokens) == size and start == 0
            context_matched = left_matched + right_matched
            if context_matched < 1 and not exact:
                continue
            candidate = {
                "kind": source.get("kind"),
                "ref_id": source.get("ref_id"),
                "reading_id": source.get("reading_id"),
                "text": source.get("text"),
                "match_level": (
                    "exact_reading"
                    if exact
                    else ("context" if context_matched >= 2 else "context_one")
                ),
                "context_matched": context_matched,
                "left_context_matched": left_matched,
                "right_context_matched": right_matched,
            }
            score = (1 if exact else 0, context_matched)
            if best is None or score > best[0]:
                best = (score, candidate)
        if best is not None:
            matches.append(best[1])

    def sort_key(item: dict[str, Any]) -> tuple[int, int, str]:
        return (
            0 if item["match_level"] == "exact_reading" else 1,
            -int(item["context_matched"]),
            str(item.get("ref_id") or ""),
        )

    matches.sort(key=sort_key)
    deduped: list[dict[str, Any]] = []
    seen: set[tuple[Any, Any, Any]] = set()
    for match in matches:
        key = (match.get("kind"), match.get("ref_id"), match.get("reading_id"))
        if key in seen:
            continue
        seen.add(key)
        deduped.append(match)
        if len(deduped) >= max_results:
            break
    return deduped


def find_commentary_mentions(
    sources: list[dict[str, Any]],
    hir_tokens: list[str],
    pua_tokens: list[str],
    left_hir: list[str],
    right_hir: list[str],
    left_pua: list[str],
    right_pua: list[str],
    *,
    max_results: int = 2,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Busca menciones en comentarios PUV sin confundirlas con variantes.

    - Lados de dos o más tokens: coincidencia contextual normal; si no, una
      ventana de tres tokens contigua dentro del comentario.
    - Sustitución de una palabra por otra: solo si el comentario contiene
      ambas palabras (evita menciones incidentales de una palabra común).
    """
    if not sources:
        return [], []
    hir_hits: list[dict[str, Any]] = []
    pua_hits: list[dict[str, Any]] = []

    def partial_windows(tokens: list[str]) -> list[dict[str, Any]]:
        hits: list[dict[str, Any]] = []
        if len(tokens) < 3:
            return hits
        for start in range(len(tokens) - 2):
            window = tokens[start:start + 3]
            for source in sources:
                if contains_sequence(source.get("tokens") or [], window):
                    hits.append(
                        {
                            "kind": "commentary",
                            "ref_id": source.get("ref_id"),
                            "reading_id": None,
                            "text": source.get("text"),
                            "match_level": "partial_3gram",
                            "phrase": window,
                            "context_matched": 0,
                        }
                    )
                    break
            if hits:
                break
        return hits

    if len(hir_tokens) >= 2:
        hir_hits = find_context_matches(
            sources, hir_tokens, left_hir, right_hir, max_results=max_results
        )
        if not hir_hits:
            hir_hits = partial_windows(hir_tokens)
    if len(pua_tokens) >= 2:
        pua_hits = find_context_matches(
            sources, pua_tokens, left_pua, right_pua, max_results=max_results
        )
        if not pua_hits:
            pua_hits = partial_windows(pua_tokens)

    if not hir_hits and not pua_hits and len(hir_tokens) == 1 and len(pua_tokens) == 1:
        shared: list[dict[str, Any]] = []
        for source in sources:
            toks = source.get("tokens") or []
            if hir_tokens[0] in toks and pua_tokens[0] in toks:
                shared.append(
                    {
                        "kind": "commentary",
                        "ref_id": source.get("ref_id"),
                        "reading_id": None,
                        "text": source.get("text"),
                        "match_level": "both_tokens",
                        "context_matched": 0,
                    }
                )
                if len(shared) >= max_results:
                    break
        if shared:
            hir_hits = shared
            pua_hits = list(shared)
    return hir_hits, pua_hits


def _excerpt(
    tokens: list[dict[str, Any]],
    start: int,
    end: int,
    *,
    radius: int = 3,
) -> str:
    """Extracto literal (palabras originales) alrededor de un intervalo."""
    left = max(0, start - radius)
    right = min(len(tokens), end + radius)
    words = [str(token["raw"]) for token in tokens[left:right]]
    text = " ".join(words)
    if left > 0:
        text = "… " + text
    if right < len(tokens):
        text = text + " …"
    return text


def _pua_footnote_marker_noise(
    hir_tokens: list[str], pua_tokens: list[str]
) -> bool:
    """Detecta letras voladas de nota Puyol pegadas al final de una palabra.

    Sólo se acepta cuando la secuencia HIR y PUA tienen la misma longitud y
    cada token PUA es el token HIR con una única letra final a-e añadida
    (p. ej. facto/factoa, deceptio/deceptiob, conscientia/conscientiad).
    """
    if not hir_tokens or not pua_tokens or len(hir_tokens) != len(pua_tokens):
        return False
    changed = False
    for hir_token, pua_token in zip(hir_tokens, pua_tokens):
        if hir_token == pua_token:
            continue
        if (
            len(pua_token) == len(hir_token) + 1
            and pua_token[:-1] == hir_token
            and pua_token[-1] in "abcde"
        ):
            changed = True
            continue
        return False
    return changed


def _surface_near(hir_tokens: list[str], pua_tokens: list[str]) -> bool:
    """Indicador débil de forma superficial próxima (no es clasificación)."""
    if not hir_tokens or not pua_tokens:
        return False
    left = "".join(hir_tokens)
    right = "".join(pua_tokens)
    if not left or not right:
        return False
    if levenshtein_distance(left, right) <= 2:
        return True
    return SequenceMatcher(None, left, right).ratio() >= 0.75


def _page_chapters(root: Path, book: int = 1) -> dict[int, list[int]]:
    resolved = normalize_book(book)
    max_chapter = chapter_count(resolved)
    page_map_path = root / "manifests" / "page-maps" / "PUV.json"
    if not page_map_path.is_file():
        raise SystemExit(f"No existe el mapa de páginas PUV: {page_map_path}")
    page_map = json.loads(page_map_path.read_text(encoding="utf-8"))
    mapping: dict[int, list[int]] = {}
    for entry in page_map.get("pages") or []:
        if resolved != 1 and entry.get("book") not in (None, resolved):
            continue
        try:
            pdf_page = int(entry["pdf_page"])
        except (KeyError, TypeError, ValueError):
            continue
        chapters = [
            int(chapter)
            for chapter in (entry.get("chapters") or [])
            if 1 <= int(chapter) <= max_chapter
        ]
        mapping[pdf_page] = chapters
    return mapping


def _fine_chapter_paths(root: Path, book: int = 1) -> list[Path]:
    slug = book_slug(book)
    fine_dir = root / "data" / "structured" / slug / "fine"
    if not fine_dir.is_dir():
        raise SystemExit(
            f"No existe la alineación fina de {slug}. Ejecuta primero: "
            f"uv run python scripts/build_book1_fine_alignment.py --book {book}"
        )
    paths = sorted(fine_dir.glob("chapter-*.json"))
    if not paths:
        raise SystemExit(f"No hay capítulos finos en {fine_dir}")
    return paths


def build_cross_audit(root: Path, *, book: int = 1) -> dict[str, Any]:
    """Construye el informe de auditoría cruzada HIR↔PUA↔PUV de un libro."""
    root = Path(root)
    book = normalize_book(book)
    slug = book_slug(book)
    chapter_paths = _fine_chapter_paths(root, book)
    page_chapters = _page_chapters(root, book)

    variants_dir = root / "data" / "variants" / slug
    bundle = load_converted_variants(variants_dir)
    variant_runs = sorted(
        path.name
        for path in variants_dir.iterdir()
        if path.is_dir() and (path / "variants.jsonl").is_file()
    ) if variants_dir.is_dir() else []

    variants_by_passage: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for variant in bundle.get("variants") or []:
        passage_id = str(variant.get("passage_id"))
        variants_by_passage[passage_id].append(variant)

    pending_by_chapter: dict[int, list[dict[str, Any]]] = defaultdict(list)
    for pending in bundle.get("pending") or []:
        try:
            page = int(pending.get("pdf_page"))
        except (TypeError, ValueError):
            continue
        for chapter in page_chapters.get(page, []):
            pending_by_chapter[chapter].append(pending)

    commentaries_by_chapter: dict[int, list[dict[str, Any]]] = defaultdict(list)
    for commentary in (bundle.get("commentaries") or {}).values():
        try:
            page = int((commentary.get("source_ref") or {}).get("pdf_page"))
        except (TypeError, ValueError):
            continue
        for chapter in page_chapters.get(page, []):
            commentaries_by_chapter[chapter].append(commentary)

    puv_sources_by_passage = {
        passage_id: build_puv_sources(variants)
        for passage_id, variants in variants_by_passage.items()
    }
    pending_sources_by_chapter = {
        chapter: build_pending_sources(rows)
        for chapter, rows in pending_by_chapter.items()
    }
    commentary_sources_by_chapter = {
        chapter: build_commentary_sources(rows)
        for chapter, rows in commentaries_by_chapter.items()
    }

    case_counts: Counter[str] = Counter()
    all_cases: list[dict[str, Any]] = []
    chapter_summaries: dict[str, dict[str, Any]] = {}
    noise_totals: Counter[str] = Counter()
    noise_examples: dict[str, list[dict[str, Any]]] = defaultdict(list)
    dropped_running_headers: list[dict[str, Any]] = []
    token_totals = {"hir": 0, "pua": 0}
    section_total = 0
    row_total = 0

    for chapter_path in chapter_paths:
        fine = json.loads(chapter_path.read_text(encoding="utf-8"))
        chapter = int(fine.get("chapter") or int(chapter_path.stem.split("-")[-1]))
        hir_tokens_all: list[dict[str, Any]] = []
        pua_tokens_all: list[dict[str, Any]] = []
        pua_rows_tokens: list[tuple[Any, str, list[str]]] = []
        chapter_stats: Counter[str] = Counter()
        sections = fine.get("sections") or []
        section_total += len(sections)

        for section in sections:
            passage_id = str(section.get("passage_id"))
            hir_pages = [int(page) for page in (section.get("hir_pages") or [])]
            hir_tokens, hir_noise = tokenize_comparison(
                clean_hir_section_text(section.get("hir_text") or "")
            )
            for token in hir_tokens:
                token["pid"] = passage_id
                token["pages"] = hir_pages
            hir_tokens_all.extend(hir_tokens)
            noise_totals["hir_roman_marker"] += hir_noise["roman_marker"]
            if hir_noise["roman_marker"] and len(noise_examples["hir_roman_marker"]) < 5:
                noise_examples["hir_roman_marker"].append(
                    {"chapter": chapter, "passage_id": passage_id, "count": hir_noise["roman_marker"]}
                )

            for row in section.get("rows") or []:
                row_total += 1
                pua = row.get("pua") or {}
                row_seq = pua.get("seq")
                row_pages = [int(page) for page in (pua.get("pages") or [])]
                cleaned, dropped = clean_pua_row_text(pua.get("text") or "")
                if dropped:
                    dropped_running_headers.append(
                        {
                            "chapter": chapter,
                            "passage_id": passage_id,
                            "row_seq": row_seq,
                            "lines": dropped,
                        }
                    )
                row_tokens, pua_noise = tokenize_comparison(cleaned, pua=True)
                for token in row_tokens:
                    token["pid"] = passage_id
                    token["row_seq"] = row_seq
                    token["pages"] = row_pages
                pua_tokens_all.extend(row_tokens)
                pua_rows_tokens.append(
                    (row_seq, passage_id, [token["token"] for token in row_tokens])
                )
                noise_totals["pua_roman_marker"] += pua_noise["roman_marker"]
                noise_totals["pua_footnote_letter"] += pua_noise["footnote_marker"]
                if pua_noise["roman_marker"] and len(noise_examples["pua_roman_marker"]) < 5:
                    noise_examples["pua_roman_marker"].append(
                        {"chapter": chapter, "passage_id": passage_id, "count": pua_noise["roman_marker"]}
                    )
                if pua_noise["footnote_marker"] and len(noise_examples["pua_footnote_letter"]) < 5:
                    noise_examples["pua_footnote_letter"].append(
                        {"chapter": chapter, "passage_id": passage_id, "count": pua_noise["footnote_marker"]}
                    )

        hir_tokens = [token["token"] for token in hir_tokens_all]
        pua_tokens = [token["token"] for token in pua_tokens_all]
        token_totals["hir"] += len(hir_tokens)
        token_totals["pua"] += len(pua_tokens)

        matcher = SequenceMatcher(None, hir_tokens, pua_tokens, autojunk=False)
        for tag, i1, i2, j1, j2 in matcher.get_opcodes():
            if tag == "equal":
                continue
            hir_hunk = hir_tokens[i1:i2]
            pua_hunk = pua_tokens[j1:j2]
            if not hir_hunk and not pua_hunk:
                continue

            if hir_hunk:
                passage_id = str(hir_tokens_all[i1]["pid"])
            else:
                passage_id = str(pua_tokens_all[j1]["pid"])

            left_hir = [token["token"] for token in hir_tokens_all[max(0, i1 - 2):i1]]
            right_hir = [token["token"] for token in hir_tokens_all[i2:i2 + 2]]
            left_pua = [token["token"] for token in pua_tokens_all[max(0, j1 - 2):j1]]
            right_pua = [token["token"] for token in pua_tokens_all[j2:j2 + 2]]

            hir_pages: list[int] = []
            if hir_hunk:
                hir_pages = sorted(
                    {
                        page
                        for token in hir_tokens_all[i1:i2]
                        for page in (token.get("pages") or [])
                    }
                )
            pua_pages: list[int] = []
            pua_row_seqs: list[Any] = []
            if pua_hunk:
                for token in pua_tokens_all[j1:j2]:
                    if token.get("row_seq") not in pua_row_seqs:
                        pua_row_seqs.append(token.get("row_seq"))
                    for page in token.get("pages") or []:
                        if page not in pua_pages:
                            pua_pages.append(page)
                pua_pages.sort()

            case: dict[str, Any] = {
                "chapter": chapter,
                "passage_id": passage_id,
                "relation": tag,  # replace | delete (HIR tiene de más) | insert (PUA tiene de más)
                "hir_tokens": hir_hunk,
                "pua_tokens": pua_hunk,
                "hir_excerpt": _excerpt(hir_tokens_all, i1, i2),
                "pua_excerpt": _excerpt(pua_tokens_all, j1, j2),
                "hir_token_span": [i1, i2] if hir_hunk else None,
                "pua_token_span": [j1, j2] if pua_hunk else None,
                "hir_pages": hir_pages,
                "pua_pages": pua_pages,
                "pua_row_seqs": pua_row_seqs,
                "classification": "",
                "flags": [],
                "puv_matches": {"hir": [], "pua": []},
                "pending_matches": {"hir": [], "pua": []},
                "commentary_matches": {"hir": [], "pua": []},
                "notes": [],
                "review_status": "needs_review",
                "human_reviewed": False,
            }

            if hir_hunk and pua_hunk and "".join(hir_hunk) == "".join(pua_hunk):
                classification = "ocr_join_split"
            elif (not hir_hunk or not pua_hunk) and len(hir_hunk or pua_hunk) >= 2 and set(
                hir_hunk or pua_hunk
            ) <= PARATEXT_WORDS:
                classification = "paratext"
            else:
                duplicate_row = None
                if len(pua_hunk) >= 3:
                    current_row_seq = (
                        pua_tokens_all[j1].get("row_seq")
                        if j1 < len(pua_tokens_all)
                        else None
                    )
                    for row_seq, row_pid, row_token_list in pua_rows_tokens:
                        if (
                            row_pid == passage_id
                            and row_seq != current_row_seq
                            and contains_sequence(row_token_list, pua_hunk)
                        ):
                            duplicate_row = row_seq
                            break
                if duplicate_row is not None:
                    classification = "pua_duplicate_fragment"
                    case["flags"].append("duplicate_pua_row")
                    case["duplicate_of_row_seq"] = duplicate_row
                elif _pua_footnote_marker_noise(hir_hunk, pua_hunk):
                    classification = "pua_footnote_marker"
                else:
                    sources = puv_sources_by_passage.get(passage_id, [])
                    hir_matches = (
                        find_context_matches(sources, hir_hunk, left_hir, right_hir)
                        if hir_hunk
                        else []
                    )
                    pua_matches = (
                        find_context_matches(sources, pua_hunk, left_pua, right_pua)
                        if pua_hunk
                        else []
                    )
                    case["puv_matches"] = {"hir": hir_matches, "pua": pua_matches}
                    if hir_matches or pua_matches:
                        if hir_matches and pua_matches:
                            classification = "puv_both_sides"
                        elif hir_matches:
                            classification = "puv_hir_side_only"
                        else:
                            classification = "puv_pua_side_only"
                    else:
                        pending_sources = pending_sources_by_chapter.get(chapter, [])
                        pending_hir = (
                            find_context_matches(
                                pending_sources, hir_hunk, left_hir, right_hir
                            )
                            if hir_hunk
                            else []
                        )
                        pending_pua = (
                            find_context_matches(
                                pending_sources, pua_hunk, left_pua, right_pua
                            )
                            if pua_hunk
                            else []
                        )
                        case["pending_matches"] = {
                            "hir": pending_hir,
                            "pua": pending_pua,
                        }
                        if pending_hir or pending_pua:
                            classification = "pending_puv_candidate"
                        else:
                            commentary_sources = commentary_sources_by_chapter.get(
                                chapter, []
                            )
                            commentary_hir, commentary_pua = find_commentary_mentions(
                                commentary_sources,
                                hir_hunk,
                                pua_hunk,
                                left_hir,
                                right_hir,
                                left_pua,
                                right_pua,
                            )
                            case["commentary_matches"] = {
                                "hir": commentary_hir,
                                "pua": commentary_pua,
                            }
                            if hir_hunk and pua_hunk and _surface_near(
                                hir_hunk, pua_hunk
                            ):
                                case["flags"].append("surface_near")
                            if commentary_hir or commentary_pua:
                                classification = "puv_commentary_mention"
                            else:
                                classification = "unreported_variant"

            case["classification"] = classification
            notes = [NOTES_BY_CLASS[classification]]
            if "surface_near" in case["flags"]:
                notes.append(
                    "Forma superficial próxima entre ambos lados (posible OCR u "
                    "ortografía; no se afirma cuál)."
                )
            case["notes"] = notes
            case_counts[classification] += 1
            chapter_stats[classification] += 1
            all_cases.append(case)

        chapter_summaries[str(chapter)] = {
            "chapter": chapter,
            "sections": len(sections),
            "rows": sum(len(section.get("rows") or []) for section in sections),
            "hir_tokens": len(hir_tokens),
            "pua_tokens": len(pua_tokens),
            "cases_total": sum(chapter_stats.values()),
            "by_classification": {
                key: chapter_stats.get(key, 0) for key in CASE_TYPE_ORDER
            },
        }

    for index, case in enumerate(all_cases, 1):
        case["case_id"] = f"XVAL-B{book:02d}-{index:04d}"
        case["chapter"] = int(case["chapter"])

    total_cases = len(all_cases)
    mapped_cases = sum(case_counts.get(key, 0) for key in PUV_COVERED_TYPES)
    mechanical_cases = sum(case_counts.get(key, 0) for key in MECHANICAL_TYPES)
    non_mechanical_cases = total_cases - mechanical_cases
    side_levels: Counter[str] = Counter()
    for case in all_cases:
        if case["classification"] not in PUV_COVERED_TYPES:
            continue
        for side in ("hir", "pua"):
            matches = case.get("puv_matches", {}).get(side) or []
            if matches:
                side_levels[str(matches[0].get("match_level"))] += 1
    coverage = {
        "puv_match_levels": {
            "exact_reading": side_levels.get("exact_reading", 0),
            "context": side_levels.get("context", 0),
            "context_one": side_levels.get("context_one", 0),
        },
        "cases_total": total_cases,
        "puv_mapped_cases": mapped_cases,
        "puv_both_sides_cases": case_counts.get("puv_both_sides", 0),
        "puv_hir_side_only_cases": case_counts.get("puv_hir_side_only", 0),
        "puv_pua_side_only_cases": case_counts.get("puv_pua_side_only", 0),
        "puv_hir_reading_supported_cases": case_counts.get("puv_both_sides", 0)
        + case_counts.get("puv_hir_side_only", 0),
        "puv_pua_reading_supported_cases": case_counts.get("puv_both_sides", 0)
        + case_counts.get("puv_pua_side_only", 0),
        "pending_puv_candidate_cases": case_counts.get("pending_puv_candidate", 0),
        "puv_commentary_mention_cases": case_counts.get("puv_commentary_mention", 0),
        "unreported_variant_cases": case_counts.get("unreported_variant", 0),
        "mechanical_cases": mechanical_cases,
        "non_mechanical_cases": non_mechanical_cases,
        "puv_mapped_share_of_cases": round(mapped_cases / total_cases, 4)
        if total_cases
        else 0.0,
        "puv_mapped_share_of_non_mechanical_cases": round(
            mapped_cases / non_mechanical_cases, 4
        )
        if non_mechanical_cases
        else 0.0,
        "surface_near_cases": sum(
            1 for case in all_cases if "surface_near" in case.get("flags", [])
        ),
    }

    report: dict[str, Any] = {
        "kind": "cross_audit_hir_pua_puv",
        "book": book,
        "status": "machine_audit_needs_review",
        "human_reviewed": False,
        "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "hypothesis": {
            "statement": "HIR = PUA + variantes PUV (cotejo a nivel de palabras; sin puntuación)",
            "machine_status": "partial_not_confirmed",
            "explanation": (
                "La auditoría es mecánica y no confirma la hipótesis: hay "
                "diferencias cubiertas por PUV, otras solo por un lado, "
                "candidatos en entradas pendientes y diferencias no halladas "
                "en las variantes activas. Todo requiere revisión humana."
            ),
        },
        "inputs": {
            "fine_alignment_dir": f"data/structured/{slug}/fine",
            "hir_fragments_dir": f"data/structured/{slug}/fragments/HIR",
            "pua_fragments_dir": f"data/structured/{slug}/fragments/PUA",
            "puv_page_map": "manifests/page-maps/PUV.json",
            "puv_variants_dir": f"data/variants/{slug}",
            "puv_runs_loaded": variant_runs,
            "sections": section_total,
            "rows": row_total,
            "hir_tokens": token_totals["hir"],
            "pua_tokens": token_totals["pua"],
            "puv_active": {
                "variants": len(bundle.get("variants") or []),
                "attestations": len(bundle.get("attestations") or {}),
                "commentaries": len(bundle.get("commentaries") or {}),
                "pending": len(bundle.get("pending") or []),
                "superseded_call_ids": len(bundle.get("superseded_call_ids") or []),
            },
        },
        "method": {
            "normalization": (
                "N1/N2 mínimo solo para comparación: minúsculas, diacríticos y "
                "æ/œ normalizados, sin puntuación, cifras, superíndices ni "
                "⟨marca⟩; guiones de partición unidos; marcadores romanos "
                "estructurales y letras sueltas de nota OCR de PUA excluidos. "
                "Los textos originales no se modifican."
            ),
            "alignment": (
                "SequenceMatcher por capítulo sobre tokens normalizados de HIR "
                "(secciones concatenadas) y PUA (filas finas concatenadas); se "
                "conservan spans, extractos, páginas y filas PUA."
            ),
            "puv_matching": (
                "Un lado no vacío de la diferencia se busca en lema/base y "
                "lecturas de variantes PUV activas del mismo passage_id; se "
                "exige lectura exacta o al menos un token de contexto "
                "adyacente. No se considera el silencio del aparato como "
                "acuerdo ni se expanden atribuciones."
            ),
            "pending_matching": (
                "Misma regla sobre entradas PUV pendientes de mapeo de páginas "
                "del mismo capítulo; son candidatos no confirmados."
            ),
            "commentary_matching": (
                "Los comentarios PUV solo se reportan como mención documental "
                "separada (contexto, ventana de tres tokens o ambas palabras); "
                "no equivalen a variante."
            ),
            "punctuation": (
                "La puntuación se excluye de esta validación (PROJECT_SPEC "
                "§19.5); las diferencias son léxico-ortográficas a nivel de "
                "palabras normalizadas."
            ),
            "scope": (
                "Auditoría mecánica; no corrige lecturas, no asigna passage_id "
                "pendientes y no declara revisión humana."
            ),
        },
        "noise_ignored": {
            "hir_roman_marker_tokens": noise_totals.get("hir_roman_marker", 0),
            "pua_roman_marker_tokens": noise_totals.get("pua_roman_marker", 0),
            "pua_footnote_letter_tokens": noise_totals.get("pua_footnote_letter", 0),
            "pua_running_header_lines": sum(
                len(item["lines"]) for item in dropped_running_headers
            ),
            "examples": dict(noise_examples),
            "dropped_running_headers": dropped_running_headers,
            "note": (
                "Ruido excluido solo en la comparación; los textos originales "
                "se conservan íntegros."
            ),
        },
        "case_type_counts": {
            key: case_counts.get(key, 0) for key in CASE_TYPE_ORDER
        },
        "coverage": coverage,
        "chapters": chapter_summaries,
        "notes": [
            "Auditoría mecánica; todos los casos quedan pendientes de revisión humana.",
            "Las entradas PUV pendientes de mapeo se reportan como candidatos y no cuentan como cobertura.",
            "Las diferencias no cubiertas pueden ser errores OCR, variantes ortográficas o lecturas no reportadas; no se decide automáticamente.",
            "Las marcas de página y pasajes permiten rastrear cada caso hasta las fuentes; no se modifica ningún artefacto original.",
        ],
        "cases": all_cases,
    }
    return report


def build_book1_cross_audit(root: Path) -> dict[str, Any]:
    """Compatibilidad: auditoría cruzada del Libro I."""
    return build_cross_audit(root, book=1)
