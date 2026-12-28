import yaml
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def test_puv_witness_catalog_covers_sigla_table_and_aliases():
    data = yaml.safe_load(
        (ROOT / "config" / "witnesses.yaml").read_text(encoding="utf-8")
    )
    witnesses = data["witnesses"]
    assert data["status"] == "pending_verification"
    assert len(witnesses) == 67
    sigla = [s for w in witnesses for s in w["puyol_sigla"]]
    assert len(sigla) == 68
    assert len(set(sigla)) == 68
    assert all(w["status"] == "pending_verification" for w in witnesses)
    assert all(w["witness_id"].startswith("W-") for w in witnesses)

    ids = {w["witness_id"]: w for w in witnesses}
    assert ids["W-ARON"]["puyol_sigla"] == ["a1"]
    assert ids["W-KEMP"]["puyol_sigla"] == ["s2"]
    # p1 y u1 son dos siglas de Puyol para el mismo Avenionensis II.
    assert ids["W-AVEN2"]["puyol_sigla"] == ["p1", "u1"]
    assert ids["W-AVEN2"]["editorial_name"] == "Avenionensis II"
    # g3 falta en la lista de p. VII pero está en p. VI y en Documents.
    assert ids["W-BELLOVAC"]["puyol_sigla"] == ["g3"]
    # Discrepancias tipográficas conservadas en notas.
    assert any("Flor. c2" in n for n in ids["W-FLOR"]["notes"])
    assert any("q1" in n for n in ids["W-PARIS1"]["notes"])
    # Los libros presentes se conservan en el orden impreso.
    assert ids["W-RAVEN"]["books_sequence"] == [1, 2, 4, 3]
    assert ids["W-KEMP"]["books_sequence"] == [1, 2, 4, 3]
    assert ids["W-BURAN"]["contains_book_i"] is False
    assert ids["W-PARIS3"]["contains_book_i"] is None
    assert data["sigla_table_discrepancies"]


def test_puv_witness_catalog_source_consistency():
    witnesses = yaml.safe_load(
        (ROOT / "config" / "witnesses.yaml").read_text(encoding="utf-8")
    )["witnesses"]
    by_id = {w["witness_id"]: w for w in witnesses}
    # Los testimonios ya existentes conservan sus fuentes relacionadas.
    assert by_id["W-ARON"]["related_sources"] == ["PUA"]
    assert by_id["W-ADV"]["related_sources"] == ["ADG", "ADP"]
    assert by_id["W-KEMP"]["related_sources"] == ["HIR", "MSK", "POH"]
    # Los nuevos no inventan fuentes relacionadas.
    assert by_id["W-AVEN2"]["related_sources"] == []
