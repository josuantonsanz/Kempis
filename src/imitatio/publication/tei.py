"""Subconjunto TEI mínimo de IMITATIO (ADR-013).

Incluye un validador estructural sin dependencias externas (comprueba
well-formedness, etiquetas y atributos admitidos por `schemas/tei-imitatio.rng`
y la estructura mínima de cabecera/cuerpo) y un constructor de documentos TEI
por capítulo a partir de páginas ya transcritas.

El TEI exportado es derivado: no sustituye a los artefactos OCR de origen.
"""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from xml.etree import ElementTree as ET

TEI_NS = "http://www.tei-c.org/ns/1.0"
XML_NS = "http://www.w3.org/XML/1998/namespace"
SUBSET_VERSION = "0.1"

ALLOWED_ELEMENTS = {
    "TEI", "teiHeader", "fileDesc", "titleStmt", "title", "editor",
    "publicationStmt", "p", "sourceDesc", "bibl", "idno", "encodingDesc",
    "projectDesc", "profileDesc", "langUsage", "language", "revisionDesc",
    "change", "text", "body", "div", "head", "seg", "note", "lb", "pb",
    "choice", "abbr", "expan", "unclear", "gap", "add", "del", "supplied",
    "handShift", "app", "lem", "rdg", "hi", "milestone",
}
# Atributos admitidos por elemento (además de xml:id / xml:lang globales).
ALLOWED_ATTRS = {
    "*": {"xml:id", "xml:lang", "n", "type", "subtype", "facs", "place",
          "confidence", "reason", "extent", "source", "cert", "wit",
          "corresp", "evidence"},
    "idno": {"type"},
    "language": {"ident"},
    "change": {"when"},
    "pb": {"n", "facs"},
    "seg": {"type", "subtype", "n", "confidence"},
    "note": {"type", "place", "n"},
    "app": {"type"},
    "lem": {"wit"},
    "rdg": {"wit"},
}
GLOBAL_ATTRS = {"xml:id", "xml:lang"}
REQUIRED_HEADER_CHILDREN = ("fileDesc",)
REQUIRED_FILEDESC_CHILDREN = ("titleStmt", "publicationStmt", "sourceDesc")


class TeiError(ValueError):
    """Error de estructura o validación del subconjunto TEI."""


def _tag_local(tag: str) -> str:
    return tag.rsplit("}", 1)[-1] if "}" in tag else tag


def _attr_name(name: str) -> str:
    if name == f"{{{XML_NS}}}id":
        return "xml:id"
    if name == f"{{{XML_NS}}}lang":
        return "xml:lang"
    return name


def _check_element(element: ET.Element, path: str, errors: list[str]) -> None:
    tag = _tag_local(element.tag)
    if tag not in ALLOWED_ELEMENTS:
        errors.append(f"{path}: etiqueta no admitida <{tag}>")
    allowed = ALLOWED_ATTRS["*"] | ALLOWED_ATTRS.get(tag, set())
    for raw_name in element.attrib:
        name = _attr_name(raw_name)
        if name not in allowed:
            errors.append(f"{path}/{tag}: atributo no admitido @{name}")
    for child in list(element):
        _check_element(child, f"{path}/{tag}", errors)


def validate_tei_subset(xml: str | bytes | ET.Element) -> list[str]:
    """Devuelve la lista de errores del subconjunto TEI (vacía si es válido)."""
    errors: list[str] = []
    if isinstance(xml, ET.Element):
        root = xml
    else:
        try:
            root = ET.fromstring(xml)
        except ET.ParseError as exc:
            return [f"XML mal formado: {exc}"]
    if _tag_local(root.tag) != "TEI":
        errors.append("La raíz debe ser <TEI>")
        return errors
    if not str(root.tag).startswith("{" + TEI_NS + "}"):
        errors.append("El elemento raíz debe estar en el espacio de nombres TEI")
    _check_element(root, "", errors)
    # Cabecera mínima
    header = next((c for c in root if _tag_local(c.tag) == "teiHeader"), None)
    text = next((c for c in root if _tag_local(c.tag) == "text"), None)
    if header is None:
        errors.append("Falta <teiHeader>")
    else:
        for req in REQUIRED_HEADER_CHILDREN:
            if not any(_tag_local(c.tag) == req for c in header):
                errors.append(f"Falta <{req}> en <teiHeader>")
        filedesc = next((c for c in header if _tag_local(c.tag) == "fileDesc"), None)
        if filedesc is not None:
            for req in REQUIRED_FILEDESC_CHILDREN:
                if not any(_tag_local(c.tag) == req for c in filedesc):
                    errors.append(f"Falta <{req}> en <fileDesc>")
    if text is None:
        errors.append("Falta <text>")
    else:
        body = next((c for c in text if _tag_local(c.tag) == "body"), None)
        if body is None:
            errors.append("Falta <body> en <text>")
        elif not any(_tag_local(c.tag) == "div" for c in body):
            errors.append("Falta <div> dentro de <body>")
    return errors


def _q(tag: str) -> str:
    return f"{{{TEI_NS}}}{tag}"


def _sub(parent: ET.Element, tag: str, text: str | None = None, **attrs: str) -> ET.Element:
    clean_attrs = {k.replace("__", ":"): v for k, v in attrs.items() if v is not None}
    # xml:id / xml:lang necesitan el namespace XML
    final_attrs: dict[str, str] = {}
    for key, value in clean_attrs.items():
        if key == "xml:id":
            final_attrs[f"{{{XML_NS}}}id"] = value
        elif key == "xml:lang":
            final_attrs[f"{{{XML_NS}}}lang"] = value
        else:
            final_attrs[key] = value
    el = ET.SubElement(parent, _q(tag), final_attrs)
    if text is not None:
        el.text = text
    return el


def build_chapter_document(
    *,
    source_id: str,
    source_title: str,
    editor: str | None,
    file_id: str | None,
    book: int,
    chapter: int,
    chapter_number: str | None = None,
    chapter_title: str | None = None,
    chapter_subtitle: str | None = None,
    argumentum: str | None = None,
    book_title: str | None = None,
    book_subtitle: str | None = None,
    pages: list[dict[str, Any]],
    notes: list[dict[str, Any]] | None = None,
    run_id: str | None = None,
    review_status: str = "needs_review",
    language: str = "la",
    generated_at: str | None = None,
) -> ET.Element:
    """Construye un elemento `<TEI>` con un capítulo.

    `pages` es una lista de diccionarios con `pdf_page`, `printed_page`, `facs`
    y `text` (texto de lectura con saltos de línea). Cada página se exporta como
    un `<p>` con `<pb>` al inicio y `<lb/>` entre líneas. Los saltos de párrafo
    y la segmentación fina se añadirán en una fase posterior.
    """
    now = generated_at or datetime.now(timezone.utc).isoformat(timespec="seconds")
    root = ET.Element(_q("TEI"), {f"{{{XML_NS}}}lang": language})
    header = _sub(root, "teiHeader")
    filedesc = _sub(header, "fileDesc")
    titlestmt = _sub(filedesc, "titleStmt")
    _sub(titlestmt, "title", f"{source_id}: Libro {book}, capítulo {chapter}")
    if editor:
        _sub(titlestmt, "editor", editor)
    pub = _sub(filedesc, "publicationStmt")
    _sub(pub, "p", "Proyecto IMITATIO — edición filológica digital de De Imitatione Christi (exportación derivada).")
    source = _sub(filedesc, "sourceDesc")
    bibl = _sub(source, "bibl")
    _sub(bibl, "idno", source_id, type="source_id")
    _sub(bibl, "title", source_title)
    if file_id:
        _sub(bibl, "idno", file_id, type="file_id")
    enc = _sub(header, "encodingDesc")
    pdesc = _sub(enc, "projectDesc")
    _sub(
        pdesc,
        "p",
        "Subconjunto TEI de IMITATIO (ADR-013, versión "
        f"{SUBSET_VERSION}); convenciones EDR-005: s alta→s, acentos conservados, "
        "marcas de Hirsche como ⟨marca⟩, notas separadas, marcas rítmicas en "
        "seg type=rhythm_mark.",
    )
    prof = _sub(header, "profileDesc")
    langusage = _sub(prof, "langUsage")
    _sub(langusage, "language", "latín" if language == "la" else language, ident=language)
    rev = _sub(header, "revisionDesc")
    change_text = f"Exportación TEI derivada; estado {review_status}"
    if run_id:
        change_text += f"; run {run_id}"
    _sub(rev, "change", change_text, when=now)

    text = _sub(root, "text")
    body = _sub(text, "body")
    book_div = _sub(body, "div", type="book", n=str(book), **{"xml:id": f"IC-B{book:02d}"})
    if book_title:
        _sub(book_div, "head", book_title, type="book_title")
    if book_subtitle:
        _sub(book_div, "head", book_subtitle, type="book_subtitle")
    chapter_div = _sub(
        book_div,
        "div",
        type="chapter",
        n=str(chapter),
        **{"xml:id": f"IC-B{book:02d}-C{chapter:03d}"},
    )
    if chapter_number:
        _sub(chapter_div, "head", chapter_number, type="chapter_number")
    if chapter_title:
        _sub(chapter_div, "head", chapter_title, type="chapter_title")
    if chapter_subtitle:
        _sub(chapter_div, "head", chapter_subtitle, type="chapter_subtitle")
    if argumentum:
        arg = _sub(chapter_div, "p", argumentum, type="argumentum")
        arg.set("n", "argumentum")

    for page in pages:
        text_value = str(page.get("text") or "")
        p_attrs: dict[str, str] = {}
        if page.get("type"):
            p_attrs["type"] = str(page["type"])
        p_el = _sub(chapter_div, "p", None, **p_attrs)
        pb_attrs: dict[str, str] = {}
        if page.get("printed_page") is not None:
            pb_attrs["n"] = str(page["printed_page"])
        if page.get("facs"):
            pb_attrs["facs"] = str(page["facs"])
        pb = _sub(p_el, "pb", **pb_attrs)
        # El texto se añade como colas de <pb>/<lb/>: una línea física por nodo.
        lines = text_value.split("\n")
        current = pb
        for index, line in enumerate(lines):
            if line:
                current.tail = (current.tail or "") + line
            if index < len(lines) - 1:
                current = _sub(p_el, "lb")

    # Notas opcionales (marginalia / footnotes) en el capítulo.
    for note in notes or []:
        attrs = {
            "type": str(note.get("type") or "marginal"),
            "place": str(note.get("place") or "margin"),
        }
        if note.get("n") is not None:
            attrs["n"] = str(note["n"])
        if note.get("xml_id"):
            attrs["xml:id"] = str(note["xml_id"])
        note_el = _sub(chapter_div, "note", None, **attrs)
        note_lines = str(note.get("text") or "").split("\n")
        current = note_el
        for idx, line in enumerate(note_lines):
            if line:
                if current is note_el:
                    note_el.text = line
                else:
                    current.tail = (current.tail or "") + line
            if idx < len(note_lines) - 1:
                current = _sub(note_el, "lb")
    return root


def to_xml_string(root: ET.Element) -> str:
    ET.register_namespace("", TEI_NS)
    ET.indent(root, space="  ")
    return ET.tostring(root, encoding="unicode", xml_declaration=False) + "\n"


def write_tei(path: Path, root: ET.Element) -> None:
    errors = validate_tei_subset(root)
    if errors:
        raise TeiError("; ".join(errors))
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(to_xml_string(root), encoding="utf-8")
    tmp.replace(path)
