import pytest

from imitatio.images.pdf import PageRangeError, parse_page_range


def test_none_or_empty_means_all_pages():
    assert parse_page_range(None, 4) == [1, 2, 3, 4]
    assert parse_page_range("  ", 2) == [1, 2]


def test_ranges_and_lists_are_sorted_and_deduplicated():
    assert parse_page_range("1-3, 5", 10) == [1, 2, 3, 5]
    assert parse_page_range("5,1-2,2", 10) == [1, 2, 5]
    assert parse_page_range("4-4", 10) == [4]


@pytest.mark.parametrize("spec", ["0", "1-0", "3-2", "a", "1-", "-2", "1,,2", "1;2"])
def test_invalid_specs_raise(spec):
    with pytest.raises(PageRangeError):
        parse_page_range(spec, 10)


def test_out_of_pdf_range_raises():
    with pytest.raises(PageRangeError):
        parse_page_range("1-11", 10)
