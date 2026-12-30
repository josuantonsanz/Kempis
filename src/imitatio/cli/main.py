"""CLI local de IMITATIO (TASK-0001, TASK-0002, TASK-0003).

Todas las órdenes funcionan sin conexión y sin coste. Ninguna llamada a API
de pago se realiza desde aquí en la Fase 0.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

import typer

from imitatio import __version__
from imitatio.core.config import ConfigError, find_project_root, load_project_config
from imitatio.core.hashing import sha256_file
from imitatio.core.paths import ensure_project_dirs
from imitatio.core.quota import QuotaExceeded, quota_status
from imitatio.images.pdf import (
    PageRangeError,
    extract_embedded_text,
    inspect_pdf,
    parse_page_range,
    render_pages,
)
from imitatio.ingest.manifests import build_manifests
from imitatio.ingest.page_maps import (
    PageMapError,
    build_page_maps,
    load_page_map,
)
from imitatio.ingest.registry import (
    RegistryError,
    get_source,
    load_registry,
    verify_source,
)
from imitatio.api.base import ProviderError
from imitatio.models.source import Source, SourcesRegistry
from imitatio.ocr.estimate import EstimationError, estimate_pilot
from imitatio.ocr.runner import OcrRunError, run_ocr
from imitatio.publication.web import render_site

app = typer.Typer(
    name="imitatio",
    help="IMITATIO — edición filológica digital de De Imitatione Christi.",
    no_args_is_help=True,
    add_completion=False,
)
source_app = typer.Typer(help="Registro y verificación de fuentes.", no_args_is_help=True)
images_app = typer.Typer(help="Extracción de imágenes de página (derivados L1).", no_args_is_help=True)
embedded_app = typer.Typer(
    help="Extracción del texto preexistente del PDF (capa separada).", no_args_is_help=True
)
quota_app = typer.Typer(help="Control del cupo diario de API.", no_args_is_help=True)
manifests_app = typer.Typer(help="Manifiestos inventariables (derivados).", no_args_is_help=True)
page_map_app = typer.Typer(
    help="Mapas de página PDF ↔ página impresa (derivados).", no_args_is_help=True
)
ocr_app = typer.Typer(help="Preparación y ejecución controlada del OCR.", no_args_is_help=True)
web_app = typer.Typer(help="Sitio web estático de estado y edición.", no_args_is_help=True)
review_app = typer.Typer(
    help="Interfaz local de revisión (prototipo de escritorio).", no_args_is_help=True
)
app.add_typer(source_app, name="source")
app.add_typer(images_app, name="images")
app.add_typer(embedded_app, name="embedded-ocr")
app.add_typer(quota_app, name="quota")
app.add_typer(manifests_app, name="manifests")
app.add_typer(page_map_app, name="page-map")
app.add_typer(ocr_app, name="ocr")
app.add_typer(web_app, name="web")
app.add_typer(review_app, name="review")


def _version_callback(value: bool) -> None:
    if value:
        typer.echo(f"imitatio {__version__}")
        raise typer.Exit()


@app.callback()
def main(
    ctx: typer.Context,
    root: Path | None = typer.Option(
        None, "--root", help="Raíz del proyecto (por defecto: se detecta automáticamente)."
    ),
    version: bool = typer.Option(
        False, "--version", callback=_version_callback, is_eager=True, help="Muestra la versión."
    ),
) -> None:
    ctx.obj = {"root": root}


def _root(ctx: typer.Context) -> Path:
    root = (ctx.obj or {}).get("root")
    return find_project_root(root) if root else find_project_root()


def _registry(root: Path) -> SourcesRegistry:
    return load_registry(root)


def _pretty(data: Any) -> str:
    return json.dumps(data, ensure_ascii=False, indent=2)


@app.command("init")
def cmd_init(ctx: typer.Context) -> None:
    """Crea los directorios estructurales que falten (idempotente)."""
    root = _root(ctx)
    created = ensure_project_dirs(root)
    if created:
        typer.echo(f"Creados {len(created)} directorios:")
        for path in created:
            typer.echo(f"  - {path.relative_to(root).as_posix()}")
    else:
        typer.echo("La estructura de directorios ya está completa.")


@app.command("status")
def cmd_status(ctx: typer.Context) -> None:
    """Resumen local del proyecto y de las fuentes registradas."""
    root = _root(ctx)
    project = load_project_config(root)
    registry = _registry(root)
    info = project.get("project", {})
    typer.echo(f"Proyecto: {info.get('name')} ({info.get('id')}) v{info.get('version')}")
    typer.echo(f"Especificación: v{info.get('spec_version')} — estado: {info.get('status')}")
    typer.echo(f"Fuentes registradas: {len(registry.sources)}")
    for source in registry.sources:
        path = root / source.file.path
        state = "presente" if path.is_file() else "AUSENTE"
        scope = "" if source.usage_status == "active" else "  [sin usar por ahora]"
        typer.echo(
            f"  {source.source_id:<5} {source.category:<22} {source.priority} "
            f"{state:<9} {source.file.path}{scope}"
        )
    if registry.not_available:
        typer.echo(
            "Fuentes no disponibles: "
            + ", ".join(s.source_id for s in registry.not_available)
        )


# ---------------------------------------------------------------------------
# source
# ---------------------------------------------------------------------------
@source_app.command("list")
def cmd_source_list(
    ctx: typer.Context,
    as_json: bool = typer.Option(False, "--json", help="Salida en JSON."),
) -> None:
    """Lista las fuentes registradas en config/sources.yaml."""
    root = _root(ctx)
    registry = _registry(root)
    if as_json:
        typer.echo(
            _pretty(
                [
                    {
                        "source_id": s.source_id,
                        "category": s.category,
                        "type": s.type,
                        "priority": s.priority,
                        "usage_status": s.usage_status,
                        "title": s.title,
                        "imprint_year": s.imprint.year,
                        "file": s.file.model_dump(),
                        "bibliographic_status": s.bibliographic_status,
                    }
                    for s in registry.sources
                ]
            )
        )
        return
    typer.echo(f"{'ID':<5} {'Categoría':<22} {'Prio':<4} {'Año':<5} {'Págs':>5}  Título / archivo")
    for s in registry.sources:
        year = s.imprint.year or "—"
        pages = str(s.file.page_count) if s.file.page_count is not None else "—"
        typer.echo(
            f"{s.source_id:<5} {s.category:<22} {s.priority:<4} {year:<5} {pages:>5}  "
            f"{s.title or '—'}"
        )
        scope = "" if s.usage_status == "active" else "  [sin usar por ahora]"
        typer.echo(f"      → {s.file.path}{scope}")
    if registry.not_available:
        typer.echo("\nNo disponibles (mencionadas en PROJECT_SPEC.md):")
        for u in registry.not_available:
            typer.echo(f"  {u.source_id:<5} {u.description} — {u.reason or ''}")


def _select_sources(
    registry: SourcesRegistry, source_id: str | None, all_sources: bool
) -> list[Source]:
    if source_id and all_sources:
        raise RegistryError("Indica un source_id o --all, no ambos.")
    if source_id:
        return [get_source(registry, source_id)]
    return list(registry.sources)


@source_app.command("verify")
def cmd_source_verify(
    ctx: typer.Context,
    source_id: str | None = typer.Argument(None, help="Identificador de fuente, p. ej. HIR."),
    all_sources: bool = typer.Option(False, "--all", help="Verifica todas las fuentes."),
    as_json: bool = typer.Option(False, "--json", help="Salida en JSON."),
) -> None:
    """Verifica existencia, tamaño, SHA-256 y número de páginas."""
    root = _root(ctx)
    registry = _registry(root)
    sources = _select_sources(registry, source_id, all_sources)
    results = [verify_source(root, s) for s in sources]
    if as_json:
        typer.echo(_pretty([r.as_dict() for r in results]))
    else:
        for r in results:
            label = "OK" if r.ok else "FALLO"
            typer.echo(
                f"[{label}] {r.source_id}: {r.path} "
                f"({r.actual_bytes} bytes, sha256 {'coincide' if r.sha256_ok else 'NO coincide'}, "
                f"páginas {r.actual_page_count if r.actual_page_count is not None else '—'})"
            )
            for problem in r.problems:
                typer.echo(f"    - {problem}")
    if not all(r.ok for r in results):
        raise typer.Exit(code=1)


@source_app.command("inspect")
def cmd_source_inspect(
    ctx: typer.Context,
    source_id: str = typer.Argument(..., help="Identificador de fuente."),
    as_json: bool = typer.Option(False, "--json", help="Salida en JSON."),
) -> None:
    """Inspecciona el PDF de una fuente (páginas, metadatos, texto preexistente)."""
    root = _root(ctx)
    registry = _registry(root)
    source = get_source(registry, source_id)
    path = root / source.file.path
    if not path.is_file():
        raise RegistryError(f"Archivo ausente: {source.file.path}")
    inspection = inspect_pdf(path)
    data = {
        "source_id": source.source_id,
        "registered_page_count": source.file.page_count,
        "registered_sha256": source.file.sha256,
        "current_sha256": sha256_file(path),
        **inspection.as_dict(),
    }
    if as_json:
        typer.echo(_pretty(data))
        return
    typer.echo(f"[{source.source_id}] {source.file.path}")
    typer.echo(f"  Páginas: {inspection.page_count} (registradas: {source.file.page_count})")
    typer.echo(
        f"  Páginas con texto preexistente: {inspection.pages_with_embedded_text}"
        f" / {inspection.page_count}"
    )
    first = inspection.page_sizes[0] if inspection.page_sizes else None
    if first:
        typer.echo(f"  Tamaño página 1: {first['width_pt']} × {first['height_pt']} pt")
    for key in ("title", "author", "creator", "producer", "creationDate", "modDate"):
        if key in inspection.metadata:
            typer.echo(f"  {key}: {inspection.metadata[key]}")
    typer.echo(f"  SHA-256 actual: {data['current_sha256']}")


def _verified_source(root: Path, registry: SourcesRegistry, source_id: str) -> Source:
    source = get_source(registry, source_id)
    result = verify_source(root, source)
    if not result.ok:
        detail = "; ".join(result.problems) or "verificación fallida"
        raise RegistryError(
            f"La fuente {source_id} no supera la verificación de integridad: {detail}. "
            "No se procesa un original alterado."
        )
    return source


# ---------------------------------------------------------------------------
# images / embedded-ocr
# ---------------------------------------------------------------------------
@images_app.command("extract")
def cmd_images_extract(
    ctx: typer.Context,
    source_id: str = typer.Argument(..., help="Identificador de fuente."),
    pages: str | None = typer.Option(
        None, "--pages", help="Rango de páginas 1-based, p. ej. '1-5' o '1-5,8'."
    ),
    dpi: int = typer.Option(300, "--dpi", min=72, max=1200, help="Resolución de renderizado."),
    image_format: str = typer.Option("png", "--format", help="png o tif (sin pérdida)."),
    output: Path | None = typer.Option(None, "--output", help="Directorio de salida."),
) -> None:
    """Renderiza páginas del PDF a PNG/TIFF con manifiesto trazable."""
    root = _root(ctx)
    registry = _registry(root)
    source = _verified_source(root, registry, source_id)
    pdf_path = root / source.file.path
    page_count = source.file.page_count or inspect_pdf(pdf_path).page_count
    try:
        page_list = parse_page_range(pages, page_count)
    except PageRangeError as exc:
        raise typer.BadParameter(str(exc)) from exc
    out_dir = output or (root / "data" / "images" / source.source_id / f"{dpi}dpi")
    manifest = render_pages(pdf_path, page_list, out_dir, dpi=dpi, image_format=image_format)
    typer.echo(
        f"{source.source_id}: {len(page_list)} página(s) renderizadas a {dpi} ppp "
        f"({image_format}) en {out_dir}"
    )
    typer.echo(f"Manifiesto: {out_dir / 'manifest.json'} ({len(manifest['pages'])} páginas registradas)")


@embedded_app.command("extract")
def cmd_embedded_extract(
    ctx: typer.Context,
    source_id: str = typer.Argument(..., help="Identificador de fuente."),
    pages: str | None = typer.Option(None, "--pages", help="Rango de páginas 1-based."),
    output: Path | None = typer.Option(None, "--output", help="Directorio de salida."),
) -> None:
    """Extrae la capa de texto preexistente del PDF (no es la lectura visual)."""
    root = _root(ctx)
    registry = _registry(root)
    source = _verified_source(root, registry, source_id)
    pdf_path = root / source.file.path
    page_count = source.file.page_count or inspect_pdf(pdf_path).page_count
    try:
        page_list = parse_page_range(pages, page_count)
    except PageRangeError as exc:
        raise typer.BadParameter(str(exc)) from exc
    out_dir = output or (root / "data" / "embedded-ocr" / source.source_id)
    manifest = extract_embedded_text(pdf_path, page_list, out_dir)
    with_text = sum(1 for p in manifest["pages"].values() if p.get("has_text"))
    typer.echo(
        f"{source.source_id}: texto preexistente extraído de {len(page_list)} página(s); "
        f"{with_text} con texto no vacío. Salida: {out_dir}"
    )


# ---------------------------------------------------------------------------
# quota
# ---------------------------------------------------------------------------
@quota_app.command("status")
def cmd_quota_status(
    ctx: typer.Context,
    provider: str = typer.Option("openai", "--provider", help="Proveedor configurado."),
    as_json: bool = typer.Option(False, "--json", help="Salida en JSON."),
) -> None:
    """Muestra el cupo diario configurado y el consumo local registrado."""
    root = _root(ctx)
    status = quota_status(root, provider)
    if as_json:
        typer.echo(_pretty(status.as_dict()))
        return
    typer.echo(
        f"Cupo diario ({status.provider}, {status.window}, {status.unit}, "
        f"cumplimiento {status.enforcement}):"
    )
    typer.echo(f"  Incluye:     {' + '.join(status.includes)}")
    typer.echo(f"  Zona horaria: {status.timezone} (reinicio a las 24:00 locales)")
    typer.echo(f"  Límite:      {status.limit:,}")
    typer.echo(f"  Consumido:   {status.used_today:,}")
    typer.echo(f"  Restante:    {status.remaining:,}")
    if status.exceeded:
        typer.echo("  ESTADO: CUPO AGOTADO — no realizar llamadas a la API.")
    typer.echo(
        "  Nota: el cupo es compartido por todo el proyecto (pruebas, OCR, etc.). "
        "No se hacen llamadas reales sin autorización."
    )


# ---------------------------------------------------------------------------
# manifests
# ---------------------------------------------------------------------------
@manifests_app.command("build")
def cmd_manifests_build(ctx: typer.Context) -> None:
    """Genera inventario de fuentes, matriz de derechos, testimonios y bibliografía."""
    root = _root(ctx)
    registry = _registry(root)
    written = build_manifests(root, registry)
    typer.echo("Manifiestos generados:")
    for key, path in written.items():
        typer.echo(f"  - {key}: {path.relative_to(root).as_posix()}")
    inventory = json.loads(written["sources"].read_text(encoding="utf-8"))
    failed = [s["source_id"] for s in inventory["sources"] if not s["verification"]["ok"]]
    if failed:
        typer.secho(
            "Fuentes que NO superan la verificación: " + ", ".join(failed),
            fg=typer.colors.RED,
            err=True,
        )
        raise typer.Exit(code=1)
    typer.echo(f"Verificadas {len(inventory['sources'])} fuentes: todas OK.")


# ---------------------------------------------------------------------------
# page-map
# ---------------------------------------------------------------------------
@page_map_app.command("build")
def cmd_page_map_build(
    ctx: typer.Context,
    source_id: str | None = typer.Argument(
        None, help="Fuente concreta (p. ej. HIR); si se omite, todas las configuradas."
    ),
) -> None:
    """Expande config/page-maps.yaml a manifests/page-maps/<ID>.json."""
    root = _root(ctx)
    registry = _registry(root)
    written = build_page_maps(root, registry, source_id=source_id)
    typer.echo("Mapas de página generados:")
    for sid, path in written.items():
        payload = json.loads(path.read_text(encoding="utf-8"))
        summary = payload["summary"]
        typer.echo(
            f"  - {sid}: {path.relative_to(root).as_posix()} "
            f"({summary['pages_mapped']} páginas asignadas, "
            f"{summary['pilot_transcription_pages']} en el piloto, "
            f"{summary['duplicate_scans']} duplicados; "
            f"revisión humana: {'sí' if payload['identification']['human_reviewed'] else 'pendiente'})"
        )


@page_map_app.command("show")
def cmd_page_map_show(
    ctx: typer.Context,
    source_id: str = typer.Argument(..., help="Identificador de fuente."),
    as_json: bool = typer.Option(False, "--json", help="Salida en JSON."),
) -> None:
    """Muestra el mapa de página generado de una fuente."""
    root = _root(ctx)
    payload = load_page_map(root, source_id)
    if as_json:
        typer.echo(_pretty(payload))
        return
    summary = payload["summary"]
    ident = payload["identification"]
    typer.echo(
        f"[{payload['source_id']}] {payload['scope']['label']} "
        f"({payload['source_path']}, {payload['source_page_count']} páginas en el PDF)"
    )
    typer.echo(
        f"  Estado de identificación: {ident['status']} "
        f"(revisión humana: {'sí' if ident['human_reviewed'] else 'pendiente'})"
    )
    typer.echo(
        f"  Páginas asignadas: {summary['pages_mapped']} | "
        f"piloto: {summary['pilot_transcription_pages']} | "
        f"duplicados: {summary['duplicate_scans']}"
    )
    typer.echo(f"  Páginas PDF del piloto: {summary['pilot_transcription_pdf_pages']}")
    typer.echo("")
    typer.echo(f"{'PDF':>5} {'Impr.':>6} {'Tipo':<12} {'Rol':<26} {'Piloto':<6} {'Dupl.':<5} Caps.")
    for page in payload["pages"]:
        printed = page["printed_page"] if page["printed_page"] is not None else "—"
        chapters = ",".join(str(c) for c in page["chapters"]) or "—"
        typer.echo(
            f"{page['pdf_page']:>5} {printed:>6} {page['page_type']:<12} "
            f"{page['role']:<26} {'sí' if page['in_pilot_scope'] else 'no':<6} "
            f"{'sí' if page['is_duplicate'] else 'no':<5} {chapters}"
        )


# ---------------------------------------------------------------------------
# ocr
# ---------------------------------------------------------------------------
@ocr_app.command("estimate")
def cmd_ocr_estimate(
    ctx: typer.Context,
    dpi: int = typer.Option(300, "--dpi", min=72, max=1200, help="Resolución de las imágenes renderizadas."),
    as_json: bool = typer.Option(False, "--json", help="Salida en JSON."),
    output: Path | None = typer.Option(None, "--output", help="Guardar la estimación JSON en esta ruta."),
) -> None:
    """Estima tokens del piloto OCR sin realizar ninguna llamada a la API."""
    root = _root(ctx)
    estimate = estimate_pilot(root, dpi=dpi)
    if output is not None:
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(
            json.dumps(estimate, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )
    if as_json:
        typer.echo(_pretty(estimate))
        return
    model = estimate["model"]
    totals = estimate["totals"]
    quota = estimate["quota"]
    typer.echo(
        f"Estimación OCR del piloto ({estimate['pilot']['scope']}) — "
        f"{model['provider']}/{model['model']} — sin llamadas reales."
    )
    typer.echo(f"  Imágenes: {dpi} ppp, detail={model['detail']}")
    typer.echo(
        f"  {'Fuente':<7} {'Págs':>5} {'Imagen':>12} {'Texto':>10} {'Entrada':>12} "
        f"{'Salida (techo)':>15} {'Total (techo)':>14}"
    )
    for src in estimate["sources"]:
        s = src["summary"]
        typer.echo(
            f"  {src['source_id']:<7} {s['pages']:>5} {s['image_tokens']:>12,} "
            f"{s['text_tokens']:>10,} {s['input_tokens']:>12,} "
            f"{s['output_token_cap']:>15,} {s['total_token_cap']:>14,}"
        )
    typer.echo(
        f"  {'TOTAL':<7} {totals['pages']:>5} {totals['image_tokens']:>12,} "
        f"{totals['text_tokens']:>10,} {totals['input_tokens']:>12,} "
        f"{totals['output_token_cap']:>15,} {totals['total_token_cap']:>14,}"
    )
    typer.echo(
        f"  Cupo diario: {quota['limit']:,} tokens; techo estimado = "
        f"{quota['percent_of_daily_limit']} % del cupo."
    )
    typer.echo(
        "  Nota: estimación conservadora de cupo; no incluye USD ni autoriza "
        "llamadas reales. Ver COSTS.md."
    )
    if output is not None:
        typer.echo(f"  Guardado en: {output}")


@ocr_app.command("run")
def cmd_ocr_run(
    ctx: typer.Context,
    sources: str | None = typer.Option(
        None, "--sources", help="Fuentes separadas por comas (por defecto: las del piloto)."
    ),
    sample: int | None = typer.Option(
        None,
        "--sample",
        min=1,
        help="N primeras páginas del piloto por fuente (p. ej. 5 para la muestra de coste).",
    ),
    previous_run: str | None = typer.Option(
        None,
        "--previous-run",
        help="Run anterior cuyas transcripciones se envían como apoyo en una segunda pasada correctora.",
    ),
    scope: str = typer.Option(
        "pilot",
        "--scope",
        help="Ámbito de páginas: pilot (43 páginas del piloto) o book1..book4 (libro completo).",
    ),
    text_only: bool = typer.Option(
        False,
        "--text-only",
        help="Segunda pasada sin imagen: solo prompt y transcripción previa (exige --previous-run).",
    ),
    concurrency: int = typer.Option(
        1,
        "--concurrency",
        min=1,
        max=8,
        help="Páginas simultáneas (1 = secuencial; máximo 8; la clave API es compartida).",
    ),
    page_retries: int | None = typer.Option(
        None,
        "--page-retries",
        min=0,
        help="Rondas adicionales de reintento para páginas fallidas (por defecto, config/models.yaml).",
    ),
    retry_pause_seconds: float | None = typer.Option(
        None,
        "--retry-pause-seconds",
        min=0.0,
        help="Pausa en segundos entre rondas de reintento (por defecto, config/models.yaml).",
    ),
    dpi: int = typer.Option(300, "--dpi", min=72, max=1200, help="Resolución de las imágenes."),
    real: bool = typer.Option(
        False,
        "--real",
        help="Ejecuta llamadas reales (exige autorización, máx. tokens, máx. USD y tarifas activas).",
    ),
    authorized_by: str | None = typer.Option(
        None, "--authorized-by", help="Quién autoriza expresamente la ejecución real."
    ),
    max_tokens: int | None = typer.Option(
        None, "--max-tokens", help="Límite duro de tokens (entrada + salida) para este run."
    ),
    max_usd: float | None = typer.Option(
        None, "--max-usd", help="Límite duro de gasto en USD para este run."
    ),
    simulated: bool = typer.Option(
        False, "--simulated", help="Ejecuta el pipeline con proveedor simulado (0 tokens, 0 coste)."
    ),
    run_id: str | None = typer.Option(None, "--run-id", help="Identificador del run (minúsculas y guiones)."),
    as_json: bool = typer.Option(False, "--json", help="Salida en JSON."),
) -> None:
    """Planifica (dry-run por defecto), simula o ejecuta el OCR visual del piloto."""
    root = _root(ctx)
    source_list = (
        [s.strip() for s in sources.split(",") if s.strip()] if sources else None
    )
    result = run_ocr(
        root,
        dpi=dpi,
        sources=source_list,
        sample_per_source=sample,
        previous_run=previous_run,
        text_only=text_only,
        scope=scope,
        concurrency=concurrency,
        page_retries=page_retries,
        retry_pause_seconds=retry_pause_seconds,
        real=real,
        simulated=simulated,
        run_id=run_id,
        authorized_by=authorized_by,
        max_tokens=max_tokens,
        max_usd=max_usd,
    )
    if as_json:
        typer.echo(_pretty(result))
        return
    if result.get("mode") == "dry_run":
        totals = result["totals"]
        model = result["model"]
        typer.echo(
            f"Plan OCR (dry-run, sin llamadas ni escritura) — {model['provider']}/{model['model']} "
            f"— {dpi} ppp, detail={model['detail']}, concurrencia={concurrency}"
        )
        selection = result.get("selection") or {}
        typer.echo(f"  Ámbito: {selection.get('scope', 'pilot')}")
        if selection.get("previous_run"):
            mode_label = "sin imagen (solo texto)" if selection.get("text_only") else "con imagen"
            typer.echo(
                f"  Segunda pasada correctora sobre el run anterior: {selection['previous_run']} "
                f"({mode_label})"
            )
        typer.echo(
            f"  Páginas seleccionadas: {totals['pages']} "
            f"(caché: {totals['cache_hits']}, pendientes: {totals['pending_calls']})"
        )
        typer.echo(
            f"  Techo estimado de todas: {totals['total_token_cap']:,} tokens "
            f"(entrada {totals['input_tokens']:,} + salida techo {totals['output_token_cap']:,})"
        )
        typer.echo(
            f"  Techo estimado pendiente: {totals['pending_total_token_cap']:,} tokens"
        )
        if totals.get("pending_worst_case_cost_usd") is not None:
            typer.echo(
                f"  Coste techo pendiente: ${totals['pending_worst_case_cost_usd']:.4f} USD"
            )
        else:
            typer.echo(
                "  Coste USD: no disponible (tarifas pendientes de autorización en config/pricing.yaml)"
            )
        for page in result["pages"]:
            typer.echo(
                f"    {page['source_id']} PDF {page['pdf_page']:>3} (impr. {page['printed_page'] or '—'}): "
                f"{page['total_token_cap']:,} tokens techo"
                f"{' [caché]' if page['cache_hit'] else ''}"
            )
        typer.echo(
            "  No se ha llamado a la API. Para simular: --simulated. "
            "Para ejecutar de verdad: --real --authorized-by ... --max-tokens ... --max-usd ..."
        )
        return
    summary = result["summary"]
    typer.echo(
        f"Run {result['run_id']} ({result['mode']}) — estado: {result['status']} — "
        f"directorio: data/ocr-runs/{result['run_id']}"
    )
    typer.echo(
        f"  Páginas: completadas {summary['completed']}, caché {summary['cached']}, "
        f"revisión {summary['needs_review']}, fallidas {summary['failed']}, "
        f"no procesadas {summary['not_processed']}"
    )
    usage = result["usage"]
    typer.echo(
        f"  Tokens: entrada {usage['input_tokens']:,}, salida {usage['output_tokens']:,}, "
        f"caché {usage['cached_tokens']:,}, total {usage['total_tokens']:,}"
    )
    if usage.get("cost_usd") is not None:
        typer.echo(f"  Coste estimado: ${usage['cost_usd']:.4f} USD")
    if result["errors"]:
        for error in result["errors"]:
            typer.echo(
                f"  ERROR {error['source_id']} PDF {error['pdf_page']}: {error['error']}"
            )


# ---------------------------------------------------------------------------
# web
# ---------------------------------------------------------------------------
@web_app.command("build")
def cmd_web_build(
    ctx: typer.Context,
    output: Path | None = typer.Option(
        None, "--output", help="Directorio de salida (por defecto: publication/web)."
    ),
) -> None:
    """Genera el sitio estático (estado, fuentes y edición) sin tocar experimentos/."""
    root = _root(ctx)
    registry = _registry(root)
    result = render_site(root, output_dir=output, registry=registry)
    status = result["status"]
    typer.echo(f"Sitio generado en {result['output_dir']}:")
    for name in result["files"]:
        typer.echo(f"  - {name}")
    stats = status["stats"]
    typer.echo(
        f"Fuentes: {stats['sources_registered']} registradas, "
        f"{stats['sources_verified']} verificadas; "
        f"páginas transcritas: {stats['transcription_pages']}; "
        f"edición disponible: {'sí' if status['edition']['available'] else 'no'}."
    )


@review_app.command("serve")
def cmd_review_serve(
    ctx: typer.Context,
    host: str = typer.Option("127.0.0.1", "--host", help="Interfaz local (por defecto solo loopback)."),
    port: int = typer.Option(8765, "--port", min=1, max=65535, help="Puerto local."),
    no_browser: bool = typer.Option(False, "--no-browser", help="No abrir el navegador automáticamente."),
    run_id: list[str] | None = typer.Option(
        None,
        "--run-id",
        help="Run a mostrar (repetible; los posteriores sobrescriben páginas del mismo source_id/pdf_page).",
    ),
) -> None:
    """Abre la interfaz local de revisión (imagen + transcripción por página)."""
    from imitatio.review.server import serve_review

    root = _root(ctx)
    try:
        serve_review(
            root,
            host=host,
            port=port,
            open_browser=not no_browser,
            run_ids=run_id or None,
        )
    except FileNotFoundError as exc:
        raise ConfigError(str(exc)) from exc
    except OSError as exc:
        raise ConfigError(f"No se pudo abrir la interfaz local en {host}:{port}: {exc}") from exc


def run() -> None:
    """Punto de entrada con manejo limpio de errores de configuración."""
    try:
        app()
    except (
        ConfigError,
        RegistryError,
        QuotaExceeded,
        PageRangeError,
        PageMapError,
        EstimationError,
        OcrRunError,
        ProviderError,
    ) as exc:
        typer.secho(f"Error: {exc}", fg=typer.colors.RED, err=True)
        sys.exit(2)


if __name__ == "__main__":
    run()
