import json
import shutil
import threading
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from PIL import Image

from imitatio.review.server import make_server
from imitatio.review.workbench import (
    build_workbench_chapter,
    events_path,
    list_witness_catalog,
    record_workbench_event,
)

ROOT = Path(__file__).resolve().parents[2]


def _write_json(path: Path, data) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


def _write_jsonl(path: Path, rows) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        "".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows),
        encoding="utf-8",
    )


def _make_workbench_project(root: Path) -> None:
    (root / "config").mkdir(parents=True, exist_ok=True)
    shutil.copy2(ROOT / "config" / "witnesses.yaml", root / "config" / "witnesses.yaml")
    base = root / "data" / "structured" / "book-01"
    _write_json(
        base / "chapters" / "chapter-001.json",
        {
            "chapter": 1,
            "hir_title": "De imitatione Christi.",
            "pua_title": "DE IMITATIONE CHRISTI.",
            "hir_fragment_count": 1,
            "pua_fragment_count": 2,
            "hir_apparatus": [
                {"kind": "hir_critical_note", "pdf_page": 60, "text": "Confer ad v. 1"}
            ],
            "hir_notes": ["mecánico"],
            "pua_notes": ["mecánico"],
            "status": "machine_prepared_pending_review",
            "human_reviewed": False,
        },
    )
    _write_jsonl(
        base / "fragments" / "HIR" / "chapter-001.jsonl",
        [
            {
                "passage_id": "IC-B01-C001-U001",
                "work": "IC",
                "book": 1,
                "chapter": 1,
                "unit": 1,
                "rhythm_member": None,
                "language": "la",
                "base_text": "I. Qui sequitur me non ambulat in tenebris.",
                "source_ref": {
                    "source_id": "HIR",
                    "file_id": "HIR-F001",
                    "pdf_page": 58,
                    "transcription_id": "T1",
                    "char_start": None,
                    "char_end": None,
                    "line_id": None,
                },
                "notes": ["machine_prepared_pending_review", "section_marker=I"],
            }
        ],
    )
    _write_jsonl(
        base / "fragments" / "PUA" / "chapter-001.jsonl",
        [
            {
                "record_type": "pua_fragment",
                "source_id": "PUA",
                "file_id": "PUA-F001",
                "book": 1,
                "chapter": 1,
                "seq": 1,
                "verse": 1,
                "section_marker": "I",
                "text": "I 1 Ut sequitur me non ambulat in tenebris.",
                "pdf_pages": [73],
                "aligned_passage_id": "IC-B01-C001-U001",
                "review_status": "machine_prepared_pending_review",
                "human_reviewed": False,
            },
            {
                "record_type": "pua_fragment",
                "source_id": "PUA",
                "file_id": "PUA-F001",
                "book": 1,
                "chapter": 1,
                "seq": 2,
                "verse": 2,
                "section_marker": None,
                "text": "2 Hæc sunt verba Christi.",
                "pdf_pages": [73],
                "aligned_passage_id": "IC-B01-C001-U001",
                "review_status": "machine_prepared_pending_review",
                "human_reviewed": False,
            },
        ],
    )
    _write_json(
        base / "concordance" / "chapter-001.json",
        {
            "chapter": 1,
            "hir_title": "De imitatione Christi.",
            "pua_title": "DE IMITATIONE CHRISTI.",
            "status": "machine_prepared_pending_review",
            "human_reviewed": False,
            "matches": [
                {
                    "passage_id": "IC-B01-C001-U001",
                    "hir_fragment_seq": 1,
                    "hir_pages": [58],
                    "pua_fragment_seqs": [1, 2],
                    "pua_verses": [1, 2],
                    "similarity": 0.9,
                    "relation": "one_to_many",
                }
            ],
        },
    )
    for source, page in (("HIR", 58), ("PUA", 73), ("PUV", 158)):
        image_dir = root / "data" / "images" / source / "300dpi"
        image_dir.mkdir(parents=True, exist_ok=True)
        Image.new("RGB", (40, 60), "white").save(image_dir / f"page-{page:04d}.png")

    run_dir = root / "data" / "variants" / "book-01" / "run-test"
    _write_json(run_dir / "manifest.json", {"run_id": "run-test"})
    _write_jsonl(
        run_dir / "variants.jsonl",
        [
            {
                "variant_id": "VAR-PUV-TEST-1",
                "passage_id": "IC-B01-C001-U001",
                "source_id": "PUV",
                "apparatus_locator": {
                    "source_id": "PUV",
                    "pdf_page": 158,
                    "printed_page": "70",
                    "entry_number": "1)",
                    "transcription_id": "T1",
                    "char_start": 0,
                    "char_end": 10,
                },
                "base_reading": {"text": "Qui sequitur", "edition": "HIR"},
                "categories": ["LEX"],
                "readings": [
                    {
                        "reading_id": "RD-T-1",
                        "text": "Ut sequitur",
                        "attestation_ids": ["ATT-T-1"],
                        "witness_ids_explicit": ["W-ARON"],
                    },
                    {
                        "reading_id": "RD-T-2",
                        "text": "Qui sequitur",
                        "attestation_ids": [],
                        "witness_ids_explicit": [],
                    },
                ],
                "commentary_ids": [],
                "cross_references": [],
                "discrepancy_ids": [],
                "review_status": "needs_review",
                "notes": ["nota de prueba"],
            }
        ],
    )
    _write_jsonl(
        run_dir / "attestations.jsonl",
        [
            {
                "attestation_id": "ATT-T-1",
                "reading_id": "RD-T-1",
                "witness_id": "W-ARON",
                "siglum": "a1",
                "attribution_type": "explicit",
                "presence": "present",
                "evidence_type": "editorial_report",
                "review_status": "needs_review",
            }
        ],
    )
    _write_jsonl(run_dir / "commentaries.jsonl", [])
    _write_jsonl(run_dir / "pending.jsonl", [])


def test_build_workbench_chapter_base(tmp_path):
    _make_workbench_project(tmp_path)
    chapter = build_workbench_chapter(tmp_path, 1)
    assert chapter is not None
    assert chapter["chapter"] == 1
    assert chapter["prefix"] == "IC-B01-C001"
    assert chapter["editing"]["working_layer"] is True
    assert chapter["editing"]["events_count"] == 0
    assert chapter["counts"] == {
        "hir_fragments": 1,
        "pua_fragments": 2,
        "notes": 1,
        "variants": 1,
        "edited": 0,
    }
    hir = chapter["hir_fragments"][0]
    assert hir["id"] == "HIR:IC-B01-C001-U001"
    assert hir["text"].startswith("Qui sequitur")
    assert hir["raw_text"].startswith("I. Qui sequitur")
    assert hir["role"] == "main_text"
    assert hir["page_links"] == [
        {"pdf_page": 58, "image_url": "/media/page/HIR/58"}
    ]
    pua = chapter["pua_fragments"][0]
    assert pua["id"] == "PUA:IC-B01-C001-S001"
    assert pua["text"].startswith("Ut sequitur")
    assert pua["raw_text"].startswith("I 1 Ut sequitur")
    assert pua["page_links"] == [
        {"pdf_page": 73, "image_url": "/media/page/PUA/73"}
    ]
    note = chapter["notes"][0]
    assert note["id"] == "NOTE:HIR:IC-B01-C001-A01"
    assert note["role"] == "note"
    variant = chapter["variants"][0]
    assert variant["variant_id"] == "VAR-PUV-TEST-1"
    assert variant["base_text"] == "Qui sequitur"
    assert variant["readings"][0]["attribution_labels"] == ["a1"]
    assert variant["page_links"] == [
        {"pdf_page": 158, "image_url": "/media/page/PUV/158"}
    ]
    assert build_workbench_chapter(tmp_path, 99) is None


def test_workbench_events_apply_and_restore_without_touching_originals(tmp_path):
    _make_workbench_project(tmp_path)
    original_hir = (
        tmp_path / "data" / "structured" / "book-01" / "fragments" / "HIR" / "chapter-001.jsonl"
    ).read_bytes()
    original_variant = (
        tmp_path / "data" / "variants" / "book-01" / "run-test" / "variants.jsonl"
    ).read_bytes()

    record_workbench_event(
        tmp_path,
        {
            "chapter": 1,
            "target_type": "fragment",
            "target_id": "HIR:IC-B01-C001-U001",
            "action": "set_text",
            "value": "Texto corregido.",
        },
    )
    record_workbench_event(
        tmp_path,
        {
            "chapter": 1,
            "target_type": "fragment",
            "target_id": "HIR:IC-B01-C001-U001",
            "action": "set_role",
            "value": "page_number",
        },
    )
    record_workbench_event(
        tmp_path,
        {
            "chapter": 1,
            "target_type": "order",
            "target_id": "pua:IC-B01-C001",
            "action": "reorder",
            "value": ["PUA:IC-B01-C001-S002", "PUA:IC-B01-C001-S001"],
        },
    )
    record_workbench_event(
        tmp_path,
        {
            "chapter": 1,
            "target_type": "variant",
            "target_id": "VAR-PUV-TEST-1",
            "action": "set_field",
            "field": "base_text",
            "value": "Nuevo lema",
        },
    )
    record_workbench_event(
        tmp_path,
        {
            "chapter": 1,
            "target_type": "variant",
            "target_id": "VAR-PUV-TEST-1",
            "action": "set_field",
            "field": "reading:RD-T-1",
            "value": "Nueva lectura",
        },
    )
    record_workbench_event(
        tmp_path,
        {
            "chapter": 1,
            "target_type": "variant",
            "target_id": "VAR-PUV-TEST-1",
            "action": "set_review_status",
            "value": "human_reviewed",
        },
    )

    chapter = build_workbench_chapter(tmp_path, 1)
    assert chapter["editing"]["events_count"] == 6
    hir = chapter["hir_fragments"][0]
    assert hir["text"] == "Texto corregido."
    assert hir["original_text"].startswith("Qui sequitur")
    assert hir["role"] == "page_number"
    assert hir["is_main_text"] is False
    assert hir["edited"] is True
    assert [item["seq"] for item in chapter["pua_fragments"]] == [2, 1]
    variant = chapter["variants"][0]
    assert variant["base_text"] == "Nuevo lema"
    assert variant["original_base_text"] == "Qui sequitur"
    assert variant["readings"][0]["text"] == "Nueva lectura"
    assert variant["readings"][0]["original_text"] == "Ut sequitur"
    assert variant["readings"][0]["edited"] is True
    assert "base_text" in variant["edited_fields"]
    assert "reading:RD-T-1" in variant["edited_fields"]
    assert variant["review_status"] == "human_reviewed"
    assert variant["original_review_status"] == "needs_review"
    assert events_path(tmp_path).is_file()

    # Originales intactos.
    assert (
        tmp_path / "data" / "structured" / "book-01" / "fragments" / "HIR" / "chapter-001.jsonl"
    ).read_bytes() == original_hir
    assert (
        tmp_path / "data" / "variants" / "book-01" / "run-test" / "variants.jsonl"
    ).read_bytes() == original_variant

    record_workbench_event(
        tmp_path,
        {
            "chapter": 1,
            "target_type": "fragment",
            "target_id": "HIR:IC-B01-C001-U001",
            "action": "restore",
        },
    )
    record_workbench_event(
        tmp_path,
        {
            "chapter": 1,
            "target_type": "variant",
            "target_id": "VAR-PUV-TEST-1",
            "action": "restore",
        },
    )
    restored = build_workbench_chapter(tmp_path, 1)
    hir = restored["hir_fragments"][0]
    assert hir["text"].startswith("Qui sequitur")
    assert hir["role"] == "main_text"
    assert hir["edited"] is False
    variant = restored["variants"][0]
    assert variant["base_text"] == "Qui sequitur"
    assert variant["readings"][0]["text"] == "Ut sequitur"
    assert variant["review_status"] == "needs_review"
    assert variant["edited"] is False

    # Validación de eventos inválidos.
    for payload in (
        {"chapter": 1, "target_type": "fragment", "target_id": "NOEXISTE", "action": "set_text", "value": "x"},
        {"chapter": 1, "target_type": "fragment", "target_id": "HIR:IC-B01-C001-U001", "action": "set_role", "value": "inventado"},
        {"chapter": 1, "target_type": "order", "target_id": "hir:IC-B01-C001", "action": "reorder", "value": ["OTRO"]},
    ):
        try:
            record_workbench_event(tmp_path, payload)
        except ValueError:
            pass
        else:
            raise AssertionError("Evento inválido aceptado: " + repr(payload))


def test_workbench_witnesses_catalog_and_editing(tmp_path):
    _make_workbench_project(tmp_path)
    catalog = list_witness_catalog(tmp_path)
    assert len(catalog) >= 60
    assert any(item["witness_id"] == "W-ADV" and item["siglum"] == "c1" for item in catalog)
    by_id = {item["witness_id"]: item for item in catalog}
    aron = by_id["W-ARON"]
    assert aron["library"] == "Bibl. Roy. de Turin"
    assert aron["books_sequence"] == [1, 2, 3, 4]
    assert "Manuscrito." in aron["brief_description"]
    assert "Bibl. Roy. de Turin" in aron["brief_description"]
    assert "libros I, II, III y IV" in aron["brief_description"]
    assert "Pendiente de verificación humana." in aron["brief_description"]
    kemp = by_id["W-KEMP"]
    assert "5855-5861" in kemp["brief_description"]
    assert "I, II, IV y III (en ese orden)" in kemp["brief_description"]
    parc2 = by_id["W-PARC2"]
    assert "Testigo sin descripción localizada." in parc2["brief_description"]
    assert "Posible Parcensis 2" in parc2["brief_description"]
    assert "Extraído de PUV" not in parc2["brief_description"]
    chapter = build_workbench_chapter(tmp_path, 1)
    reading = chapter["variants"][0]["readings"][0]
    assert reading["witness_ids_explicit"] == ["W-ARON"]
    assert reading["original_witness_ids_explicit"] == ["W-ARON"]
    assert reading["attribution_labels"] == ["a1"]

    record_workbench_event(
        tmp_path,
        {
            "chapter": 1,
            "target_type": "variant",
            "target_id": "VAR-PUV-TEST-1",
            "action": "set_witnesses",
            "field": "reading:RD-T-1",
            "value": ["W-ADV", "W-CAV"],
        },
    )
    edited = build_workbench_chapter(tmp_path, 1)
    reading = edited["variants"][0]["readings"][0]
    assert reading["witness_ids_explicit"] == ["W-ADV", "W-CAV"]
    assert reading["attribution_labels"] == ["c1", "b2"]
    assert reading["original_witness_ids_explicit"] == ["W-ARON"]
    assert reading["edited"] is True
    assert "witnesses:RD-T-1" in edited["variants"][0]["edited_fields"]

    for bad_value in (["W-NOEXISTE"], ["W-ADV", "W-ADV"]):
        try:
            record_workbench_event(
                tmp_path,
                {
                    "chapter": 1,
                    "target_type": "variant",
                    "target_id": "VAR-PUV-TEST-1",
                    "action": "set_witnesses",
                    "field": "reading:RD-T-1",
                    "value": bad_value,
                },
            )
        except ValueError:
            pass
        else:
            raise AssertionError("Testigos inválidos aceptados: " + repr(bad_value))

    record_workbench_event(
        tmp_path,
        {
            "chapter": 1,
            "target_type": "variant",
            "target_id": "VAR-PUV-TEST-1",
            "action": "restore",
        },
    )
    restored = build_workbench_chapter(tmp_path, 1)
    reading = restored["variants"][0]["readings"][0]
    assert reading["witness_ids_explicit"] == ["W-ARON"]
    assert reading["attribution_labels"] == ["a1"]
    assert reading["edited"] is False


def test_workbench_split_fragment_and_restore(tmp_path):
    _make_workbench_project(tmp_path)
    original_text = "Qui sequitur me non ambulat in tenebris."
    offset = 20
    record_workbench_event(
        tmp_path,
        {
            "chapter": 1,
            "target_type": "fragment",
            "target_id": "HIR:IC-B01-C001-U001",
            "action": "split",
            "value": {"offset": offset},
        },
    )
    chapter = build_workbench_chapter(tmp_path, 1)
    assert len(chapter["hir_fragments"]) == 2
    first, second = chapter["hir_fragments"]
    assert first["id"] == "HIR:IC-B01-C001-U001"
    assert first["text"] == original_text[:offset].strip()
    assert first["original_text"] == original_text
    assert "split" in first["edited_fields"]
    assert second["id"] == "HIR:IC-B01-C001-U001~S01"
    assert second["split_from"] == "HIR:IC-B01-C001-U001"
    assert second["text"] == original_text[offset:].strip()
    assert second["original_text"] == original_text[offset:].strip()
    assert second["edited"] is True
    assert "split" in second["edited_fields"]

    # El segundo fragmento se puede marcar como número de página y reordenar.
    record_workbench_event(
        tmp_path,
        {
            "chapter": 1,
            "target_type": "fragment",
            "target_id": "HIR:IC-B01-C001-U001~S01",
            "action": "set_role",
            "value": "page_number",
        },
    )
    chapter = build_workbench_chapter(tmp_path, 1)
    second = chapter["hir_fragments"][1]
    assert second["role"] == "page_number"
    assert second["is_main_text"] is False
    assert "role" in second["edited_fields"]

    # Restaurar cualquiera de las partes deshace la división.
    record_workbench_event(
        tmp_path,
        {
            "chapter": 1,
            "target_type": "fragment",
            "target_id": "HIR:IC-B01-C001-U001~S01",
            "action": "restore",
        },
    )
    chapter = build_workbench_chapter(tmp_path, 1)
    assert len(chapter["hir_fragments"]) == 1
    restored = chapter["hir_fragments"][0]
    assert restored["id"] == "HIR:IC-B01-C001-U001"
    assert restored["text"] == original_text
    assert restored["edited"] is False

    for bad_value in ({"offset": 0}, {"offset": len(original_text)}, {"offset": -1}, {"offset": "x"}):
        try:
            record_workbench_event(
                tmp_path,
                {
                    "chapter": 1,
                    "target_type": "fragment",
                    "target_id": "HIR:IC-B01-C001-U001",
                    "action": "split",
                    "value": bad_value,
                },
            )
        except ValueError:
            pass
        else:
            raise AssertionError("División inválida aceptada: " + repr(bad_value))


def test_workbench_http_endpoints(tmp_path):
    _make_workbench_project(tmp_path)
    server = make_server(tmp_path, port=0, run_ids=[])
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    base = f"http://127.0.0.1:{server.server_address[1]}"
    try:
        with urlopen(base + "/api/workbench/book1/witnesses") as response:
            catalog = json.loads(response.read().decode("utf-8"))
        assert any(
            item["witness_id"] == "W-ADV" and item.get("brief_description")
            for item in catalog["witnesses"]
        )
        with urlopen(base + "/api/workbench/book1/chapters/1") as response:
            chapter = json.loads(response.read().decode("utf-8"))
        assert chapter["counts"]["variants"] == 1
        payload = {
            "chapter": 1,
            "target_type": "fragment",
            "target_id": "PUA:IC-B01-C001-S001",
            "action": "set_text",
            "value": "Ut sequitur (editado).",
        }
        request = Request(
            base + "/api/workbench/book1/events",
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urlopen(request) as response:
            result = json.loads(response.read().decode("utf-8"))
        assert response.status == 200
        assert result["ok"] is True
        assert result["event"]["action"] == "set_text"
        with urlopen(base + "/api/workbench/book1/chapters/1") as response:
            chapter = json.loads(response.read().decode("utf-8"))
        assert chapter["pua_fragments"][0]["text"] == "Ut sequitur (editado)."
        assert chapter["editing"]["events_count"] == 1
        with urlopen(base + "/api/workbench/book1/events?chapter=1") as response:
            data = json.loads(response.read().decode("utf-8"))
        assert len(data["events"]) == 1
        bad = Request(
            base + "/api/workbench/book1/events",
            data=json.dumps({"chapter": 1, "action": "nope"}).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            urlopen(bad)
        except HTTPError as exc:
            assert exc.code == 400
        else:
            raise AssertionError("Se esperaba HTTP 400")
        with urlopen(base + "/") as response:
            html = response.read().decode("utf-8")
        assert 'id="msk-image"' in html
        assert 'class="workbench"' in html
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=2)

def test_workbench_variant_groups_and_editable_verse(tmp_path):
    _make_workbench_project(tmp_path)
    base = tmp_path / "data" / "structured" / "book-01"
    pua_path = base / "fragments" / "PUA" / "chapter-001.jsonl"
    pua_rows = [
        json.loads(line)
        for line in pua_path.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    pua_rows[0]["verse"] = None
    pua_rows[0]["text"] = "I Nómnibus rebus."
    _write_jsonl(pua_path, pua_rows)

    variants_path = (
        tmp_path / "data" / "variants" / "book-01" / "run-test" / "variants.jsonl"
    )
    existing = json.loads(
        variants_path.read_text(encoding="utf-8").splitlines()[0]
    )
    existing["apparatus_reference"] = {
        "chapter": 1,
        "kind": "verse",
        "verse": 1,
        "inferred": False,
        "resolution": "marcador_numerico",
        "order": 1,
    }
    title_variant = {
        "variant_id": "VAR-PUV-TEST-TITLE",
        "passage_id": "IC-B01-C001-U001",
        "source_id": "PUV",
        "apparatus_locator": {
            "source_id": "PUV",
            "pdf_page": 158,
            "printed_page": "70",
            "entry_number": "Titre)",
            "transcription_id": "T1",
            "char_start": 0,
            "char_end": 8,
        },
        "base_reading": {"text": "De imitatione", "edition": "HIR"},
        "categories": ["LEX"],
        "readings": [
            {
                "reading_id": "RD-TT-1",
                "text": "De imitatione",
                "attestation_ids": [],
                "witness_ids_explicit": [],
            }
        ],
        "commentary_ids": [],
        "cross_references": [],
        "discrepancy_ids": [],
        "review_status": "needs_review",
        "apparatus_reference": {
            "chapter": 1,
            "kind": "title",
            "verse": None,
            "inferred": False,
            "resolution": "marcador_titre",
            "order": 0,
        },
        "notes": [],
    }
    _write_jsonl(variants_path, [existing, title_variant])

    chapter = build_workbench_chapter(tmp_path, 1)
    assert chapter is not None
    groups = chapter["variant_groups"]
    assert groups[0]["kind"] == "title"
    assert groups[0]["variant_ids"] == ["VAR-PUV-TEST-TITLE"]
    assert groups[1]["kind"] == "verse"
    assert groups[1]["verse"] == 1
    assert groups[1]["variant_ids"] == ["VAR-PUV-TEST-1"]
    assert groups[1]["inferred"] is True
    assert groups[1]["text"] == "Nómnibus rebus."
    assert groups[2]["verse"] == 2
    assert groups[2]["text"] == "Hæc sunt verba Christi."
    assert groups[2]["variant_ids"] == []
    assert chapter["puyol_verses"][0]["inferred"] is True
    pua = chapter["pua_fragments"][0]
    assert pua["verse"] is None
    assert pua["verse_effective"] == 1
    assert pua["verse_inferred"] is True

    record_workbench_event(
        tmp_path,
        {
            "chapter": 1,
            "target_type": "fragment",
            "target_id": "PUA:IC-B01-C001-S001",
            "action": "set_verse",
            "value": 1,
        },
    )
    edited = build_workbench_chapter(tmp_path, 1)
    pua = edited["pua_fragments"][0]
    assert pua["verse"] == 1
    assert pua["verse_effective"] == 1
    assert pua["verse_inferred"] is False
    assert pua["edited"] is True
    assert "verse" in pua["edited_fields"]
    assert edited["puyol_verses"][0]["inferred"] is False

    record_workbench_event(
        tmp_path,
        {
            "chapter": 1,
            "target_type": "fragment",
            "target_id": "PUA:IC-B01-C001-S001",
            "action": "restore",
        },
    )
    restored = build_workbench_chapter(tmp_path, 1)
    pua = restored["pua_fragments"][0]
    assert pua["verse"] is None
    assert pua["verse_effective"] == 1
    assert pua["verse_inferred"] is True
    assert pua["edited"] is False

def test_workbench_attaches_pdf_highlights_to_page_links(tmp_path):
    import pymupdf
    import yaml

    _make_workbench_project(tmp_path)
    pdf_path = tmp_path / "corpus" / "editions" / "PUA" / "original" / "test.pdf"
    pdf_path.parent.mkdir(parents=True, exist_ok=True)
    doc = pymupdf.open()
    for _ in range(72):
        doc.new_page(width=300, height=500)
    page = doc.new_page(width=300, height=500)
    page.insert_text((20, 80), "I 1 Ut sequitur me non ambulat", fontsize=10)
    page.insert_text((20, 120), "2 Haec sunt verba Christi.", fontsize=10)
    doc.save(pdf_path)
    doc.close()
    (tmp_path / "config" / "sources.yaml").write_text(
        yaml.safe_dump(
            {
                "sources": [
                    {
                        "source_id": "PUA",
                        "file": {"path": pdf_path.relative_to(tmp_path).as_posix()},
                    }
                ]
            },
            allow_unicode=True,
        ),
        encoding="utf-8",
    )
    chapter = build_workbench_chapter(tmp_path, 1)
    assert chapter is not None
    first = chapter["pua_fragments"][0]
    highlights = first["page_links"][0].get("highlights") or []
    assert len(highlights) >= 1
    assert 0.0 <= highlights[0]["y"] < 0.5
    second = chapter["pua_fragments"][1]
    second_highlights = second["page_links"][0].get("highlights") or []
    assert len(second_highlights) >= 1
    assert second_highlights[0]["y"] > highlights[0]["y"]

def test_workbench_splits_hir_by_section_and_fine_fragment(tmp_path):
    _make_workbench_project(tmp_path)
    fine_dir = tmp_path / "data" / "structured" / "book-01" / "fine"
    _write_json(
        fine_dir / "chapter-001.json",
        {
            "chapter": 1,
            "sections": [
                {
                    "passage_id": "IC-B01-C001-U001",
                    "section_marker": None,
                    "hir_text": "I. Qui sequitur me \n5 non ambulat in tenebris.\n10",
                    "hir_pages": [58],
                    "unit": 1,
                    "rows": [
                        {
                            "fine_id": "IC-B01-C001-U001-F001",
                            "passage_id": "IC-B01-C001-U001",
                            "row_number": 1,
                            "hir_text": "I. Qui sequitur me ",
                            "hir_pages": [58],
                            "empty_hir": False,
                            "pua": {"seq": 1, "verse": 1},
                        },
                        {
                            "fine_id": "IC-B01-C001-U001-F002",
                            "passage_id": "IC-B01-C001-U001",
                            "row_number": 2,
                            "hir_text": "\n5 non ambulat in tenebris.\n10",
                            "hir_pages": [58],
                            "empty_hir": False,
                            "pua": {"seq": 2, "verse": 2},
                        },
                    ],
                }
            ],
        },
    )
    chapter = build_workbench_chapter(tmp_path, 1)
    assert chapter is not None
    assert chapter["counts"]["hir_fragments"] == 2
    fragments = chapter["hir_fragments"]
    assert [fragment["id"] for fragment in fragments] == [
        "HIR:IC-B01-C001-U001-F001",
        "HIR:IC-B01-C001-U001-F002",
    ]
    assert all(fragment["kind"] == "hir_fragment" for fragment in fragments)
    assert fragments[0]["row_number"] == 1
    assert fragments[0]["section_marker"] == "I"
    assert fragments[0]["section_id"] == "HIR:IC-B01-C001-U001"
    assert fragments[0]["text"] == "Qui sequitur me"
    assert fragments[1]["text"] == "non ambulat in tenebris."
    assert fragments[0]["raw_text"] == "I. Qui sequitur me "
    assert fragments[1]["raw_text"] == "\n5 non ambulat in tenebris.\n10"
    assert "".join(fragment["raw_text"] for fragment in fragments) == (
        "I. Qui sequitur me \n5 non ambulat in tenebris.\n10"
    )
    assert chapter["hir_sections"] == [
        {
            "id": "HIR:IC-B01-C001-U001",
            "passage_id": "IC-B01-C001-U001",
            "section_marker": "I",
            "label": "Sección I",
            "unit": 1,
            "pages": [58],
            "page_links": [
                {"pdf_page": 58, "image_url": "/media/page/HIR/58"}
            ],
            "fragment_ids": [
                "HIR:IC-B01-C001-U001-F001",
                "HIR:IC-B01-C001-U001-F002",
            ],
            "text": "I. Qui sequitur me \n5 non ambulat in tenebris.\n10",
        }
    ]


def test_clean_hir_editable_text_removes_section_and_line_numbers():
    from imitatio.review.workbench import _clean_hir_editable_text

    cleaned = _clean_hir_editable_text(
        "35 II. In quibus homo peccavit:\n5 in illis gravius punietur.\n10",
        section_start=True,
        section_marker="II",
    )
    assert cleaned == "In quibus homo peccavit:\nin illis gravius punietur."
    assert _clean_hir_editable_text(
        "\n Ut quid non prævides?\n15 dolor.",
        section_start=False,
    ) == "Ut quid non prævides?\ndolor."
    assert _clean_hir_editable_text(
        "1. Felix quem veritas docet.",
        section_start=True,
        section_marker="I",
    ) == "Felix quem veritas docet."

def test_workbench_cleans_dirty_overlay_text_for_hir_and_pua(tmp_path):
    _make_workbench_project(tmp_path)
    record_workbench_event(
        tmp_path,
        {
            "chapter": 1,
            "target_type": "fragment",
            "target_id": "HIR:IC-B01-C001-U001",
            "action": "set_text",
            "value": "I. Qui sequitur\n5 non ambulat in tenebris.",
        },
    )
    record_workbench_event(
        tmp_path,
        {
            "chapter": 1,
            "target_type": "fragment",
            "target_id": "PUA:IC-B01-C001-S001",
            "action": "set_text",
            "value": "I 1 Ut sequitur\n2 Hæc sunt verba.",
        },
    )
    chapter = build_workbench_chapter(tmp_path, 1)
    hir = chapter["hir_fragments"][0]
    assert hir["text"] == "Qui sequitur\nnon ambulat in tenebris."
    assert hir["edited"] is True
    pua = chapter["pua_fragments"][0]
    assert pua["text"] == "Ut sequitur\nHæc sunt verba."
    assert pua["edited"] is True

def _configure_edition_variants(root: Path) -> None:
    run_dir = root / "data" / "variants" / "book-01" / "run-test"
    _write_jsonl(
        run_dir / "variants.jsonl",
        [
            {
                "variant_id": "VAR-PUV-TEST-TITLE",
                "passage_id": "IC-B01-C001-U001",
                "source_id": "PUV",
                "apparatus_locator": {
                    "source_id": "PUV",
                    "pdf_page": 158,
                    "printed_page": "70",
                    "entry_number": "Titre)",
                    "transcription_id": "T1",
                    "char_start": 0,
                    "char_end": 10,
                },
                "base_reading": {"text": "DE IMITATIONE CHRISTI", "edition": "HIR"},
                "categories": ["LEX"],
                "readings": [
                    {
                        "reading_id": "RD-TT-1",
                        "text": "De imitatione",
                        "attestation_ids": [],
                        "witness_ids_explicit": ["W-ARON"],
                    }
                ],
                "commentary_ids": [],
                "apparatus_reference": {
                    "chapter": 1,
                    "kind": "title",
                    "verse": None,
                    "inferred": False,
                    "resolution": "marcador_titre",
                    "order": 0,
                },
                "review_status": "needs_review",
            },
            {
                "variant_id": "VAR-PUV-TEST-A",
                "passage_id": "IC-B01-C001-U001",
                "source_id": "PUV",
                "apparatus_locator": {
                    "source_id": "PUV",
                    "pdf_page": 158,
                    "printed_page": "70",
                    "entry_number": "1)",
                    "transcription_id": "T1",
                    "char_start": 0,
                    "char_end": 10,
                },
                "base_reading": {"text": "Ut sequitur", "edition": "HIR"},
                "categories": ["LEX"],
                "readings": [
                    {
                        "reading_id": "RD-A-1",
                        "text": "Ut sequitur",
                        "is_base_reading": True,
                        "witness_ids_explicit": ["W-ARON", "W-KEMP"],
                    },
                    {
                        "reading_id": "RD-A-2",
                        "text": "Sequitur",
                        "witness_ids_explicit": ["W-KEMP", "W-RAVEN"],
                        "collective_expressions": ["ceteri codices"],
                    },
                    {
                        "reading_id": "RD-A-3",
                        "text": None,
                        "witness_ids_explicit": ["W-ARON"],
                    },
                ],
                "commentary_ids": [],
                "apparatus_reference": {
                    "chapter": 1,
                    "kind": "verse",
                    "verse": 1,
                    "inferred": False,
                    "resolution": "marcador_numerico",
                    "order": 1,
                },
                "review_status": "needs_review",
            },
            {
                "variant_id": "VAR-PUV-TEST-B",
                "passage_id": "IC-B01-C001-U001",
                "source_id": "PUV",
                "apparatus_locator": {
                    "source_id": "PUV",
                    "pdf_page": 158,
                    "printed_page": "70",
                    "entry_number": "—",
                    "transcription_id": "T1",
                    "char_start": 0,
                    "char_end": 10,
                },
                "base_reading": {"text": "Hæc sunt verba", "edition": "HIR"},
                "categories": ["TRP"],
                "readings": [
                    {
                        "reading_id": "RD-B-1",
                        "text": "Hæc verba sunt",
                        "witness_ids_explicit": ["W-PARIS2"],
                    }
                ],
                "commentary_ids": ["COM-TEST-1"],
                "apparatus_reference": {
                    "chapter": 1,
                    "kind": "verse",
                    "verse": 2,
                    "inferred": False,
                    "resolution": "guion_continuacion",
                    "order": 2,
                },
                "review_status": "needs_review",
            },
            {
                "variant_id": "VAR-PUV-TEST-C",
                "passage_id": "IC-B01-C001-U001",
                "source_id": "PUV",
                "apparatus_locator": {
                    "source_id": "PUV",
                    "pdf_page": 158,
                    "printed_page": "70",
                    "entry_number": "—",
                    "transcription_id": "T1",
                    "char_start": 0,
                    "char_end": 10,
                },
                "base_reading": {"text": "lema inexistente", "edition": "HIR"},
                "categories": ["UNC"],
                "readings": [
                    {
                        "reading_id": "RD-C-1",
                        "text": "otra lectura",
                        "witness_ids_explicit": [],
                    }
                ],
                "commentary_ids": [],
                "apparatus_reference": {
                    "chapter": 1,
                    "kind": "verse",
                    "verse": 1,
                    "inferred": True,
                    "resolution": "guion_continuacion",
                    "order": 3,
                },
                "review_status": "needs_review",
            },
            {
                "variant_id": "VAR-PUV-TEST-E",
                "passage_id": "IC-B01-C001-U001",
                "source_id": "PUV",
                "apparatus_locator": {
                    "source_id": "PUV",
                    "pdf_page": 158,
                    "printed_page": "70",
                    "entry_number": "—",
                    "transcription_id": "T1",
                    "char_start": 0,
                    "char_end": 10,
                },
                "base_reading": {"text": "", "edition": "HIR"},
                "categories": ["ADD"],
                "readings": [
                    {
                        "reading_id": "RD-E-1",
                        "text": "additio",
                        "witness_ids_explicit": ["W-KEMP"],
                    }
                ],
                "commentary_ids": [],
                "apparatus_reference": {
                    "chapter": 1,
                    "kind": "verse",
                    "verse": 2,
                    "inferred": True,
                    "resolution": "sin_marcador_en_aparato",
                    "order": 4,
                },
                "review_status": "needs_review",
            },
            {
                "variant_id": "VAR-PUV-TEST-F",
                "passage_id": "IC-B01-C001-U001",
                "source_id": "PUV",
                "apparatus_locator": {
                    "source_id": "PUV",
                    "pdf_page": 158,
                    "printed_page": "70",
                    "entry_number": "—",
                    "transcription_id": "T1",
                    "char_start": 0,
                    "char_end": 10,
                },
                "base_reading": {"text": "me non ambulat", "edition": "HIR"},
                "categories": ["LEX"],
                "readings": [
                    {
                        "reading_id": "RD-F-1",
                        "text": "me ambulat",
                        "witness_ids_explicit": ["W-ARON"],
                    }
                ],
                "commentary_ids": [],
                "apparatus_reference": {
                    "chapter": 1,
                    "kind": "verse",
                    "verse": 1,
                    "inferred": False,
                    "resolution": "guion_continuacion",
                    "order": 5,
                },
                "review_status": "needs_review",
            },
        ],
    )
    _write_jsonl(
        run_dir / "commentaries.jsonl",
        [
            {
                "commentary_id": "COM-TEST-1",
                "kind": "philological_note",
                "text": "Nota de prueba\nsegunda línea",
            }
        ],
    )


def test_edition_puyol_sections_and_traditional_apparatus(tmp_path):
    from imitatio.review.edition import build_edition

    _make_workbench_project(tmp_path)
    _configure_edition_variants(tmp_path)
    edition = build_edition(tmp_path, 1, source="PUA")
    assert edition is not None
    assert edition["source"] == "PUA"
    assert edition["source_label"] == "Puyol · Aronensis"
    assert edition["human_reviewed"] is False
    assert edition["preferred_witness"]["witness_id"] == "W-KEMP"
    assert edition["preferred_witness"]["siglum"] == "s2"
    assert edition["title"] == "DE IMITATIONE CHRISTI."
    assert edition["sections"]
    assert edition["sections"][0]["label"] == "Sección I"
    assert edition["sections"][0]["line_start"] == 1

    lines = [line for section in edition["sections"] for line in section["lines"]]
    assert lines
    assert [line["line_number"] for line in lines] == list(range(1, len(lines) + 1))
    assert " ".join(line["text"] for line in lines).startswith(
        "Ut sequitur me non ambulat in tenebris."
    )
    assert all(len(line["text"]) <= edition["line_width"] for line in lines)
    assert lines[0]["verse"] == 1
    assert sum(1 for line in lines if line["verse_start"]) == 2
    # Las variantes ancladas generan marcas inline sobre la palabra/expresión.
    assert any(line["marks"] for line in lines)
    for line in lines:
        assert isinstance(line["marks"], list)
        for mark in line["marks"]:
            assert 0 <= mark["start"] < mark["end"] <= len(line["text"])
            assert mark["variant_ids"]
    line_one = lines[0]
    mark_a = next(
        mark for mark in line_one["marks"] if "VAR-PUV-TEST-A" in mark["variant_ids"]
    )
    assert line_one["text"][mark_a["start"]:mark_a["end"]] == "Ut sequitur"
    mark_f = next(
        mark for mark in line_one["marks"] if "VAR-PUV-TEST-F" in mark["variant_ids"]
    )
    assert line_one["text"][mark_f["start"]:mark_f["end"]] == "me non ambulat"

    entries = edition["entries"]
    by_id = {entry["variant_id"]: entry for entry in entries}
    title = by_id["VAR-PUV-TEST-TITLE"]
    assert title["anchor_status"] == "title"
    assert title["label"] == "Título."
    assert title["line_number"] is None
    assert title["text"].startswith("Título. DE IMITATIONE CHRISTI]")
    assert any(
        entry["variant_id"] == "VAR-PUV-TEST-TITLE" for entry in entries
    )

    variant_a = by_id["VAR-PUV-TEST-A"]
    assert variant_a["line_number"] == 1
    assert variant_a["label"] == "1."
    assert variant_a["lemma"] == "Ut sequitur"
    assert variant_a["readings_text"] == (
        "s2, a1; Sequitur s2, a2, ceteri codices; om. a1"
    )
    assert "s2" in variant_a["readings_text"]
    assert variant_a["readings"][0]["witness_labels"] == ["s2", "a1"]

    variant_f = by_id["VAR-PUV-TEST-F"]
    assert variant_f["line_number"] == 1
    assert variant_f["lemma"] == "me non ambulat"

    variant_b = by_id["VAR-PUV-TEST-B"]
    assert variant_b["line_number"] == 2
    assert variant_b["text"].endswith(" | Nota de prueba segunda línea")
    assert variant_b["readings"][0]["witness_labels"]
    assert "s2" not in variant_b["readings"][0]["witness_labels"]
    assert variant_b["readings"][0]["preferred_witness_present"] is False

    unanchored = {entry["variant_id"]: entry for entry in edition["unanchored"]}
    assert set(unanchored) == {"VAR-PUV-TEST-C", "VAR-PUV-TEST-E"}
    assert unanchored["VAR-PUV-TEST-C"]["anchor_status"] == "lema_no_localizado"
    assert unanchored["VAR-PUV-TEST-C"]["line_number"] is None
    assert unanchored["VAR-PUV-TEST-E"]["anchor_status"] == "lema_vacio"
    assert "(sin lema)]" in unanchored["VAR-PUV-TEST-E"]["text"]

    for entry in edition["entries"]:
        for reading in entry["readings"]:
            if reading["preferred_witness_present"]:
                assert reading["witness_labels"][0] == "s2"


def test_edition_puyol_sections_continuous_and_respects_width(tmp_path):
    from imitatio.review.edition import build_edition

    _make_workbench_project(tmp_path)
    _configure_edition_variants(tmp_path)
    edition = build_edition(tmp_path, 1, source="PUA", line_width=20)
    assert edition is not None
    lines = [line for section in edition["sections"] for line in section["lines"]]
    assert [line["line_number"] for line in lines] == list(range(1, len(lines) + 1))
    assert all(len(line["text"]) <= 20 for line in lines)
    # La sección entera aparece de corrido en un único bloque, sin páginas.
    assert len(edition["sections"]) >= 1
    for section in edition["sections"]:
        assert section["lines"]
        assert section["line_start"] == section["lines"][0]["line_number"]
        assert section["line_end"] == section["lines"][-1]["line_number"]
    assert "pages" not in edition
    assert len(edition["entries"]) + len(
        edition["unanchored"]
    ) == edition["summary"]["apparatus_entries"]
    assert edition["summary"]["sections"] == len(edition["sections"])
    # Un lema que cruza dos líneas deja una marca en cada línea, con el mismo
    # variant_id, y cada marca apunta al texto exacto de su línea.
    cross_marks = [
        (line, mark)
        for section in edition["sections"]
        for line in section["lines"]
        for mark in line["marks"]
        if "VAR-PUV-TEST-F" in mark["variant_ids"]
    ]
    assert len(cross_marks) == 2
    assert cross_marks[0][0]["line_number"] == 1
    assert cross_marks[1][0]["line_number"] == 2
    assert cross_marks[0][0]["text"][
        cross_marks[0][1]["start"]:cross_marks[0][1]["end"]
    ].strip() == "me non"
    assert cross_marks[1][0]["text"][
        cross_marks[1][1]["start"]:cross_marks[1][1]["end"]
    ].strip() == "ambulat"


def test_edition_puyol_recalculates_with_local_edits(tmp_path):
    from imitatio.review.edition import build_edition

    _make_workbench_project(tmp_path)
    _configure_edition_variants(tmp_path)
    record_workbench_event(
        tmp_path,
        {
            "chapter": 1,
            "target_type": "fragment",
            "target_id": "PUA:IC-B01-C001-S001",
            "action": "set_text",
            "value": "Ut sequitur me non ambulat in tenebris.\nNova verba.",
        },
    )
    record_workbench_event(
        tmp_path,
        {
            "chapter": 1,
            "target_type": "variant",
            "target_id": "VAR-PUV-TEST-A",
            "action": "set_field",
            "field": "reading:RD-A-2",
            "value": "Sequitur (editado)",
        },
    )
    record_workbench_event(
        tmp_path,
        {
            "chapter": 1,
            "target_type": "variant",
            "target_id": "VAR-PUV-TEST-A",
            "action": "set_witnesses",
            "field": "reading:RD-A-2",
            "value": ["W-ARON"],
        },
    )
    record_workbench_event(
        tmp_path,
        {
            "chapter": 1,
            "target_type": "variant",
            "target_id": "VAR-PUV-TEST-A",
            "action": "set_witnesses",
            "field": "reading:RD-A-3",
            "value": ["W-ARON", "W-KEMP"],
        },
    )
    edition = build_edition(tmp_path, 1, source="PUA")
    assert edition is not None
    text = " ".join(
        line["text"]
        for section in edition["sections"]
        for line in section["lines"]
    )
    assert "Nova verba." in text
    entry = next(
        item
        for item in edition["entries"]
        if item["variant_id"] == "VAR-PUV-TEST-A"
    )
    assert "Sequitur (editado) a1" in entry["readings_text"]
    assert "om. s2, a1" in entry["readings_text"]
    assert entry["edited"] is True
    assert "reading:RD-A-2" in entry["edited_fields"] or entry["edited_fields"]


def test_workbench_edition_http_endpoint(tmp_path):
    from urllib.error import HTTPError

    _make_workbench_project(tmp_path)
    _configure_edition_variants(tmp_path)
    server = make_server(tmp_path, port=0, run_ids=[])
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    base = f"http://127.0.0.1:{server.server_address[1]}"
    try:
        with urlopen(base + "/api/workbench/book1/edition/1?source=PUA") as response:
            data = json.loads(response.read().decode("utf-8"))
        assert response.status == 200
        assert data["source_label"] == "Puyol · Aronensis"
        assert data["summary"]["apparatus_entries"] == 6
        assert data["summary"]["sections"] == len(data["sections"]) == 1
        assert data["sections"][0]["lines"]
        assert "pages" not in data
        with urlopen(base + "/api/workbench/book1/chapters/1") as response:
            chapter = json.loads(response.read().decode("utf-8"))
        assert chapter["counts"]["variants"] == 6
        try:
            urlopen(base + "/api/workbench/book1/edition/1?source=HIR")
        except HTTPError as exc:
            assert exc.code == 400
        else:
            raise AssertionError("HIR debe estar aún no disponible")
        try:
            urlopen(base + "/api/workbench/book1/edition/999?source=PUA")
        except HTTPError as exc:
            assert exc.code == 404
        else:
            raise AssertionError("Capítulo inexistente debe dar 404")
        with urlopen(base + "/") as response:
            html = response.read().decode("utf-8")
        assert 'data-mode="edition"' in html
        assert 'id="witness-legend"' in html
        assert 'id="edition-popover"' in html
        assert 'id="witness-popover"' in html
        with urlopen(base + "/assets/app.js") as response:
            script = response.read().decode("utf-8")
        assert "renderEdition" in script
        assert "renderWitnessLegend" in script
        assert "showWitnessPopover" in script
        assert "buildEditionLine" in script
        assert "workbenchUrl" in script
        assert '"edition/"' in script
        assert "renderAnchors" in script
        assert 'id="book-select"' in html
        assert 'id="anchor-priority-filter"' in html
        assert 'data-mode="anchors"' in html
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=2)


def test_ocr_review_decisions_layer(tmp_path):
    from imitatio.review.ocr_review import (
        list_ocr_review_cases,
        record_ocr_review_decision,
    )

    _write_jsonl(
        tmp_path / "data" / "reviews" / "book-01" / "ocr_review_cases.jsonl",
        [
            {
                "case_id": "XVAL-B01-0001",
                "category": "short_lexical_candidate",
                "priority": "P1",
                "review_status": "needs_review",
                "human_reviewed": False,
                "hir_tokens": ["qui"],
                "pua_tokens": ["ut"],
            }
        ],
    )
    cases = list_ocr_review_cases(tmp_path, 1)
    assert cases[0]["decision"] is None
    decision = record_ocr_review_decision(
        tmp_path,
        1,
        "XVAL-B01-0001",
        {
            "category": "ocr_error_pua",
            "corrected_text": "Qui",
            "note": "La imagen muestra QUI; OCR leyó Ut.",
            "evidence_refs": ["PUA-P0073"],
        },
    )
    assert decision["category"] == "ocr_error_pua"
    assert decision["corrected_text"] == "Qui"
    assert decision["human_reviewed"] is False
    cases = list_ocr_review_cases(tmp_path, 1)
    assert cases[0]["decision"]["category"] == "ocr_error_pua"
    assert (tmp_path / "data" / "reviews" / "book-01" / "ocr_review_decisions.jsonl").is_file()
    import pytest

    with pytest.raises(ValueError, match="corrected_text"):
        record_ocr_review_decision(
            tmp_path, 1, "XVAL-B01-0001", {"category": "ocr_error_pua"}
        )
    with pytest.raises(ValueError, match="Categoría"):
        record_ocr_review_decision(
            tmp_path, 1, "XVAL-B01-0001", {"category": "inventada"}
        )


def test_anchor_proposals_api_and_decisions(tmp_path):
    proposal = {
        "proposal_id": "ANCHOR-BOOK-01-VAR-TEST-1",
        "book": 1,
        "variant_id": "VAR-TEST-1",
        "status": "pending_verification",
        "review_status": "needs_review",
        "human_reviewed": False,
        "priority": "P1",
        "flags": ["no_lexical_overlap"],
        "automated_anchor_status": "lema_no_localizado",
        "locator": {"pdf_page": 158, "printed_page": "70", "entry_number": "1)"},
        "mechanical_reference": {"chapter": 1, "kind": "verse", "verse": 2, "inferred": False},
        "proposal": {
            "status": "located",
            "proposed_chapter": 1,
            "proposed_verse": 2,
            "proposed_passage_id": "IC-B01-C001-U001",
            "matched_text": "verba Christi",
            "confidence": "high",
        },
        "validation": {
            "verse_found": True,
            "proposed_passage_matches_context": True,
            "matched_text_literal_in_verse": True,
            "matched_text_in_verse_normalized": True,
            "overlap_with_variant_terms": ["verba"],
        },
        "source_run_id": "run-test",
    }
    _write_jsonl(
        tmp_path / "data" / "reviews" / "book-01" / "variant_anchor_proposals.jsonl",
        [proposal],
    )
    server = make_server(tmp_path, port=0, run_ids=[])
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    base = f"http://127.0.0.1:{server.server_address[1]}"
    try:
        with urlopen(base + "/api/workbench/book1/anchors") as response:
            data = json.loads(response.read().decode("utf-8"))
        assert len(data["proposals"]) == 1
        item = data["proposals"][0]
        assert item["proposal_id"] == "ANCHOR-BOOK-01-VAR-TEST-1"
        assert item["decision"] is None
        assert item["page_links"][0]["source_id"] == "PUV"
        assert item["page_links"][0]["pdf_page"] == 158

        request = Request(
            base + "/api/workbench/book1/anchors/ANCHOR-BOOK-01-VAR-TEST-1/decision",
            data=json.dumps({"action": "defer", "note": "revisar cita"}).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urlopen(request) as response:
            result = json.loads(response.read().decode("utf-8"))
        assert result["ok"] is True
        assert result["decision"]["action"] == "defer"
        assert result["decision"]["note"] == "revisar cita"
        assert (tmp_path / "data" / "reviews" / "book-01" / "variant_anchor_decisions.jsonl").is_file()

        with urlopen(base + "/api/workbench/book1/anchors") as response:
            data = json.loads(response.read().decode("utf-8"))
        assert data["proposals"][0]["decision"]["action"] == "defer"

        bad_request = Request(
            base + "/api/workbench/book1/anchors/ANCHOR-BOOK-01-VAR-TEST-1/decision",
            data=json.dumps({"action": "inventada"}).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            urlopen(bad_request)
        except HTTPError as exc:
            assert exc.code == 400
        else:
            raise AssertionError("Acción inválida debe devolver 400")
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=2)


def test_workbench_multibook_isolated_layers_and_api(tmp_path):
    _make_workbench_project(tmp_path)
    source_book = tmp_path / "data" / "structured" / "book-01"
    target_book = tmp_path / "data" / "structured" / "book-02"
    shutil.copytree(source_book, target_book)
    for path in target_book.rglob("*"):
        if not path.is_file():
            continue
        text = path.read_text(encoding="utf-8")
        text = text.replace("IC-B01", "IC-B02").replace(
            '"book": 1,', '"book": 2,'
        )
        path.write_text(text, encoding="utf-8")

    book2 = build_workbench_chapter(tmp_path, 1, book=2)
    assert book2 is not None
    assert book2["book"] == 2
    assert book2["prefix"] == "IC-B02-C001"
    assert book2["hir_title"] == "De imitatione Christi."
    assert book2["counts"]["variants"] == 0
    assert book2["editing"]["events_file"] == "data/reviews/book-02/workbench_events.jsonl"
    target_id = book2["pua_fragments"][0]["id"]
    record_workbench_event(
        tmp_path,
        {
            "chapter": 1,
            "target_type": "fragment",
            "target_id": target_id,
            "action": "set_text",
            "value": "Texto editado solo en Libro II.",
        },
        book=2,
    )
    assert events_path(tmp_path, 2).is_file()
    assert not events_path(tmp_path, 1).exists()
    edited = build_workbench_chapter(tmp_path, 1, book=2)
    assert edited["pua_fragments"][0]["text"] == "Texto editado solo en Libro II."
    untouched = build_workbench_chapter(tmp_path, 1)
    assert untouched["pua_fragments"][0]["text"] != "Texto editado solo en Libro II."

    server = make_server(tmp_path, port=0, run_ids=[])
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    base = f"http://127.0.0.1:{server.server_address[1]}"
    try:
        with urlopen(base + "/api/books") as response:
            books = json.loads(response.read().decode("utf-8"))["books"]
        assert [item["book"] for item in books] == [1, 2]
        with urlopen(base + "/api/workbench/book2/chapters/1") as response:
            chapter = json.loads(response.read().decode("utf-8"))
        assert chapter["book"] == 2
        assert chapter["prefix"] == "IC-B02-C001"
        assert chapter["pua_fragments"][0]["text"] == "Texto editado solo en Libro II."
        with urlopen(base + "/api/books/2/chapters/1") as response:
            detail = json.loads(response.read().decode("utf-8"))
        assert detail["book"] == 2
        assert detail["matches"][0]["passage_id"] == "IC-B02-C001-U001"
        with urlopen(base + "/api/workbench/book1/chapters/1") as response:
            book1 = json.loads(response.read().decode("utf-8"))
        assert book1["book"] == 1
        assert book1["pua_fragments"][0]["text"] != "Texto editado solo en Libro II."
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=2)
