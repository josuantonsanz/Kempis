import json
import threading
from pathlib import Path
from urllib.request import urlopen

from PIL import Image

from imitatio.review.library import (
    get_page,
    list_pages,
    page_image_path,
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
        assert ".compare-grid" in css
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=2)

    assert (ASSETS_DIR / "index.html").is_file()
    assert (ASSETS_DIR / "app.js").is_file()
    assert (ASSETS_DIR / "app.css").is_file()
