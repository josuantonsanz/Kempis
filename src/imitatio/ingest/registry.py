"""Carga y verificación del registro de fuentes (config/sources.yaml)."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from imitatio.core.config import ConfigError, load_yaml
from imitatio.core.hashing import sha256_file
from imitatio.models.source import Source, SourcesRegistry


class RegistryError(ConfigError):
    """Error al cargar o consultar el registro de fuentes."""


def load_registry(root: Path) -> SourcesRegistry:
    raw: Any = load_yaml(Path(root) / "config" / "sources.yaml")
    try:
        registry = SourcesRegistry.model_validate(raw)
    except Exception as exc:  # pydantic.ValidationError y otros
        raise RegistryError(f"config/sources.yaml no es válido: {exc}") from exc
    return registry


def get_source(registry: SourcesRegistry, source_id: str) -> Source:
    try:
        return registry.get(source_id)
    except KeyError as exc:
        known = ", ".join(s.source_id for s in registry.sources)
        raise RegistryError(
            f"Fuente desconocida: {source_id!r}. Fuentes registradas: {known}"
        ) from exc


@dataclass
class VerificationResult:
    source_id: str
    path: str
    exists: bool
    bytes_ok: bool = False
    sha256_ok: bool = False
    page_count_ok: bool | None = None
    actual_bytes: int | None = None
    actual_sha256: str | None = None
    actual_page_count: int | None = None
    problems: list[str] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        page_ok = self.page_count_ok is not False
        return self.exists and self.bytes_ok and self.sha256_ok and page_ok

    def as_dict(self) -> dict[str, Any]:
        return {
            "source_id": self.source_id,
            "path": self.path,
            "ok": self.ok,
            "exists": self.exists,
            "bytes_ok": self.bytes_ok,
            "sha256_ok": self.sha256_ok,
            "page_count_ok": self.page_count_ok,
            "actual_bytes": self.actual_bytes,
            "actual_sha256": self.actual_sha256,
            "actual_page_count": self.actual_page_count,
            "problems": self.problems,
        }


def _count_pdf_pages(path: Path) -> int:
    import pymupdf

    with pymupdf.open(path) as doc:
        return int(doc.page_count)


def verify_source(
    root: Path, source: Source, *, check_pages: bool = True
) -> VerificationResult:
    path = Path(root) / source.file.path
    result = VerificationResult(
        source_id=source.source_id, path=source.file.path, exists=path.is_file()
    )
    if not result.exists:
        result.problems.append(f"Archivo ausente: {source.file.path}")
        return result

    result.actual_bytes = path.stat().st_size
    result.bytes_ok = result.actual_bytes == source.file.bytes
    if not result.bytes_ok:
        result.problems.append(
            f"Tamaño distinto: esperado {source.file.bytes}, observado {result.actual_bytes}"
        )

    result.actual_sha256 = sha256_file(path)
    result.sha256_ok = result.actual_sha256 == source.file.sha256
    if not result.sha256_ok:
        result.problems.append("SHA-256 distinto del registrado")

    if check_pages and source.file.page_count is not None:
        try:
            result.actual_page_count = _count_pdf_pages(path)
        except Exception as exc:  # PDF ilegible
            result.page_count_ok = False
            result.problems.append(f"No se pudo leer el PDF: {exc}")
        else:
            result.page_count_ok = result.actual_page_count == source.file.page_count
            if not result.page_count_ok:
                result.problems.append(
                    f"Número de páginas distinto: esperado {source.file.page_count}, "
                    f"observado {result.actual_page_count}"
                )
    return result


def verify_all(
    root: Path, registry: SourcesRegistry, *, check_pages: bool = True
) -> list[VerificationResult]:
    return [
        verify_source(root, source, check_pages=check_pages)
        for source in registry.sources
    ]
