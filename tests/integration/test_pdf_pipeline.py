import json
from pathlib import Path

import pytest
from typer.testing import CliRunner

from imitatio.cli.main import app
from imitatio.core.hashing import sha256_file
from imitatio.images.pdf import (
    extract_embedded_text,
    inspect_pdf,
    render_pages,
)

runner = CliRunner()


def test_inspect_pdf_reports_pages_and_embedded_text(synthetic_pdf):
    info = inspect_pdf(synthetic_pdf)
    assert info.page_count == 3
    assert info.pages_with_embedded_text == 2
    assert info.metadata.get("title") == "Synthetic witness"


def test_render_pages_creates_images_and_manifest(synthetic_pdf, tmp_path):
    out = tmp_path / "images"
    manifest = render_pages(synthetic_pdf, [1, 3], out, dpi=72, image_format="png")
    assert set(manifest["pages"]) == {"1", "3"}
    assert manifest["source_sha256"] == sha256_file(synthetic_pdf)
    for page, entry in manifest["pages"].items():
        target = out / entry["file"]
        assert target.is_file()
        assert entry["sha256"] == sha256_file(target)
        assert entry["bytes"] > 0
    assert (out / "manifest.json").is_file()
    # Reejecución idempotente: no duplica ni pierde entradas
    manifest2 = render_pages(synthetic_pdf, [2], out, dpi=72, image_format="png")
    assert set(manifest2["pages"]) == {"1", "2", "3"}


def test_render_pages_rejects_unsupported_format(synthetic_pdf, tmp_path):
    with pytest.raises(ValueError):
        render_pages(synthetic_pdf, [1], tmp_path, image_format="jpg")


def test_extract_embedded_text_keeps_page_separation(synthetic_pdf, tmp_path):
    out = tmp_path / "ocr"
    manifest = extract_embedded_text(synthetic_pdf, [1, 2, 3], out)
    assert manifest["pages"]["1"]["has_text"] is True
    assert manifest["pages"]["2"]["has_text"] is True
    assert manifest["pages"]["3"]["has_text"] is False
    assert "Oportet, a1, a2" in (out / "page-0001.txt").read_text(encoding="utf-8")
    assert (out / "page-0003.txt").read_text(encoding="utf-8") == ""


def test_cli_version():
    result = runner.invoke(app, ["--version"])
    assert result.exit_code == 0
    assert "imitatio 0.1.0" in result.output


def test_cli_quota_status_json(project_root):
    result = runner.invoke(
        app, ["--root", str(project_root), "quota", "status", "--json"]
    )
    assert result.exit_code == 0, result.output
    payload = json.loads(result.output)
    assert payload["limit"] == 10_000_000
    assert payload["enforcement"] == "hard"
    assert payload["provider"] == "openai"
    assert payload["timezone"] == "Europe/Madrid"
    assert payload["includes"] == ["input", "output"]


def test_real_sources_verify_when_originals_present(project_root):
    """Verifica integridad de los originales del intake si están presentes."""
    if not (project_root / "PDFs").is_dir():
        pytest.skip("Intake PDFs/ no disponible en este entorno")
    result = runner.invoke(
        app, ["--root", str(project_root), "source", "verify", "--all", "--json"]
    )
    assert result.exit_code == 0, result.output
    results = json.loads(result.output)
    assert len(results) == 8
    assert all(r["ok"] for r in results), [r for r in results if not r["ok"]]
