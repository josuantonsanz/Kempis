"""Fixtures comunes de pruebas. Ninguna prueba llama a APIs externas."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))


@pytest.fixture(scope="session")
def project_root() -> Path:
    return ROOT


@pytest.fixture
def synthetic_pdf(tmp_path: Path) -> Path:
    """PDF sintético de 3 páginas: dos con texto latino y una sin texto."""
    import pymupdf

    pdf_path = tmp_path / "synthetic.pdf"
    doc = pymupdf.open()
    page = doc.new_page(width=300, height=400)
    page.insert_text((36, 60), "Oportet, a1, a2 = Opta, h2, i2.")
    page2 = doc.new_page(width=300, height=400)
    page2.insert_text((36, 60), "opto, ceteri.")
    doc.new_page(width=300, height=400)  # página 3 sin capa de texto
    doc.set_metadata({"title": "Synthetic witness", "author": "tests"})
    doc.save(pdf_path)
    doc.close()
    return pdf_path
