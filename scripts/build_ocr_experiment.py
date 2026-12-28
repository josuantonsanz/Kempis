"""Genera la página HTML experimental con la transcripción mecánica de un run OCR.

Uso:
    uv run python scripts/build_ocr_experiment.py \
        --run-id 20261228-pilot-sample15-01 \
        --output publication/web/experimentos/muestra-ocr-piloto.html

La página muestra la capa diplomática `text` tal como la devolvió el modelo,
sin corregir ni modernizar, y deja constancia explícita de que es un texto
mecánico pendiente de revisión humana. El HTML escapa todo el contenido.
"""

from __future__ import annotations

from datetime import datetime, timezone
from html import escape
import argparse
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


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


def build_html(root: Path, run_id: str) -> str:
    run_dir = root / "data" / "ocr-runs" / run_id
    manifest_path = run_dir / "run.json"
    if not manifest_path.is_file():
        raise SystemExit(f"No existe el manifiesto del run: {manifest_path}")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    if manifest.get("mode") != "real":
        raise SystemExit("La página experimental solo admite runs reales.")

    pages = manifest.get("pages") or []
    total_pages = len(pages)
    now = datetime.now(timezone.utc).isoformat(timespec="seconds")
    usage = manifest.get("usage") or {}
    summary = manifest.get("summary") or {}
    model = manifest.get("model") or {}
    model_name = model.get("model") or "—"
    provider = model.get("provider") or "—"

    by_source: dict[str, list[dict]] = {}
    for page in pages:
        by_source.setdefault(str(page["source_id"]), []).append(page)

    toc_links = []
    sections = []
    for source_id, source_pages in by_source.items():
        source_pages.sort(key=lambda p: int(p["pdf_page"]))
        page_links = " · ".join(
            f'<a href="#{_e(source_id.lower())}-{int(p["pdf_page"])}">'
            f'PDF {int(p["pdf_page"])}</a>'
            for p in source_pages
        )
        toc_links.append(
            f'<li><strong>{_e(source_id)}</strong> ({len(source_pages)} páginas): '
            f"{page_links}</li>"
        )

        articles = []
        for page in source_pages:
            artifact_path = root / page["artifact"]
            artifact = json.loads(artifact_path.read_text(encoding="utf-8"))
            status = str(page.get("status") or "—")
            if status == "needs_review":
                badge_class = "ocr-badge ocr-badge--review"
                badge_label = "requiere revisión"
            elif status == "cached":
                badge_class = "ocr-badge ocr-badge--cached"
                badge_label = "caché (sin nueva llamada)"
            else:
                badge_class = "ocr-badge ocr-badge--ok"
                badge_label = "procesada (mecánica)"
            warnings = page.get("warnings") or []
            lines = artifact.get("lines") or []
            signs = (artifact.get("punctuation") or {}).get("signs") or []
            text = artifact.get("text") or ""
            reading = artifact.get("reading_text") or text
            marginalia = artifact.get("marginalia") or []
            footnotes = artifact.get("footnotes") or []
            warnings_html = ""
            if warnings:
                items = "".join(f"<li>{_e(w)}</li>" for w in warnings)
                warnings_html = (
                    f"<details class=\"ocr-details\"><summary>Avisos automáticos "
                    f"({len(warnings)})</summary><ul>{items}</ul></details>"
                )
            if reading != text:
                body_html = (
                    '<p class="ocr-label">Lectura derivada (palabras partidas reunidas; EDR-005)</p>'
                    f'<pre class="ocr-text" lang="la">{_e(reading)}</pre>'
                    '<details class="ocr-details"><summary>Texto diplomático '
                    '(<code>text</code>, con guiones y saltos físicos)</summary>'
                    f'<pre class="ocr-text" lang="la">{_e(text)}</pre></details>'
                )
            else:
                body_html = f'<pre class="ocr-text" lang="la">{_e(text)}</pre>'
            notes_html = ""
            if marginalia:
                marg_items = []
                for item in marginalia:
                    side = {"left": "izquierda", "right": "derecha", "top": "arriba", "bottom": "abajo", "interlinear": "interlineal", "other": "otro"}.get(
                        str(item.get("side") or ""), str(item.get("side") or "—")
                    )
                    anchor = item.get("anchor")
                    anchor_html = (
                        f'<span class="ocr-anchor">ancla: {_e(anchor)}</span>'
                        if anchor
                        else ""
                    )
                    marg_items.append(
                        f'<li><strong>Margen {_e(side)}</strong> {anchor_html}'
                        f'<pre class="ocr-note-text" lang="la">{_e(item.get("text") or "")}</pre></li>'
                    )
                notes_html += (
                    f'<div class="ocr-notes"><h4>Notas marginales ({len(marginalia)})</h4>'
                    f'<ul>{"".join(marg_items)}</ul></div>'
                )
            if footnotes:
                foot_items = []
                for item in footnotes:
                    label = item.get("label")
                    foot_items.append(
                        f'<li><strong>{_e(label or "—")}</strong>'
                        f'<pre class="ocr-note-text" lang="la">{_e(item.get("text") or "")}</pre></li>'
                    )
                notes_html += (
                    f'<div class="ocr-notes"><h4>Notas a pie ({len(footnotes)})</h4>'
                    f'<ul>{"".join(foot_items)}</ul></div>'
                )
            article_id = f'{source_id.lower()}-{int(page["pdf_page"])}'
            articles.append(
                f"""
        <article class="ocr-page" id="{_e(article_id)}">
          <header class="ocr-page-head">
            <h3>{_e(source_id)} · PDF {int(page["pdf_page"])}
              <span class="ocr-printed">p. impresa {_e(page.get("printed_page") or "—")}</span></h3>
            <p class="ocr-meta">
              <span class="{badge_class}">{_e(badge_label)}</span>
              <span>estado del artefacto: <code>{_e(artifact.get("review_status"))}</code></span>
              <span>{_fmt_int(len(text))} caracteres</span>
              <span>{_fmt_int(len(lines))} líneas</span>
              <span>{_fmt_int(len(signs))} signos</span>
              <span>{_fmt_int(len(marginalia))} notas marginales</span>
              <span>{_fmt_int(len(footnotes))} notas a pie</span>
            </p>
          </header>
          {body_html}
          {notes_html}
          {warnings_html}
        </article>"""
            )

        sections.append(
            f"""
    <section aria-labelledby="{_e(source_id.lower())}-t">
      <h2 id="{_e(source_id.lower())}-t">{_e(source_id)} <span class="ocr-count">({len(source_pages)} páginas)</span></h2>
      {''.join(articles)}
    </section>"""
        )

    return f"""<!doctype html>
<html lang="es">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Piloto OCR del Libro I — Experimento — IMITATIO</title>
<meta name="description" content="Transcripción mecánica sin revisar del piloto OCR de IMITATIO. Contenido experimental, no es la edición publicada.">
<meta name="color-scheme" content="light">
<link rel="stylesheet" href="../styles.css">
<link rel="stylesheet" href="experimentos.css">
<style>
.ocr-warning {{
  margin: 0 0 20px;
  padding: 15px 19px;
  color: #8a6d3b;
  background-color: #fcf8e3;
  border: 1px solid #fbeed5;
  border-radius: 4px;
}}
.ocr-warning strong {{ color: #c09853; }}
.ocr-summary {{ margin-bottom: 20px; }}
.ocr-toc {{ margin: 0 0 24px; padding: 12px 19px; background: #f5f5f5; border: 1px solid #e3e3e3; border-radius: 4px; }}
.ocr-toc ul {{ margin: 8px 0 0; }}
.ocr-page {{ margin: 0 0 28px; }}
.ocr-page-head {{ margin-bottom: 8px; }}
.ocr-page h3 {{ margin: 0 0 4px; font-size: 20px; }}
.ocr-printed {{ margin-left: 8px; font-size: 13px; font-weight: normal; color: #777777; }}
.ocr-meta {{ margin: 0; font-size: 13px; color: #555555; }}
.ocr-meta span + span {{ margin-left: 8px; }}
.ocr-count {{ font-size: 14px; font-weight: normal; color: #777777; }}
.ocr-badge {{ display: inline-block; padding: 2px 5px; font-size: 11px; font-weight: bold; line-height: 14px; color: #ffffff; text-shadow: 0 -1px 0 rgba(0, 0, 0, 0.25); border-radius: 3px; }}
.ocr-badge--ok {{ background-color: #468847; }}
.ocr-badge--review {{ background-color: #b94a48; }}
.ocr-badge--cached {{ background-color: #3a87ad; }}
.ocr-text {{
  margin: 0;
  padding: 15px;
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
  box-shadow: 0 1px 3px rgba(0, 0, 0, 0.055);
}}
.ocr-details {{ margin-top: 8px; font-size: 13px; color: #555555; }}
.ocr-details summary {{ cursor: pointer; }}
.ocr-details ul {{ margin: 6px 0 0; }}
.ocr-label {{ margin: 12px 0 4px; font-size: 12px; font-weight: bold; color: #555555; }}
.ocr-notes {{ margin: 10px 0 0; padding: 10px 15px; font-size: 13px; background: #f5f5f5; border: 1px solid #e3e3e3; border-radius: 4px; }}
.ocr-notes h4 {{ margin: 0 0 6px; font-size: 14px; }}
.ocr-notes ul {{ margin: 0; }}
.ocr-notes li {{ margin-bottom: 8px; }}
.ocr-anchor {{ margin-left: 8px; color: #777777; font-size: 12px; }}
.ocr-note-text {{ margin: 3px 0 0; padding: 6px 8px; font-family: Georgia, "Times New Roman", serif; font-size: 14px; line-height: 1.45; white-space: pre-wrap; background: #ffffff; border: 1px solid #dddddd; border-radius: 3px; }}
@media (max-width: 767px) {{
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
    <p class="tagline">Experimento · Piloto OCR del Libro I</p>
    <p class="lede">Transcripción mecánica sin revisión humana. Contenido experimental: no forma parte de la edición publicada.</p>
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
    <li class="active" aria-current="page">Piloto OCR del Libro I</li>
  </ul>

  <section aria-labelledby="intro-t">
    <h2 id="intro-t">Piloto OCR del Libro I, capítulos 1–3 ({total_pages} páginas)</h2>
    <div class="ocr-warning" role="note">
      <p><strong>Texto mecánico sin revisión humana.</strong> Esta página reproduce la capa diplomática <code>text</code> que devolvió el modelo para las páginas del piloto (Libro I, capítulos 1–3; fuentes impresas HIR, PUA y PUV). <strong>No es la edición publicada ni texto aprobado:</strong> no se ha corregido, modernizado, completado ni armonizado. Puede contener errores de lectura.</p>
      <p>El manifiesto del run marca {_fmt_int(summary.get("completed"))} páginas como <code>completed</code>, {_fmt_int(summary.get("needs_review"))} como <code>needs_review</code> y {_fmt_int(summary.get("cached"))} como <code>cached</code> (reutilizadas de la caché, sin nueva llamada). Convenciones EDR-005 aplicadas: s alta escrita como <code>s</code>, acentos conservados, marcas de Hirsche como <code>⟨marca⟩</code>, notas marginales y a pie separadas, y palabras partidas reunidas en la lectura derivada. Los avisos automáticos (<code>lines</code> o <code>punctuation.signs</code> vacíos en parte de los artefactos) mantienen <strong>las {total_pages} páginas pendientes de revisión humana</strong>. No se muestran lecturas corregidas.</p>
    </div>

    <div class="table-wrap ocr-summary" role="region" aria-label="Datos del run" tabindex="0">
      <table class="sources-table">
        <tbody>
          <tr><th scope="row" class="src-id">Run</th><td><code>{_e(manifest.get("run_id"))}</code> ({_e(manifest.get("mode"))}, {_e(manifest.get("status"))}){_e((" · segunda pasada sobre " + str(manifest.get("previous_run"))) if manifest.get("previous_run") else "")}</td></tr>
          <tr><th scope="row" class="src-id">Modelo</th><td>{_e(provider)} / {_e(model_name)}</td></tr>
          <tr><th scope="row" class="src-id">Fecha</th><td>{_e(manifest.get("finished_at") or manifest.get("created_at"))}</td></tr>
          <tr><th scope="row" class="src-id">Páginas</th><td>{_fmt_int(summary.get("planned"))} planificadas · {_fmt_int(summary.get("completed"))} <code>completed</code> · {_fmt_int(summary.get("needs_review"))} <code>needs_review</code> · {_fmt_int(summary.get("cached"))} <code>cached</code> · {_fmt_int(summary.get("failed"))} fallidas</td></tr>
          <tr><th scope="row" class="src-id">Tokens</th><td>entrada {_fmt_int(usage.get("input_tokens"))} + salida {_fmt_int(usage.get("output_tokens"))} = <strong>{_fmt_int(usage.get("total_tokens"))}</strong> (cacheados {_fmt_int(usage.get("cached_tokens"))})</td></tr>
          <tr><th scope="row" class="src-id">Coste</th><td>{_fmt_money(usage.get("cost_usd"))} estimados con <code>usage</code></td></tr>
          <tr><th scope="row" class="src-id">Límites</th><td>autorización: {_e(manifest.get("authorized_by"))} · {_fmt_int((manifest.get("limits") or {}).get("max_tokens"))} tokens · ${float((manifest.get("limits") or {}).get("max_usd") or 0):.2f} USD</td></tr>
        </tbody>
      </table>
    </div>

    <div class="ocr-toc">
      <strong>Índice de páginas</strong>
      <ul>{''.join(toc_links)}</ul>
    </div>
  </section>
{''.join(sections)}

  <p class="note">Página generada por <code>scripts/build_ocr_experiment.py</code> a partir de los artefactos locales del run (no versionados) el {_e(now)}. El texto se muestra tal cual; el HTML escapa el contenido.</p>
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
        default="20261228-pilot-v3-pass2-01",
        help="Identificador del run en data/ocr-runs/<run_id>/",
    )
    parser.add_argument(
        "--output",
        default="publication/web/experimentos/muestra-ocr-piloto.html",
        help="Ruta de la página HTML de salida (relativa a la raíz del proyecto).",
    )
    args = parser.parse_args()
    html = build_html(ROOT, args.run_id)
    output = Path(args.output)
    if not output.is_absolute():
        output = ROOT / output
    output.write_text(html, encoding="utf-8")
    print(f"Página experimental generada en {output}")


if __name__ == "__main__":
    main()
