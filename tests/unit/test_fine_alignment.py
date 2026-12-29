from imitatio.alignment.fine import align_section_to_verses, tokenize_with_spans


def test_tokenize_with_spans_skips_hirsche_mark_and_ignores_diacritics():
    text = "Hæc sunt verba⟨marca⟩ Christi, quæ præcellit."
    tokens = tokenize_with_spans(text)
    assert [t["token"] for t in tokens] == [
        "haec",
        "sunt",
        "verba",
        "christi",
        "quae",
        "praecellit",
    ]
    for token in tokens:
        assert text[token["start"]:token["end"]].lower().startswith(
            token["raw"][0].lower()
        )


def test_align_section_to_verses_preserves_hir_text_and_projects_divisions():
    hir_text = (
        "I. Qui sequitur me non ambulat in tenebris:\n"
        "dicit Dominus.\n"
        "Hæc sunt verba Christi quibus admonemur:\n"
        "et ab omni cæcitate cordis liberari.\n"
    )
    pua = [
        {
            "seq": 1,
            "verse": 1,
            "section_marker": "I",
            "text": "I 1 Ut sequitur me non ambulat in tenebris, dicit Dominus.",
            "pages": [73],
        },
        {
            "seq": 2,
            "verse": 2,
            "section_marker": None,
            "text": "2 Hæc sunt verba Christi quibus admonemur, et ab omni cæcitate cordis liberari.",
            "pages": [73],
        },
    ]
    result = align_section_to_verses(
        hir_text,
        pua,
        passage_id="IC-B01-C001-U001",
        section_marker="I",
        hir_pages=[58],
    )
    assert result["concat_matches_original"] is True
    assert len(result["rows"]) == 2
    assert "".join(row["hir_text"] for row in result["rows"]) == hir_text
    first, second = result["rows"]
    assert first["fine_id"] == "IC-B01-C001-U001-F001"
    assert "Qui sequitur" in first["hir_text"]
    assert second["fine_id"] == "IC-B01-C001-U001-F002"
    assert "Hæc sunt verba" in second["hir_text"]
    assert first["pua"]["verse"] == 1 and second["pua"]["verse"] == 2
    assert first["similarity"] > 0.5
    assert result["status"] == "machine_prepared_pending_review"
    assert result["human_reviewed"] is False


def test_align_section_to_verses_handles_empty_hir_row():
    result = align_section_to_verses(
        "I. Vnum verbum.",
        [
            {"seq": 1, "verse": 1, "text": "1 Vnum verbum.", "pages": [1]},
            {"seq": 2, "verse": 2, "text": "2 Alia verba prorsus absentia.", "pages": [1]},
        ],
        passage_id="IC-B01-C001-U001",
        section_marker="I",
    )
    assert result["concat_matches_original"] is True
    assert len(result["rows"]) == 2
    assert result["rows"][1]["empty_hir"] is True
    assert result["rows"][1]["hir_text"] == ""
