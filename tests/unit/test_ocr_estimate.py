import json
import shutil
from pathlib import Path

import pytest
import yaml
from PIL import Image

from imitatio.core.hashing import sha256_file
from imitatio.ocr.estimate import (
    EstimationError,
    estimate_image_tokens,
    estimate_pilot,
    split_frontmatter,
)

ROOT = Path(__file__).resolve().parents[2]


def test_estimate_image_tokens_matches_official_example_for_1024_square():
    result = estimate_image_tokens(1024, 1024)
    assert result["patches"] == 1024
    assert result["image_tokens"] == 1229  # ceil(1024 * 1.2)
    assert result["scaled_width_px"] == 1024


def test_estimate_image_tokens_small_image_and_limits():
    assert estimate_image_tokens(100, 100)["patches"] == 16
    assert estimate_image_tokens(100, 100)["image_tokens"] == 20
    with pytest.raises(EstimationError, match="supera el límite"):
        estimate_image_tokens(7000, 7000)


def test_split_frontmatter_requires_yaml_and_body(tmp_path):
    meta, body = split_frontmatter("---\nversion: '1'\n---\n\nCuerpo\n")
    assert meta == {"version": "1"}
    assert body == "Cuerpo"
    with pytest.raises(EstimationError):
        split_frontmatter("sin frontmatter")
    with pytest.raises(EstimationError):
        split_frontmatter("---\nversion: '1'\n---\n")


def _minimal_estimate_project(tmp_path: Path) -> Path:
    (tmp_path / "config").mkdir()
    shutil.copy(ROOT / "config" / "models.yaml", tmp_path / "config" / "models.yaml")
    ocr = yaml.safe_load((ROOT / "config" / "ocr.yaml").read_text(encoding="utf-8"))
    ocr["pilot"]["sources"] = ["PUA"]
    (tmp_path / "config" / "ocr.yaml").write_text(
        yaml.safe_dump(ocr, allow_unicode=True), encoding="utf-8"
    )
    shutil.copytree(ROOT / "prompts", tmp_path / "prompts")
    shutil.copytree(ROOT / "schemas", tmp_path / "schemas")

    image_dir = tmp_path / "data" / "images" / "PUA" / "300dpi"
    image_dir.mkdir(parents=True)
    image_path = image_dir / "page-0001.png"
    Image.new("RGB", (1024, 1024), "white").save(image_path)
    image_sha = sha256_file(image_path)
    (image_dir / "manifest.json").write_text(
        json.dumps(
            {
                "pages": {
                    "1": {
                        "pdf_page": 1,
                        "file": "page-0001.png",
                        "sha256": image_sha,
                    }
                }
            }
        ),
        encoding="utf-8",
    )

    maps_dir = tmp_path / "manifests" / "page-maps"
    maps_dir.parent.mkdir(parents=True)
    maps_dir.mkdir()
    (maps_dir / "PUA.json").write_text(
        json.dumps(
            {
                "kind": "page_map",
                "source_id": "PUA",
                "pages": [
                    {
                        "pdf_page": 1,
                        "printed_page": "1",
                        "chapters": [1],
                        "in_pilot_scope": True,
                    }
                ],
                "summary": {"pilot_transcription_pdf_pages": [1]},
            }
        ),
        encoding="utf-8",
    )
    return tmp_path


def test_estimate_pilot_uses_real_images_maps_and_prompts(tmp_path):
    root = _minimal_estimate_project(tmp_path)
    estimate = estimate_pilot(root, now="2026-12-28T00:00:00+00:00")
    assert estimate["api_calls_made"] == 0
    assert estimate["totals"]["pages"] == 1
    page = estimate["sources"][0]["pages"][0]
    assert page["image_tokens"] == 1229
    assert page["width_px"] == 1024
    assert page["output_token_cap"] == 12000
    assert page["input_tokens"] == 1229 + page["text_tokens_estimate"]
    assert estimate["totals"]["total_token_cap"] == page["input_tokens"] + 12000
    assert estimate["quota"]["fits_within_daily_limit"] is True
    assert estimate["sources"][0]["prompt"]["extension_prompt"].endswith("puyol-v2.md")


def test_estimate_pilot_rejects_tampered_rendered_image(tmp_path):
    root = _minimal_estimate_project(tmp_path)
    image_path = root / "data" / "images" / "PUA" / "300dpi" / "page-0001.png"
    Image.new("RGB", (1000, 1000), "white").save(image_path)
    with pytest.raises(EstimationError, match="no coincide con su manifiesto"):
        estimate_pilot(root)


def test_estimate_pilot_requires_rendered_images(tmp_path):
    root = _minimal_estimate_project(tmp_path)
    shutil.rmtree(root / "data" / "images")
    with pytest.raises(EstimationError, match="Faltan las imágenes"):
        estimate_pilot(root)
