from pathlib import Path
import json

from imitatio.alignment.apparatus import (
    build_pua_verse_index,
    build_puyol_verse_chunks,
    parse_pua_marker,
    resolve_puv_apparatus,
)


def _write_json(path: Path, data) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


def _write_jsonl(path: Path, rows) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        "".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows),
        encoding="utf-8",
    )


def test_parse_pua_marker_handles_glued_markers_and_missing_numbers():
    assert parse_pua_marker("V¹⁵ Si omni anno") == ("V", 15)
    assert parse_pua_marker("VI²⁹ Tunc plus") == ("VI", 29)
    assert parse_pua_marker("V21 Quam felix") == ("V", 21)
    assert parse_pua_marker("III¹⁰ Qui veram") == ("III", 10)
    assert parse_pua_marker("I Nómnibus rebus") == ("I", None)
    assert parse_pua_marker("III § Quid aliud") == ("III", None)
    assert parse_pua_marker("IIIº Antiqua consuetudo") == ("III", None)
    assert parse_pua_marker("10 Si scires") == (None, 10)
    assert parse_pua_marker("²⁶ Quidam vero") == (None, 26)


def test_build_puyol_verse_chunks_splits_glued_and_infers_missing_numbers():
    fragments = [
        {
            "seq": 1,
            "text": "I Nómnibus rebus réspice finem.\n2 O miserime peccator.",
            "pdf_pages": [147, 148],
            "aligned_passage_id": "IC-B01-C024-U001",
        },
        {
            "seq": 2,
            "text": (
                "28 Tunc amplius.\n"
                "VI²⁹ Tunc plus lætificábit.\n"
                "30 Tunc plus ponderábit."
            ),
            "pdf_pages": [151],
            "aligned_passage_id": "IC-B01-C024-U002",
        },
    ]
    chunks = build_puyol_verse_chunks(fragments)
    assert [chunk["verse"] for chunk in chunks] == [1, 2, 28, 29, 30]
    assert chunks[0]["visible_verse"] is None
    assert chunks[0]["inferred"] is True
    assert chunks[0]["inferred_reason"] == "sin_numero_visible"
    assert chunks[1]["inferred"] is False
    assert chunks[3]["visible_verse"] == 29
    assert chunks[3]["inferred"] is False
    assert chunks[3]["text"].startswith("VI²⁹ Tunc plus")
    assert chunks[3]["aligned_passage_id"] == "IC-B01-C024-U002"
    assert chunks[0]["fragment_id"] is None


def test_build_pua_verse_index_assigns_fragment_ids_and_passages(tmp_path):
    _write_jsonl(
        tmp_path / "data" / "structured" / "book-01" / "fragments" / "PUA" / "chapter-024.jsonl",
        [
            {
                "seq": 1,
                "verse": None,
                "section_marker": "I",
                "pdf_pages": [147],
                "aligned_passage_id": "IC-B01-C024-U001",
                "text": "I Nómnibus rebus.",
            },
            {
                "seq": 2,
                "verse": 2,
                "section_marker": None,
                "pdf_pages": [148],
                "aligned_passage_id": "IC-B01-C024-U001",
                "text": "2 O miserime.",
            },
        ],
    )
    _write_json(
        tmp_path / "data" / "structured" / "book-01" / "chapters" / "chapter-024.json",
        {"chapter": 24, "pua_title": "DE JUDICIO ET PŒNIS PECCATORUM."},
    )
    index = build_pua_verse_index(tmp_path, 24)
    assert index["title"] == "DE JUDICIO ET PŒNIS PECCATORUM."
    assert index["by_verse"][1]["fragment_id"] == "PUA:IC-B01-C024-S001"
    assert index["by_verse"][1]["inferred"] is True
    assert index["verse_to_passages"][1] == {"IC-B01-C024-U001"}
    assert index["by_verse"][2]["text"] == "2 O miserime."


def test_resolve_puv_apparatus_handles_chapter_boundary_title_and_continuations(tmp_path):
    page_text = (
        "3) iudicem = iudicem, a1.\n"
        "CAP. II.\n"
        "Titre) De exemplo = de exemplo, a1.\n"
        "— titulo = titulus, a1.\n"
        "— In omnibus = in omnibus, a1.\n"
        "1) iudicem = iudicem, a1.\n"
        "— iudicem = iudicem, a1.\n"
        "2) omnia = omnia, a1."
    )
    lines = page_text.splitlines()
    artifact_rel = "data/ocr-runs/ocr-test/pages/PUV-P0001.json"
    _write_json(
        tmp_path / artifact_rel,
        {"reading_text": page_text, "transcription_id": "TR-P0001"},
    )
    _write_json(
        tmp_path / "data" / "ocr-runs" / "ocr-test" / "run.json",
        {"pages": [{"source_id": "PUV", "pdf_page": 1, "artifact": artifact_rel}]},
    )
    _write_json(
        tmp_path / "manifests" / "page-maps" / "PUV.json",
        {
            "file_id": "PUV-F001",
            "pages": [
                {
                    "pdf_page": 1,
                    "printed_page": "10",
                    "chapters": [1, 2],
                    "page_type": "apparatus",
                }
            ],
        },
    )
    base = tmp_path / "data" / "structured" / "book-01"
    _write_jsonl(
        base / "fragments" / "HIR" / "chapter-001.jsonl",
        [{"passage_id": "IC-B01-C001-U001", "base_text": "Iudicem."}],
    )
    _write_jsonl(
        base / "fragments" / "HIR" / "chapter-002.jsonl",
        [{"passage_id": "IC-B01-C002-U001", "base_text": "In omnibus iudicem. Omnia."}],
    )
    _write_jsonl(
        base / "fragments" / "PUA" / "chapter-001.jsonl",
        [
            {
                "seq": 1,
                "verse": 3,
                "pdf_pages": [73],
                "aligned_passage_id": "IC-B01-C001-U001",
                "text": "3 Iudicem.",
            }
        ],
    )
    _write_jsonl(
        base / "fragments" / "PUA" / "chapter-002.jsonl",
        [
            {
                "seq": 1,
                "verse": 1,
                "pdf_pages": [73],
                "aligned_passage_id": "IC-B01-C002-U001",
                "text": "1 In omnibus iudicem.",
            },
            {
                "seq": 2,
                "verse": 2,
                "pdf_pages": [73],
                "aligned_passage_id": "IC-B01-C002-U001",
                "text": "2 Omnia.",
            },
        ],
    )
    _write_json(
        base / "chapters" / "chapter-001.json",
        {"chapter": 1, "pua_title": "DE IUDICE."},
    )
    _write_json(
        base / "chapters" / "chapter-002.json",
        {"chapter": 2, "pua_title": "DE EXEMPLO."},
    )
    variants_dir = tmp_path / "data" / "ocr-experiments" / "run-test" / "variants"
    variant_lines = [line for line in lines if not line.startswith("CAP.")]
    for index, line in enumerate(variant_lines, 1):
        marker = line.split(" ", 1)[0] if line.split(" ", 1)[0] in {"—", "Titre)"} else line.split(" ", 1)[0].rstrip(")")
        lemma = line.split("=", 1)[0].strip()
        for prefix in ("3) ", "1) ", "2) ", "Titre) "):
            if lemma.startswith(prefix):
                lemma = lemma[len(prefix):].strip()
        if lemma.startswith("— "):
            lemma = lemma[2:].strip()
        output = {
            "segment_id": f"S{index:03d}",
            "kind": "variant_entry",
            "chapter_marker": "1,2",
            "local_marker": marker if marker in {"—", "Titre)"} else marker + ")",
            "lemma": lemma,
            "lemma_kind": "heading" if marker == "Titre)" else "base_reading",
            "readings": [{"reading_id": "r1", "text": "lectura", "kind": "variant"}],
            "categories": ["LEX"],
            "commentary": None,
            "commentary_kind": "none",
            "cross_references": [],
            "source_span": line,
            "certainty": "high",
            "notes": [],
        }
        _write_json(variants_dir / f"PUV-P0001-page__S{index:03d}.json", output)

    references = resolve_puv_apparatus(
        tmp_path, ["run-test"], ocr_run="ocr-test"
    )
    first = references["PUV-P0001-page__S001"]
    assert first["chapter"] == 1
    assert first["kind"] == "verse"
    assert first["verse"] == 3
    assert first["passage_id"] == "IC-B01-C001-U001"
    title = references["PUV-P0001-page__S002"]
    assert title["chapter"] == 2
    assert title["kind"] == "title"
    assert title["passage_id"] == "IC-B01-C002-U001"
    title_cont = references["PUV-P0001-page__S003"]
    assert title_cont["kind"] == "title"
    assert title_cont["resolution"] == "continuacion_titulo"
    verse_from_title = references["PUV-P0001-page__S004"]
    assert verse_from_title["kind"] == "verse"
    assert verse_from_title["verse"] == 1
    assert verse_from_title["inferred"] is True
    assert verse_from_title["resolution"] == "continuacion_titulo_es_versiculo_1"
    assert references["PUV-P0001-page__S005"]["verse"] == 1
    dash = references["PUV-P0001-page__S006"]
    assert dash["verse"] == 1
    assert dash["inferred"] is True
    assert dash["resolution"] == "guion_continuacion"
    assert references["PUV-P0001-page__S007"]["verse"] == 2
    assert first["order"] == 0
    assert [
        references[f"PUV-P0001-page__S{i:03d}"]["order"] for i in range(2, 8)
    ] == list(range(6))
