from pathlib import Path

import yaml

from imitatio.core.hashing import sha256_file
from imitatio.ingest.registry import load_registry

ROOT = Path(__file__).resolve().parents[2]


def test_repository_license_is_attribution_based():
    license_text = (ROOT / "LICENSE").read_text(encoding="utf-8")
    assert license_text.startswith("Attribution 4.0 International")
    assert "Creative Commons Attribution 4.0 International Public License" in license_text
    mit = (ROOT / "LICENSE-MIT.txt").read_text(encoding="utf-8")
    assert mit.startswith("MIT License")
    pyproject = (ROOT / "pyproject.toml").read_text(encoding="utf-8")
    assert "Proprietary" not in pyproject
    assert "CC BY 4.0" in pyproject or "CC-BY-4.0" in pyproject
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    assert "CC BY 4.0" in readme and "MIT" in readme


def test_ui_smells_guide_lives_in_docs():
    assert (ROOT / "docs" / "LLM_UI_SMELLS.md").is_file()
    assert not (ROOT / "LLM_UI_SMELLS.md").exists()


def test_active_sources_have_verified_copy_in_corpus():
    registry = load_registry(ROOT)
    active = [s for s in registry.sources if s.usage_status == "active"]
    assert {s.source_id for s in active} == {"HIR", "PUA", "PUV", "MSK", "POH", "ROS"}
    for source in active:
        assert source.file.path.startswith("corpus/"), source.source_id
        assert source.file.path.endswith(".pdf")
        assert source.file.intake_path == f"PDFs/{Path(source.file.path).name}"
        copy = ROOT / source.file.path
        assert copy.is_file(), f"Falta copia verificada: {source.file.path}"
        assert copy.stat().st_size == source.file.bytes
        assert sha256_file(copy) == source.file.sha256
        meta = yaml.safe_load(
            (copy.parents[1] / "metadata.yaml").read_text(encoding="utf-8")
        )
        assert meta["original"]["location"] == source.file.path
        assert meta["original"]["stored_in_repo"] is True
        assert meta["original"]["copied_into_corpus_dir"] is True


def test_unused_sources_are_not_copied_into_corpus():
    registry = load_registry(ROOT)
    for source_id in ("ADG", "ADP"):
        source = registry.get(source_id)
        assert source.usage_status == "not_used_for_now"
        assert source.file.path == source.file.intake_path
        assert source.file.path.startswith("PDFs/")
        copy_dir = ROOT / "corpus" / "editions" / source_id / "original"
        assert not (copy_dir / Path(source.file.path).name).exists()
