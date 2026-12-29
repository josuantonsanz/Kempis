from pathlib import Path

import pytest
import yaml

from imitatio.ingest.manifests import load_witnesses
from imitatio.ingest.registry import load_registry

ROOT = Path(__file__).resolve().parents[2]


def _source_folder(source) -> Path:
    if source.category == "manuscript_facsimile":
        return ROOT / "corpus" / "manuscripts" / source.source_id
    if source.category == "apparatus":
        return ROOT / "corpus" / "apparatus" / source.source_id
    return ROOT / "corpus" / "editions" / source.source_id


def test_every_registered_source_has_metadata_and_readme():
    registry = load_registry(ROOT)
    for source in registry.sources:
        folder = _source_folder(source)
        metadata_path = folder / "metadata.yaml"
        assert metadata_path.is_file(), f"Falta {metadata_path}"
        assert (folder / "README.md").is_file(), f"Falta README en {folder}"
        meta = yaml.safe_load(metadata_path.read_text(encoding="utf-8"))
        assert meta["source_id"] == source.source_id
        assert meta["file_id"] == source.file.file_id
        assert meta["priority"] == source.priority
        assert meta["bibliographic_status"] == source.bibliographic_status
        # La ficha no duplica el hash: la fuente de verdad es config/sources.yaml
        assert "sha256" not in meta.get("original", {})
        assert meta["original"]["location"] == source.file.path


def test_unavailable_sources_have_placeholder_folders():
    registry = load_registry(ROOT)
    for item in registry.not_available:
        if item.source_id in {"ADV"}:
            continue  # ADV es un identificador editorial pendiente, no una fuente con carpeta
        matches = list((ROOT / "corpus").glob(f"**/{item.source_id}/metadata.yaml"))
        assert matches, f"Sin ficha provisional para {item.source_id}"
        meta = yaml.safe_load(matches[0].read_text(encoding="utf-8"))
        assert meta["status"] == "not_available"
        assert meta["file"] is None


def test_witness_catalogue_consistent_with_sources():
    registry = load_registry(ROOT)
    witnesses = load_witnesses(ROOT)
    ids = {w["witness_id"] for w in witnesses["witnesses"]}
    assert {"W-KEMP", "W-ARON", "W-ADV"} <= ids

    declared = set()
    for source in registry.sources:
        declared.update(source.related_witnesses)
        for wid in source.related_witnesses:
            assert wid in ids, f"{source.source_id} referencia testigo desconocido {wid}"

    for witness in witnesses["witnesses"]:
        for source_id in witness.get("related_sources", []):
            assert source_id in {s.source_id for s in registry.sources}
            source = registry.get(source_id)
            assert witness["witness_id"] in source.related_witnesses

    # Ningún testigo se declara verificado sin verificación real
    for witness in witnesses["witnesses"]:
        assert witness["status"] == "pending_verification"


def test_msk_folder_has_partial_offset_and_no_invented_folios():
    foliation = yaml.safe_load(
        (ROOT / "corpus" / "manuscripts" / "MSK" / "foliation.yaml").read_text(
            encoding="utf-8"
        )
    )
    assert foliation["status"] == "partial_offset_identified_pending_review"
    assert foliation["folios"] == []
    assert foliation["facsimile"]["index_pdf_page"] == 30
    assert foliation["facsimile"]["text_start_pdf_page"] == 31
    assert foliation["facsimile"]["text_end_pdf_page"] == 260
    assert foliation["facsimile"]["book_boundaries"]["book_1"]["text_start_pdf_page"] == 31
    assert foliation["facsimile"]["book_boundaries"]["book_1"]["text_end_pdf_page"] == 72
    assert foliation["facsimile"]["book_boundaries"]["book_2"]["text_start_pdf_page"] == 73
    assert foliation["facsimile"]["folio_numbers"] == []
    chapters = foliation["book_i_chapters"]
    assert [item["chapter"] for item in chapters] == list(range(1, 26))
    assert all(item["status"] == "pending_review" for item in chapters)
    assert all(31 <= item["pdf_page"] <= 68 for item in chapters)
    assert chapters[0]["pdf_page"] == 31
    assert chapters[-1]["pdf_page"] == 68


def test_project_config_declares_python_uv_stack():
    project = yaml.safe_load((ROOT / "config" / "project.yaml").read_text(encoding="utf-8"))
    assert project["stack"]["language"] == "python"
    assert project["stack"]["package_manager"] == "uv"
    assert project["stack"]["frontend_future"] == "python_server_rendered"
    assert not (ROOT / "package.json").exists()


def test_pilot_scope_and_no_manuscript_ocr():
    project = yaml.safe_load((ROOT / "config" / "project.yaml").read_text(encoding="utf-8"))
    pilot = project["pilot"]
    assert pilot["scope"] == "Libro I, capítulos 1-3"
    assert pilot["books"] == [1]
    assert pilot["chapters"] == [1, 2, 3]
    assert pilot["manuscript_ocr"] is False
    assert pilot["sources"] == ["HIR", "PUA", "PUV"]
    assert project["policies"]["manuscript_ocr"] is False

    ocr = yaml.safe_load((ROOT / "config" / "ocr.yaml").read_text(encoding="utf-8"))
    assert ocr["manuscript_ocr"] is False
    assert ocr["pilot"]["chapters"] == [1, 2, 3]

    models = yaml.safe_load((ROOT / "config" / "models.yaml").read_text(encoding="utf-8"))
    assert models["models"]["manuscript_transcription"]["enabled"] is False


@pytest.mark.parametrize(
    "rel",
    [
        "config/publication/devotional.yaml",
        "config/publication/bilingual.yaml",
        "config/publication/philological.yaml",
        "config/publication/complete.yaml",
        "config/normalization.yaml",
        "config/collation.yaml",
        "config/validation.yaml",
        "config/ocr.yaml",
    ],
)
def test_config_files_are_valid_yaml(rel):
    data = yaml.safe_load((ROOT / rel).read_text(encoding="utf-8"))
    assert isinstance(data, dict)
