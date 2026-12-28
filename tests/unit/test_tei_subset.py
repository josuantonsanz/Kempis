from pathlib import Path
from xml.etree import ElementTree as ET

from imitatio.publication.tei import (
    TEI_NS,
    XML_NS,
    build_chapter_document,
    to_xml_string,
    validate_tei_subset,
)

ROOT = Path(__file__).resolve().parents[2]


def _sample_root():
    return build_chapter_document(
        source_id="HIR",
        source_title="Hirsche, De imitatione Christi",
        editor="Karl Hirsche",
        file_id="HIR-F001",
        book=1,
        chapter=1,
        chapter_number="Cap. I.",
        chapter_title="De imitatione Christi et contemptu omnium vanitatum mundi.",
        chapter_subtitle=None,
        argumentum="Argumento de prueba.",
        book_title="Liber primus",
        book_subtitle=None,
        pages=[
            {
                "pdf_page": 58,
                "printed_page": "3",
                "facs": "data/images/HIR/300dpi/page-0058.png",
                "text": "Primera línea\nSegunda línea",
            },
            {
                "pdf_page": 59,
                "printed_page": "4",
                "facs": "data/images/HIR/300dpi/page-0059.png",
                "text": "Tercera línea",
            },
        ],
        notes=[
            {"type": "marginal", "place": "left", "text": "nota al margen\nsegunda línea"},
            {"type": "footnote", "place": "foot", "n": "a", "text": "nota a pie"},
        ],
        run_id="test-run-001",
        review_status="needs_review",
    )


def test_tei_subset_accepts_built_chapter_and_serializes():
    root = _sample_root()
    assert validate_tei_subset(root) == []
    xml = to_xml_string(root)
    assert xml.startswith("<TEI")
    assert 'xmlns="http://www.tei-c.org/ns/1.0"' in xml
    assert "<pb" in xml and "<lb" in xml
    assert "Primera línea" in xml
    assert "nota al margen" in xml
    assert validate_tei_subset(xml) == []
    # Comprobación de estructura con ElementTree tras releer.
    parsed = ET.fromstring(xml)
    assert parsed.tag == f"{{{TEI_NS}}}TEI"
    body = parsed.find(f".//{{{TEI_NS}}}body")
    assert body is not None
    divs = body.findall(f".//{{{TEI_NS}}}div")
    assert len(divs) == 2
    assert divs[0].attrib.get("type") == "book"
    assert divs[1].attrib.get("type") == "chapter"
    assert divs[1].attrib.get(f"{{{XML_NS}}}id") == "IC-B01-C001"


def test_tei_subset_rejects_unknown_elements_and_attributes():
    bad = """<TEI xmlns="http://www.tei-c.org/ns/1.0"><text><body><div type="book"><p>hola</p></div></body></text></TEI>"""
    errors = validate_tei_subset(bad)
    assert any("teiHeader" in error for error in errors)
    bad2 = """<TEI xmlns="http://www.tei-c.org/ns/1.0"><teiHeader><fileDesc><titleStmt><title>x</title></titleStmt><publicationStmt><p>x</p></publicationStmt><sourceDesc><bibl><idno type="source_id">HIR</idno></bibl></sourceDesc></fileDesc></teiHeader><text><body><div type="book"><inventado>x</inventado></div></body></text></TEI>"""
    errors2 = validate_tei_subset(bad2)
    assert any("inventado" in error for error in errors2)


def test_tei_subset_rng_file_exists_and_is_wellformed():
    path = ROOT / "schemas" / "tei-imitatio.rng"
    assert path.is_file()
    tree = ET.parse(path)
    assert tree.getroot().tag.endswith("grammar")
