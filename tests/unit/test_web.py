import json
from pathlib import Path

import yaml
from typer.testing import CliRunner

from imitatio.cli.main import app
from imitatio.publication.web import collect_status, render_site

ROOT = Path(__file__).resolve().parents[2]
runner = CliRunner()


def test_render_site_generates_expected_files_and_status(tmp_path):
    out = tmp_path / "site"
    result = render_site(ROOT, output_dir=out)
    written = set(result["files"])
    assert {
        "index.html",
        "styles.css",
        "site.js",
        "data/status.json",
        "data/reader.json",
        "CNAME",
        ".nojekyll",
    } <= written
    assert (out / "CNAME").read_text(encoding="utf-8").strip() == "kempis.glosasdeguardia.es"
    assert (out / ".nojekyll").is_file()

    status = json.loads((out / "data/status.json").read_text(encoding="utf-8"))
    assert status["site"]["custom_domain"] == "kempis.glosasdeguardia.es"
    assert status["site"]["repository_url"] == "https://github.com/josuantonsanz/Kempis"
    stats = status["stats"]
    assert stats["sources_registered"] == 8
    assert stats["sources_verified"] == 8
    assert stats["sources_active"] == 6
    assert stats["sources_not_used_for_now"] == 2
    assert stats["pages_registered"] == 3659
    assert stats["rights_all_allowed"] is True
    assert stats["witnesses_total"] == 67
    # No hay transcripciones L3/L4 todavía: la edición debe permanecer vacía.
    assert stats["transcription_pages"] == 0
    assert status["edition"]["available"] is False
    assert len(status["sources"]) == 8
    assert {s["source_id"] for s in status["sources"]} == {
        "HIR",
        "PUA",
        "PUV",
        "MSK",
        "ADG",
        "ADP",
        "POH",
        "ROS",
    }
    hir = next(s for s in status["sources"] if s["source_id"] == "HIR")
    assert hir["role"] == "base_text"
    assert hir["path"].startswith("corpus/editions/HIR/original/")
    assert hir["intake_path"] == "PDFs/Hirsche - Kempensis.pdf"
    assert hir["repository_dir"].endswith("/corpus/editions/HIR")

    reader = json.loads((out / "data" / "reader.json").read_text(encoding="utf-8"))
    assert reader["meta"]["human_reviewed"] is False
    assert reader["meta"]["status"] == "machine_prepared_pending_review"
    assert reader["stats"]["chapters"] == 25
    assert reader["stats"]["total_variants"] == 1066
    assert reader["stats"]["PUA"]["entries"] > 0
    assert reader["stats"]["HIR"]["entries"] > 0
    assert reader["stats"]["books"] == 3
    assert reader["stats"]["total_chapters"] == 55
    assert len(reader["witnesses"]) == 67
    assert len(reader["chapters"]) == 25
    assert [item["book"] for item in reader["books"]] == [1, 2, 4]
    book2 = reader["books"][1]
    assert book2["label"] == "Libro II"
    assert book2["stats"]["chapters"] == 12
    assert book2["stats"]["total_variants"] > 0
    assert book2["stats"]["PUA"]["entries"] > 0
    assert book2["stats"]["HIR"]["entries"] > 0
    assert len(book2["chapters"]) == 12
    book2_chone = book2["chapters"][0]
    assert book2_chone["titles"]["HIR"] == "De interna conversatione."
    for version in ("PUA", "HIR"):
        assert book2_chone["versions"][version]["sections"]
        assert book2_chone["versions"][version]["marks"] > 0
        assert book2_chone["versions"][version]["total_variants"] > 0
    book4 = reader["books"][2]
    assert book4["label"] == "Libro IV"
    assert book4["stats"]["chapters"] == 18
    assert book4["stats"]["total_variants"] == 0
    assert len(book4["chapters"]) == 18
    book4_chone = book4["chapters"][0]
    for version in ("PUA", "HIR"):
        assert book4_chone["versions"][version]["sections"]
        assert book4_chone["versions"][version]["marks"] == 0
    chapter_one = reader["chapters"][0]
    assert chapter_one["chapter"] == 1
    for version in ("PUA", "HIR"):
        data = chapter_one["versions"][version]
        assert data["sections"]
        assert data["marks"] > 0
        texts: list[str] = []
        has_marks = False
        for section in data["sections"]:
            for paragraph in section["paragraphs"]:
                if paragraph.get("lines"):
                    for line in paragraph["lines"]:
                        texts.append(line["text"])
                        has_marks = has_marks or bool(line.get("marks"))
                else:
                    texts.append(paragraph["text"])
                    has_marks = has_marks or bool(paragraph.get("marks"))
        text = " ".join(texts)
        assert "⟨marca⟩" not in text
        assert has_marks
    assert chapter_one["titles"]["PUA"] == (
        "De imitatione Christi, et contemptu omnium vanitatum mundi."
    )
    assert chapter_one["titles"]["HIR"] == (
        "De imitatione Christi et contemptu omnium vanitatum mundi."
    )
    chapter_four = next(item for item in reader["chapters"] if item["chapter"] == 4)
    assert chapter_four["titles"]["PUA"] == "De prudentia in agendis."
    assert chapter_one["versions"]["PUA"]["sections"][0]["paragraphs"][0]["text"].startswith(
        "Ut sequitur"
    )
    hir_first_paragraph = chapter_one["versions"]["HIR"]["sections"][0]["paragraphs"][0]
    assert hir_first_paragraph["lines"][0]["text"] == (
        "Qui sequitur me non ambulat in tenebris:"
    )
    assert hir_first_paragraph["lines"][1]["text"] == "dicit Dominus."
    assert reader["entries"]["PUA"]
    assert reader["entries"]["HIR"]

    css = (out / "styles.css").read_text(encoding="utf-8")
    assert "--paper:" in css
    assert "width: min(430px" in css or "min(430px" in css
    assert "variant-mark" in css
    assert "apparatus-popover" in css
    assert "max-width: 44rem" in css
    assert ".hir-paragraph .text-line" in css
    assert "@media (max-width: 920px)" in css
    assert "fonts.googleapis" not in css
    assert "linear-gradient" not in css

    js = (out / "site.js").read_text(encoding="utf-8")
    assert "reader.json" in js
    assert "version-button" in js
    assert "book-select" in js
    assert "apparatus-popover" in js
    assert "info-panel" in js
    assert "witness-filter" in js

    html = (out / "index.html").read_text(encoding="utf-8")
    assert 'lang="es"' in html
    assert "IMITATIO" in html
    assert 'id="book-select"' in html
    assert 'id="toc-list"' in html
    assert 'id="reader"' in html
    assert 'id="info-toggle"' in html
    assert 'id="info-panel"' in html
    assert 'id="apparatus-popover"' in html
    assert 'data-version="PUA"' in html
    assert 'data-version="HIR"' in html
    assert 'class="version-button is-active" data-version="HIR"' in html
    assert "experimentos/" not in html
    assert "Todavía no hay texto transcrito" not in html
    assert '<script src="site.js" defer></script>' in html
    assert "https://fonts." not in html and "cdn." not in html


def test_render_site_is_idempotent_and_preserves_experiments(tmp_path):
    out = tmp_path / "site"
    experiment = out / "experimentos" / "propio.html"
    experiment.parent.mkdir(parents=True)
    experiment.write_text("<!doctype html><title>prueba propia</title>", encoding="utf-8")
    render_site(ROOT, output_dir=out)
    first = (out / "index.html").read_text(encoding="utf-8")
    first_status = (out / "data" / "status.json").read_text(encoding="utf-8")
    first_js = (out / "site.js").read_text(encoding="utf-8")
    first_reader = (out / "data" / "reader.json").read_text(encoding="utf-8")
    render_site(ROOT, output_dir=out)
    assert (out / "index.html").read_text(encoding="utf-8") == first
    assert (out / "data" / "status.json").read_text(encoding="utf-8") == first_status
    assert (out / "site.js").read_text(encoding="utf-8") == first_js
    assert (out / "data" / "reader.json").read_text(encoding="utf-8") == first_reader
    assert experiment.is_file(), "web build no debe borrar los experimentos del responsable"


def _synthetic_project(tmp_path: Path) -> Path:
    (tmp_path / "config" / "publication").mkdir(parents=True)
    (tmp_path / "config" / "project.yaml").write_text(
        yaml.safe_dump(
            {
                "project": {
                    "id": "imitatio-christi",
                    "name": "IMITATIO",
                    "work": "De Imitatione Christi",
                    "version": "0.1.0",
                    "spec_version": "1.0.2",
                    "status": "foundation",
                },
                "editorial": {"base_text": "HIR"},
                "policies": {"manuscript_ocr": False},
                "pilot": {
                    "scope": "Libro I, capítulos 1-3",
                    "sources": ["HIR"],
                    "manuscript_ocr": False,
                    "status": "sample_executed_remaining_pending_authorization",
                },
            },
            allow_unicode=True,
        ),
        encoding="utf-8",
    )
    (tmp_path / "config" / "publication" / "web.yaml").write_text(
        yaml.safe_dump(
            {
                "id": "web",
                "site": {
                    "output_dir": "publication/web",
                    "custom_domain": "kempis.glosasdeguardia.es",
                    "repository_url": "https://github.com/josuantonsanz/Kempis",
                    "repository_branch": "main",
                    "experiments_dir": "experimentos",
                    "edition_enabled": False,
                },
                "license": {"content": "CC-BY-4.0", "code": "MIT"},
            }
        ),
        encoding="utf-8",
    )
    (tmp_path / "config" / "sources.yaml").write_text(
        yaml.safe_dump(
            {
                "schema_version": 1,
                "updated": "2026-12-28",
                "intake_root": "PDFs",
                "sources": [
                    {
                        "source_id": "TST",
                        "category": "edition",
                        "type": "printed_edition",
                        "priority": "P2",
                        "title": "<script>alert('x')</script>",
                        "editor": "Editor <b>falso</b>",
                        "imprint": {"year": "1900"},
                        "file": {
                            "file_id": "TST-F001",
                            "path": "PDFs/test.pdf",
                            "bytes": 10,
                            "sha256": "0" * 64,
                            "page_count": 1,
                        },
                    }
                ],
            },
            allow_unicode=True,
        ),
        encoding="utf-8",
    )
    (tmp_path / "config" / "witnesses.yaml").write_text(
        yaml.safe_dump(
            {
                "witnesses": [
                    {"witness_id": "W-TST", "status": "pending_verification"}
                ]
            }
        ),
        encoding="utf-8",
    )
    return tmp_path


def test_render_site_escapes_untrusted_metadata(tmp_path):
    root = _synthetic_project(tmp_path)
    out = tmp_path / "out"
    render_site(root, output_dir=out)
    html = (out / "index.html").read_text(encoding="utf-8")
    assert "<script>alert" not in html
    assert "<b>falso</b>" not in html
    assert 'id="reader"' in html
    status = json.loads((out / "data" / "status.json").read_text(encoding="utf-8"))
    assert status["stats"]["sources_registered"] == 1
    assert status["edition"]["available"] is False
    reader = json.loads((out / "data" / "reader.json").read_text(encoding="utf-8"))
    assert reader["chapters"] == []
    assert reader["stats"]["chapters"] == 0


def test_cli_web_build(tmp_path):
    out = tmp_path / "site"
    result = runner.invoke(
        app, ["--root", str(ROOT), "web", "build", "--output", str(out)]
    )
    assert result.exit_code == 0, result.output
    assert "Sitio generado" in result.output
    assert "edición disponible: no" in result.output
    assert (out / "index.html").is_file()
    assert (out / "data" / "reader.json").is_file()


def test_collect_status_uses_real_counts():
    status = collect_status(ROOT)
    assert status["stats"]["pages_active"] == sum(
        s["pages"] for s in status["sources"] if s["usage_status"] == "active"
    )
    assert status["editorial"]["punctuation_policy"] == "modern_values_with_function_label"
    assert status["editorial"]["manuscript_collation"] == "deferred_to_owner_in_app"
