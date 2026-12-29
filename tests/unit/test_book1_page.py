from imitatio.publication.book1_page import render_book1_page


def _chapters():
    return [
        {
            "chapter": 1,
            "hir_title": "De imitatione Christi <et contemptu>.",
            "pua_title": "DE IMITATIONE CHRISTI.",
            "matches": [
                {
                    "passage_id": "IC-B01-C001-U001",
                    "unit": 1,
                    "section_marker": "I",
                    "hir_text": "I. Qui sequitur me & non ambulat <in> tenebris.",
                    "hir_pages": [58],
                    "pua_fragments": [
                        {
                            "seq": 1,
                            "verse": 1,
                            "section_marker": "I",
                            "text": "I 1 Ut sequitur me non ambulat in tenebris.",
                            "pages": [73],
                        }
                    ],
                    "pua_pages": [73],
                    "relation": "one_to_many",
                    "similarity": 0.9,
                }
            ],
            "hir_apparatus": [
                {"pdf_page": 60, "text": "Confer ad v. 1 & argumentum."}
            ],
            "puv_pages": [
                {
                    "pdf_page": 156,
                    "printed_page": "68",
                    "role": "title_apparatus",
                    "text": "VARIANTES DU LIVRE I / <TITRE> & texte.",
                }
            ],
        },
        {
            "chapter": 2,
            "hir_title": "De humili sentire sui ipsius.",
            "pua_title": "DE HUMILI SENTIRE SUI IPSIUS.",
            "matches": [],
            "hir_apparatus": [],
            "puv_pages": [],
        },
    ]


def test_render_book1_page_two_columns_and_escaping():
    html = render_book1_page(
        _chapters(), generated_at="2026-12-29T10:00:00+00:00", run_id="test-run"
    )
    assert "HIR y PUA a dos columnas" in html
    assert "Borrador mecánico" in html
    assert "No es la edición publicada" in html
    assert 'id="cap-1"' in html
    assert 'id="cap-2"' in html
    assert "IC-B01-C001-U001" in html
    assert "Hirsche 1891" in html and "Puyol, Aronensis 1886" in html
    assert "Qui sequitur me &amp; non ambulat &lt;in&gt; tenebris." in html
    assert "De imitatione Christi &lt;et contemptu&gt;." in html
    assert "Confer ad v. 1 &amp; argumentum." in html
    assert "VARIANTES DU LIVRE I / &lt;TITRE&gt; &amp; texte." in html
    assert "Aparato crítico de Hirsche" in html
    assert "Aparato de variantes de PUV" in html
    assert "test-run" in html
    # El texto de los datos nunca se inyecta como HTML/script.
    assert "<et contemptu>" not in html
    assert "<in> tenebris" not in html
    assert "&lt;TITRE&gt;" in html


def test_render_book1_page_empty_chapter_fallback():
    html = render_book1_page(_chapters()[1:], generated_at="2026-12-29T10:00:00+00:00")
    assert "Sin fragmentos concordados en este capítulo." in html
    assert "Cap. 2" in html


def test_render_book1_page_uses_fine_sections_when_present():
    chapters = _chapters()
    chapters[0]["sections"] = [
        {
            "passage_id": "IC-B01-C001-U001",
            "section_marker": "I",
            "hir_pages": [58],
            "rows": [
                {
                    "fine_id": "IC-B01-C001-U001-F001",
                    "row_number": 1,
                    "hir_text": "I. Qui sequitur me non ambulat in tenebris.",
                    "similarity": 0.9,
                    "empty_hir": False,
                    "pua": {
                        "seq": 1,
                        "verse": 1,
                        "section_marker": "I",
                        "text": "I 1 Ut sequitur me non ambulat in tenebris.",
                        "pages": [73],
                    },
                },
                {
                    "fine_id": "IC-B01-C001-U001-F002",
                    "row_number": 2,
                    "hir_text": "",
                    "similarity": 0.0,
                    "empty_hir": True,
                    "pua": {
                        "seq": 2,
                        "verse": 2,
                        "section_marker": None,
                        "text": "2 Alia verba.",
                        "pages": [73],
                    },
                },
            ],
        }
    ]
    html = render_book1_page(chapters, generated_at="2026-12-29T10:00:00+00:00")
    assert "b1-section" in html
    assert "Sección I" in html
    assert "IC-B01-C001-U001-F001" in html
    assert "Sin texto HIR alineado en esta fila" in html
    assert "1 sección(es) HIR · 2 fila(s) finas PUA" in html
    assert "cortes finos por sección" in html


def test_render_book1_page_variants_at_row_and_pending_details():
    chapters = _chapters()
    chapters[0]["sections"] = [
        {
            "passage_id": "IC-B01-C001-U001",
            "section_marker": "I",
            "hir_pages": [58],
            "rows": [
                {
                    "fine_id": "IC-B01-C001-U001-F001",
                    "row_number": 1,
                    "hir_text": "I. Qui sequitur me non ambulat in tenebris.",
                    "similarity": 0.9,
                    "empty_hir": False,
                    "pua": {
                        "seq": 1,
                        "verse": 1,
                        "section_marker": "I",
                        "text": "I 1 Ut sequitur me non ambulat in tenebris.",
                        "pages": [73],
                    },
                    "variants": [
                        {
                            "variant_id": "VAR-PUV-P0158-page-S007",
                            "lemma": "hæc sunt verba Christi",
                            "categories": ["LEX"],
                            "locator": "PUV PDF 158 · p. 70 · entrada 2)",
                            "readings": [
                                {
                                    "text": "hæc verba sunt Christi",
                                    "kind": "variant",
                                    "attribution": "r2",
                                },
                                {
                                    "text": None,
                                    "kind": "omission",
                                    "attribution": "x3",
                                },
                            ],
                            "commentaries": [
                                {"kind": "philological_note", "text": "Nota de Puyol."}
                            ],
                            "notes": ["Extracción mecánica de PUV."],
                        }
                    ],
                }
            ],
        }
    ]
    chapters[0]["pending_variants"] = [
        {
            "variant_id": "PUV-P0156-page__S003",
            "lemma": "Sans titre.",
            "categories": [],
            "locator": "PUV PDF 156",
            "readings": [],
            "commentaries": [],
            "notes": ["pendiente de asignar a fragmento"],
        }
    ]
    html = render_book1_page(chapters, generated_at="2026-12-29T10:00:00+00:00")
    assert "b1-variants" in html
    assert "PUV · variantes de Puyol (1)" in html
    assert "VAR-PUV-P0158-page-S007" in html
    assert "hæc verba sunt Christi" in html
    assert "omisión" in html and "(omisión)" in html
    assert "Comentario de Puyol" in html
    assert "Entradas de PUV pendientes de asignar a un fragmento (1)" in html
    assert "1</strong> variante(s) de PUV" in html
