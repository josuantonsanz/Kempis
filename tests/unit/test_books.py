from pathlib import Path

import pytest

from imitatio.alignment.segments import parse_hir_book
from imitatio.core.books import (
    BOOK_SPECS,
    book_chapters,
    book_prefix,
    book_slug,
    chapter_count,
    normalize_book,
    parse_ocr_scope,
)
from imitatio.ingest.page_maps import load_page_map

ROOT = Path(__file__).resolve().parents[2]


def test_book_catalogue_and_identifiers():
    assert chapter_count(1) == 25
    assert chapter_count(2) == 12
    assert chapter_count(3) == 59
    assert chapter_count(4) == 18
    assert book_slug(1) == "book-01"
    assert book_slug(2) == "book-02"
    assert book_prefix(2) == "IC-B02"
    assert book_chapters(2) == list(range(1, 13))
    assert normalize_book("book-03") == 3
    assert normalize_book("IC-B04") == 4
    assert normalize_book("II") == 2
    assert parse_ocr_scope("pilot") is None
    assert parse_ocr_scope("book2") == 2
    assert parse_ocr_scope("book4") == 4
    with pytest.raises(ValueError):
        normalize_book(5)
    with pytest.raises(ValueError):
        parse_ocr_scope("book9")
    assert set(BOOK_SPECS) == {1, 2, 3, 4}


def test_page_maps_cover_all_four_books_and_chapters():
    for source_id in ("HIR", "PUA", "PUV"):
        page_map = load_page_map(ROOT, source_id)
        assert page_map["scope"]["books"] == [1, 2, 3, 4]
        assert page_map["identification"]["status"] == "machine_prepared_pending_review"
        assert page_map["identification"]["human_reviewed"] is False
        assert {page.get("book") for page in page_map["pages"]} >= {1, 2, 3, 4}
        for book in (1, 2, 3, 4):
            primary_pages = [
                page
                for page in page_map["pages"]
                if page.get("book") == book
                and not page.get("is_duplicate")
                and page.get("page_type") in {"text", "apparatus"}
            ]
            assert primary_pages, f"{source_id} sin páginas primarias en libro {book}"
            first_by_chapter: dict[int, int] = {}
            for page in primary_pages:
                for chapter in page.get("chapters") or []:
                    first_by_chapter.setdefault(int(chapter), int(page["pdf_page"]))
            missing = [
                chapter
                for chapter in book_chapters(book)
                if chapter not in first_by_chapter
            ]
            assert not missing, f"{source_id} libro {book}: faltan capítulos {missing}"
            # Los inicios de capítulo deben ser monótonos en el PDF.
            starts = [first_by_chapter[chapter] for chapter in book_chapters(book)]
            assert starts == sorted(starts)


def test_puv_map_fixes_cross_book_duplicates_and_printed_pages():
    page_map = load_page_map(ROOT, "PUV")
    by_page = {int(page["pdf_page"]): page for page in page_map["pages"]}
    # 362-368 son escaneos duplicados de páginas del Libro I (PDF 352-358).
    for offset, pdf_page in enumerate(range(362, 369)):
        entry = by_page[pdf_page]
        primary = 352 + offset
        assert entry["is_duplicate"] is True
        assert entry["book"] == 1
        assert entry["primary_pdf_page"] == primary
        assert entry["chapters"] == [25]
        assert by_page[primary]["book"] == 1
        assert by_page[primary]["is_duplicate"] is False
    # Un duplicado dentro de 378 que apuntaba a 368 se resuelve al primario 358.
    assert by_page[378]["is_duplicate"] is True
    assert by_page[378]["primary_pdf_page"] == 358
    assert by_page[378]["book"] == 1
    # Números impresos corregidos con evidencia documental.
    assert by_page[376]["printed_page"] == "186"
    assert by_page[416]["printed_page"] == "206"
    assert by_page[419]["printed_page"] == "209"


def test_parse_hir_book_accepts_generic_chapter_count():
    pages = [
        {
            "pdf_page": 1,
            "text": "De exemplo.\nCap. I.\nI. Primus textus.",
            "mapped_chapter": 1,
        },
        {
            "pdf_page": 2,
            "text": "Secundus textus.\nCap. II.\nI. Alter textus.",
            "mapped_chapter": 2,
        },
    ]
    parsed = parse_hir_book(pages, max_chapters=12)
    assert set(parsed) == set(range(1, 13))
    assert parsed[1].fragments
    assert parsed[2].fragments
    assert parsed[12].fragments == []
