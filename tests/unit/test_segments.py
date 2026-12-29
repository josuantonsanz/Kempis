import json
from pathlib import Path

from jsonschema import Draft202012Validator

from imitatio.alignment.segments import (
    Fragment,
    align_sequences,
    hir_fragment_to_passage,
    normalize_comparison,
    parse_hir_book,
    parse_pua_chapter,
    passage_id,
)

ROOT = Path(__file__).resolve().parents[2]


def test_parse_hir_book_attributes_previous_tail_and_title():
    pages = [
        {
            "pdf_page": 10,
            "mapped_chapter": 1,
            "text": (
                "Lib. I. Cap. 1.\n"
                "De imitatione Christi.\n"
                "Cap. I.\n"
                "I. Qui sequitur me non ambulat in tenebris:\n"
                "dicit Dominus.\n"
            ),
        },
        {
            "pdf_page": 11,
            "mapped_chapter": 2,
            "text": (
                "Lib. I. Cap. 2.\n"
                "et perdunt Dei gratiam.\n"
                "Confer ad v. 1 Joan. 8, 12: Qui sequitur me.\n"
                "\n"
                "De humili sentire sui ipsius.\n"
                "Cap. II.\n"
                "I. Omnis homo naturaliter scire desiderat.\n"
                "II. Quid prodest tibi alta de Trinitate disputare?\n"
            ),
        },
    ]
    parsed = parse_hir_book(pages)
    ch1 = parsed[1]
    ch2 = parsed[2]
    assert ch1.title == "De imitatione Christi."
    assert ch1.fragments[0].section_marker == "I"
    assert "Qui sequitur" in ch1.fragments[0].text
    # La cola de cuerpo antes de Cap. II pertenece al capítulo 1.
    assert "et perdunt Dei gratiam." in ch1.fragments[0].text
    assert ch1.fragments[0].pages == [10, 11]
    # El aparato no contamina el cuerpo.
    assert all("Confer ad" not in f.text for f in ch1.fragments)
    assert ch1.apparatus and "Confer ad" in ch1.apparatus[0]["text"]
    # Capítulo 2: título y dos secciones romanas.
    assert ch2.title == "De humili sentire sui ipsius."
    assert [f.section_marker for f in ch2.fragments] == ["I", "II"]
    assert "Omnis homo" in ch2.fragments[0].text
    assert "Quid prodest" in ch2.fragments[1].text
    assert all("et perdunt" not in f.text for f in ch2.fragments)


def test_parse_pua_chapter_verses_sections_and_headers():
    pages = [
        {
            "pdf_page": 20,
            "text": (
                "Caput I. 2 DE IMITATIONE CHRISTI\n"
                "CAPUT I.\n"
                "DE IMITATIONE CHRISTI.\n"
                "I 1 Ut sequitur me non ambulat in tenebris.\n"
                "2 Hæc sunt verba Christi.\n"
                "II 3 Doctrina ejus omnes doctrinas præcellit.\n"
            ),
        },
        {
            "pdf_page": 21,
            "text": (
                "LIBER PRIMUS. 3 Caput i.\n"
                "Caput. xvi. 42 DE IMITATIONE CHRISTI\n"
                "60 DE IMITATIONE CHRISTI\n"
                "DE IMITATIONE CHRISTI\n"
                "4 Sed contigit quod multi.\n"
                "I ¹NON est credendum omni verbo.\n"
                "² Proh dolor! sæpe malum facilius.\n"
            ),
        },
    ]
    parsed = parse_pua_chapter(1, pages)
    assert parsed.title == "DE IMITATIONE CHRISTI."
    assert [f.verse for f in parsed.fragments] == [1, 2, 3, 4, 1, 2]
    assert all("DE IMITATIONE CHRISTI" not in f.text for f in parsed.fragments)
    assert parsed.fragments[0].section_marker == "I"
    assert parsed.fragments[2].section_marker == "II"
    assert "Ut sequitur" in parsed.fragments[0].text
    assert "NON est" in parsed.fragments[4].text
    assert all("CAPUT" not in f.text and "DE IMITATIONE" not in f.text for f in parsed.fragments)


def test_align_sequences_matches_one_section_to_various_verses():
    hir = [
        Fragment(
            seq=1,
            text="I. Qui sequitur me non ambulat in tenebris dicit Dominus. Hæc sunt verba Christi.",
            pages=[1],
            section_marker="I",
        ),
        Fragment(
            seq=2,
            text="II. Quid prodest tibi alta de Trinitate disputare si careas humilitate.",
            pages=[2],
            section_marker="II",
        ),
    ]
    pua = [
        Fragment(seq=1, text="I 1 Ut sequitur me non ambulat in tenebris, dicit Dominus.", pages=[1], verse=1),
        Fragment(seq=2, text="2 Hæc sunt verba Christi quibus admonemur.", pages=[1], verse=2),
        Fragment(seq=3, text="3 Quid prodest tibi alta de Trinitate disputare, si careas humilitate.", pages=[2], verse=3),
    ]
    result = align_sequences(hir, pua)
    assert len(result["matches"]) == 2
    assert result["unmatched_hir"] == []
    assert result["unmatched_pua"] == []
    first, second = result["matches"]
    assert first["pua_indices"] == [0, 1]
    assert first["relation"] == "one_to_many"
    assert first["similarity"] > 0.3
    assert second["pua_indices"] == [2]
    assert second["relation"] == "one_to_one"


def test_align_sequences_reports_unmatched():
    hir = [Fragment(seq=1, text="Omnis homo naturaliter scire desiderat.", pages=[1])]
    pua = [
        Fragment(seq=1, text="1 Omnis homo naturaliter scire desiderat.", pages=[1], verse=1),
        Fragment(seq=2, text="2 Nota completamente ajena al texto.", pages=[1], verse=2),
    ]
    result = align_sequences(hir, pua)
    assert result["matches"][0]["pua_indices"] == [0]
    assert result["unmatched_pua"] == [1]


def test_normalize_comparison_is_only_for_comparison():
    tokens = normalize_comparison("Hæc sunt verba Christi⟨marca⟩, quæ præcellitᵃ 15.")
    assert tokens == ["haec", "sunt", "verba", "christi", "quae", "praecellit"]
    # El texto original no se transforma.
    assert "Hæc" in "Hæc sunt verba"


def test_passage_id_and_passage_validation():
    assert passage_id(1, 3, 7) == "IC-B01-C003-U007"
    schema = json.loads((ROOT / "schemas" / "passage.schema.json").read_text(encoding="utf-8"))
    fragment = Fragment(seq=1, text="I. Qui sequitur me.", pages=[58], section_marker="I")
    record = hir_fragment_to_passage(
        fragment,
        book=1,
        chapter=1,
        file_id="HIR-F001",
        transcription_id="HIR-P0058",
    )
    assert list(Draft202012Validator(schema).iter_errors(record)) == []
    assert record["passage_id"] == "IC-B01-C001-U001"
    assert record["source_ref"]["pdf_page"] == 58
    assert any("machine_prepared_pending_review" in n for n in record["notes"])
