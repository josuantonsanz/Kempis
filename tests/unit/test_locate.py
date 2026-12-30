from pathlib import Path
import json

import pymupdf
import yaml

from imitatio.review.locate import (
    locate_in_page,
    match_tokens,
    merge_highlight_boxes,
    merge_paragraph_boxes,
)


def _write_config(root: Path, pdf_path: Path) -> None:
    (root / "config").mkdir(parents=True, exist_ok=True)
    (root / "config" / "sources.yaml").write_text(
        yaml.safe_dump(
            {
                "sources": [
                    {
                        "source_id": "TST",
                        "file": {"path": pdf_path.relative_to(root).as_posix()},
                    }
                ]
            },
            allow_unicode=True,
        ),
        encoding="utf-8",
    )


def _make_pdf(path: Path) -> None:
    doc = pymupdf.open()
    page = doc.new_page(width=300, height=600)
    page.insert_text((30, 60), "Alpha beta gamma", fontsize=12)
    page.insert_text((30, 260), "Delta epsilon", fontsize=12)
    page.insert_text((30, 500), "Alpha beta omega", fontsize=12)
    path.parent.mkdir(parents=True, exist_ok=True)
    doc.save(path)
    doc.close()


def test_match_tokens_normalizes_long_s_and_ligatures():
    assert match_tokens("Qui ſequitur me æternum") == [
        "qui",
        "sequitur",
        "me",
        "aeternum",
    ]
    assert match_tokens("fequitur ftudium fanctum") == [
        "sequitur",
        "studium",
        "sanctum",
    ]
    assert match_tokens("stabisᶜ") == ["stabis"]


def test_locate_in_page_returns_normalized_boxes_and_uses_hint(tmp_path):
    pdf_path = tmp_path / "corpus" / "TST" / "original" / "test.pdf"
    _make_pdf(pdf_path)
    _write_config(tmp_path, pdf_path)
    boxes = locate_in_page(tmp_path, "TST", 1, "Alpha beta gamma")
    assert len(boxes) == 1
    box = boxes[0]
    assert 0.0 <= box["x"] < 0.2
    assert 0.05 <= box["y"] < 0.16
    assert box["w"] > 0.2
    assert box["h"] > 0.0
    # El mismo lema aparece dos veces; el hint elige la aparición inferior.
    lower = locate_in_page(tmp_path, "TST", 1, "Alpha beta", hint_fraction=0.85)
    assert lower and lower[0]["y"] > 0.6
    upper = locate_in_page(tmp_path, "TST", 1, "Alpha beta", hint_fraction=0.12)
    assert upper and upper[0]["y"] < 0.2
    # Texto ausente: no se inventan cajas.
    assert locate_in_page(tmp_path, "TST", 1, "no existe esta frase") == []


def test_merge_highlight_boxes_returns_single_enclosing_area():
    boxes = [
        {"x": 0.1, "y": 0.2, "w": 0.3, "h": 0.02},
        {"x": 0.25, "y": 0.25, "w": 0.5, "h": 0.03},
        {"x": 0.05, "y": 0.31, "w": 0.2, "h": 0.02},
    ]
    area = merge_highlight_boxes(boxes)
    assert area == [{"x": 0.05, "y": 0.2, "w": 0.7, "h": 0.13}]
    assert merge_highlight_boxes([]) == []


def test_merge_paragraph_boxes_groups_lines_by_vertical_gap():
    boxes = [
        {"x": 0.10, "y": 0.100, "w": 0.60, "h": 0.020},
        {"x": 0.50, "y": 0.102, "w": 0.20, "h": 0.020},
        {"x": 0.12, "y": 0.125, "w": 0.55, "h": 0.020},
        {"x": 0.10, "y": 0.185, "w": 0.58, "h": 0.020},
    ]
    blocks = merge_paragraph_boxes(boxes)
    assert len(blocks) == 2
    assert blocks[0] == {"x": 0.1, "y": 0.1, "w": 0.6, "h": 0.045}
    assert blocks[1] == {"x": 0.1, "y": 0.185, "w": 0.58, "h": 0.02}
    assert merge_paragraph_boxes([]) == []


def test_locate_pua_uses_fuzzy_visual_lines(tmp_path):
    pdf_path = tmp_path / "corpus" / "editions" / "PUA" / "original" / "test.pdf"
    doc = pymupdf.open()
    page = doc.new_page(width=600, height=800)
    page.insert_text((120, 120), "fequitur me non ambulat in tenebris", fontsize=14)
    page.insert_text((120, 150), "Hoc facit verbum fanctum et iustum", fontsize=14)
    pdf_path.parent.mkdir(parents=True, exist_ok=True)
    doc.save(pdf_path)
    doc.close()
    (tmp_path / "config").mkdir(parents=True, exist_ok=True)
    (tmp_path / "config" / "sources.yaml").write_text(
        yaml.safe_dump(
            {
                "sources": [
                    {
                        "source_id": "PUA",
                        "file": {"path": pdf_path.relative_to(tmp_path).as_posix()},
                    }
                ]
            },
            allow_unicode=True,
        ),
        encoding="utf-8",
    )
    boxes = locate_in_page(
        tmp_path,
        "PUA",
        1,
        "Sequitur me non ambulat in tenebris\nHoc facit verbum sanctum et iustum",
    )
    assert len(boxes) >= 1
    union_bottom = max(box["y"] + box["h"] for box in boxes)
    assert union_bottom > 0.12


def test_locate_in_page_handles_pdf_without_text_layer(tmp_path):
    pdf_path = tmp_path / "corpus" / "TST" / "original" / "empty.pdf"
    doc = pymupdf.open()
    doc.new_page(width=100, height=100)
    pdf_path.parent.mkdir(parents=True, exist_ok=True)
    doc.save(pdf_path)
    doc.close()
    _write_config(tmp_path, pdf_path)
    assert locate_in_page(tmp_path, "TST", 1, "Alpha beta") == []
    assert locate_in_page(tmp_path, "XXX", 1, "Alpha beta") == []
