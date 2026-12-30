"""Catálogo mínimo de los cuatro libros de De Imitatione Christi.

Centraliza los identificadores, rutas y números de capítulo que antes estaban
fijados al Libro I en scripts y módulos del pipeline. Los datos de cada libro
viven en ``data/<tipo>/book-0N/`` y los pasajes usan el prefijo ``IC-B0N``.
"""

from __future__ import annotations

from dataclasses import dataclass
import re

BOOK_CHAPTERS = {1: 25, 2: 12, 3: 59, 4: 18}
BOOK_LABELS = {
    1: "Libro I",
    2: "Libro II",
    3: "Libro III",
    4: "Libro IV",
}


@dataclass(frozen=True)
class BookSpec:
    book: int
    slug: str
    prefix: str
    chapters: int
    label: str


BOOK_SPECS = {
    number: BookSpec(
        book=number,
        slug=f"book-{number:02d}",
        prefix=f"IC-B{number:02d}",
        chapters=count,
        label=BOOK_LABELS[number],
    )
    for number, count in BOOK_CHAPTERS.items()
}

_ROMAN_TABLE = (
    (1000, "M"), (900, "CM"), (500, "D"), (400, "CD"),
    (100, "C"), (90, "XC"), (50, "L"), (40, "XL"),
    (10, "X"), (9, "IX"), (5, "V"), (4, "IV"), (1, "I"),
)
_ROMAN_VALUES = {"I": 1, "V": 5, "X": 10, "L": 50, "C": 100, "D": 500, "M": 1000}


def normalize_book(value: int | str) -> int:
    """Acepta 1..4, ``book-02``, ``IC-B02``, ``libro 2`` o ``II``."""
    if isinstance(value, bool):
        raise ValueError(f"Libro inválido: {value!r}")
    if isinstance(value, int):
        number = value
    else:
        raw = str(value or "").strip()
        match = re.search(r"(\d+)\s*$", raw)
        if match:
            number = int(match.group(1))
        else:
            upper = raw.upper().replace("LIBRO", "").replace("LIBER", "").strip()
            number = (
                int_to_roman_upper(upper)
                if upper and all(char in _ROMAN_VALUES for char in upper)
                else 0
            )
    if number not in BOOK_SPECS:
        raise ValueError(f"Libro no soportado: {value!r} (válidos: 1-4)")
    return number


# Conjunto auxiliar para normalizar números romanos de libro (I-IV).
_ROMAN_TABLE_KEYS = {symbol for _, symbol in _ROMAN_TABLE}


def int_to_roman(number: int) -> str:
    value = int(number)
    if value < 1:
        raise ValueError(f"Número romano inválido: {number}")
    parts: list[str] = []
    for amount, symbol in _ROMAN_TABLE:
        while value >= amount:
            parts.append(symbol)
            value -= amount
    return "".join(parts)


def int_to_roman_upper(token: str) -> int:
    """Convierte un numeral romano (I..LX, sin validación estricta) a entero."""
    text = str(token or "").strip().upper()
    if not text or any(char not in _ROMAN_VALUES for char in text):
        return 0
    total = 0
    previous = 0
    for char in reversed(text):
        current = _ROMAN_VALUES[char]
        if current < previous:
            total -= current
        else:
            total += current
            previous = current
    return total


def roman_to_int(token: str | None) -> int | None:
    value = int_to_roman_upper(token or "")
    return value if value > 0 else None


def book_spec(book: int | str = 1) -> BookSpec:
    return BOOK_SPECS[normalize_book(book)]


def book_slug(book: int | str = 1) -> str:
    return book_spec(book).slug


def book_prefix(book: int | str = 1) -> str:
    return book_spec(book).prefix


def book_label(book: int | str = 1) -> str:
    return book_spec(book).label


def chapter_count(book: int | str = 1) -> int:
    return book_spec(book).chapters


def book_chapters(book: int | str = 1) -> list[int]:
    return list(range(1, chapter_count(book) + 1))


def book_from_slug(slug: str) -> int:
    match = re.search(r"book-(\d+)", str(slug))
    if not match:
        raise ValueError(f"Slug de libro inválido: {slug!r}")
    return normalize_book(int(match.group(1)))


def parse_ocr_scope(scope: str) -> int | None:
    """Devuelve el número de libro para ``book1``..``book4``; None para pilot."""
    raw = str(scope or "").strip().lower()
    if raw == "pilot":
        return None
    match = re.fullmatch(r"book([1-4])", raw)
    if not match:
        raise ValueError(f"Ámbito OCR desconocido: {scope!r}")
    return int(match.group(1))


def ocr_scope_for_book(book: int) -> str:
    return f"book{normalize_book(book)}"
