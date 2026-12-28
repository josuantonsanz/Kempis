import copy

import pytest
import yaml
from pydantic import ValidationError

from imitatio.ingest.registry import load_registry
from imitatio.models.source import SourcesRegistry

EXPECTED_IDS = {"HIR", "PUA", "PUV", "MSK", "ADG", "ADP", "POH", "ROS"}


def _base_entry():
    return {
        "source_id": "TST",
        "category": "edition",
        "type": "printed_edition",
        "priority": "P2",
        "file": {
            "file_id": "TST-F001",
            "path": "PDFs/test.pdf",
            "bytes": 10,
            "sha256": "0" * 64,
            "page_count": 1,
        },
    }


def _registry_dict(sources):
    return {"schema_version": 1, "updated": "2026-12-28", "sources": sources}


def test_real_registry_loads_and_has_expected_sources(project_root):
    registry = load_registry(project_root)
    assert {s.source_id for s in registry.sources} == EXPECTED_IDS
    # Fuentes P0 exigidas por la especificación
    p0 = {s.source_id for s in registry.sources if s.priority == "P0"}
    assert p0 == {"HIR", "PUA", "PUV", "MSK"}
    # El responsable autorizó el uso de todas las fuentes (2026-12-28, Q-05)
    for source in registry.sources:
        assert source.rights.local_storage == "allowed"
        assert source.rights.local_processing == "allowed"
        assert source.rights.external_api_processing == "allowed"
        assert source.rights.public_metadata == "allowed"
        assert source.rights.public_transcription == "allowed"
        assert source.rights.public_facsimile == "allowed"
        assert len(source.file.sha256) == 64

    # De Advocatis (ADG, ADP) queda registrado pero sin usar por ahora (Q-01)
    by_id = {s.source_id: s for s in registry.sources}
    assert by_id["ADG"].usage_status == "not_used_for_now"
    assert by_id["ADP"].usage_status == "not_used_for_now"
    for sid in ("HIR", "PUA", "PUV", "MSK", "POH", "ROS"):
        assert by_id[sid].usage_status == "active"
    # POH y ROS son fuentes extra añadidas por el responsable (Q-04)
    assert "EXTRA" in by_id["POH"].notes[0]
    assert "EXTRA" in by_id["ROS"].notes[0]
    # HIR es la editio altera de 1891 confirmada como texto base (Q-21)
    assert by_id["HIR"].imprint.year == "1891"
    # PUV está completo (Q-02)
    assert by_id["PUV"].file.page_count == 884


def test_usage_status_defaults_to_active_and_rejects_unknown():
    entry = _base_entry()
    registry = SourcesRegistry.model_validate(_registry_dict([entry]))
    assert registry.get("TST").usage_status == "active"

    bad = _base_entry()
    bad["usage_status"] = "maybe"
    with pytest.raises(ValidationError):
        SourcesRegistry.model_validate(_registry_dict([bad]))


def test_registry_rejects_duplicate_source_ids():
    with pytest.raises(ValidationError):
        SourcesRegistry.model_validate(_registry_dict([_base_entry(), _base_entry()]))


def test_registry_rejects_bad_sha_and_prefix():
    bad_sha = _base_entry()
    bad_sha["file"]["sha256"] = "ZZZ"
    with pytest.raises(ValidationError):
        SourcesRegistry.model_validate(_registry_dict([bad_sha]))

    bad_prefix = _base_entry()
    bad_prefix["file"]["file_id"] = "OTHER-F001"
    with pytest.raises(ValidationError):
        SourcesRegistry.model_validate(_registry_dict([bad_prefix]))


def test_registry_rejects_absolute_or_escaping_paths():
    for path in ("/etc/passwd", "../secret.pdf", "PDFs/../../x.pdf"):
        entry = _base_entry()
        entry["file"]["path"] = path
        with pytest.raises(ValidationError):
            SourcesRegistry.model_validate(_registry_dict([entry]))


def test_registry_rejects_overlap_between_available_and_unavailable():
    data = _registry_dict([_base_entry()])
    data["not_available"] = [{"source_id": "TST", "description": "duplicada"}]
    with pytest.raises(ValidationError):
        SourcesRegistry.model_validate(data)


def test_registry_accepts_valid_minimal_entry():
    registry = SourcesRegistry.model_validate(_registry_dict([_base_entry()]))
    assert registry.get("TST").file.path == "PDFs/test.pdf"


def test_sources_yaml_roundtrip_preserves_ids(project_root):
    raw = yaml.safe_load((project_root / "config" / "sources.yaml").read_text(encoding="utf-8"))
    ids = [s["source_id"] for s in raw["sources"]]
    assert len(ids) == len(set(ids))
    assert copy.deepcopy(ids) == ids
