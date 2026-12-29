import json
from pathlib import Path

from jsonschema import Draft202012Validator

from imitatio.extraction.variants import (
    convert_entry,
    find_passage_mapping,
    load_witness_index,
    resolve_marker_verse,
)

ROOT = Path(__file__).resolve().parents[2]


def _validate(record, schema_name):
    schema = json.loads((ROOT / "schemas" / schema_name).read_text(encoding="utf-8"))
    errors = list(Draft202012Validator(schema).iter_errors(record))
    assert errors == [], errors


def test_find_passage_mapping_exact_and_short_lemma():
    candidates = [
        {"passage_id": "IC-B01-C001-U001", "text": "Qui sequitur me non ambulat in tenebris."},
        {"passage_id": "IC-B01-C001-U002", "text": "Oportet magis sentire compunctionem."},
    ]
    assert find_passage_mapping("Qui sequitur me", candidates)["passage_id"] == "IC-B01-C001-U001"
    assert find_passage_mapping("Oportet", candidates)["passage_id"] == "IC-B01-C001-U002"
    # «si» no debe bastar para mapear «si volumus».
    result = find_passage_mapping("si volumus", candidates)
    assert result["status"] == "unmapped"
    # Lema sin tokens o vacío queda sin mapear.
    assert find_passage_mapping(None, candidates)["status"] == "unmapped"


def test_resolve_marker_verse():
    verse_map = {2: {"IC-B01-C001-U001"}, 9: {"IC-B01-C001-U002"}}
    assert resolve_marker_verse("2)", verse_map)["passage_id"] == "IC-B01-C001-U001"
    assert resolve_marker_verse("—", verse_map)["status"] == "none"
    assert resolve_marker_verse("99)", verse_map)["status"] == "unmapped"
    ambiguous = {2: {"IC-B01-C001-U001", "IC-B01-C001-U002"}}
    assert resolve_marker_verse("2)", ambiguous)["status"] == "ambiguous"


def test_convert_entry_produces_valid_variants_attestations_and_commentaries():
    witness_index = load_witness_index(ROOT)
    candidates = [
        {"passage_id": "IC-B01-C001-U001", "text": "Hæc sunt verba Christi quibus admonemur."}
    ]
    output = {
        "segment_id": "PUV-P0158-page__S007",
        "kind": "variant_entry",
        "chapter_marker": "CAPUT I.",
        "local_marker": "2)",
        "lemma": "hæc sunt verba Christi",
        "lemma_kind": "base_reading",
        "readings": [
            {
                "reading_id": "r1",
                "text": "hæc verba sunt Christi",
                "kind": "variant",
                "literal_attribution": "r2",
                "explicit_sigla": ["r2"],
                "explicit_names": [],
                "collective_expressions": [],
                "exception_expressions": [],
                "attribution_status": "explicit",
                "evidence_quote": "hæc verba sunt Christi, r2",
            },
            {
                "reading_id": "r2",
                "text": None,
                "kind": "omission",
                "literal_attribution": "Manque dans x3",
                "explicit_sigla": ["x3"],
                "explicit_names": [],
                "collective_expressions": [],
                "exception_expressions": [],
                "attribution_status": "explicit",
                "evidence_quote": "Manque dans x3",
            },
            {
                "reading_id": "r3",
                "text": "verba Christi",
                "kind": "variant",
                "literal_attribution": "ceteri codices",
                "explicit_sigla": [],
                "explicit_names": [],
                "collective_expressions": ["ceteri codices"],
                "exception_expressions": [],
                "attribution_status": "explicit",
                "evidence_quote": "verba Christi, ceteri codices",
            },
            {
                "reading_id": "r4",
                "text": "verba X",
                "kind": "variant",
                "literal_attribution": "zz9",
                "explicit_sigla": ["zz9"],
                "explicit_names": [],
                "collective_expressions": [],
                "exception_expressions": [],
                "attribution_status": "explicit",
                "evidence_quote": "verba X, zz9",
            },
        ],
        "categories": ["LEX"],
        "commentary": "Commentaire de Puyol.",
        "commentary_kind": "philological_note",
        "cross_references": ["I. II, 13"],
        "source_span": "2) hæc sunt verba Christi = hæc verba sunt Christi, r2",
        "certainty": "high",
        "notes": ["nota del modelo"],
    }
    source_ref = {
        "source_id": "PUV",
        "file_id": "PUV-F001",
        "pdf_page": 158,
        "printed_page": "70",
        "transcription_id": "TR-PUV-P0158",
        "char_start": 100,
        "char_end": 200,
        "line_id": None,
    }
    page_meta = {"pdf_page": 158, "printed_page": "70", "chapters": [1]}
    result = convert_entry(
        output,
        call_id="PUV-P0158-page__S007",
        page_meta=page_meta,
        witness_index=witness_index,
        passage_candidates=candidates,
        source_ref=source_ref,
        verse_to_passage={2: {"IC-B01-C001-U001"}},
    )
    assert len(result["variants"]) == 1
    assert result["pending"] == []
    variant = result["variants"][0]
    assert variant["passage_id"] == "IC-B01-C001-U001"
    assert variant["variant_id"] == "VAR-PUV-P0158-page-S007"
    assert variant["base_reading"]["text"] == "hæc sunt verba Christi"
    assert variant["review_status"] == "needs_review"
    _validate(variant, "variant.schema.json")

    attestations = result["attestations"]
    assert len(attestations) == 4
    assert attestations[0]["witness_id"] == "W-CELEST"  # r2
    assert attestations[0]["presence"] == "present"
    assert attestations[1]["witness_id"] == "W-PARC1"  # x3
    assert attestations[1]["presence"] == "omitted"
    assert attestations[2]["attribution_type"] == "collective"
    assert attestations[2]["collective_expression"] == "ceteri codices"
    assert attestations[2]["witness_id"] is None
    # Sigla desconocida: se conserva sin inventar witness_id.
    assert attestations[3]["witness_id"] is None
    assert attestations[3]["siglum"] == "zz9"
    for attestation in attestations:
        _validate(attestation, "attestation.schema.json")

    commentaries = result["commentaries"]
    assert len(commentaries) == 1
    assert commentaries[0]["related_variant_ids"] == [variant["variant_id"]]
    assert commentaries[0]["related_passage_ids"] == ["IC-B01-C001-U001"]
    _validate(commentaries[0], "commentary.schema.json")


def test_convert_entry_leaves_unmapped_lemma_pending():
    witness_index = load_witness_index(ROOT)
    output = {
        "segment_id": "PUV-P0158-page__S002",
        "kind": "variant_entry",
        "chapter_marker": "CAPUT I.",
        "local_marker": "Titre)",
        "lemma": "et contemptu omnium vanitatum mundi",
        "lemma_kind": "heading",
        "readings": [
            {
                "reading_id": "r1",
                "text": "et de contemptu",
                "kind": "variant",
                "literal_attribution": "a1",
                "explicit_sigla": ["a1"],
                "explicit_names": [],
                "collective_expressions": [],
                "exception_expressions": [],
                "attribution_status": "explicit",
                "evidence_quote": "et de contemptu, a1",
            }
        ],
        "categories": ["LEX"],
        "commentary": None,
        "commentary_kind": "none",
        "cross_references": [],
        "source_span": "Titre) et de contemptu, a1",
        "certainty": "medium",
        "notes": [],
    }
    result = convert_entry(
        output,
        call_id="PUV-P0158-page__S002",
        page_meta={"pdf_page": 158, "printed_page": "70", "chapters": [1]},
        witness_index=witness_index,
        passage_candidates=[
            {"passage_id": "IC-B01-C001-U001", "text": "I. Qui sequitur me non ambulat in tenebris."}
        ],
        source_ref={
            "source_id": "PUV",
            "file_id": "PUV-F001",
            "pdf_page": 158,
            "printed_page": "70",
            "transcription_id": "TR",
            "char_start": None,
            "char_end": None,
            "line_id": None,
        },
    )
    assert result["variants"] == []
    assert len(result["pending"]) == 1
    assert result["pending"][0]["reason"] == "lemma_no_mapeado_a_passage_id"
