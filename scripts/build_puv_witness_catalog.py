"""Genera el catálogo de testigos de Puyol (config/witnesses.yaml) a partir de
las páginas introductorias de PUV (pp. VI-VII, 8-10 y 35-36; PDF 44-45, 66-69,
103-104), OCRizadas en el run `puv-intro-sigles-20261228-02`.

El catálogo queda en estado `pending_verification`: los datos proceden de una
extracción mecánica y de la lectura atenta de las imágenes, sin verificación
humana ni cotejo con catálogos bibliográficos externos. Las discrepancias
tipográficas observadas en las tablas de Puyol se conservan en notas.

Uso: uv run python scripts/build_puv_witness_catalog.py
"""

from __future__ import annotations

from pathlib import Path
import yaml

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "config" / "witnesses.yaml"

# (witness_id, siglum_primary, sigla_all, abbreviated_name, editorial_name,
#  library, shelfmark, books_sequence, books_note, kind, extra_notes)
# books_sequence=None significa que Documents collationnés no lo enumera o no
# se ha podido leer con seguridad.
DATA = [
    # --- a-d ---
    ("W-ARON", "a1", ["a1"], "Aron.", "Aronensis", "Bibl. Roy. de Turin", None, [1, 2, 3, 4], None, "manuscript", []),
    ("W-RAVEN", "a2", ["a2"], "Raven.", "Ravennatensis", "Bibl. Communale de Ravenne", None, [1, 2, 4, 3], None, "manuscript", []),
    ("W-ANGEL", "b1", ["b1"], "Angel.", "Angelicanus", "Bibl. Angel. de Rome", None, [1, 2, 4], None, "manuscript", []),
    ("W-CAV", "b2", ["b2"], "Cav.", "Cavensis", "Bibl. Nat. de Paris", "mss. lat. 13,599", [1, 2, 3, 4], None, "manuscript", []),
    ("W-ADV", "c1", ["c1"], "Adv.", "Advocatis", "Bibl. du Chapitre de Verceil", None, [1, 2, 3, 4], None, "manuscript", []),
    ("W-EST", "c2", ["c2"], "Est.", "Estensis", "Bibl. de Modène", None, [1, 2, 3, 4], None, "manuscript", []),
    ("W-GEORG", "c3", ["c3"], "Georg.", "Georgianus", "Bibl. de l'Univ. de Padoue", "950", [1, 2, 3, 4], None, "manuscript", []),
    ("W-BOB", "d1", ["d1"], "Bob.", "Bobbiensis", "Bibl. Nat. de Paris", "mss. lat. 13,598", [1, 2, 3, 4], None, "manuscript", []),
    ("W-PANOR", "d2", ["d2"], "Panor.", "Panormitanus", "Bibl. Nat. de Palerme", None, [1, 2, 3, 4], None, "manuscript", []),
    ("W-VATIC", "d3", ["d3"], "Vat.", "Vaticanus", "Bibl. Vaticane", "mss. 9230", [1, 2, 3, 4], None, "manuscript", []),
    # --- e-g ---
    ("W-CHIG", "e1", ["e1"], "Chig.", "Chigianus", "Bibl. Chigiana, Rome", None, [1, 2, 3, 4], None, "manuscript", []),
    ("W-FLOR", "e2", ["e2"], "Flor.", "Florentinus", "Bibl. de Florence", "mss. 2733. B 3", [1, 2, 3, 4], None, "manuscript", [
        "La tabla de p. VI (PDF 44) imprime «Flor. c2.» (repetido con Est. c2.); la de p. VII (PDF 45) da e2 Flor. Se adopta e2 y se conserva la discrepancia."
    ]),
    ("W-PAP", "e3", ["e3"], "Pap.", "Papiensis", "Bibl. de Brera, Milan", None, [1, 2, 3, 4], None, "manuscript", []),
    ("W-VENET", "e4", ["e4"], "Venet.", None, None, None, None, "No consta en Documents collationnés (pp. 8-10); Puyol cita la edición «Le Venetus de 1483» entre las Éditions Princeps (p. 10).", "printed_edition", [
        "Identificación como edición impresa pendiente de verificar; se conserva el siglum literal e4."
    ]),
    ("W-MANT", "f1", ["f1"], "Mant.", "Mantuanus", "Bibl. Nat. de Paris", "mss. lat. 13,603", [1, 2, 3, 4], None, "manuscript", []),
    ("W-PARM", "f2", ["f2"], "Parm.", "Parmensis", "Bibl. Imp. de Saint-Pétersbourg", None, [1, 2, 3, 4], None, "manuscript", []),
    ("W-JUSTIN", "g1", ["g1"], "Justin.", "Justinianus", "Bibl. Ambroisienne de Milan", "ms. 36", [1, 2, 3, 4], None, "manuscript", []),
    ("W-SANGER", "g2", ["g2"], "Sanger.", "Sangermanensis", "Bibl. Nat. de Paris", "mss. lat. 13,601", [1, 2, 3, 4], None, "manuscript", []),
    ("W-BELLOVAC", "g3", ["g3"], "Bellovac.", "Bellovacensis", "Beauvais", None, [1, 2, 3, 4], None, "manuscript", [
        "Presente en la tabla de p. VI (PDF 44: «Bellovac. g3.») y en Documents collationnés, pero omitido en la lista de p. VII (PDF 45)."
    ]),
    # --- h-l ---
    ("W-CAPP", "h1", ["h1"], "Capp.", "Capponianus", "Bibl. Vatic.", "Capp. 116", [1, 2], None, "manuscript", []),
    ("W-MARC", "h2", ["h2"], "Marc.", "Marcianus", "Bibl. de S. Marc, Venise", "mss. lat. 111.109", [1, 2, 3, 4], None, "manuscript", []),
    ("W-UNIV", "i1", ["i1"], "Univ.", "Universitatis", "Bibl. de l'Univ. de Padoue", "mss. 743", [1, 2, 3, 4], None, "manuscript", []),
    ("W-VERON", "i2", ["i2"], "Veron.", "Veronensis", "Bibl. Nat. de Paris", "mss. lat. 18,089", [1, 2, 3, 4], None, "manuscript", []),
    ("W-BLES", "l1", ["l1"], "Bles.", "Blesensis", "Bibl. Nat. de Paris", "mss. lat. 2922", [1, 2], None, "manuscript", []),
    ("W-PARC2", "l2", ["l2"], "Parc. 2", None, None, None, None, "No localizado en Documents collationnés (pp. 8-10); sigla en p. VII.", "unknown", [
        "Posible Parcensis 2; expansión no verificada en esta página."
    ]),
    ("W-SLUS", "l3", ["l3"], "Slus.", "Slusianus", "Bibl. Nat. de Paris", "mss. lat. 13,601", [1, 2, 3, 4], None, "manuscript", []),
    # --- m ---
    ("W-ALLAT", "m1", ["m1"], "Allat.", "Allatianus", "Bibl. Nat. de Paris", "mss. lat. 13,605", [1, 2, 3, 4], None, "manuscript", []),
    ("W-INDESD3", "m2", ["m2"], "Indesd. 3", "Indesdorfensis III", "Bibl. Roy. de Munich", "mss. lat. 7521", [1], None, "manuscript", []),
    ("W-MELL2", "m3", ["m3"], "Mell. 2", None, None, None, None, "No localizado en Documents collationnés (pp. 8-10); sigla en p. VII.", "unknown", [
        "Posible Mellicensis 2; expansión no verificada en esta página."
    ]),
    ("W-MELL1", "m4", ["m4"], "Mell. 1", None, None, None, None, "No localizado en Documents collationnés (pp. 8-10); sigla en p. VII.", "unknown", [
        "Posible Mellicensis 1; expansión no verificada en esta página."
    ]),
    ("W-PALAT2", "m5", ["m5"], "Palat. 2", "Palatinus II", "Bibl. Vatic.", "mss. Pal. lat. 415", [1, 2, 3], None, "manuscript", []),
    ("W-SALSB", "m6", ["m6"], "Salsb.", None, None, None, None, "No localizado en Documents collationnés (pp. 8-10); sigla en p. VII.", "unknown", [
        "Posible Salisburgensis; expansión no verificada en esta página."
    ]),
    ("W-BURAN", "m7", ["m7"], "Bur.", "Buranus, ou Benedictoburanus", "Bibl. Roy. de Munich", "mss. lat. 4619", [2, 3, 4], None, "manuscript", []),
    ("W-AVEN3", "m8", ["m8"], "Aven. 3", None, None, None, None, "No localizado en Documents collationnés (pp. 8-10); sigla en p. VII.", "unknown", [
        "Posible Avenionensis III; expansión no verificada en esta página."
    ]),
    # --- n-o ---
    ("W-INDESD1", "n1", ["n1"], "Indesd. 1", "Indesdorfensis I", "Bibl. Roy. de Munich", "mss. lat. 7830", [1, 2, 3], None, "manuscript", []),
    ("W-WEIH", "n2", ["n2"], "Weih.", "Weihenstephanensis", "Bibl. Roy. de Munich", "mss. lat. 21,701", [1, 2, 3], None, "manuscript", []),
    ("W-WEING", "n3", ["n3"], "Weing.", None, None, None, None, "No localizado en Documents collationnés (pp. 8-10); sigla en p. VII.", "unknown", [
        "Posible Weingartensis; expansión no verificada en esta página."
    ]),
    ("W-ZAINER", "n4", ["n4"], "Zainer", None, None, None, None, "No consta en Documents collationnés (pp. 8-10); Puyol cita «L'incunable de Gunther Zainer» entre las Éditions Princeps (p. 10).", "printed_edition", [
        "Identificación como edición impresa pendiente de verificar; se conserva el siglum literal n4."
    ]),
    ("W-MAZAR", "o1", ["o1"], "Mazar.", "Mazarinaeus", "Bibl. Nat. de Paris", "mss. lat. 3592", [1], None, "manuscript", []),
    ("W-PALAT1", "o2", ["o2"], "Palat. 1", "Palatinus I", "Bibl. Vatic.", "mss. Pal. lat. 719", [1], None, "manuscript", []),
    # --- p-q ---
    ("W-AVEN2", "p1", ["p1", "u1"], "Aven. 2", "Avenionensis II", "Bibl. Nat. de Paris", "mss. lat. 13,604", [1, 2, 3], "fragments de IV", "manuscript", [
        "Puyol da dos siglas para el mismo testimonio: «Aven. 2 p1, u1» (p. VI); en p. VII: «p1 Aven. 2 (u1)» y «u1 Aven. 2 (p1)». Se codifica un solo witness_id con alias p1/u1."
    ]),
    ("W-PALAT3", "p2", ["p2"], "Palat. 3", "Palatinus III", "Bibl. Vatic.", "mss. Pal. lat. 419", [3, 2], None, "manuscript", []),
    ("W-BAMB", "p3", ["p3"], "Bamb.", "Bambergensis", "Bibl. Casan. de Rome", None, [1, 2, 3, 4], None, "manuscript", []),
    ("W-PAD", "p5", ["p5"], "Pad.", "Paduanus", "Bibl. de l'Univ. de Padoue", "513", [2, 3, 4], None, "manuscript", []),
    ("W-REBD", "q1", ["q1"], "Rebd.", "Rebdorfensis", "Bibl. Nat. de Paris", "mss. lat. 10,706", [1, 2, 3, 4], None, "manuscript", []),
    ("W-PARIS1", "q2", ["q2"], "Paris. 1", "Parisiensis I", "Bibl. Nat. de Paris", "mss. lat. 10,714", [1], None, "manuscript", [
        "La tabla de p. VI (PDF 44) imprime «Pari. 1 q1.» (repetido q1 con Rebd.); la de p. VII (PDF 45) da q2 Paris. 1. Se adopta q2 y se conserva la discrepancia."
    ]),
    # --- r-s ---
    ("W-AVEN1", "r1", ["r1"], "Aven. 1", "Avenionensis I", "Bibl. Nat. de Paris", "mss. lat. 13,600", [1, 2, 3], None, "manuscript", []),
    ("W-CELEST", "r2", ["r2"], "Celest.", "Celestinorum", "Bibl. Roy. de Turin", None, [1, 2, 3], None, "manuscript", []),
    ("W-LEB", "r3", ["r3"], "Leb.", "Lebeuf", "Bibl. de l'Arsenal, Paris", "no 950", [1, 2, 3], None, "manuscript", []),
    ("W-PREP", "r4", ["r4"], "Prep.", "Prepensis", "Bibl. Nat. de Palerme", None, [1, 2, 3], None, "manuscript", []),
    ("W-GAESD", "s1", ["s1"], "Gaesd.", "Gaësdonckensis", "Bibl. du collège de Gaësdonck", None, [1, 2, 3, 4], None, "manuscript", []),
    ("W-KEMP", "s2", ["s2"], "Kemp.", "Kempisianus", "Bibl. Roy. de Bruxelles", "5855-5861", [1, 2, 4, 3], None, "manuscript", []),
    ("W-GRAM", "s3", ["s3"], "Gram.", "Grammontensis, ou Gerardimontensis", "Bibl. Nat. de Paris", "mss. lat. 13,596", [1, 2, 3, 4], None, "manuscript", []),
    ("W-THEVEN", "s4", ["s4"], "Theven.", "Thevenotianus", "Bibl. Nat. de Paris", "mss. lat. 3591", [1], None, "manuscript", []),
    ("W-AFFLIGH", "s5", ["s5"], "Affligh.", "Afflighemensis", "Bibl. Maz. de Paris", None, [3], None, "manuscript", []),
    # --- u-z ---
    ("W-PARIS2", "u2", ["u2"], "Paris. 2", "Parisiensis II", "Bibl. Nat. de Paris", "mss. lat. 10,715", [2, 1, 3, 4], None, "manuscript", []),
    ("W-PARIS3", "u3", ["u3"], "Paris. 3", "Parisiensis III", "Bibl. Nat. de Paris", "mss. lat. 13,602", None, "La línea de Documents collationnés no enumera los libros; el Tableau (p. 35) lo incluye en «Livre I (10 mss)».", "manuscript", []),
    ("W-NICOL", "v1", ["v1"], "Nicol.", "Nicolaitanus Passaviensis", "Bibl. Roy. de Munich", "mss. lat. 16,232", [1], None, "manuscript", []),
    ("W-OCHSENH", "v2", ["v2"], "Ochsenh.", "Ochsenhausen", "Bibl. Nat. de Paris", "Nouv. acq. Lat. 226", [1], None, "manuscript", []),
    ("W-METENS1", "x1", ["x1"], "Metens. 1", "Metensis", "Bibl. Nat. de Paris", "mss. lat. 2980", [1], "Le chapitre xxiv du L. I.", "manuscript", [
        "La tabla de siglas distingue Metens. 1 (x1) y Metens. 2 (x2); Documents collationnés solo ofrece un «Metensis». Se asigna x1 al Metensis descrito (cap. xxiv del L. I) y x2 queda sin descripción localizada."
    ]),
    ("W-METENS2", "x2", ["x2"], "Metens. 2", None, None, None, None, "No localizado en Documents collationnés (pp. 8-10); sigla en p. VII.", "unknown", []),
    ("W-PARC1", "x3", ["x3"], "Parc. 1", None, None, None, None, "No localizado en Documents collationnés (pp. 8-10); sigla en p. VII.", "unknown", []),
    ("W-PARC3", "x4", ["x4"], "Parc. 3", None, None, None, None, "No localizado en Documents collationnés (pp. 8-10); sigla en p. VII.", "unknown", []),
    ("W-STAMP", "x5", ["x5"], "Stamp.", "Stamparum", "Bibl. Nat. de Paris, Cabinet des Estampes", "E a 2", [1], "fragments de III", "manuscript", []),
    ("W-ABBATISV", "y1", ["y1"], "Abbatisv.", "Abbatisvillæus", "Bibl. Nat. de Paris", "mss. lat. 13,758", [1, 2], "Les 8 derniers chapitres du L. I et le L. II.", "manuscript", [
        "La lectura del nombre completo en la imagen es dudosa (OCR: «Abbatisvillerus»); el siglum y1 y la abreviatura Abbatisv. son claros."
    ]),
    ("W-ALTEMP", "y2", ["y2"], "Alt.", "Altempsianus", "Bibl. Casan. de Rome", "mss. lat. A. V. 40", [2, 3, 1], None, "manuscript", []),
    ("W-DELAM", "y3", ["y3"], "Delam.", "Delamare", "Bibl. Nat. de Paris", "mss. lat. 3629", [2, 3, 1], None, "manuscript", []),
]

# Campos que ya existían y deben conservarse (identidad editorial y fuentes
# relacionadas); el resto de campos descriptivos se actualiza con PUV.
PRESERVE = {"proposed_sigla", "related_sources", "notes"}


def main() -> None:
    existing_data = yaml.safe_load(OUT.read_text(encoding="utf-8"))
    existing = {w["witness_id"]: w for w in existing_data.get("witnesses", [])}
    witnesses = []
    for (
        wid, siglum, sigla_all, abbrev, editorial, library, shelfmark,
        books, books_note, kind, extra_notes,
    ) in DATA:
        old = existing.get(wid, {})
        notes = []
        for note in old.get("notes", []) or []:
            notes.append(note)
        for note in extra_notes:
            if note not in notes:
                notes.append(note)
        notes.append(
            "Extraído de PUV, páginas introductorias: tablas de siglas PDF 44-45 "
            "(pp. VI-VII), Documents collationnés PDF 66-69 (pp. 8-11) y Tableau "
            "des mss PDF 103-104 (pp. 35-36); run OCR puv-intro-sigles-20261228-02. "
            "Pendiente de verificación humana."
        )
        entry = {
            "witness_id": wid,
            "puyol_siglum": siglum,
            "puyol_sigla": list(sigla_all),
            "abbreviated_name": abbrev,
            "editorial_name": editorial if editorial is not None else old.get("editorial_name"),
            "library": library,
            "shelfmark": shelfmark,
            "books_sequence": books,
            "books_note": books_note,
            "contains_book_i": (1 in books) if books is not None else None,
            "witness_kind": kind,
            "proposed_sigla": old.get("proposed_sigla"),
            "status": "pending_verification",
            "related_sources": old.get("related_sources", []),
            "notes": notes,
        }
        witnesses.append(entry)

    # El catálogo de siglas tiene 68 siglas; p1/u1 son alias del mismo testigo,
    # por lo que quedan 67 testigos. Comprobación de cobertura de siglas.
    all_sigla = [s for w in witnesses for s in w["puyol_sigla"]]
    assert len(witnesses) == 67, len(witnesses)
    assert len(all_sigla) == 68, len(all_sigla)
    assert len(set(all_sigla)) == 68, "siglas duplicadas"

    out = {
        "schema_version": 2,
        "updated": "2026-12-28",
        "status": "pending_verification",
        "catalog_source": "PUV, páginas introductorias, OCR run puv-intro-sigles-20261228-02 (revisión humana pendiente)",
        "sigla_table_discrepancies": [
            "p. VI (PDF 44): «Flor. c2.»; p. VII (PDF 45): «e2 Flor.». Se adopta e2 y se anota la discrepancia.",
            "p. VI (PDF 44): «Pari. 1 q1.»; p. VII (PDF 45): «q2 Paris. 1.». Se adopta q2 y se anota la discrepancia.",
            "p. VI (PDF 44): «Bellovac. g3.»; falta en la lista de p. VII (PDF 45).",
            "p. VII: «p1 Aven. 2 (u1)» y «u1 Aven. 2 (p1)» se codifican como un solo testigo W-AVEN2 con alias p1/u1.",
            "La tabla de p. VI dice «Abbatisv. y1.»; el OCR de Documents collationnés leyó «Abbatisvillerus»; nombre completo pendiente de verificar.",
            "Siglas de p. VII sin entrada localizada en Documents collationnés (pp. 8-10): Mell. 1 (m4), Mell. 2 (m3), Parc. 1 (x3), Parc. 2 (l2), Parc. 3 (x4), Salsb. (m6), Weing. (n3), Metens. 2 (x2), Aven. 3 (m8); Zainer (n4) y Venet. (e4) se asocian a Éditions Princeps.",
            "Calvet (Musée Calvet, Avignon, n° 329; L. IV) aparece en Documents collationnés sin siglum en la tabla de pp. VI-VII y se excluye de la lista de siglas; se anota como documento sin sigla.",
        ],
        "witnesses": witnesses,
    }
    OUT.write_text(
        yaml.safe_dump(out, allow_unicode=True, sort_keys=False, width=100),
        encoding="utf-8",
    )
    print(f"Catálogo escrito en {OUT}: {len(witnesses)} testigos, {len(all_sigla)} siglas")


if __name__ == "__main__":
    main()
