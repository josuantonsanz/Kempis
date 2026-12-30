import json
from pathlib import Path

import pymupdf
import pytest
import yaml
from typer.testing import CliRunner

from imitatio.cli.main import app
from imitatio.core.hashing import sha256_file
from imitatio.ingest.page_maps import (
    PageMapError,
    build_page_map,
    build_page_maps,
    load_page_map,
    load_page_map_config,
)
from imitatio.ingest.registry import load_registry

ROOT = Path(__file__).resolve().parents[2]
runner = CliRunner()


def _make_pdf(path: Path, pages: int) -> None:
    doc = pymupdf.open()
    for _ in range(pages):
        doc.new_page(width=200, height=300)
    doc.save(path)
    doc.close()


def _tmp_project(tmp_path: Path, *, pages: int = 4) -> Path:
    pdf_dir = tmp_path / "PDFs"
    pdf_dir.mkdir()
    pdf_path = pdf_dir / "sample.pdf"
    _make_pdf(pdf_path, pages)
    registry_data = {
        "schema_version": 1,
        "updated": "2026-12-28",
        "intake_root": "PDFs",
        "sources": [
            {
                "source_id": "TST",
                "category": "edition",
                "type": "printed_edition",
                "priority": "P1",
                "title": "Sample title",
                "imprint": {"place": None, "publisher": None, "year": "1900"},
                "related_witnesses": ["W-TST"],
                "bibliographic_status": "observed_on_title_page_pending_verification",
                "file": {
                    "file_id": "TST-F001",
                    "path": "PDFs/sample.pdf",
                    "bytes": pdf_path.stat().st_size,
                    "sha256": sha256_file(pdf_path),
                    "page_count": pages,
                },
                "rights": {"local_storage": "assumed_allowed"},
            }
        ],
        "not_available": [],
    }
    (tmp_path / "config").mkdir()
    (tmp_path / "config" / "sources.yaml").write_text(
        yaml.safe_dump(registry_data, allow_unicode=True), encoding="utf-8"
    )
    map_data = {
        "schema_version": 1,
        "maps": {
            "TST": {
                "scope": {
                    "label": "Piloto de prueba",
                    "books": [1],
                    "chapters": [1],
                    "complete": False,
                    "description": "Subconjunto de prueba.",
                },
                "identification": {
                    "status": "machine_prepared_pending_review",
                    "human_reviewed": False,
                    "method": ["Texto preexistente y revisión visual."],
                    "notes": ["Mapa de prueba."],
                },
                "pages": [
                    {
                        "pdf_page": 2,
                        "printed_page": "2",
                        "page_type": "text",
                        "role": "duplicate_scan",
                        "book": 1,
                        "chapters": [1],
                        "in_pilot_scope": False,
                        "is_duplicate": True,
                        "primary_pdf_page": 1,
                        "notes": ["Escaneo duplicado."],
                    },
                    {
                        "pdf_page": 1,
                        "printed_page": "1",
                        "page_type": "text",
                        "role": "chapter_opening",
                        "book": 1,
                        "chapters": [1],
                        "in_pilot_scope": True,
                        "is_duplicate": False,
                        "primary_pdf_page": None,
                        "notes": [],
                    },
                    {
                        "pdf_page": 3,
                        "printed_page": "3",
                        "page_type": "text",
                        "role": "next_chapter_boundary",
                        "book": 1,
                        "chapters": [2],
                        "in_pilot_scope": False,
                        "is_duplicate": False,
                        "primary_pdf_page": None,
                        "notes": [],
                    },
                ],
            }
        },
    }
    (tmp_path / "config" / "page-maps.yaml").write_text(
        yaml.safe_dump(map_data, allow_unicode=True), encoding="utf-8"
    )
    return tmp_path


def test_build_page_map_uses_verified_file_facts_and_sorts_pages(tmp_path):
    root = _tmp_project(tmp_path)
    registry = load_registry(root)
    definition = load_page_map_config(root)["maps"]["TST"]
    payload = build_page_map(root, registry, "TST", definition, now="2026-12-28T00:00:00+00:00")
    assert payload["kind"] == "page_map"
    assert payload["source_id"] == "TST"
    assert payload["file_id"] == "TST-F001"
    assert payload["source_sha256"] == sha256_file(root / "PDFs" / "sample.pdf")
    assert payload["source_page_count"] == 4
    assert payload["generated_at"] == "2026-12-28T00:00:00+00:00"
    assert payload["generated_by"] == "imitatio page-map build"
    assert payload["identification"]["status"] == "machine_prepared_pending_review"
    assert payload["identification"]["human_reviewed"] is False
    assert [p["pdf_page"] for p in payload["pages"]] == [1, 2, 3]
    assert payload["summary"] == {
        "pages_mapped": 3,
        "pilot_transcription_pages": 1,
        "pilot_transcription_pdf_pages": [1],
        "duplicate_scans": 1,
    }
    assert payload["pages"][1]["primary_pdf_page"] == 1


def test_build_page_maps_writes_manifest_and_is_idempotent(tmp_path):
    root = _tmp_project(tmp_path)
    registry = load_registry(root)
    written = build_page_maps(root, registry, now="2026-12-28T00:00:00+00:00")
    assert set(written) == {"TST"}
    target = written["TST"]
    assert target == root / "manifests" / "page-maps" / "TST.json"
    first = target.read_bytes()
    build_page_maps(root, registry, now="2026-12-28T00:00:00+00:00")
    assert target.read_bytes() == first
    loaded = load_page_map(root, "TST")
    assert loaded["summary"]["pilot_transcription_pdf_pages"] == [1]


def test_build_page_maps_rejects_unknown_or_unconfigured_source(tmp_path):
    root = _tmp_project(tmp_path)
    registry = load_registry(root)
    with pytest.raises(PageMapError, match="No hay mapa configurado"):
        build_page_maps(root, registry, source_id="NOPE")
    with pytest.raises(PageMapError, match="No existe el mapa"):
        load_page_map(root, "TST")


def test_build_page_map_rejects_tampered_original(tmp_path):
    root = _tmp_project(tmp_path)
    registry = load_registry(root)
    definition = load_page_map_config(root)["maps"]["TST"]
    (root / "PDFs" / "sample.pdf").write_bytes(b"altered")
    with pytest.raises(PageMapError, match="no supera la verificación"):
        build_page_map(root, registry, "TST", definition)


@pytest.mark.parametrize(
    "mutate, message",
    [
        (
            lambda d: d["pages"][0].update({"pdf_page": 9}),
            "fuera de 1..4",
        ),
        (
            lambda d: d["pages"].append(dict(d["pages"][0])),
            "pdf_page duplicada",
        ),
        (
            lambda d: d["pages"][0].update({"primary_pdf_page": 99}),
            "no está en el mapa",
        ),
        (
            lambda d: d["pages"].append(
                {
                    "pdf_page": 4,
                    "printed_page": "2",
                    "page_type": "text",
                    "role": "duplicate_scan",
                    "book": 1,
                    "chapters": [1],
                    "in_pilot_scope": False,
                    "is_duplicate": True,
                    "primary_pdf_page": 2,
                    "notes": [],
                }
            ),
            "a su vez duplicada",
        ),
        (
            lambda d: d["pages"][0].update({"in_pilot_scope": True}),
            "no puede entrar en el piloto",
        ),
        (
            lambda d: d["pages"][1].update({"primary_pdf_page": 2}),
            "debe ser null",
        ),
        (
            lambda d: d["identification"].update({"human_reviewed": True}),
            "no es coherente",
        ),
        (
            lambda d: d["pages"][1].update({"page_type": "invented"}),
            "page_type inválido",
        ),
        (
            lambda d: d["scope"].update({"complete": True}),
            "exige todas las páginas",
        ),
    ],
)
def test_build_page_map_validates_structure_and_duplicates(tmp_path, mutate, message):
    root = _tmp_project(tmp_path)
    registry = load_registry(root)
    definition = load_page_map_config(root)["maps"]["TST"]
    mutate(definition)
    with pytest.raises(PageMapError, match=message):
        build_page_map(root, registry, "TST", definition)


def test_committed_pilot_page_maps_are_consistent_with_registry():
    registry = load_registry(ROOT)
    expected_pilot = {"HIR": 10, "PUA": 11, "PUV": 22}
    # Incluye los duplicados del Libro I y los detectados en los Libros II–IV.
    expected_duplicates = {"HIR": 0, "PUA": 0, "PUV": 248}
    for source_id, pilot_count in expected_pilot.items():
        payload = load_page_map(ROOT, source_id)
        source = registry.get(source_id)
        assert payload["source_path"] == source.file.path
        assert payload["source_sha256"] == source.file.sha256
        assert payload["source_page_count"] == source.file.page_count
        assert payload["scope"]["complete"] is False
        assert payload["scope"]["books"] == [1, 2, 3, 4]
        assert payload["identification"]["status"] == "machine_prepared_pending_review"
        assert payload["identification"]["human_reviewed"] is False
        assert payload["summary"]["pilot_transcription_pages"] == pilot_count
        assert payload["summary"]["duplicate_scans"] == expected_duplicates[source_id]
        pdf_pages = payload["summary"]["pilot_transcription_pdf_pages"]
        assert len(pdf_pages) == pilot_count
        assert len(set(pdf_pages)) == pilot_count
        by_page = {p["pdf_page"]: p for p in payload["pages"]}
        for page in payload["pages"]:
            if page["is_duplicate"]:
                assert page["in_pilot_scope"] is False
                primary = by_page[page["primary_pdf_page"]]
                assert primary["is_duplicate"] is False
            else:
                assert page["primary_pdf_page"] is None
        pilot_pages = [p for p in payload["pages"] if p["in_pilot_scope"]]
        assert [p["pdf_page"] for p in pilot_pages] == pdf_pages
        assert all(not p["is_duplicate"] for p in pilot_pages)


def test_cli_page_map_show_json(project_root):
    result = runner.invoke(
        app, ["--root", str(project_root), "page-map", "show", "PUV", "--json"]
    )
    assert result.exit_code == 0, result.output
    payload = json.loads(result.output)
    assert payload["source_id"] == "PUV"
    assert payload["summary"]["pilot_transcription_pdf_pages"][0] == 156
    assert payload["summary"]["pilot_transcription_pdf_pages"][-1] == 197
