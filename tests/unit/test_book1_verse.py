import json

from imitatio.publication.book1_verse import (
    build_verse_data,
    render_verse_page,
    split_section_lines,
)


def _write_json(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


def _write_jsonl(path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        "".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows),
        encoding="utf-8",
    )


def test_split_section_lines_separates_printed_numbers_and_counts():
    section = {
        "passage_id": "IC-B01-C001-U001",
        "hir_text": "I. Qui sequitur me.\n5 si velimus:\n6 et ab omni.",
    }
    lines, next_line_no = split_section_lines(section, 1)
    assert next_line_no == 4
    assert [(line["line_no"], line["printed_no"], line["text"]) for line in lines] == [
        (1, None, "I. Qui sequitur me."),
        (2, 5, "si velimus:"),
        (3, 6, "et ab omni."),
    ]
    assert lines[1]["char_start"] == len("I. Qui sequitur me.\n")
    assert lines[1]["char_end"] == len("I. Qui sequitur me.\n5 si velimus:")
    assert lines[1]["raw_line"] == "5 si velimus:"


def _make_fixture(tmp_path):
    _write_json(
        tmp_path / "data" / "structured" / "book-01" / "chapters" / "chapter-001.json",
        {
            "chapter": 1,
            "hir_title": "De imitatione <b>Christi</b>.",
        },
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
                        "5 et qui spiritum haberet.\n"
                        "6 Seipsum amet."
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
                    {
                        "reading_id": "R1",
                        "text": "Doctrina ejus",
                        "witness_ids_explicit": ["W-ADV"],
                    },
                    {
                        "reading_id": "R2",
                        "text": "Doctrina",
                        "witness_ids_explicit": ["W-ADV"],
                    },
                ],
            }
        ],
    )
    _write_jsonl(run_dir / "attestations.jsonl", [])
    _write_jsonl(run_dir / "commentaries.jsonl", [])
    _write_jsonl(run_dir / "pending.jsonl", [])


def test_build_and_render_verse_page_synthetic(tmp_path):
    _make_fixture(tmp_path)
    data = build_verse_data(tmp_path)
    assert data["status"] == "machine_prepared_pending_review"
    assert data["human_reviewed"] is False
    assert data["totals"]["chapters"] == 1
    assert data["totals"]["stanzas"] == 1
    assert data["totals"]["lines"] == 3
    assert data["totals"]["aron_notes"] == 2
    assert data["totals"]["adv_notes"] == 1

    chapter = data["chapters"][0]
    lines = chapter["stanzas"][0]["lines"]
    assert [line["line_no"] for line in lines] == [1, 2, 3]
    assert [line["printed_no"] for line in lines] == [None, 5, 6]
    assert lines[1]["text"] == "et qui spiritum haberet."
    assert lines[1]["notes"]["aron"] == [
        {
            "kind": "add",
            "reading": "ejus",
            "omitted": None,
            "hir": "",
            "pua": "ejus",
        }
    ]
    assert lines[0]["notes"]["aron"][0]["kind"] == "replace"
    assert lines[0]["notes"]["aron"][0]["reading"] == "ejus"
    assert lines[0]["notes"]["adv"][0]["reading"] == "Doctrina ejus"
    assert lines[0]["notes"]["adv"][0]["anchor"] == "hir_exact"
    # La unión seipsum/se ipsum no genera nota de Aronensis.
    assert all(not line["notes"]["aron"] for line in lines[2:])

    html = render_verse_page(data)
    assert 'id="cap-1"' in html
    assert 'data-printed-line="5"' in html
    assert "Aron." in html and "Adv." in html
    assert "Doctrina ejus" in html
    assert "&lt;b&gt;Christi&lt;/b&gt;" in html
    assert "sin revisión humana" in html
    assert "human_reviewed: false" in html
