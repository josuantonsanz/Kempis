"""CLI local de IMITATIO (TASK-0001, TASK-0002, TASK-0003).

Todas las órdenes funcionan sin conexión y sin coste. Ninguna llamada a API
de pago se realiza desde aquí en la Fase 0.
"""

from __future__ import annotations

import json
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
from imitatio.ingest.registry import (
    RegistryError,
    get_source,
    load_registry,
    verify_source,
)
from imitatio.models.source import Source, SourcesRegistry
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
web_app = typer.Typer(help="Sitio web estático de estado y edición.", no_args_is_help=True)
app.add_typer(source_app, name="source")
app.add_typer(images_app, name="images")
app.add_typer(embedded_app, name="embedded-ocr")
app.add_typer(quota_app, name="quota")
app.add_typer(manifests_app, name="manifests")
app.add_typer(web_app, name="web")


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


def run() -> None:
    """Punto de entrada con manejo limpio de errores de configuración."""
    try:
        app()
    except (ConfigError, RegistryError, QuotaExceeded, PageRangeError) as exc:
        typer.secho(f"Error: {exc}", fg=typer.colors.RED, err=True)
        raise typer.Exit(code=2) from exc


if __name__ == "__main__":
    run()
