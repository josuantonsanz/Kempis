import json
from pathlib import Path

from imitatio.validation.cross_audit import (
    build_book1_cross_audit,
    clean_hir_section_text,
    clean_pua_row_text,
    find_commentary_mentions,
    find_context_matches,
    levenshtein_distance,
    token_text,
    tokenize_comparison,
)


def _source(kind, ref_id, tokens, text, reading_id=None):
    return {
        "kind": kind,
        "ref_id": ref_id,
        "reading_id": reading_id,
        "tokens": tokens,
        "text": text,
    }


def test_tokenize_comparison_normalizes_joins_hyphens_and_ignores_noise():
    assert clean_hir_section_text("II. Doctrina Christi") == "Doctrina Christi"
    cleaned, dropped = clean_pua_row_text(
        "1 Hæc sunt verba.\nLIBER PRIMVS.  II  Caput III"
    )
    assert cleaned == "Hæc sunt verba."
    assert dropped == ["LIBER PRIMVS.  II  Caput III"]
    tokens, noise = tokenize_comparison(
        "Doctrína ejusᵃ omnes,a et IV confi-déntiam ⟨marca⟩",
        pua=True,
    )
    assert [token["token"] for token in tokens] == [
        "doctrina",
        "ejus",
        "omnes",
        "et",
        "confidentiam",
    ]
    assert noise["roman_marker"] == 1
    assert noise["footnote_marker"] == 1
    # La «a» preposicional no se descarta.
    tokens_a, _ = tokenize_comparison("a Deo", pua=True)
    assert [token["token"] for token in tokens_a] == ["a", "deo"]
    assert levenshtein_distance("contradictiones", "contradictores") == 2


def test_find_context_matches_requires_context_or_exact_reading():
    sources = [
        _source("reading", "VAR-1", ["doctrina", "christi", "omnes"], "Doctrina Christi omnes", "R1"),
        _source("reading", "VAR-2", ["spiritum", "ejus"], "spiritum ejus", "R2"),
        _source("base", "VAR-3", ["exterius"], "exterius"),
    ]
    hit = find_context_matches(sources, ["christi"], ["doctrina"], ["omnes"])
    assert [match["ref_id"] for match in hit] == ["VAR-1"]
    assert hit[0]["match_level"] == "context"
    # Una palabra de un solo token sin contexto no basta aunque aparezca.
    assert find_context_matches(sources, ["christi"], ["aliena"], ["verba"]) == []
    # Coincidencia exacta con una lectura/base completa: sí.
    exact = find_context_matches(sources, ["exterius"], [], [])
    assert [match["ref_id"] for match in exact] == ["VAR-3"]
    assert exact[0]["match_level"] == "exact_reading"
    # Un lado vacío no produce coincidencias.
    assert find_context_matches(sources, [], ["doctrina"], ["omnes"]) == []


def test_find_commentary_mentions_is_separate_and_conservative():
    commentary = _source(
        "commentary",
        "COM-1",
        token_text(
            "Entre les mots, valde pretiosum, et les mots, sed proh dolor, "
            "quelques manuscrits ont introduit la phrase suivante : Nunc "
            "sunt dies salutis, nunc tempus acceptable."
        ),
        "comentario",
    )
    hir_hits, pua_hits = find_commentary_mentions(
        [commentary],
        ["nunc", "sunt", "dies", "salutis", "nunc", "tempus", "acceptabile"],
        [],
        [],
        [],
        [],
        [],
    )
    assert pua_hits == []
    assert len(hir_hits) == 1
    assert hir_hits[0]["match_level"] == "partial_3gram"
    assert hir_hits[0]["phrase"] == ["nunc", "sunt", "dies"]

    both = _source(
        "commentary",
        "COM-2",
        token_text("on choisit entre contradictiones et contradictores"),
        "comentario",
    )
    hir_hits, pua_hits = find_commentary_mentions(
        [both],
        ["contradictiones"],
        ["contradictores"],
        [],
        [],
        [],
        [],
    )
    assert hir_hits[0]["match_level"] == "both_tokens"
    assert pua_hits[0]["ref_id"] == "COM-2"

    # Una mención incidental de una sola palabra no cuenta.
    incidental = _source(
        "commentary",
        "COM-3",
        token_text("juvarent se rapportant à omnia, ou bien juvaret à si scirem"),
        "comentario",
    )
    assert find_commentary_mentions(
        [incidental], ["scirem"], ["scientia"], [], [], [], []
    ) == ([], [])


def test_pua_footnote_marker_noise_detection():
    from imitatio.validation.cross_audit import _pua_footnote_marker_noise

    assert _pua_footnote_marker_noise(["facto"], ["factoa"])
    assert _pua_footnote_marker_noise(["deceptio"], ["deceptiob"])
    assert not _pua_footnote_marker_noise(["plures"], ["purae"])
    assert not _pua_footnote_marker_noise(["viam"], ["virium"])


def _write_json(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


def _write_jsonl(path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        "".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows),
        encoding="utf-8",
    )


def test_build_cross_audit_synthetic(tmp_path):
    _write_json(
        tmp_path / "manifests" / "page-maps" / "PUV.json",
        {"file_id": "PUV-F001", "pages": [{"pdf_page": 10, "chapters": [1]}]},
    )
    _write_json(
        tmp_path / "data" / "structured" / "book-01" / "fine" / "chapter-001.json",
        {
            "chapter": 1,
            "sections": [
                {
                    "passage_id": "IC-B01-C001-U001",
                    "hir_text": (
                        "I. Doctrina Christi omnes doctrinas præcellit⟨marca⟩\n"
                        "et qui spiritum haberet.\n"
                        "Seipsum amet."
                    ),
                    "hir_pages": [1],
                    "rows": [
                        {
                            "row_number": 1,
                            "pua": {
                                "seq": 1,
                                "verse": 1,
                                "text": "1 Doctrina ejus omnes doctrinas præcellitᵃ",
                                "pages": [10],
                            },
                        },
                        {
                            "row_number": 2,
                            "pua": {
                                "seq": 2,
                                "verse": 2,
                                "text": "2 et qui spiritum ejus haberet. se ipsum amet.",
                                "pages": [10],
                            },
                        },
                    ],
                }
            ],
        },
    )
    run_dir = tmp_path / "data" / "variants" / "book-01" / "run-test"
    _write_json(run_dir / "manifest.json", {"run_id": "run-test"})
    _write_jsonl(
        run_dir / "variants.jsonl",
        [
            {
                "variant_id": "VAR-PUV-TEST-1",
                "passage_id": "IC-B01-C001-U001",
                "base_reading": {"text": "Doctrina"},
                "readings": [
                    {"reading_id": "R1", "text": "Doctrina Christi"},
                    {"reading_id": "R2", "text": "Doctrina ejus"},
                ],
            }
        ],
    )
    _write_jsonl(run_dir / "attestations.jsonl", [])
    _write_jsonl(run_dir / "commentaries.jsonl", [])
    _write_jsonl(
        run_dir / "pending.jsonl",
        [
            {
                "call_id": "PUV-P0010-page__S002",
                "pdf_page": 10,
                "output": {
                    "lemma": "spiritum ejus",
                    "readings": [{"reading_id": "r1", "text": "spiritum ejus"}],
                },
            }
        ],
    )

    report = build_book1_cross_audit(tmp_path)
    counts = report["case_type_counts"]
    assert counts["puv_both_sides"] == 1
    assert counts["pending_puv_candidate"] == 1
    assert counts["ocr_join_split"] == 1
    assert report["coverage"]["cases_total"] == 3
    assert report["status"] == "machine_audit_needs_review"
    assert report["human_reviewed"] is False
    assert report["hypothesis"]["machine_status"] == "partial_not_confirmed"
    assert all(case["review_status"] == "needs_review" for case in report["cases"])
    assert all(case["human_reviewed"] is False for case in report["cases"])
    assert all(case["case_id"].startswith("XVAL-B01-") for case in report["cases"])

    both = next(case for case in report["cases"] if case["classification"] == "puv_both_sides")
    assert both["hir_tokens"] == ["christi"]
    assert both["pua_tokens"] == ["ejus"]
    assert both["puv_matches"]["hir"][0]["ref_id"] == "VAR-PUV-TEST-1"
    assert both["puv_matches"]["pua"][0]["reading_id"] == "R2"
    pending = next(case for case in report["cases"] if case["classification"] == "pending_puv_candidate")
    assert pending["pua_tokens"] == ["ejus"]
    assert pending["pending_matches"]["pua"][0]["ref_id"] == "PUV-P0010-page__S002"
    join = next(case for case in report["cases"] if case["classification"] == "ocr_join_split")
    assert join["hir_tokens"] == ["seipsum"]
    assert join["pua_tokens"] == ["se", "ipsum"]
