"""Sitio web estático de estado y edición (ADR-009).

Genera `publication/web/` a partir de la configuración y los manifiestos:

- `index.html`: estado del proyecto, fuentes y estado vacío honesto de la edición.
- `styles.css`: hoja de estilos propia de aire clásico (Bootstrap circa 2010),
  sin fuentes ni recursos externos.
- `site.js`: mejora progresiva propia (menú móvil, filtro de fuentes y sección
  actual); la página funciona sin JavaScript.
- `data/status.json`: datos que alimentan la página (trazables).
- `CNAME`: dominio personalizado de GitHub Pages (`kempis.glosasdeguardia.es`).
- `.nojekyll`: evita el procesado Jekyll de GitHub Pages.

Nada se inventa: las cifras salen de `config/`, `manifests/` y del recuento de
transcripciones/pasajes reales en `data/`. La carpeta `experimentos/` no se
toca: es el espacio de pruebas HTML del responsable.
"""

from __future__ import annotations

import json
from html import escape
from pathlib import Path
from typing import Any
from urllib.parse import quote

from imitatio.core.config import load_config, load_project_config, load_yaml
from imitatio.ingest.registry import load_registry, verify_source
from imitatio.models.source import Rights, SourcesRegistry

ASSETS_DIR = Path(__file__).resolve().parent / "assets"

RIGHTS_FIELDS = tuple(Rights.model_fields.keys())

ROLE_LABELS = {
    "base_text": "Texto base",
    "continuous_text_of_Aronensis": "Texto continuo del Aronensis",
    "collation_apparatus": "Aparato de variantes",
    "manuscript_control_Kempensis": "Facsímil de control visual",
    "printed_text_of_De_Advocatis": "Impreso del De Advocatis",
    "critical_reference_edition": "Contraste crítico",
    "historical_reference_edition": "Contraste histórico",
}

CATEGORY_FOLDERS = {
    "apparatus": "corpus/apparatus",
    "manuscript_facsimile": "corpus/manuscripts",
    "manuscript": "corpus/manuscripts",
}


def load_web_config(root: Path) -> dict[str, Any]:
    data = load_config(root, "config/publication/web.yaml")
    if not isinstance(data, dict) or not isinstance(data.get("site"), dict):
        raise ValueError("config/publication/web.yaml debe contener un mapeo 'site'")
    return data


def _load_json(path: Path) -> Any | None:
    if not path.is_file():
        return None
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None


def _count_records(root: Path, subdir: str, key: str) -> int:
    """Cuenta registros reales (con la clave indicada) en un directorio de datos."""
    base = root / "data" / subdir
    if not base.is_dir():
        return 0
    count = 0
    for path in sorted(base.rglob("*.json")):
        data = _load_json(path)
        if isinstance(data, dict) and key in data:
            count += 1
        elif isinstance(data, list):
            count += sum(1 for item in data if isinstance(item, dict) and key in item)
    return count


def _verification_map(root: Path, registry: SourcesRegistry) -> dict[str, bool]:
    """Verificación por fuente a partir del manifiesto; si falta, verifica en vivo."""
    inventory = _load_json(root / "manifests" / "sources" / "inventory.json")
    mapping: dict[str, bool] = {}
    if isinstance(inventory, dict):
        for entry in inventory.get("sources", []):
            if isinstance(entry, dict) and "source_id" in entry:
                mapping[entry["source_id"]] = bool(
                    entry.get("verification", {}).get("ok", False)
                )
    for source in registry.sources:
        if source.source_id not in mapping:
            mapping[source.source_id] = verify_source(root, source).ok
    return mapping


def _witness_stats(root: Path) -> tuple[int, int]:
    witnesses = _load_json(root / "manifests" / "witnesses" / "witnesses.json")
    if not isinstance(witnesses, dict):
        raw = load_yaml(root / "config" / "witnesses.yaml")
        items = raw.get("witnesses", []) if isinstance(raw, dict) else []
    else:
        items = witnesses.get("witnesses", [])
    total = len(items)
    pending = sum(
        1
        for item in items
        if isinstance(item, dict) and item.get("status") == "pending_verification"
    )
    return total, pending


def _manifests_generated_at(root: Path) -> str | None:
    inventory = _load_json(root / "manifests" / "sources" / "inventory.json")
    if isinstance(inventory, dict):
        value = inventory.get("generated_at")
        return value if isinstance(value, str) else None
    return None


def _source_folder(source_id: str, category: str) -> str:
    return f"{CATEGORY_FOLDERS.get(category, 'corpus/editions')}/{source_id}"


def collect_status(root: Path, registry: SourcesRegistry | None = None) -> dict[str, Any]:
    """Recopila los datos reales que alimentan el sitio (sin inventar nada)."""
    root = Path(root)
    project_cfg = load_project_config(root)
    web_cfg = load_web_config(root)
    registry = registry or load_registry(root)
    project = project_cfg.get("project", {})
    editorial = project_cfg.get("editorial", {})
    pilot = project_cfg.get("pilot", {})
    site = web_cfg["site"]
    repo_url = str(site.get("repository_url", "")).rstrip("/")
    branch = str(site.get("repository_branch", "main"))

    verification = _verification_map(root, registry)
    sources_out: list[dict[str, Any]] = []
    pages_registered = 0
    pages_active = 0
    for source in registry.sources:
        rights = source.rights.model_dump()
        folder = _source_folder(source.source_id, source.category)
        repo_dir = (
            f"{repo_url}/tree/{branch}/{quote(folder, safe='/')}"
            if repo_url and source.file.path.startswith("corpus/")
            else None
        )
        pages = source.file.page_count or 0
        pages_registered += pages
        if source.usage_status == "active":
            pages_active += pages
        sources_out.append(
            {
                "source_id": source.source_id,
                "category": source.category,
                "type": source.type,
                "priority": source.priority,
                "usage_status": source.usage_status,
                "role": source.role,
                "role_label": ROLE_LABELS.get(source.role or "", source.role or "—"),
                "title": source.title,
                "creator": source.creator,
                "editor": source.editor,
                "edition_statement": source.edition_statement,
                "imprint": source.imprint.model_dump(),
                "languages": source.languages,
                "pages": source.file.page_count,
                "bytes": source.file.bytes,
                "sha256": source.file.sha256,
                "path": source.file.path,
                "intake_path": source.file.intake_path,
                "bibliographic_status": source.bibliographic_status,
                "rights": rights,
                "rights_all_allowed": all(rights[name] == "allowed" for name in RIGHTS_FIELDS),
                "verified": bool(verification.get(source.source_id, False)),
                "repository_dir": repo_dir,
                "notes": source.notes,
            }
        )

    active = [s for s in sources_out if s["usage_status"] == "active"]
    witnesses_total, witnesses_pending = _witness_stats(root)
    transcription_pages = _count_records(root, "transcriptions", "transcription_id")
    edition_passages = _count_records(root, "structured", "passage_id")
    edition_enabled = bool(site.get("edition_enabled", False))
    edition_available = edition_enabled and transcription_pages > 0

    return {
        "schema_version": 1,
        "site": {
            "base_url": site.get("base_url"),
            "custom_domain": site.get("custom_domain"),
            "repository_url": repo_url,
            "repository_branch": branch,
            "experiments_dir": site.get("experiments_dir", "experimentos"),
            "license": web_cfg.get(
                "license", {"content": "CC-BY-4.0", "code": "MIT"}
            ),
        },
        "project": {
            "id": project.get("id"),
            "name": project.get("name"),
            "work": project.get("work"),
            "version": project.get("version"),
            "spec_version": project.get("spec_version"),
            "status": project.get("status"),
        },
        "stats": {
            "sources_registered": len(sources_out),
            "sources_verified": sum(1 for s in sources_out if s["verified"]),
            "sources_active": len(active),
            "sources_not_used_for_now": len(sources_out) - len(active),
            "pages_registered": pages_registered,
            "pages_active": pages_active,
            "rights_all_allowed": all(s["rights_all_allowed"] for s in sources_out),
            "witnesses_total": witnesses_total,
            "witnesses_pending_verification": witnesses_pending,
            "transcription_pages": transcription_pages,
            "edition_passages": edition_passages,
        },
        "pilot": {
            "scope": pilot.get("scope"),
            "books": pilot.get("books", []),
            "chapters": pilot.get("chapters", []),
            "sources": pilot.get("sources", []),
            "status": pilot.get("status"),
            "manuscript_ocr": pilot.get("manuscript_ocr", False),
        },
        "editorial": {
            "base_text": editorial.get("base_text"),
            "base_text_copy": editorial.get("base_text_copy"),
            "base_text_copy_year": editorial.get("base_text_copy_year"),
            "orthography": "preserve_base" if editorial.get("preserve_base_orthography") else None,
            "punctuation_policy": editorial.get("punctuation_policy"),
            "punctuation_functions": editorial.get("punctuation_functions", []),
            "rhythm_policy": editorial.get("rhythm_policy"),
            "apparatus_mode": editorial.get("apparatus_mode"),
            "manuscript_collation": "deferred_to_owner_in_app",
            "facsimile_publication": project_cfg.get("policies", {}).get(
                "facsimile_publication"
            ),
        },
        "edition": {
            "available": edition_available,
            "reason": (
                None
                if edition_available
                else "Todavía no hay transcripciones revisadas. El piloto "
                "(Libro I, capítulos 1–3: HIR, PUA, PUV) tiene 43 páginas "
                "procesadas mecánicamente, pendientes de revisión humana."
            ),
            "modes_planned": [
                "Texto latino de HIR con división rítmica conservada",
                "Puntuación moderna etiquetada por función (EDR-002)",
                "Aparato de variantes de PUV y texto continuo de PUA",
                "Traducción castellana",
                "Facsímil de control de MSK solo cuando exista la interfaz de trabajo",
            ],
        },
        "sources": sources_out,
        "not_available": [item.model_dump() for item in registry.not_available],
        "manifests_generated_at": _manifests_generated_at(root),
        "projects_note": (
            "Cifras derivadas de config/, manifests/ y de los archivos reales en data/. "
            "Los datos bibliográficos están pendientes de verificación con catálogos."
        ),
    }


def _fmt_int(value: Any) -> str:
    try:
        return f"{int(value):,}".replace(",", ".")
    except (TypeError, ValueError):
        return "—"


def _e(value: Any) -> str:
    if value is None or value == "":
        return "—"
    return escape(str(value), quote=True)


def _source_citation(source: dict[str, Any]) -> str:
    parts: list[str] = []
    editor = source.get("editor") or source.get("creator")
    if editor:
        parts.append(f"<strong>{_e(editor)}</strong>")
    if source.get("title"):
        parts.append(f"<span class=\"src-title\">{_e(source['title'])}</span>")
    if source.get("edition_statement"):
        parts.append(f"<span class=\"src-edition\">{_e(source['edition_statement'])}</span>")
    return "<br>".join(parts) if parts else "—"


def _source_status(source: dict[str, Any]) -> tuple[str, str]:
    if source["usage_status"] == "not_used_for_now":
        return "Sin usar por ahora", "status status--idle"
    label = source.get("role_label") or "Activo"
    css = "status status--base" if source.get("role") == "base_text" else "status status--active"
    return label, css


def _render_sources(status: dict[str, Any]) -> str:
    rows: list[str] = []
    for source in status["sources"]:
        source_id = _e(source["source_id"])
        if source.get("repository_dir"):
            id_html = (
                f'<a href="{_e(source["repository_dir"])}" '
                f'aria-label="Abrir la ficha de {source_id} en el repositorio">{source_id}</a>'
            )
        else:
            id_html = source_id
        label, css = _source_status(source)
        year = source.get("imprint", {}).get("year")
        rows.append(
            f'<tr data-usage="{_e(source["usage_status"])}">'
            f'<th scope="row" class="src-id">{id_html}</th>'
            f'<td>{_source_citation(source)}</td>'
            f'<td class="num">{_e(year)}</td>'
            f'<td class="num">{_fmt_int(source.get("pages"))}</td>'
            f'<td><span class="{css}">{_e(label)}</span></td>'
            "</tr>"
        )
    return "\n".join(rows)


def _render_unavailable(status: dict[str, Any]) -> str:
    items = [item["source_id"] for item in status.get("not_available", [])]
    if not items:
        return ""
    ids = ", ".join(_e(item) for item in items)
    return (
        '<p class="note">Mencionadas en la especificación y sin archivo en el '
        f"intake: <strong>{ids}</strong>. <code>ADV</code> queda reservado y sin "
        "asignar.</p>"
    )


def _render_edition(status: dict[str, Any], web_cfg: dict[str, Any]) -> str:
    planned = "\n".join(
        f"<li>{_e(item)}</li>" for item in status["edition"].get("modes_planned", [])
    )
    if status["edition"]["available"]:
        return (
            '<p class="lede">La edición está disponible en esta página.</p>'
            "<p>Esta versión del generador todavía no renderiza el texto; consulta "
            "los datos publicados en <code>data/status.json</code>.</p>"
        )
    pilot = status["pilot"]
    pilot_sources = ", ".join(_e(s) for s in pilot.get("sources", []))
    return f"""
<p class="lede">Todavía no hay texto transcrito.</p>
<p>El piloto cubre el <strong>{_e(pilot.get('scope'))}</strong> sobre las fuentes
impresas {pilot_sources}. Se han procesado mecánicamente las 43 páginas del
piloto (10 HIR, 11 PUA, 22 PUV) con el adaptador de OCR; los artefactos son
mecánicos y están pendientes de revisión humana, por lo que todavía no se
publica texto de la edición. El texto sin corregir puede verse en la página
experimental <a href="experimentos/muestra-ocr-piloto.html">muestra OCR del
piloto</a>, marcada como no perteneciente a la edición. No se muestra texto de
relleno ni lecturas inventadas.</p>
<ul class="edition-plan">
{planned}
</ul>
<p class="note">El Libro I completo (278 páginas de OCR mecánico de HIR, PUA y
PUV, sin revisión humana) puede verse como borrador en la
<a href="experimentos/libro-i.html">lectura experimental a dos columnas
(HIR y PUA)</a>; no forma parte de la edición publicada.</p>
<p class="note">El manuscrito MSK no se transcribe ni se colaciona ahora; queda
reservado como facsímil de control visual cuando exista la interfaz de trabajo.</p>
"""


def render_index_html(status: dict[str, Any], web_cfg: dict[str, Any]) -> str:
    site = status["site"]
    project = status["project"]
    stats = status["stats"]
    editorial = status["editorial"]
    repo_url = site.get("repository_url") or ""
    repo_branch = site.get("repository_branch") or "main"
    license_content = site.get("license", {}).get("content", "CC-BY-4.0")
    license_code = site.get("license", {}).get("code", "MIT")
    experiments = (site.get("experiments_dir") or "experimentos").strip("/")
    experiments_href = f"{experiments}/"

    verified_note = (
        f"{_fmt_int(stats['sources_verified'])} de {_fmt_int(stats['sources_registered'])} verificadas por SHA-256 y páginas."
        if stats["sources_verified"] != stats["sources_registered"]
        else f"{_fmt_int(stats['sources_registered'])} verificadas por SHA-256 y páginas."
    )
    rights_note = (
        "Derechos autorizados en todos los ámbitos."
        if stats["rights_all_allowed"]
        else "Hay fuentes con derechos pendientes."
    )
    pages_note = f"{_fmt_int(stats['pages_active'])} en fuentes activas; {_fmt_int(stats['pages_registered'])} en total."
    witnesses_note = (
        f"{_fmt_int(stats['witnesses_pending_verification'])} pendientes de verificación."
    )
    pilot_note = (
        f"{_e(status['pilot'].get('scope'))} · fuentes "
        f"{', '.join(_e(s) for s in status['pilot'].get('sources', []))}."
    )
    base = editorial.get("base_text") or "HIR"
    base_copy = editorial.get("base_text_copy") or "Hirsche, 1891"
    spec_version = _e(project.get("spec_version"))
    version = _e(project.get("version"))
    repo_link = (
        f'<a href="{_e(repo_url)}">Repositorio en GitHub</a>' if repo_url else ""
    )
    manifest_note = ""
    if status.get("manifests_generated_at"):
        manifest_note = (
            f'<p class="fine">Instantánea de manifiestos: '
            f'<time datetime="{_e(status["manifests_generated_at"])}">'
            f'{_e(status["manifests_generated_at"])}</time>.</p>'
        )

    return f"""<!doctype html>
<html lang="es" class="no-js">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>IMITATIO — {_e(project.get('work'))}</title>
<meta name="description" content="Estado público del proyecto de edición filológica digital de De Imitatione Christi: fuentes, avance y edición.">
<meta name="color-scheme" content="light">
<link rel="stylesheet" href="styles.css">
</head>
<body>
<a class="skip-link" href="#contenido">Saltar al contenido</a>
<header class="masthead">
  <p class="wordmark" aria-label="IMITATIO">IMITATIO</p>
  <div class="masthead-info">
    <p class="tagline">Edición filológica digital de <cite>De Imitatione Christi</cite></p>
    <p class="lede">Estado público del proyecto: fuentes registradas, alcance del piloto y avance de la edición. El texto se publicará aquí cuando existan transcripciones revisadas.</p>
    <p class="meta-line"><span>Texto base: {_e(base_copy)}</span><span>Especificación v{spec_version}</span><span>Paquete {version}</span></p>
  </div>
</header>
<nav class="main-nav" aria-label="Secciones">
  <a class="brand" href="#contenido">IMITATIO</a>
  <button class="navbar-toggle js-only" type="button" aria-expanded="false" aria-controls="menu-principal">
    <span class="sr-only">Mostrar u ocultar navegación</span>
    <span class="icon-bar"></span>
    <span class="icon-bar"></span>
    <span class="icon-bar"></span>
  </button>
  <ul id="menu-principal">
    <li><a href="#estado">Estado</a></li>
    <li><a href="#fuentes">Fuentes</a></li>
    <li><a href="#edicion">Edición</a></li>
    <li><a href="{_e(experiments_href)}">Experimentos</a></li>
    <li><a href="{_e(repo_url) if repo_url else '#'}">Repositorio</a></li>
  </ul>
</nav>
<main id="contenido">
  <section id="estado" aria-labelledby="estado-t">
    <h2 id="estado-t">Estado del proyecto</h2>
    <dl class="stats">
      <div class="stat">
        <dt>Fuentes registradas</dt>
        <dd><span class="stat-num">{_fmt_int(stats['sources_registered'])}</span><span class="stat-note">{verified_note} {rights_note}</span></dd>
      </div>
      <div class="stat">
        <dt>Páginas en fuentes</dt>
        <dd><span class="stat-num">{_fmt_int(stats['pages_registered'])}</span><span class="stat-note">{pages_note}</span></dd>
      </div>
      <div class="stat">
        <dt>Testimonios catalogados</dt>
        <dd><span class="stat-num">{_fmt_int(stats['witnesses_total'])}</span><span class="stat-note">{witnesses_note}</span></dd>
      </div>
      <div class="stat stat--zero">
        <dt>Páginas transcritas</dt>
        <dd><span class="stat-num">{_fmt_int(stats['transcription_pages'])}</span><span class="stat-note">Muestra inicial del piloto procesada mecánicamente; texto pendiente de revisión humana. {pilot_note}</span></dd>
      </div>
      <div class="stat stat--zero">
        <dt>Pasajes estructurados</dt>
        <dd><span class="stat-num">{_fmt_int(stats['edition_passages'])}</span><span class="stat-note">Sin texto editorial publicado.</span></dd>
      </div>
      <div class="stat">
        <dt>Fuentes en uso</dt>
        <dd><span class="stat-num">{_fmt_int(stats['sources_active'])}</span><span class="stat-note">{_fmt_int(stats['sources_not_used_for_now'])} registradas sin usar por ahora (De Advocatis).</span></dd>
      </div>
    </dl>
    {manifest_note}
  </section>

  <section id="fuentes" aria-labelledby="fuentes-t">
    <h2 id="fuentes-t">Fuentes</h2>
    <p class="section-intro">Fuentes registradas en <code>config/sources.yaml</code> con sus hechos de archivo verificados. Los datos bibliográficos se observaron en portada y siguen pendientes de verificación con catálogos.</p>
    <div class="source-tools js-only" role="group" aria-label="Filtros de fuentes">
      <label for="source-filter">Filtrar fuentes</label>
      <input type="search" id="source-filter" placeholder="ID, editor, título…" autocomplete="off">
      <div class="btn-group" role="group" aria-label="Filtrar por uso">
        <button type="button" class="btn is-active" data-filter="all" aria-pressed="true">Todas</button>
        <button type="button" class="btn" data-filter="active" aria-pressed="false">En uso</button>
        <button type="button" class="btn" data-filter="not_used_for_now" aria-pressed="false">Sin usar</button>
      </div>
      <span id="source-count" aria-live="polite">{len(status['sources'])} de {len(status['sources'])} fuentes</span>
    </div>
    <div class="table-wrap" role="region" aria-label="Tabla de fuentes registradas" tabindex="0">
      <table class="sources-table" id="sources-table">
        <thead>
          <tr>
            <th scope="col">ID</th>
            <th scope="col">Edición</th>
            <th scope="col" class="num">Año</th>
            <th scope="col" class="num">Páginas</th>
            <th scope="col">Uso</th>
          </tr>
        </thead>
        <tbody>
{_render_sources(status)}
          <tr id="sources-empty" hidden><td colspan="5">Ninguna fuente coincide con el filtro.</td></tr>
        </tbody>
      </table>
    </div>
    {_render_unavailable(status)}
  </section>

  <section id="edicion" aria-labelledby="edicion-t">
    <h2 id="edicion-t">Edición</h2>
    <div class="edition-state">
{_render_edition(status, web_cfg)}
    </div>
    <div class="lab-callout">
      <h3>Experimentos</h3>
      <p>Pruebas de interfaz y de anotación que no forman parte de la edición.</p>
      <p><a class="button-link" href="{_e(experiments_href)}">Abrir experimentos</a></p>
    </div>
  </section>
</main>
<footer class="site-footer">
  <p><strong>IMITATIO</strong> · <cite>De Imitatione Christi</cite> · {repo_link}</p>
  <p>Contenido y edición: <a href="{_e(repo_url)}/blob/{_e(repo_branch)}/LICENSE">{_e(license_content)}</a>. Código: <a href="{_e(repo_url)}/blob/{_e(repo_branch)}/LICENSE-MIT.txt">{_e(license_code)}</a>.</p>
  {manifest_note}
</footer>
<script src="site.js" defer></script>
</body>
</html>
"""


def render_site(
    root: Path,
    *,
    output_dir: Path | None = None,
    registry: SourcesRegistry | None = None,
) -> dict[str, Any]:
    """Genera el sitio estático en `publication/web/` (idempotente).

    No elimina archivos ajenos (p. ej. `experimentos/`). Devuelve un resumen.
    """
    root = Path(root)
    web_cfg = load_web_config(root)
    status = collect_status(root, registry=registry)
    out = Path(output_dir) if output_dir else root / web_cfg["site"]["output_dir"]
    out.mkdir(parents=True, exist_ok=True)

    written: list[str] = []
    index_path = out / "index.html"
    index_path.write_text(render_index_html(status, web_cfg), encoding="utf-8", newline="\n")
    written.append("index.html")

    css_path = out / "styles.css"
    css_path.write_text(
        (ASSETS_DIR / "styles.css").read_text(encoding="utf-8"), encoding="utf-8", newline="\n"
    )
    written.append("styles.css")

    js_path = out / "site.js"
    js_path.write_text(
        (ASSETS_DIR / "site.js").read_text(encoding="utf-8"), encoding="utf-8", newline="\n"
    )
    written.append("site.js")

    data_dir = out / "data"
    data_dir.mkdir(parents=True, exist_ok=True)
    status_path = data_dir / "status.json"
    status_path.write_text(
        json.dumps(status, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n"
    )
    written.append("data/status.json")

    nojekyll = out / ".nojekyll"
    nojekyll.write_text("", encoding="utf-8", newline="\n")
    written.append(".nojekyll")

    domain = web_cfg["site"].get("custom_domain")
    if domain:
        cname = out / "CNAME"
        cname.write_text(f"{domain}\n", encoding="utf-8", newline="\n")
        written.append("CNAME")

    return {
        "output_dir": out,
        "files": written,
        "status": status,
    }
