"""Genera la página experimental con la lectura mecánica del piloto OCR.

Uso:
    uv run python scripts/build_ocr_experiment.py
    uv run python scripts/build_ocr_experiment.py \
        --run-id 20261228-pilot-v3-pass2-01 \
        --run-id 20261228-hir-v31-textonly-01 \
        --output publication/web/experimentos/muestra-ocr-piloto.html

Si se indican varios runs, las páginas de los runs posteriores sobrescriben a
las del mismo (source_id, pdf_page) en los anteriores. Así se compone la mejor
versión disponible por página (p. ej. HIR v3.1 con los corchetes corregidos y
PUA/PUV v3).

La página está pensada para lectura humana: muestra primero la lectura derivada
con las palabras partidas reunidas, deja el texto diplomático y los detalles
técnicos en desplegables, separa las notas y evita presentar los artefactos como
texto revisado o como edición publicada. Todo el contenido se escapa.
"""

from __future__ import annotations

import argparse
from datetime import datetime, timezone
from html import escape
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_RUNS = [
    "20261228-pilot-v3-pass2-01",
    "20261228-hir-v31-textonly-01",
]
SOURCE_ORDER = ["HIR", "PUA", "PUV"]


def _e(value: object) -> str:
    return escape("" if value is None else str(value), quote=True)


def _fmt_int(value: object) -> str:
    try:
        return f"{int(value):,}".replace(",", ".")
    except (TypeError, ValueError):
        return "—"


def _fmt_money(value: object) -> str:
    try:
        return f"${float(value):.6f} USD"
    except (TypeError, ValueError):
        return "—"


def _load_runs(root: Path, run_ids: list[str]) -> tuple[list[dict], list[dict]]:
    """Carga los runs y devuelve (páginas compuestas, metadatos de runs)."""
    pages: dict[tuple[str, int], dict] = {}
    run_meta: list[dict] = []
    for run_id in run_ids:
        run_dir = root / "data" / "ocr-runs" / run_id
        manifest_path = run_dir / "run.json"
        if not manifest_path.is_file():
            raise SystemExit(f"No existe el manifiesto del run: {manifest_path}")
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        if manifest.get("mode") != "real":
            raise SystemExit(f"La página experimental solo admite runs reales: {run_id}")
        for page in manifest.get("pages") or []:
            artifact_path = root / page["artifact"]
            artifact = json.loads(artifact_path.read_text(encoding="utf-8"))
            key = (str(page["source_id"]), int(page["pdf_page"]))
            pages[key] = {
                "source_id": page["source_id"],
                "pdf_page": int(page["pdf_page"]),
                "printed_page": page.get("printed_page"),
                "artifact": artifact,
                "artifact_path": page["artifact"],
                "run_id": run_id,
                "status": page.get("status"),
                "warnings": page.get("warnings") or [],
                "previous_run": manifest.get("previous_run"),
                "text_only": bool(manifest.get("text_only", False)),
            }
        run_meta.append(
            {
                "run_id": run_id,
                "mode": manifest.get("mode"),
                "status": manifest.get("status"),
                "approved_by": manifest.get("authorized_by"),
                "model": manifest.get("model") or {},
                "previous_run": manifest.get("previous_run"),
                "text_only": bool(manifest.get("text_only", False)),
                "usage": manifest.get("usage") or {},
                "summary": manifest.get("summary") or {},
            }
        )
    order = {sid: index for index, sid in enumerate(SOURCE_ORDER)}
    ordered = sorted(
        pages.values(),
        key=lambda p: (order.get(p["source_id"], len(order)), p["pdf_page"]),
    )
    return ordered, run_meta


def _article_html(page: dict) -> str:
    source_id = page["source_id"]
    pdf_page = page["pdf_page"]
    artifact = page["artifact"]
    text = artifact.get("text") or ""
    reading = artifact.get("reading_text") or text
    lines = artifact.get("lines") or []
    signs = (artifact.get("punctuation") or {}).get("signs") or []
    marginalia = artifact.get("marginalia") or []
    footnotes = artifact.get("footnotes") or []
    warnings = page.get("warnings") or []
    printed = page.get("printed_page")
    article_id = f"{source_id.lower()}-{pdf_page}"

    body_parts = []
    if reading != text:
        body_parts.append(
            '<p class="ocr-label">Lectura con palabras partidas reunidas</p>'
            f'<pre class="ocr-text" lang="la">{_e(reading)}</pre>'
            '<details class="ocr-details"><summary>Ver texto diplomático '
            "(con guiones y saltos de línea)</summary>"
            f'<pre class="ocr-text ocr-text--diplomatic" lang="la">{_e(text)}</pre></details>'
        )
    else:
        body_parts.append(f'<pre class="ocr-text" lang="la">{_e(text)}</pre>')

    notes_parts = []
    if marginalia:
        side_labels = {
            "left": "izquierda",
            "right": "derecha",
            "top": "arriba",
            "bottom": "abajo",
            "interlinear": "interlineal",
            "other": "otro",
        }
        items = []
        for item in marginalia:
            side = side_labels.get(str(item.get("side") or ""), str(item.get("side") or "—"))
            anchor = item.get("anchor")
            anchor_html = f' <span class="ocr-anchor">junto a: {_e(anchor)}</span>' if anchor else ""
            items.append(
                f'<li><strong>Margen {_e(side)}</strong>{anchor_html}'
                f'<div class="ocr-note-text" lang="la">{_e(item.get("text") or "")}</div></li>'
            )
        notes_parts.append(
            f'<div class="ocr-notes"><h4>Notas al margen ({len(marginalia)})</h4>'
            f'<ul>{"".join(items)}</ul></div>'
        )
    if footnotes:
        items = []
        for item in footnotes:
            items.append(
                f'<li><strong>{_e(item.get("label") or "—")}</strong>'
                f'<div class="ocr-note-text" lang="la">{_e(item.get("text") or "")}</div></li>'
            )
        notes_parts.append(
            f'<div class="ocr-notes"><h4>Notas a pie de página ({len(footnotes)})</h4>'
            f'<ul>{"".join(items)}</ul></div>'
        )

    warning_items = "".join(f"<li>{_e(w)}</li>" for w in warnings)
    warning_html = (
        f"<ul>{warning_items}</ul>" if warnings else "<p>Sin avisos automáticos.</p>"
    )
    run_label = page["run_id"]
    if page.get("text_only"):
        run_label += " (segunda pasada sin imagen)"
    details_html = f"""
          <details class="ocr-details ocr-tech">
            <summary>Detalles técnicos de esta página</summary>
            <p class="ocr-tech-line">Origen: <code>{_e(run_label)}</code></p>
            <p class="ocr-tech-line">Estado mecánico: <code>{_e(artifact.get("review_status"))}</code> · {_fmt_int(len(text))} caracteres · {_fmt_int(len(lines))} líneas · {_fmt_int(len(signs))} signos</p>
            <p class="ocr-tech-line">Artefacto: <code>{_e(page["artifact_path"])}</code></p>
            <p class="ocr-tech-line">Avisos automáticos ({len(warnings)}):</p>
            {warning_html}
          </details>"""

    return f"""
        <article class="ocr-page" id="{_e(article_id)}">
          <header class="ocr-page-head">
            <h3>{_e(source_id)} · PDF {pdf_page}
              <span class="ocr-printed">p. impresa {_e(printed or "—")}</span></h3>
            <p class="ocr-meta">
              <span class="ocr-badge ocr-badge--review">Borrador sin revisar</span>
              <span>{_fmt_int(len(marginalia))} notas al margen</span>
              <span>{_fmt_int(len(footnotes))} notas a pie</span>
            </p>
          </header>
          {''.join(body_parts)}
          {''.join(notes_parts)}
          {details_html}
        </article>"""


def build_html(root: Path, run_ids: list[str]) -> str:
    pages, run_meta = _load_runs(root, run_ids)
    total_pages = len(pages)
    now = datetime.now(timezone.utc).isoformat(timespec="seconds")
    by_source: dict[str, list[dict]] = {}
    for page in pages:
        by_source.setdefault(page["source_id"], []).append(page)

    toc_links = []
    sections = []
    for source_id in SOURCE_ORDER:
        source_pages = by_source.get(source_id)
        if not source_pages:
            continue
        source_pages.sort(key=lambda p: p["pdf_page"])
        page_links = " · ".join(
            f'<a href="#{_e(source_id.lower())}-{p["pdf_page"]}">{_fmt_int(p["pdf_page"])}</a>'
            for p in source_pages
        )
        toc_links.append(
            f'<li><strong>{_e(source_id)}</strong> '
            f'<span class="ocr-count">({len(source_pages)} páginas)</span>: '
            f"{page_links}</li>"
        )
        articles = "".join(_article_html(page) for page in source_pages)
        sections.append(
            f"""
    <section class="ocr-source" aria-labelledby="{_e(source_id.lower())}-t">
      <h2 id="{_e(source_id.lower())}-t">{_e(source_id)} <span class="ocr-count">({len(source_pages)} páginas)</span></h2>
      {articles}
    </section>"""
        )

    runs_html = "".join(
        f'<li><code>{_e(r["run_id"])}</code>: {_fmt_int(r["summary"].get("planned"))} páginas · '
        f'{_fmt_int(r["usage"].get("total_tokens"))} tokens · {_fmt_money(r["usage"].get("cost_usd"))} · '
        f'{_e("sin imagen" if r["text_only"] else "con imagen")}</li>'
        for r in run_meta
    )
    source_names = ", ".join(sid for sid in SOURCE_ORDER if sid in by_source)

    return f"""<!doctype html>
<html lang="es">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Texto del piloto OCR — Experimentos — IMITATIO</title>
<meta name="description" content="Borrador mecánico sin revisión humana del Libro I, capítulos 1–3, en HIR, PUA y PUV. Experimento de IMITATIO; no es la edición publicada.">
<meta name="color-scheme" content="light">
<link rel="stylesheet" href="../styles.css">
<link rel="stylesheet" href="experimentos.css">
<style>
.ocr-warning {{
  margin: 0 0 18px;
  padding: 15px 19px;
  color: #8a6d3b;
  background-color: #fcf8e3;
  border: 1px solid #fbeed5;
  border-radius: 4px;
}}
.ocr-warning strong {{ color: #c09853; }}
.ocr-help {{
  margin: 0 0 18px;
  padding: 14px 19px;
  font-size: 14px;
  line-height: 1.5;
  background: #f5f5f5;
  border: 1px solid #e3e3e3;
  border-radius: 4px;
}}
.ocr-help h3 {{ margin: 0 0 6px; font-size: 15px; }}
.ocr-help ul {{ margin: 0 0 0 18px; padding: 0; }}
.ocr-help li {{ margin: 3px 0; }}
.ocr-toc {{ margin: 0 0 24px; padding: 12px 19px; background: #f5f5f5; border: 1px solid #e3e3e3; border-radius: 4px; }}
.ocr-toc ul {{ margin: 0; }}
.ocr-toc li {{ margin: 4px 0; }}
.ocr-toc a {{ display: inline-block; padding: 0 3px; }}
.ocr-source {{ margin-top: 30px; }}
.ocr-page {{ margin: 0 0 32px; padding: 14px 16px 10px; background: #fbfbfb; border: 1px solid #e3e3e3; border-radius: 4px; }}
.ocr-page-head {{ margin-bottom: 6px; }}
.ocr-page h3 {{ margin: 0 0 4px; font-size: 20px; }}
.ocr-printed {{ margin-left: 8px; font-size: 13px; font-weight: normal; color: #777777; }}
.ocr-meta {{ margin: 0; font-size: 13px; color: #555555; }}
.ocr-meta span + span {{ margin-left: 10px; }}
.ocr-count {{ font-size: 14px; font-weight: normal; color: #777777; }}
.ocr-badge {{ display: inline-block; padding: 2px 5px; font-size: 11px; font-weight: bold; line-height: 14px; color: #ffffff; text-shadow: 0 -1px 0 rgba(0, 0, 0, 0.25); border-radius: 3px; }}
.ocr-badge--review {{ background-color: #b94a48; }}
.ocr-label {{ margin: 10px 0 4px; font-size: 12px; font-weight: bold; color: #555555; }}
.ocr-text {{
  margin: 0;
  padding: 14px 15px;
  overflow-x: auto;
  font-family: Georgia, "Times New Roman", serif;
  font-size: 16px;
  line-height: 1.55;
  white-space: pre-wrap;
  overflow-wrap: anywhere;
  color: #222222;
  background: #ffffff;
  border: 1px solid #dddddd;
  border-radius: 4px;
}}
.ocr-text--diplomatic {{ margin-top: 6px; font-size: 15px; color: #444444; }}
.ocr-details {{ margin-top: 10px; font-size: 13px; color: #555555; }}
.ocr-details summary {{ cursor: pointer; font-weight: bold; }}
.ocr-details ul {{ margin: 6px 0 0; }}
.ocr-tech {{ font-size: 12px; color: #666666; }}
.ocr-tech-line {{ margin: 6px 0 0; }}
.ocr-notes {{ margin: 10px 0 0; padding: 10px 15px; font-size: 13px; background: #f5f5f5; border: 1px solid #e3e3e3; border-radius: 4px; }}
.ocr-notes h4 {{ margin: 0 0 6px; font-size: 14px; }}
.ocr-notes ul {{ margin: 0; }}
.ocr-notes li {{ margin-bottom: 8px; }}
.ocr-anchor {{ color: #777777; font-size: 12px; }}
.ocr-note-text {{ margin: 3px 0 0; padding: 6px 8px; font-family: Georgia, "Times New Roman", serif; font-size: 14px; line-height: 1.45; white-space: pre-wrap; background: #ffffff; border: 1px solid #dddddd; border-radius: 3px; }}
.ocr-minor {{ font-size: 12px; color: #777777; }}
@media (max-width: 767px) {{
  .ocr-page {{ padding: 10px; }}
  .ocr-text {{ padding: 10px; font-size: 15px; }}
  .ocr-meta span {{ display: inline-block; margin: 2px 6px 2px 0; }}
  .ocr-meta span + span {{ margin-left: 0; }}
}}
</style>
</head>
<body>
<a class="skip-link" href="#contenido">Saltar al contenido</a>
<header class="masthead masthead--small">
  <p class="wordmark" aria-label="IMITATIO">IMITATIO</p>
  <div class="masthead-info">
    <p class="tagline">Experimento · Texto del piloto OCR</p>
    <p class="lede">Borrador de lectura mecánica, sin revisión humana. Contenido experimental: no forma parte de la edición publicada.</p>
  </div>
</header>
<nav class="main-nav" aria-label="Navegación">
  <a class="brand" href="../">IMITATIO</a>
  <ul id="menu-principal">
    <li><a href="../">Volver al inicio</a></li>
    <li><a href="./">Experimentos</a></li>
    <li><a href="../#estado">Estado</a></li>
    <li><a href="../#edicion">Edición</a></li>
  </ul>
</nav>
<main id="contenido">
  <ul class="breadcrumb" aria-label="Ruta de navegación">
    <li><a href="../">Inicio</a></li>
    <li><a href="./">Experimentos</a></li>
    <li class="active" aria-current="page">Texto del piloto OCR</li>
  </ul>

  <section aria-labelledby="intro-t">
    <h2 id="intro-t">Libro I, capítulos 1–3: borrador de {total_pages} páginas</h2>
    <div class="ocr-warning" role="note">
      <p><strong>Esto es un borrador mecánico, no la edición.</strong> El texto lo ha producido un modelo de IA (GPT-5.6 Terra) a partir de imágenes de tres ediciones impresas: <strong>{_e(source_names)}</strong>. Puede contener errores de lectura. <strong>Ninguna página ha sido revisada todavía por una persona</strong> y no se publica como texto de la edición.</p>
    </div>

    <div class="ocr-help">
      <h3>Cómo leer esta página</h3>
      <ul>
        <li>Debajo de cada encabezado está la <strong>lectura con las palabras partidas reunidas</strong> (<code>reading_text</code>): es la versión más cómoda de leer.</li>
        <li>Si quieres ver el <strong>texto diplomático</strong> tal como lo devolvió el modelo, con sus guiones y saltos de línea, despliega «Ver texto diplomático».</li>
        <li><strong>⟨marca⟩</strong> es una marca tipográfica de Hirsche que aún no hemos identificado; se deja marcada a propósito para no confundirla con un número o una letra.</li>
        <li>La <strong>s alta</strong> se ha escrito como <code>s</code>; los acentos y diacríticos se conservan tal como aparecen.</li>
        <li>En Puyol (PUA) las <strong>notas al margen</strong> y las <strong>notas a pie</strong> se muestran separadas del cuerpo.</li>
        <li>Los <strong>detalles técnicos</strong> (versión, avisos, archivo) están plegados al final de cada página para no estorbar la lectura.</li>
      </ul>
    </div>

    <div class="ocr-toc">
      <strong>Ir directamente a una página</strong>
      <ul>{''.join(toc_links)}</ul>
      <p class="ocr-minor">Los números son páginas del PDF de cada fuente.</p>
    </div>
  </section>
{''.join(sections)}

  <details class="ocr-details">
    <summary>Detalles técnicos de la composición</summary>
    <p>Esta página combina las mejores versiones disponibles por página. La lectura de HIR procede de la prueba con el prompt de Hirsche 3.1.0 y corrección sin imagen; PUA y PUV proceden de la segunda pasada v3 (EDR-005). No se ha editado manualmente el texto.</p>
    <ul>{runs_html}</ul>
    <p class="ocr-minor">Generada por <code>scripts/build_ocr_experiment.py</code> el {_e(now)}. Los archivos de origen están en <code>data/ocr-runs/</code>.</p>
  </details>
</main>
<footer class="site-footer">
  <p><strong>IMITATIO</strong> · Experimentos · <a href="../">Volver al inicio</a></p>
</footer>
<script src="experimentos.js"></script>
</body>
</html>
"""


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--run-id",
        action="append",
        default=None,
        help="Run a incluir (repetible; los posteriores sobrescriben páginas del mismo source_id/pdf_page).",
    )
    parser.add_argument(
        "--output",
        default="publication/web/experimentos/muestra-ocr-piloto.html",
        help="Ruta de la página HTML de salida (relativa a la raíz del proyecto).",
    )
    args = parser.parse_args()
    run_ids = args.run_id or DEFAULT_RUNS
    output = Path(args.output)
    if not output.is_absolute():
        output = ROOT / output
    html = build_html(ROOT, run_ids)
    output.write_text(html, encoding="utf-8")
    print(f"Página experimental generada en {output}")


if __name__ == "__main__":
    main()
