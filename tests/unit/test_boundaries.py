from imitatio.extraction.boundaries import (
    classify_page_boundary,
    is_unit_marker,
    merge_boundary_components,
    merge_boundary_text,
)


def _seg(text, kind):
    return {"raw_text": text, "kind": kind}


def test_classify_not_split_when_left_closes_and_right_starts_new_unit():
    result = classify_page_boundary(
        _seg("Prima unitas explicit.", "variant_unit"),
        _seg("2) Alia unitas incipit.", "variant_unit"),
        {"printed_page": "10"},
        {"printed_page": "11"},
    )
    assert result.decision == "not_split"
    assert result.split_kind is None


def test_classify_split_variant_across_hyphen():
    result = classify_page_boundary(
        _seg("21) sequentes suam sensualita-", "variant_unit"),
        _seg("tem = suam sequentes sensualitatem, m1.", "variant_unit"),
        {"printed_page": "10"},
        {"printed_page": "11"},
    )
    assert result.decision == "reprocess"
    assert result.split_kind == "split_variant"
    assert result.merge_rule == "edr005_hyphen_join"
    assert "left_ends_hyphen" in result.flags


def test_classify_split_commentary_lowercase_continuation():
    result = classify_page_boundary(
        _seg("Habituellement, les textes du L. I se partagent de la maniere", "commentary"),
        _seg("suivante Fl et GHK.", "commentary"),
        {"printed_page": "70"},
        {"printed_page": "71"},
    )
    assert result.decision == "reprocess"
    assert result.split_kind == "split_commentary"
    assert result.merge_rule == "line_join"
    assert "right_starts_lowercase" in result.flags


def test_classify_printed_page_gap_is_unresolved_missing_scan_pages():
    result = classify_page_boundary(
        _seg("Tous les manuscrits et toutes les editions, sauf le C. Gerard.,", "commentary"),
        _seg("18) suae sanctae institutionis = suae institutionis, b1.", "variant_unit"),
        {"printed_page": "130"},
        {"printed_page": "132"},
    )
    assert result.decision == "unresolved_missing_scan_pages"
    assert "printed_page_gap" in result.flags
    assert "131" in result.reasons[0]


def test_classify_separate_explicit_entries():
    result = classify_page_boundary(
        _seg("d2 Explicit liber primus de I. C.", "variant_unit"),
        _seg("d3 Explicit liber primus de l. C.\ne1 Explicit liber primus.", "variant_unit"),
        {"printed_page": "177"},
        {"printed_page": "178"},
    )
    assert result.decision == "separate_entries"
    assert "explicit_entry_list" in result.flags


def test_merge_boundary_text_rules():
    hyphen = merge_boundary_text(
        "juxta verba immediate praeceden-",
        "tia in titulo capitis",
    )
    assert hyphen["rule"] == "edr005_hyphen_join"
    assert hyphen["text"] == "juxta verba immediate praecedentia in titulo capitis"

    line = merge_boundary_text("frase partida", "y continuacion")
    assert line["rule"] == "line_join"
    assert line["text"] == "frase partida\ny continuacion"


def test_merge_boundary_components_preserves_order_and_rules():
    merged = merge_boundary_components(
        [
            {"raw_text": "primer fragmento-"},
            {"raw_text": "unido y continua"},
            {"raw_text": "hasta el final."},
        ]
    )
    assert merged["text"] == "primer fragmentounido y continua\nhasta el final."
    assert merged["merge_rules"] == ["edr005_hyphen_join", "line_join"]
    assert len(merged["steps"]) == 2


def test_is_unit_marker():
    assert is_unit_marker("21) quælibet res")
    assert is_unit_marker("\u2014 aliquando habeamus")
    assert not is_unit_marker("quoties inter homines fui")


def test_audit_sorts_by_printed_page_and_records_scan_order_anomaly(tmp_path):
    import json
    import sys
    from pathlib import Path

    root = Path(__file__).resolve().parents[2]
    scripts = str(root / "scripts")
    if scripts not in sys.path:
        sys.path.insert(0, scripts)
    from audit_puv_page_boundaries import audit

    page_map = tmp_path / "manifests" / "page-maps" / "PUV.json"
    page_map.parent.mkdir(parents=True)
    page_map.write_text(
        json.dumps(
            {
                "pages": [
                    {"pdf_page": 278, "printed_page": "130", "page_type": "apparatus"},
                    {"pdf_page": 279, "printed_page": "133", "page_type": "apparatus"},
                    {"pdf_page": 280, "printed_page": "132", "page_type": "apparatus"},
                ]
            }
        ),
        encoding="utf-8",
    )
    seg_dir = (
        tmp_path
        / "data"
        / "ocr-experiments"
        / "puv-book1-variants-20261229-b1"
        / "segments"
    )
    seg_dir.mkdir(parents=True)
    for pdf_page, text in (
        (278, "Prima unitas explicit."),
        (280, "2) Alia unitas incipit."),
        (279, "3) Tertia unitas explicit."),
    ):
        (seg_dir / f"PUV-P{pdf_page:04d}-page.json").write_text(
            json.dumps(
                {
                    "chunk_id": f"PUV-P{pdf_page:04d}-page",
                    "segments": [
                        {
                            "segment_id": "S001",
                            "kind": "variant_unit",
                            "raw_text": text,
                        }
                    ],
                }
            ),
            encoding="utf-8",
        )
    report = audit(tmp_path, "ocr-test")
    assert report["logical_page_order"] == [278, 280, 279]
    assert [b["left_pdf_page"] for b in report["boundaries"]] == [278, 280]
    assert len(report["scan_order_anomalies"]) == 2
    assert report["boundaries"][0]["decision"] == "unresolved_missing_scan_pages"
    assert report["boundaries"][0]["flags"] == ["printed_page_gap"]
    assert report["boundaries"][1]["decision"] == "not_split"


def test_audit_page_map_filters_by_book_and_names_report(tmp_path):
    import json
    import sys
    from pathlib import Path

    root = Path(__file__).resolve().parents[2]
    scripts = str(root / "scripts")
    if scripts not in sys.path:
        sys.path.insert(0, scripts)
    from audit_puv_page_boundaries import audit_filename, page_map

    page_map_path = tmp_path / "manifests" / "page-maps" / "PUV.json"
    page_map_path.parent.mkdir(parents=True)
    page_map_path.write_text(
        json.dumps(
            {
                "pages": [
                    {"pdf_page": 278, "printed_page": "130", "page_type": "apparatus", "book": 1},
                    {"pdf_page": 359, "printed_page": "182", "page_type": "apparatus", "book": 2},
                    {"pdf_page": 360, "printed_page": "183", "page_type": "apparatus", "book": 2, "is_duplicate": True},
                ]
            }
        ),
        encoding="utf-8",
    )
    assert [p["pdf_page"] for p in page_map(tmp_path, 1)] == [278]
    assert [p["pdf_page"] for p in page_map(tmp_path, 2)] == [359]
    assert audit_filename(1) == "puv-book1-page-boundaries.json"
    assert audit_filename(2) == "puv-book-02-page-boundaries.json"


def test_audit_page_order_handles_missing_and_duplicate_printed_pages(tmp_path):
    import json
    import sys
    from pathlib import Path

    root = Path(__file__).resolve().parents[2]
    scripts = str(root / "scripts")
    if scripts not in sys.path:
        sys.path.insert(0, scripts)
    from audit_puv_page_boundaries import page_map

    page_map_path = tmp_path / "manifests" / "page-maps" / "PUV.json"
    page_map_path.parent.mkdir(parents=True)
    page_map_path.write_text(
        json.dumps(
            {
                "pages": [
                    {"pdf_page": 375, "printed_page": "185", "page_type": "apparatus", "book": 2},
                    {"pdf_page": 376, "printed_page": None, "page_type": "apparatus", "book": 2},
                    {"pdf_page": 377, "printed_page": "187", "page_type": "apparatus", "book": 2},
                    {"pdf_page": 410, "printed_page": "200", "page_type": "apparatus", "book": 2},
                    {"pdf_page": 418, "printed_page": "208", "page_type": "apparatus", "book": 2},
                    {"pdf_page": 419, "printed_page": "200", "page_type": "apparatus", "book": 2},
                    {"pdf_page": 420, "printed_page": "210", "page_type": "apparatus", "book": 2},
                ]
            }
        ),
        encoding="utf-8",
    )
    assert [p["pdf_page"] for p in page_map(tmp_path, 2)] == [
        375,
        376,
        377,
        410,
        418,
        419,
        420,
    ]
