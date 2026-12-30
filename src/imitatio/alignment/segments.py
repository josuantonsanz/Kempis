"""Segmentación provisional en párrafos/fragmentos y concordancia HIR↔PUA.

Los fragmentos son **mecánicos y provisionales** (`machine_prepared_pending_review`):
se derivan de los artefactos OCR del Libro I y sirven para numerar unidades de
trabajo y para la concordancia de base HIR con PUA. No sustituyen a la
transcripción documental ni a una edición revisada.

- HIR: se limpian encabezados de página y aparato crítico (Confer, Argumentum,
  Dispositio) y se corta por marcadores de sección romanos visibles (`I.`,
  `II.`, ...). El texto visible se conserva (incluido el marcador). En las
  páginas de apertura de capítulo, el texto y el aparato que preceden al título
  y a `Cap. X.` se atribuyen al capítulo anterior.
- PUA: se limpian encabezados de página y títulos de capítulo; se corta por
  número de versículo visible (arábigo o superíndice) y, si aparece, por
  marcador de sección romano (`I`, `II`, ...).
- Alineación: emparejamiento dinámico por similitud Dice de tokens
  normalizados para comparación (N1/N2 mínimo: minúsculas, diacríticos
  eliminados solo para comparar, `æ/œ` expandidas, sin puntuación ni números).
  La normalización de comparación no altera el texto original.
"""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass, field
import math
import re
import unicodedata
from typing import Any

from imitatio.core.books import int_to_roman

ROMAN_VALUES = {int_to_roman(number): number for number in range(1, 61)}
ROMAN_MARKER = re.compile(r"^(?:\d{1,3}\s+)?([IVXLC]+)\.\s+(\S.*)$")
_ROMAN_ALT = "|".join(
    sorted(ROMAN_VALUES, key=len, reverse=True)
)
PUA_ROMAN = re.compile(
    r"^((?:" + _ROMAN_ALT + r"))(?:[.,]\s*|\s+)"
)
SUPERSCRIPT_TO_ASCII = str.maketrans({
    "⁰": "0", "¹": "1", "²": "2", "³": "3", "⁴": "4", "⁵": "5",
    "⁶": "6", "⁷": "7", "⁸": "8", "⁹": "9",
    "\u00b9": "1", "\u00b2": "2", "\u00b3": "3",
})
SUPERSCRIPT_CHARS = "⁰¹²³⁴⁵⁶⁷⁸⁹\u00b9\u00b2\u00b3"
SUPERSCRIPT_RE = re.compile(rf"^([{re.escape(SUPERSCRIPT_CHARS)}]+)\s*")
ARABIC_VERSE_RE = re.compile(r"^(\d{1,3})(?:[.,]\s*|\s+)")
RUNNING_HIR = re.compile(
    r"^Lib\.?\s*(?:I|II|III|IV|[1-4])\.?\s*Cap\.?\s*[0-9IVXLC]+\.?$", re.I
)
RUNNING_PUA = re.compile(
    r"^(?:LIBER\s+(?:PRIMUS|SECUNDUS|TERTIUS|QUARTUS|I|II|III|IV)\b.*|"
    r"Caput\.?\s+[ivxlcIVXLC0-9]+\b.*|"
    r"\d{1,3}\s+(?:DE\s+)?(?:IMITATIONE|INITIATIONE)\s+CHRISTI\.?)$"
)
RUNNING_PUA_HEADER = re.compile(
    r"^(?:DE\s+)?(?:IMITATIONE|INITIATIONE)\s+CHRISTI\.?$"
)
PUA_CHAPTER_HEADING = re.compile(r"^CAPUT\s+([IVXLC]+)\.?\s*$", re.I)
HIR_CHAPTER_HEADING = re.compile(r"^Cap\.?\s*([IVXLC0-9]+)\.?\s*$", re.I)
HIR_APPARATUS_START = re.compile(
    r"^(?:Argumentum\b|Dispositio\b|Confer\s+ad\b|Ad\s+vv?\.)",
    re.I,
)
HIR_APPARATUS_HINT = re.compile(
    r"(?:\bAd\s+vv?\.\s*\d|\(\s*\d+\s*[—–-]\s*\d+\s*\)|\bConfer\s+ad\b|\bDispositio\b)"
)


@dataclass
class Fragment:
    """Fragmento provisional de una fuente (texto visible conservado)."""

    seq: int
    text: str
    pages: list[int] = field(default_factory=list)
    section_marker: str | None = None
    verse: int | None = None
    title: str | None = None


@dataclass
class ChapterParse:
    chapter: int
    title: str | None
    fragments: list[Fragment]
    apparatus: list[dict[str, Any]]
    notes: list[str] = field(default_factory=list)


def _is_page_number_line(line: str) -> bool:
    s = line.strip()
    return bool(re.fullmatch(r"[—–-]*\s*\d{1,3}\s*[—–-]*", s))


def _split_blocks(lines: list[str]) -> list[list[str]]:
    blocks: list[list[str]] = []
    current: list[str] = []
    for line in lines:
        if line.strip():
            current.append(line.rstrip())
        elif current:
            blocks.append(current)
            current = []
    if current:
        blocks.append(current)
    return blocks


def _clean_hir_page(text: str) -> list[str]:
    lines: list[str] = []
    for idx, line in enumerate(text.splitlines()):
        stripped = line.strip()
        if not stripped:
            lines.append("")
            continue
        if idx == 0 and RUNNING_HIR.match(stripped):
            continue
        if _is_page_number_line(stripped):
            continue
        lines.append(line.rstrip())
    return lines


def _hir_heading_chapter(line: str, max_chapter: int = 25) -> int | None:
    match = HIR_CHAPTER_HEADING.match(line.strip())
    if not match:
        return None
    token = match.group(1).upper()
    if token.isdigit():
        value = int(token)
        return value if 1 <= value <= max_chapter else None
    value = ROMAN_VALUES.get(token)
    return value if value is not None and 1 <= value <= max_chapter else None


def _is_title_line(line: str) -> bool:
    s = line.strip()
    if not s or len(s) > 130:
        return False
    if any(ch.isdigit() for ch in s):
        return False
    if any(ch in s for ch in "—–()[]:;"):
        return False
    if HIR_APPARATUS_START.match(s) or HIR_APPARATUS_HINT.search(s):
        return False
    if HIR_CHAPTER_HEADING.match(s):
        return False
    return any(ch.isalpha() for ch in s)


def _block_is_apparatus(block: list[str]) -> bool:
    first = block[0].strip()
    if HIR_APPARATUS_START.match(first):
        return True
    joined = " ".join(block)
    if HIR_APPARATUS_HINT.search(joined):
        return True
    # Continuaciones de Argumentum/Dispositio sin cifras de rango pero con
    # referencias bíblicas o parentéticas propias del aparato.
    if re.search(r"\(\s*\d+\s*(?:—|–|-)\s*\d+\s*\)", joined):
        return True
    return False


def _split_lines_body_apparatus(lines: list[str]) -> tuple[list[str], list[str]]:
    """Separa en una lista de líneas el cuerpo del aparato que empieza a mitad."""
    cut = next(
        (i for i, line in enumerate(lines) if HIR_APPARATUS_START.match(line.strip())),
        None,
    )
    if cut is None:
        return lines, []
    return lines[:cut], lines[cut:]


def parse_hir_book(
    pages: list[dict[str, Any]],
    *,
    max_chapters: int = 25,
) -> dict[int, ChapterParse]:
    """Procesa las páginas HIR de un libro y devuelve capítulos 1..max_chapters.

    Cada página debe incluir `pdf_page`, `text` y `mapped_chapter` (capítulo
    asignado en el mapa de página, usado como respaldo si el OCR del
    encabezado no es fiable). Las páginas de apertura pueden contener cola del
    capítulo anterior y aparato del capítulo anterior antes de su título.
    """
    titles: dict[int, list[str]] = {ch: [] for ch in range(1, max_chapters + 1)}
    body_lines: dict[int, list[tuple[int, str]]] = {ch: [] for ch in range(1, max_chapters + 1)}
    apparatus: dict[int, list[dict[str, Any]]] = {ch: [] for ch in range(1, max_chapters + 1)}
    notes: dict[int, list[str]] = {ch: [] for ch in range(1, max_chapters + 1)}
    current_chapter = 1

    def add_apparatus(ch: int, pdf_page: int, block: list[str]) -> None:
        text = "\n".join(line.strip() for line in block if line.strip())
        if text:
            apparatus.setdefault(ch, []).append(
                {"kind": "hir_critical_note", "pdf_page": pdf_page, "text": text}
            )

    def add_previous_blocks(
        ch: int, pdf_page: int, lines_before: list[str]
    ) -> None:
        for block in _split_blocks(lines_before):
            if not any(ch_.isalnum() for ch_ in " ".join(block)):
                continue
            body_chunk, apparatus_chunk = _split_lines_body_apparatus(block)
            if body_chunk:
                if _block_is_apparatus(body_chunk):
                    add_apparatus(ch, pdf_page, body_chunk)
                else:
                    for line in body_chunk:
                        if line.strip():
                            body_lines.setdefault(ch, []).append((pdf_page, line.strip()))
            if apparatus_chunk:
                add_apparatus(ch, pdf_page, apparatus_chunk)

    def add_current_blocks(ch: int, pdf_page: int, lines_after: list[str]) -> None:
        for block in _split_blocks(lines_after):
            body_chunk, apparatus_chunk = _split_lines_body_apparatus(block)
            if body_chunk:
                if _block_is_apparatus(body_chunk):
                    # Bloque de aparato puro (continuación de notas): no es cuerpo.
                    add_apparatus(ch, pdf_page, body_chunk)
                else:
                    for line in body_chunk:
                        if line.strip():
                            body_lines.setdefault(ch, []).append((pdf_page, line.strip()))
            if apparatus_chunk:
                add_apparatus(ch, pdf_page, apparatus_chunk)

    for page in sorted(pages, key=lambda p: int(p["pdf_page"])):
        pdf_page = int(page["pdf_page"])
        mapped = page.get("mapped_chapter")
        mapped_chapter = int(mapped) if mapped else None
        lines = _clean_hir_page(str(page.get("text") or ""))
        heading_idx = next(
            (i for i, line in enumerate(lines) if HIR_CHAPTER_HEADING.match(line.strip())),
            None,
        )
        if heading_idx is None:
            ch = mapped_chapter or current_chapter
            current_chapter = ch
            add_current_blocks(ch, pdf_page, lines)
            continue

        heading_ch = (
            _hir_heading_chapter(lines[heading_idx], max_chapters)
            or mapped_chapter
            or current_chapter
        )
        current_chapter = heading_ch
        before = lines[:heading_idx]
        after = lines[heading_idx + 1:]
        # Separar título inmediatamente anterior al encabezado (1-2 líneas).
        title_lines: list[str] = []
        cut_idx = len(before)
        while cut_idx > 0:
            candidate = before[cut_idx - 1]
            if not candidate.strip():
                cut_idx -= 1
                continue
            if len(title_lines) < 2 and _is_title_line(candidate):
                title_lines.insert(0, candidate.strip())
                cut_idx -= 1
                continue
            break
        if title_lines:
            existing = " ".join(titles.get(heading_ch, []))
            joined = " ".join(title_lines)
            if not existing:
                titles[heading_ch] = title_lines
            elif joined not in existing:
                titles[heading_ch].extend(title_lines)
            # Las líneas de título no son cuerpo del capítulo anterior.
            before_rest = before[:cut_idx]
        else:
            before_rest = before
        prev_ch = heading_ch - 1
        if before_rest and any(line.strip() for line in before_rest):
            if prev_ch >= 1:
                add_previous_blocks(prev_ch, pdf_page, before_rest)
            else:
                notes[heading_ch].append(
                    f"PDF {pdf_page}: texto antes del encabezado sin capítulo anterior."
                )
        # Evitar duplicar si el título capturado pertenecía al capítulo anterior?
        add_current_blocks(heading_ch, pdf_page, after)

    result: dict[int, ChapterParse] = {}
    for ch in range(1, max_chapters + 1):
        fragments: list[Fragment] = []
        current_lines: list[str] = []
        current_pages: list[int] = []
        current_marker: str | None = None

        def flush() -> None:
            nonlocal current_lines, current_pages
            text = "\n".join(current_lines).strip()
            if text:
                fragments.append(
                    Fragment(
                        seq=len(fragments) + 1,
                        text=text,
                        pages=sorted(set(current_pages)),
                        section_marker=current_marker,
                    )
                )
            current_lines = []
            current_pages = []

        for pdf_page, line in body_lines.get(ch, []):
            marker_match = ROMAN_MARKER.match(line)
            if marker_match and marker_match.group(1) in ROMAN_VALUES:
                if current_lines:
                    flush()
                current_marker = marker_match.group(1)
            if not current_lines:
                current_pages = [pdf_page]
            elif pdf_page not in current_pages:
                current_pages.append(pdf_page)
            current_lines.append(line)
        flush()
        title = " ".join(titles.get(ch, [])).strip() or None
        chapter_notes = [
            "Segmentación mecánica por secciones romanas; pendiente de revisión humana."
        ] + notes.get(ch, [])
        result[ch] = ChapterParse(
            chapter=ch,
            title=title,
            fragments=fragments,
            apparatus=apparatus.get(ch, []),
            notes=chapter_notes,
        )
    return result


def parse_hir_chapter(
    chapter: int,
    pages: list[dict[str, Any]],
    *,
    chapter_roman: str | None = None,
    max_chapters: int = 25,
) -> ChapterParse:
    """Compatibilidad: procesa páginas ya atribuidas a un solo capítulo."""
    enriched = []
    for page in pages:
        item = dict(page)
        item.setdefault("mapped_chapter", chapter)
        enriched.append(item)
    return parse_hir_book(enriched, max_chapters=max_chapters)[chapter]


def _pua_leading_markers(line: str) -> tuple[str | None, int | None, int]:
    """Devuelve (marcador_romano, versículo, longitud_consumida)."""
    pos = 0
    roman_marker: str | None = None
    match = PUA_ROMAN.match(line)
    if match:
        roman_marker = match.group(1)
        pos = match.end()
    rest = line[pos:].lstrip()
    if rest != line[pos:]:
        pos = len(line) - len(rest)
    sup = SUPERSCRIPT_RE.match(rest)
    if sup:
        digits = sup.group(1).translate(SUPERSCRIPT_TO_ASCII)
        if digits.isdigit():
            return roman_marker, int(digits), pos + sup.end()
    arabic = ARABIC_VERSE_RE.match(rest)
    if arabic:
        return roman_marker, int(arabic.group(1)), pos + arabic.end()
    return roman_marker, None, pos


def parse_pua_chapter(
    chapter: int,
    pages: list[dict[str, Any]],
) -> ChapterParse:
    """Divide un capítulo PUA en fragmentos por versículo visible (y sección)."""
    fragments: list[Fragment] = []
    title_parts: list[str] = []
    current_lines: list[str] = []
    current_pages: list[int] = []
    current_marker: str | None = None
    current_verse: int | None = None
    in_heading = False
    body_started = False

    def flush() -> None:
        nonlocal current_lines, current_pages
        text = "\n".join(current_lines).strip()
        if text:
            fragments.append(
                Fragment(
                    seq=len(fragments) + 1,
                    text=text,
                    pages=sorted(set(current_pages)),
                    section_marker=current_marker,
                    verse=current_verse,
                )
            )
        current_lines = []
        current_pages = []

    for page in pages:
        pdf_page = int(page["pdf_page"])
        for raw in str(page.get("text") or "").splitlines():
            line = raw.strip()
            if not line:
                continue
            if _is_page_number_line(line):
                continue
            if RUNNING_PUA.match(line):
                continue
            if RUNNING_PUA_HEADER.match(line) and not in_heading:
                continue
            if PUA_CHAPTER_HEADING.match(line):
                # El título del capítulo empieza tras el encabezado CAPUT;
                # descartar titulillos anteriores (p. ej. portadilla).
                title_parts = []
                in_heading = True
                continue
            if in_heading and not body_started:
                letters = [c for c in line if c.isalpha()]
                if letters and all(c.isupper() for c in letters):
                    title_parts.append(line)
                    continue
                in_heading = False
            if not body_started and not in_heading:
                letters = [c for c in line if c.isalpha()]
                if letters and all(c.isupper() for c in letters) and len(line) < 100:
                    title_parts.append(line)
                    continue
            roman_marker, verse, _consumed = _pua_leading_markers(line)
            if roman_marker or verse is not None:
                if current_lines:
                    flush()
                current_marker = roman_marker
                current_verse = verse
                body_started = True
            elif not body_started:
                body_started = True
            if not current_lines:
                current_pages = [pdf_page]
            elif pdf_page not in current_pages:
                current_pages.append(pdf_page)
            current_lines.append(line)
    flush()
    return ChapterParse(
        chapter=chapter,
        title=" ".join(title_parts).strip() or None,
        fragments=fragments,
        apparatus=[],
        notes=["Segmentación mecánica por versículos visibles; pendiente de revisión humana."],
    )


def normalize_comparison(text: str) -> list[str]:
    """Tokens normalizados solo para comparación (no altera el original)."""
    text = text.replace("⟨marca⟩", " ")
    text = text.replace("æ", "ae").replace("Æ", "Ae")
    text = text.replace("œ", "oe").replace("Œ", "Oe")
    # Eliminar superíndices y letras modificadoras (marcas de nota al pie)
    # antes de NFKD, para que no se conviertan en letras o cifras.
    filtered = "".join(
        ch
        for ch in text
        if ch not in SUPERSCRIPT_CHARS and unicodedata.category(ch) != "Lm"
    )
    text = unicodedata.normalize("NFKD", filtered)
    chars: list[str] = []
    for ch in text:
        category = unicodedata.category(ch)
        if category.startswith("M") or category in {"No", "Nl"}:
            continue
        if ch.isalpha() or ch.isspace():
            chars.append(ch.lower())
    return re.findall(r"[a-z]+", "".join(chars))


def _dice_tokens(a: list[str], b: list[str]) -> float:
    if not a or not b:
        return 0.0
    ca, cb = Counter(a), Counter(b)
    overlap = sum(min(count, cb[token]) for token, count in ca.items())
    return 2.0 * overlap / (len(a) + len(b))


def align_sequences(
    hir_fragments: list[Fragment],
    pua_fragments: list[Fragment],
    *,
    min_similarity: float = 0.30,
    max_span: int = 40,
) -> dict[str, Any]:
    """Alinea fragmentos HIR con fragmentos PUA por similitud de tokens.

    Permite uno-a-uno y uno-a-varios (una sección HIR con varios versículos
    PUA) mediante programación dinámica. Devuelve emparejamientos y sobrantes.
    """
    hir_tokens = [normalize_comparison(f.text) for f in hir_fragments]
    pua_tokens = [normalize_comparison(f.text) for f in pua_fragments]
    n, m = len(hir_fragments), len(pua_fragments)
    neg = -math.inf
    dp = [[neg] * (m + 1) for _ in range(n + 1)]
    back: list[list[tuple[Any, ...] | None]] = [
        [None] * (m + 1) for _ in range(n + 1)
    ]
    for j in range(m + 1):
        dp[0][j] = 0.0
        if j > 0:
            back[0][j] = ("skip_pua", 0, j - 1)
    for i in range(n + 1):
        dp[i][0] = 0.0
        if i > 0:
            back[i][0] = ("skip_hir", i - 1, 0)

    for i in range(n):
        for j in range(m + 1):
            base = dp[i][j]
            if base == neg:
                continue
            if base > dp[i + 1][j]:
                dp[i + 1][j] = base
                back[i + 1][j] = ("skip_hir", i, j)
            if j < m and base > dp[i][j + 1]:
                dp[i][j + 1] = base
                back[i][j + 1] = ("skip_pua", i, j)
            if j < m:
                span_tokens: list[str] = []
                for k in range(j, min(m, j + max_span)):
                    span_tokens.extend(pua_tokens[k])
                    sim = _dice_tokens(hir_tokens[i], span_tokens)
                    if sim < min_similarity:
                        continue
                    score = sim
                    cand = base + score
                    if cand > dp[i + 1][k + 1]:
                        dp[i + 1][k + 1] = cand
                        back[i + 1][k + 1] = ("match", i, j, k, sim)

    # Propagar saltos de PUA en la última fila (cuando ya se emparejaron todos
    # los fragmentos HIR) para que el óptimo global pueda descartar sobrantes.
    for j in range(1, m + 1):
        if dp[n][j - 1] > dp[n][j]:
            dp[n][j] = dp[n][j - 1]
            back[n][j] = ("skip_pua", n, j - 1)

    matches: list[dict[str, Any]] = []
    matched_hir: set[int] = set()
    matched_pua: set[int] = set()
    i, j = n, m
    while i > 0 or j > 0:
        step = back[i][j]
        if step is None:
            if i > 0:
                i -= 1
            elif j > 0:
                j -= 1
            continue
        kind = step[0]
        if kind == "match":
            _, hi, pj, pk, sim = step
            span_len = pk - pj + 1
            matches.append(
                {
                    "hir_index": hi,
                    "pua_indices": list(range(pj, pk + 1)),
                    "similarity": round(float(sim), 4),
                    "relation": "one_to_one" if span_len == 1 else "one_to_many",
                }
            )
            matched_hir.add(hi)
            matched_pua.update(range(pj, pk + 1))
            i, j = hi, pj
        elif kind == "skip_hir":
            i, j = step[1], step[2]
        else:
            i, j = step[1], step[2]
    matches.sort(key=lambda item: item["hir_index"])
    return {
        "matches": matches,
        "unmatched_hir": [idx for idx in range(n) if idx not in matched_hir],
        "unmatched_pua": [idx for idx in range(m) if idx not in matched_pua],
    }


def passage_id(book: int, chapter: int, unit: int) -> str:
    return f"IC-B{book:02d}-C{chapter:03d}-U{unit:03d}"


def hir_fragment_to_passage(
    fragment: Fragment,
    *,
    book: int,
    chapter: int,
    file_id: str,
    transcription_id: str | None,
    source_text: str | None = None,
) -> dict[str, Any]:
    """Convierte un fragmento HIR en un objeto `Passage` (L4) provisional."""
    pid = passage_id(book, chapter, fragment.seq)
    notes = [
        "machine_prepared_pending_review",
        "Segmentación mecánica por marcador de sección; revisión humana pendiente.",
    ]
    if fragment.section_marker:
        notes.append(f"section_marker={fragment.section_marker}")
    if fragment.title:
        notes.append(f"section_title={fragment.title}")
    first_page = fragment.pages[0] if fragment.pages else None
    if first_page is None:
        raise ValueError("Fragmento sin página de origen")
    return {
        "passage_id": pid,
        "work": "IC",
        "book": book,
        "chapter": chapter,
        "unit": fragment.seq,
        "rhythm_member": None,
        "language": "la",
        "base_text": source_text if source_text is not None else fragment.text,
        "rhythm_division_status": "not_examined",
        "source_ref": {
            "source_id": "HIR",
            "file_id": file_id,
            "pdf_page": first_page,
            "transcription_id": transcription_id,
            "char_start": None,
            "char_end": None,
            "line_id": None,
        },
        "parent_id": None,
        "notes": notes,
    }


def pua_fragment_to_record(
    fragment: Fragment,
    *,
    chapter: int,
    file_id: str,
    aligned_passage_id: str | None,
    book: int = 1,
) -> dict[str, Any]:
    return {
        "record_type": "pua_fragment",
        "source_id": "PUA",
        "file_id": file_id,
        "book": book,
        "chapter": chapter,
        "seq": fragment.seq,
        "verse": fragment.verse,
        "section_marker": fragment.section_marker,
        "text": fragment.text,
        "pdf_pages": fragment.pages,
        "aligned_passage_id": aligned_passage_id,
        "review_status": "machine_prepared_pending_review",
        "human_reviewed": False,
    }
