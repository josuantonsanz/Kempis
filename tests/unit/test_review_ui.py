import json
import threading
from pathlib import Path
from urllib.request import urlopen

from PIL import Image

import pymupdf

from imitatio.review.library import (
    get_book1_chapter,
    get_book_chapter,
    get_msk_info,
    get_page,
    list_book1_chapters,
    list_book_chapters,
    list_books,
    list_pages,
    load_msk_chapters,
    page_image_path,
    render_msk_page_png,
    resolve_runs,
)
from imitatio.review.server import ASSETS_DIR, make_server

ROOT = Path(__file__).resolve().parents[2]


def _write_run(root: Path, run_id: str, *, reading: str, notes: bool = True) -> Path:
    run_dir = root / "data" / "ocr-runs" / run_id
    pages_dir = run_dir / "pages"
    pages_dir.mkdir(parents=True)
    artifact = {
        "transcription_id": f"TR-PUA-P0073-v1-{run_id}",
        "source_id": "PUA",
        "file_id": "PUA-F001",
        "pdf_page": 73,
        "page_label": "1",
        "version": 1,
        "type": "diplomatic",
        "engine": {"kind": "visual_model", "model": "fake", "run_id": run_id},
        "text": "DE\nIMITATIONE CHRISTI\nI 1 Qui sequitur",
        "reading_text": reading,
        "lines": [
            {
                "line_id": "L1",
                "line_role": "body",
                "text": "DE",
                "char_start": 0,
                "char_end": 2,
            }
        ],
        "marginalia": (
            [{"side": "left", "text": "Christus dux", "anchor": "I 1 Qui sequitur"}]
            if notes
            else []
        ),
        "footnotes": [{"label": "a", "text": "Joann. viii. 12."}] if notes else [],
        "illegible": [],
        "abbreviations": [],
        "punctuation": {
            "policy": "modern_values_with_function_label",
            "text": "DE\nIMITATIONE CHRISTI\nI 1 Qui sequitur",
            "signs": [],
        },
        "review_status": "needs_review",
        "notes": ["borrador"],
    }
    artifact_rel = f"data/ocr-runs/{run_id}/pages/PUA-P0073.json"
    (root / artifact_rel).write_text(
        json.dumps(artifact, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    manifest = {
        "kind": "ocr_run",
        "schema_version": 1,
        "run_id": run_id,
        "mode": "real",
        "status": "completed",
        "authorized_by": "test",
        "pages": [
            {
                "source_id": "PUA",
                "pdf_page": 73,
                "printed_page": "1",
                "status": "needs_review",
                "artifact": artifact_rel,
                "warnings": ["lines[i]: aviso de prueba"],
            }
        ],
    }
    (run_dir / "run.json").write_text(
        json.dumps(manifest, ensure_ascii=False), encoding="utf-8"
    )
    return run_dir


def _make_project(tmp_path: Path) -> Path:
    _write_run(tmp_path, "run-old", reading="texto antiguo")
    _write_run(
        tmp_path,
        "run-new",
        reading="DE\nIMITATIONE CHRISTI\n\nI 1 Qui sequitur\n\n2 Hæc sunt verba",
    )
    image_dir = tmp_path / "data" / "images" / "PUA" / "300dpi"
    image_dir.mkdir(parents=True)
    Image.new("RGB", (40, 60), "white").save(image_dir / "page-0073.png")
    return tmp_path


def test_review_library_loads_composite_and_provisional_fragments(tmp_path):
    root = _make_project(tmp_path)
    assert resolve_runs(root, ["run-old", "run-new"]) == ["run-old", "run-new"]
    pages = list_pages(root, ["run-old", "run-new"])
    assert len(pages) == 1
    summary = pages[0]
    assert summary["source_id"] == "PUA"
    assert summary["pdf_page"] == 73
    assert summary["run_id"] == "run-new"
    assert summary["image_url"] == "/media/page/PUA/73"
    assert summary["fragments_count"] >= 2

    page = get_page(root, "PUA", 73, ["run-old", "run-new"])
    assert page is not None
    assert page["run_id"] == "run-new"
    assert "2 Hæc sunt verba" in page["reading_text"]
    assert page["fragments"][0]["provisional"] is True
    assert page["fragments"][0]["fragment_id"] == "PUA-P0073-F001"
    assert page["marginalia"][0]["side"] == "left"
    assert page["footnotes"][0]["label"] == "a"
    assert page["manuscript_available"] is False
    assert "MSK" in page["manuscript_note"]
    assert page_image_path(root, "PUA", 73) == root / "data" / "images" / "PUA" / "300dpi" / "page-0073.png"
    assert page_image_path(root, "XXX", 73) is None


def test_review_http_server_serves_page_api_and_image(tmp_path):
    root = _make_project(tmp_path)
    server = make_server(root, port=0, run_ids=["run-old", "run-new"])
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    base = f"http://127.0.0.1:{server.server_address[1]}"
    try:
        with urlopen(base + "/") as response:
            html = response.read().decode("utf-8")
        assert response.status == 200
        assert "IMITATIO" in html
        assert "app.js" in html

        with urlopen(base + "/api/pages") as response:
            data = json.loads(response.read().decode("utf-8"))
        assert len(data["pages"]) == 1
        assert data["pages"][0]["source_id"] == "PUA"

        with urlopen(base + "/api/page/PUA/73") as response:
            page = json.loads(response.read().decode("utf-8"))
        assert page["reading_text"].startswith("DE")
        assert page["fragments"]

        with urlopen(base + "/media/page/PUA/73") as response:
            image_bytes = response.read()
        assert response.status == 200
        assert image_bytes.startswith(b"\x89PNG")

        with urlopen(base + "/assets/app.css") as response:
            css = response.read().decode("utf-8")
        assert ".workbench" in css
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=2)

    assert (ASSETS_DIR / "index.html").is_file()
    assert (ASSETS_DIR / "app.js").is_file()
    assert (ASSETS_DIR / "app.css").is_file()


def _write_book1_fragments(
    root: Path,
    book: int = 1,
    *,
    hir_page: int = 58,
    pua_page: int = 73,
) -> None:
    slug = f"book-{book:02d}"
    prefix = f"IC-B{book:02d}"
    passage_id = f"{prefix}-C001-U001"
    base = root / "data" / "structured" / slug
    for rel in ("chapters", "fragments/HIR", "fragments/PUA", "concordance"):
        (base / rel).mkdir(parents=True, exist_ok=True)
    meta = {
        "chapter": 1,
        "hir_title": "De imitatione Christi.",
        "pua_title": "DE IMITATIONE CHRISTI.",
        "hir_fragment_count": 1,
        "pua_fragment_count": 2,
        "hir_apparatus": [{"kind": "hir_critical_note", "pdf_page": 60, "text": "Confer ad v. 1"}],
        "hir_notes": ["mecánico"],
        "pua_notes": ["mecánico"],
        "status": "machine_prepared_pending_review",
        "human_reviewed": False,
    }
    (base / "chapters" / "chapter-001.json").write_text(json.dumps(meta, ensure_ascii=False), encoding="utf-8")
    hir = {
        "passage_id": passage_id,
        "work": "IC",
        "book": book,
        "chapter": 1,
        "unit": 1,
        "rhythm_member": None,
        "language": "la",
        "base_text": "I. Qui sequitur me non ambulat in tenebris.",
        "rhythm_division_status": "not_examined",
        "source_ref": {"source_id": "HIR", "file_id": "HIR-F001", "pdf_page": hir_page, "transcription_id": "T1", "char_start": None, "char_end": None, "line_id": None},
        "parent_id": None,
        "notes": ["machine_prepared_pending_review", "section_marker=I"],
    }
    (base / "fragments" / "HIR" / "chapter-001.jsonl").write_text(json.dumps(hir, ensure_ascii=False) + "\n", encoding="utf-8")
    pua_rows = [
        {"record_type": "pua_fragment", "source_id": "PUA", "file_id": "PUA-F001", "book": book, "chapter": 1, "seq": 1, "verse": 1, "section_marker": "I", "text": "I 1 Ut sequitur me non ambulat in tenebris.", "pdf_pages": [pua_page], "aligned_passage_id": passage_id, "review_status": "machine_prepared_pending_review", "human_reviewed": False},
        {"record_type": "pua_fragment", "source_id": "PUA", "file_id": "PUA-F001", "book": book, "chapter": 1, "seq": 2, "verse": 2, "section_marker": None, "text": "2 Hæc sunt verba Christi.", "pdf_pages": [pua_page], "aligned_passage_id": passage_id, "review_status": "machine_prepared_pending_review", "human_reviewed": False},
    ]
    (base / "fragments" / "PUA" / "chapter-001.jsonl").write_text(
        "".join(json.dumps(row, ensure_ascii=False) + "\n" for row in pua_rows), encoding="utf-8"
    )
    conc = {
        "chapter": 1,
        "hir_title": "De imitatione Christi.",
        "pua_title": "DE IMITATIONE CHRISTI.",
        "status": "machine_prepared_pending_review",
        "human_reviewed": False,
        "matches": [
            {
                "passage_id": passage_id,
                "hir_fragment_seq": 1,
                "hir_pages": [hir_page],
                "pua_fragment_seqs": [1, 2],
                "pua_verses": [1, 2],
                "similarity": 0.9,
                "relation": "one_to_many",
            }
        ],
        "unmatched_hir": [],
        "unmatched_pua": [],
    }
    (base / "concordance" / "chapter-001.json").write_text(json.dumps(conc, ensure_ascii=False), encoding="utf-8")
    for source, page in (("HIR", hir_page), ("PUA", pua_page)):
        image_dir = root / "data" / "images" / source / "300dpi"
        image_dir.mkdir(parents=True, exist_ok=True)
        Image.new("RGB", (40, 60), "white").save(image_dir / f"page-{page:04d}.png")


def test_review_book1_fragments_library_and_api(tmp_path):
    _write_book1_fragments(tmp_path)
    chapters = list_book1_chapters(tmp_path)
    assert [c["chapter"] for c in chapters] == [1]
    chapter = get_book1_chapter(tmp_path, 1)
    assert chapter is not None
    assert chapter["human_reviewed"] is False
    assert chapter["hir_title"] == "De imitatione Christi."
    assert len(chapter["matches"]) == 1
    match = chapter["matches"][0]
    assert match["passage_id"] == "IC-B01-C001-U001"
    assert match["section_marker"] == "I"
    assert [f["verse"] for f in match["pua_fragments"]] == [1, 2]
    assert match["hir_image_urls"] == ["/media/page/HIR/58"]
    assert match["pua_image_urls"] == ["/media/page/PUA/73"]
    assert chapter["hir_apparatus"][0]["pdf_page"] == 60
    assert get_book1_chapter(tmp_path, 99) is None

    server = make_server(tmp_path, port=0, run_ids=[])
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    base = f"http://127.0.0.1:{server.server_address[1]}"
    try:
        with urlopen(base + "/api/book1/chapters") as response:
            data = json.loads(response.read().decode("utf-8"))
        assert data["chapters"][0]["chapter"] == 1
        with urlopen(base + "/api/book1/chapters/1") as response:
            detail = json.loads(response.read().decode("utf-8"))
        assert detail["matches"][0]["hir_text"].startswith("I. Qui sequitur")
        with urlopen(base + "/media/page/HIR/58") as response:
            assert response.status == 200
            assert response.read().startswith(b"\x89PNG")
        with urlopen(base + "/assets/app.css") as response:
            css = response.read().decode("utf-8")
        assert ".item-card" in css
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=2)


def test_review_multibook_library_and_api(tmp_path):
    _write_book1_fragments(tmp_path)
    _write_book1_fragments(tmp_path, 2, hir_page=140, pua_page=163)
    books = list_books(tmp_path)
    assert [item["book"] for item in books] == [1, 2]
    assert books[1]["label"] == "Libro II"
    assert [item["chapter"] for item in list_book_chapters(tmp_path, 2)] == [1]
    detail = get_book_chapter(tmp_path, 2, 1)
    assert detail is not None
    assert detail["book"] == 2
    assert detail["matches"][0]["passage_id"] == "IC-B02-C001-U001"
    assert detail["matches"][0]["hir_image_urls"] == ["/media/page/HIR/140"]
    assert detail["matches"][0]["pua_image_urls"] == ["/media/page/PUA/163"]
    assert get_book_chapter(tmp_path, 2, 99) is None

    server = make_server(tmp_path, port=0, run_ids=[])
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    base = f"http://127.0.0.1:{server.server_address[1]}"
    try:
        with urlopen(base + "/api/books") as response:
            api_books = json.loads(response.read().decode("utf-8"))["books"]
        assert [item["book"] for item in api_books] == [1, 2]
        with urlopen(base + "/api/books/2/chapters") as response:
            chapters = json.loads(response.read().decode("utf-8"))["chapters"]
        assert chapters[0]["chapter"] == 1
        with urlopen(base + "/api/books/2/chapters/1") as response:
            chapter = json.loads(response.read().decode("utf-8"))
        assert chapter["book"] == 2
        assert chapter["matches"][0]["hir_image_urls"] == ["/media/page/HIR/140"]
        with urlopen(base + "/api/book1/chapters/1") as response:
            legacy = json.loads(response.read().decode("utf-8"))
        assert legacy["book"] == 1
        assert legacy["matches"][0]["passage_id"] == "IC-B01-C001-U001"
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=2)


def test_msk_viewer_info_render_and_media_endpoint(tmp_path):
    pdf_path = tmp_path / "corpus" / "manuscripts" / "MSK" / "original" / "C. brusselensis.pdf"
    pdf_path.parent.mkdir(parents=True)
    doc = pymupdf.open()
    for _ in range(40):
        doc.new_page(width=195, height=264)
    doc.save(pdf_path)
    doc.close()

    info = get_msk_info(tmp_path)
    assert info["available"] is True
    assert info["page_count"] == 40
    assert info["index_pdf_page"] == 30
    assert info["text_start_pdf_page"] == 31
    assert info["offset_status"] == "partial_offset_identified_pending_review"
    assert info["chapters"] == []
    assert "revisión humana" in info["note"]

    real_chapters = load_msk_chapters(ROOT)
    assert len(real_chapters) == 25
    assert real_chapters[0]["chapter"] == 1 and real_chapters[0]["pdf_page"] == 31
    assert real_chapters[-1]["chapter"] == 25 and real_chapters[-1]["pdf_page"] == 68
    assert all(item["status"] == "pending_review" for item in real_chapters)
    # Dos capítulos pueden comenzar en la misma página (p. ej. PDF 36 y 39).
    pages = [item["pdf_page"] for item in real_chapters]
    assert len(pages) > len(set(pages))

    png = render_msk_page_png(tmp_path, 31)
    assert png is not None and png.startswith(b"\x89PNG")
    assert render_msk_page_png(tmp_path, 999) is None
    # Sin PDF MSK no hay visor disponible.
    empty_root = tmp_path / "sin_msk"
    empty_root.mkdir()
    assert get_msk_info(empty_root)["available"] is False
    assert render_msk_page_png(empty_root, 31) is None

    server = make_server(tmp_path, port=0, run_ids=[])
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    base = f"http://127.0.0.1:{server.server_address[1]}"
    try:
        with urlopen(base + "/api/msk") as response:
            payload = json.loads(response.read().decode("utf-8"))
        assert payload["available"] is True
        assert payload["page_count"] == 40
        with urlopen(base + "/media/msk/31") as response:
            assert response.status == 200
            assert response.read().startswith(b"\x89PNG")
        with urlopen(base + "/assets/index.html") as response:
            html = response.read().decode("utf-8")
        assert 'id="msk-viewer"' in html and "msk-image" in html
        with urlopen(base + "/assets/app.js") as response:
            js = response.read().decode("utf-8")
        assert "/api/msk" in js and "/media/msk/" in js
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=2)
