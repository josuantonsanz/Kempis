import json
from pathlib import Path

import pymupdf
import yaml

from imitatio.core.hashing import sha256_file
from imitatio.ingest.manifests import build_manifests
from imitatio.ingest.registry import load_registry
from imitatio.models.source import SourcesRegistry


def _make_pdf(path: Path) -> int:
    doc = pymupdf.open()
    doc.new_page(width=200, height=300)
    doc.new_page(width=200, height=300)
    doc.save(path)
    doc.close()
    return 2


def _tmp_project(tmp_path: Path) -> tuple[Path, SourcesRegistry]:
    pdf_dir = tmp_path / "PDFs"
    pdf_dir.mkdir()
    pdf_path = pdf_dir / "sample.pdf"
    pages = _make_pdf(pdf_path)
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
        "not_available": [
            {"source_id": "MISS", "description": "Fuente ausente", "priority": "P1"}
        ],
    }
    (tmp_path / "config").mkdir()
    (tmp_path / "config" / "sources.yaml").write_text(
        yaml.safe_dump(registry_data, allow_unicode=True), encoding="utf-8"
    )
    (tmp_path / "config" / "witnesses.yaml").write_text(
        yaml.safe_dump(
            {
                "schema_version": 1,
                "updated": "2026-12-28",
                "witnesses": [
                    {
                        "witness_id": "W-TST",
                        "editorial_name": "Testis",
                        "status": "pending_verification",
                        "related_sources": ["TST"],
                    }
                ],
            },
            allow_unicode=True,
        ),
        encoding="utf-8",
    )
    return tmp_path, load_registry(tmp_path)


def test_build_manifests_writes_all_files_with_consistent_data(tmp_path):
    root, registry = _tmp_project(tmp_path)
    written = build_manifests(root, registry, now="2026-12-28T00:00:00+00:00")
    assert set(written) == {"sources", "rights", "witnesses", "bibliography"}
    for path in written.values():
        assert path.is_file()

    inventory = json.loads(written["sources"].read_text(encoding="utf-8"))
    assert inventory["generated_at"] == "2026-12-28T00:00:00+00:00"
    entry = inventory["sources"][0]
    assert entry["source_id"] == "TST"
    assert entry["verification"]["ok"] is True
    assert entry["verification"]["actual_page_count"] == 2
    assert inventory["not_available"][0]["source_id"] == "MISS"

    rights = json.loads(written["rights"].read_text(encoding="utf-8"))
    row = rights["sources"][0]
    assert row["source_id"] == "TST"
    assert row["local_storage"] == "assumed_allowed"
    # Las dimensiones no declaradas quedan en pending, no en allowed
    assert row["external_api_processing"] == "pending"
    assert row["public_facsimile"] == "pending"
    assert rights["dimensions"]["external_api_processing"]["pending"] == 1

    witnesses = json.loads(written["witnesses"].read_text(encoding="utf-8"))
    assert witnesses["witnesses"][0]["witness_id"] == "W-TST"
    assert witnesses["status"] == "pending_verification"

    bibliography = json.loads(written["bibliography"].read_text(encoding="utf-8"))
    bib = bibliography["entries"][0]
    assert bib["title"] == "Sample title"
    assert bib["imprint"]["place"] is None          # desconocido, no inventado
    assert bib["bibliographic_status"].endswith("pending_verification")


def test_build_manifests_is_idempotent_and_notices_tampering(tmp_path):
    root, registry = _tmp_project(tmp_path)
    build_manifests(root, registry, now="2026-12-28T00:00:00+00:00")
    again = build_manifests(root, registry, now="2026-12-28T00:00:00+00:00")
    inventory = json.loads(again["sources"].read_text(encoding="utf-8"))
    assert inventory["sources"][0]["verification"]["ok"] is True

    # Si el original cambia, el inventario debe reflejarlo (no ocultar el fallo)
    (root / "PDFs" / "sample.pdf").write_bytes(b"altered")
    build_manifests(root, registry, now="2026-12-28T01:00:00+00:00")
    inventory = json.loads(again["sources"].read_text(encoding="utf-8"))
    verification = inventory["sources"][0]["verification"]
    assert verification["ok"] is False
    assert verification["bytes_ok"] is False
    assert verification["sha256_ok"] is False
    assert verification["problems"]
