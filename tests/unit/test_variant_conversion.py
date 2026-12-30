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


def test_convert_entry_accepts_resolved_apparatus_reference():
    witness_index = load_witness_index(ROOT)
    output = {
        "segment_id": "PUV-P0331-page__S013",
        "kind": "variant_entry",
        "chapter_marker": "23,24",
        "local_marker": "1)",
        "lemma": "omnibus rebus respice",
        "lemma_kind": "base_reading",
        "readings": [
            {
                "reading_id": "r1",
                "text": "omnibus respice",
                "kind": "variant",
                "literal_attribution": "s1.",
                "explicit_sigla": ["s1"],
                "explicit_names": [],
                "collective_expressions": [],
                "exception_expressions": [],
                "attribution_status": "explicit",
                "evidence_quote": "omnibus respice, s1.",
            }
        ],
        "categories": ["OM"],
        "commentary": None,
        "commentary_kind": "none",
        "cross_references": [],
        "source_span": "1) omnibus rebus respice == omnibus respice, s1.",
        "certainty": "high",
        "notes": [],
    }
    result = convert_entry(
        output,
        call_id="PUV-P0331-page__S013",
        page_meta={"pdf_page": 331, "printed_page": "163", "chapters": [23, 24]},
        witness_index=witness_index,
        passage_candidates=[
            {"passage_id": "IC-B01-C024-U001", "text": "In omnibus rebus respice finem."},
            {"passage_id": "IC-B01-C023-U003", "text": "Alia verba."},
        ],
        source_ref={
            "source_id": "PUV",
            "file_id": "PUV-F001",
            "pdf_page": 331,
            "printed_page": "163",
            "transcription_id": "TR",
            "char_start": 1512,
            "char_end": 1558,
            "line_id": None,
        },
        resolved_reference={
            "chapter": 24,
            "kind": "verse",
            "verse": 1,
            "inferred": False,
            "resolution": "marcador_numerico",
            "order": 1,
            "passage_id": "IC-B01-C024-U001",
        },
    )
    assert len(result["variants"]) == 1
    assert result["pending"] == []
    variant = result["variants"][0]
    assert variant["passage_id"] == "IC-B01-C024-U001"
    assert variant["apparatus_reference"] == {
        "chapter": 24,
        "kind": "verse",
        "verse": 1,
        "inferred": False,
        "resolution": "marcador_numerico",
        "order": 1,
    }
    assert any("Referencia PUV" in note and "versículo 1" in note for note in variant["notes"])
    _validate(variant, "variant.schema.json")


def test_convert_entry_anchors_title_variant_to_chapter():
    witness_index = load_witness_index(ROOT)
    output = {
        "segment_id": "PUV-P0331-page__S012",
        "kind": "variant_entry",
        "chapter_marker": None,
        "local_marker": "Titre)",
        "lemma": "De judicio et pœnis peccatorum",
        "lemma_kind": "heading",
        "readings": [
            {
                "reading_id": "r1",
                "text": "de judiciis et pœnis peccatorum",
                "kind": "variant",
                "literal_attribution": "a2",
                "explicit_sigla": ["a2"],
                "explicit_names": [],
                "collective_expressions": [],
                "exception_expressions": [],
                "attribution_status": "explicit",
                "evidence_quote": "de judiciis et pœnis peccatorum, a2.",
            }
        ],
        "categories": ["LEX"],
        "commentary": None,
        "commentary_kind": "none",
        "cross_references": [],
        "source_span": "Titre) De judicio et pœnis peccatorum == de judiciis et pœnis peccatorum, a2.",
        "certainty": "high",
        "notes": [],
    }
    result = convert_entry(
        output,
        call_id="PUV-P0331-page__S012",
        page_meta={"pdf_page": 331, "printed_page": "163", "chapters": [23, 24]},
        witness_index=witness_index,
        passage_candidates=[
            {"passage_id": "IC-B01-C024-U001", "text": "In omnibus rebus respice finem."}
        ],
        source_ref={
            "source_id": "PUV",
            "file_id": "PUV-F001",
            "pdf_page": 331,
            "printed_page": "163",
            "transcription_id": "TR",
            "char_start": 1262,
            "char_end": 1511,
            "line_id": None,
        },
        resolved_reference={
            "chapter": 24,
            "kind": "title",
            "verse": None,
            "inferred": False,
            "resolution": "marcador_titre",
            "order": 0,
            "passage_id": "IC-B01-C024-U001",
        },
    )
    assert len(result["variants"]) == 1
    variant = result["variants"][0]
    assert variant["passage_id"] == "IC-B01-C024-U001"
    assert variant["apparatus_reference"]["kind"] == "title"
    assert variant["apparatus_reference"]["verse"] is None
    assert any("título del capítulo 24" in note for note in variant["notes"])
    _validate(variant, "variant.schema.json")


def _write_jsonl(path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        "".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows),
        encoding="utf-8",
    )


def _write_json(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


def test_load_converted_variants_applies_supersession(tmp_path):
    from imitatio.extraction.variants import load_converted_variants

    orig = tmp_path / "001-orig"
    overlay = tmp_path / "002-overlay"
    orig.mkdir()
    overlay.mkdir()
    _write_json(orig / "manifest.json", {"run_id": "orig"})
    _write_jsonl(
        orig / "variants.jsonl",
        [
            {"variant_id": "VAR-PUV-P0001-page-S002", "passage_id": "IC-B01-C001-U001"},
            {"variant_id": "VAR-PUV-P0001-page-S001", "passage_id": "IC-B01-C001-U001"},
        ],
    )
    _write_jsonl(
        orig / "attestations.jsonl",
        [
            {"attestation_id": "ATT-PUV-P0001-page-S002-R01-A01"},
            {"attestation_id": "ATT-PUV-P0001-page-S001-R01-A01"},
        ],
    )
    _write_jsonl(
        orig / "commentaries.jsonl",
        [
            {"commentary_id": "COM-PUV-P0001-page-S002-C01"},
            {"commentary_id": "COM-PUV-P0001-page-S001-C01"},
        ],
    )
    _write_jsonl(
        orig / "pending.jsonl",
        [
            {"call_id": "PUV-P0001-page__S002"},
            {"call_id": "PUV-P0001-page__S009"},
        ],
    )
    _write_json(
        overlay / "manifest.json",
        {"supersedes_call_ids": ["PUV-P0001-page__S002", "PUV-P0002-page__S001"]},
    )
    _write_jsonl(
        overlay / "variants.jsonl",
        [{"variant_id": "VAR-PUV-B0001-P0002", "passage_id": "IC-B01-C001-U001"}],
    )
    _write_jsonl(
        overlay / "attestations.jsonl",
        [{"attestation_id": "ATT-PUV-B0001-P0002-R01-A01"}],
    )
    _write_jsonl(
        overlay / "commentaries.jsonl",
        [{"commentary_id": "COM-PUV-B0001-P0002-C01"}],
    )
    _write_jsonl(overlay / "pending.jsonl", [{"call_id": "PUV-B0001-P0002"}])

    loaded = load_converted_variants(tmp_path)
    assert {row["variant_id"] for row in loaded["variants"]} == {
        "VAR-PUV-B0001-P0002",
        "VAR-PUV-P0001-page-S001",
    }
    assert set(loaded["attestations"]) == {
        "ATT-PUV-B0001-P0002-R01-A01",
        "ATT-PUV-P0001-page-S001-R01-A01",
    }
    assert set(loaded["commentaries"]) == {
        "COM-PUV-B0001-P0002-C01",
        "COM-PUV-P0001-page-S001-C01",
    }
    assert [row["call_id"] for row in loaded["pending"]] == [
        "PUV-P0001-page__S009",
        "PUV-B0001-P0002",
    ]
    assert loaded["superseded_call_ids"] == [
        "PUV-P0001-page__S002",
        "PUV-P0002-page__S001",
    ]


def test_convert_boundary_run_produces_overlay_and_unresolved_pending(tmp_path):
    import shutil

    from imitatio.extraction.variants import convert_boundary_run

    shutil.copytree(ROOT / "schemas", tmp_path / "schemas")
    (tmp_path / "config").mkdir(parents=True)
    shutil.copy2(
        ROOT / "config" / "witnesses.yaml",
        tmp_path / "config" / "witnesses.yaml",
    )
    _write_json(
        tmp_path / "manifests" / "page-maps" / "PUV.json",
        {
            "file_id": "PUV-F001",
            "pages": [
                {"pdf_page": 1, "printed_page": "1", "chapters": [1]},
                {"pdf_page": 2, "printed_page": "2", "chapters": [1]},
            ],
        },
    )
    _write_json(
        tmp_path / "manifests" / "audits" / "b.json",
        {
            "decision_counts": {"unresolved_missing_scan_pages": 1},
            "boundaries": [
                {
                    "boundary_id": "PUV-B0003-P0004",
                    "left_pdf_page": 3,
                    "right_pdf_page": 4,
                    "left_printed_page": "3",
                    "right_printed_page": "5",
                    "left_call_id": "PUV-P0003-page__S001",
                    "right_call_id": "PUV-P0004-page__S001",
                    "decision": "unresolved_missing_scan_pages",
                    "flags": ["printed_page_gap"],
                    "reasons": ["falta la pagina impresa 4"],
                    "note": None,
                }
            ],
        },
    )
    ocr_pages = []
    for pdf_page in (1, 2):
        artifact_rel = f"data/ocr-runs/ocr-test/pages/P{pdf_page}.json"
        (tmp_path / artifact_rel).parent.mkdir(parents=True, exist_ok=True)
        _write_json(
            tmp_path / artifact_rel,
            {
                "reading_text": "Haec sunt verba.",
                "transcription_id": f"TR-P{pdf_page}",
            },
        )
        ocr_pages.append(
            {"source_id": "PUV", "pdf_page": pdf_page, "artifact": artifact_rel}
        )
    _write_json(
        tmp_path / "data" / "ocr-runs" / "ocr-test" / "run.json",
        {"pages": ocr_pages},
    )
    _write_jsonl(
        tmp_path
        / "data"
        / "structured"
        / "book-01"
        / "fragments"
        / "HIR"
        / "chapter-001.jsonl",
        [{"passage_id": "IC-B01-C001-U001", "base_text": "Haec sunt verba."}],
    )
    exp_dir = tmp_path / "data" / "ocr-experiments" / "boundary-test"
    _write_json(
        exp_dir / "manifest.json",
        {"run_id": "boundary-test", "audit": "manifests/audits/b.json"},
    )
    _write_json(
        exp_dir / "boundary_units.json",
        {
            "units": [
                {
                    "boundary_id": "PUV-B0001-P0002",
                    "call_id": "PUV-B0001-P0002",
                    "left_pdf_page": 1,
                    "right_pdf_page": 2,
                    "left_printed_page": "1",
                    "right_printed_page": "2",
                    "split_kind": "split_variant",
                    "merge_rules": ["line_join"],
                    "component_call_ids": [
                        "PUV-P0001-page__S002",
                        "PUV-P0002-page__S001",
                    ],
                },
                {
                    "boundary_id": "PUV-B0002-P0003",
                    "call_id": "PUV-B0002-P0003",
                    "left_pdf_page": 2,
                    "right_pdf_page": 3,
                    "left_printed_page": "2",
                    "right_printed_page": "3",
                    "split_kind": "split_commentary",
                    "merge_rules": ["line_join"],
                    "component_call_ids": [
                        "PUV-P0002-page__S009",
                        "PUV-P0003-page__S001",
                    ],
                },
            ]
        },
    )
    _write_json(
        exp_dir / "variants" / "PUV-B0001-P0002.json",
        {
            "segment_id": "PUV-B0001-P0002",
            "kind": "variant_entry",
            "chapter_marker": "CAPUT I.",
            "local_marker": "2)",
            "lemma": "Haec sunt verba",
            "lemma_kind": "base_reading",
            "readings": [
                {
                    "reading_id": "r1",
                    "text": "verba sunt haec",
                    "kind": "variant",
                    "literal_attribution": "r2",
                    "explicit_sigla": ["r2"],
                    "explicit_names": [],
                    "collective_expressions": [],
                    "exception_expressions": [],
                    "attribution_status": "explicit",
                    "evidence_quote": "verba sunt haec, r2",
                }
            ],
            "categories": ["LEX"],
            "commentary": None,
            "commentary_kind": "none",
            "cross_references": [],
            "source_span": "2) Haec sunt verba = verba sunt haec, r2",
            "certainty": "high",
            "notes": [],
        },
    )
    out = tmp_path / "out"
    summary = convert_boundary_run(
        tmp_path,
        "boundary-test",
        output_dir=out,
        ocr_run="ocr-test",
    )
    assert summary["counts"]["variants"] == 1
    assert summary["counts"]["readings"] == 1
    assert summary["counts"]["attestations"] == 1
    assert summary["counts"]["pending"] == 1
    assert summary["supersedes_call_ids"] == [
        "PUV-P0001-page__S002",
        "PUV-P0002-page__S001",
    ]
    by_call = {row["call_id"]: row for row in summary["boundary_corrections"]}
    assert by_call["PUV-B0001-P0002"]["converted"] is True
    assert by_call["PUV-B0002-P0003"]["converted"] is False

    variants = [
        json.loads(line)
        for line in (out / "variants.jsonl").read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    assert len(variants) == 1
    variant = variants[0]
    assert variant["variant_id"] == "VAR-PUV-B0001-P0002"
    assert variant["passage_id"] == "IC-B01-C001-U001"
    assert any("Q-30" in note and "PDF 1" in note and "PDF 2" in note for note in variant["notes"])
    _validate(variant, "variant.schema.json")

    attestations = [
        json.loads(line)
        for line in (out / "attestations.jsonl").read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    assert len(attestations) == 1
    assert attestations[0]["witness_id"] == "W-CELEST"
    assert any("Q-30" in note for note in attestations[0]["notes"])
    _validate(attestations[0], "attestation.schema.json")

    pending = [
        json.loads(line)
        for line in (out / "pending.jsonl").read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    assert len(pending) == 1
    assert pending[0]["boundary_id"] == "PUV-B0003-P0004"
    assert pending[0]["reason"] == "unresolved_missing_scan_pages"
    assert pending[0]["status"] == "pending_verification"
    assert pending[0]["pdf_page"] == 3
    assert pending[0]["right_pdf_page"] == 4
