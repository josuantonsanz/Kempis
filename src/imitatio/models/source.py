"""Modelos de datos para el registro de fuentes (TASK-0002).

Separación de responsabilidades:
- `Source` describe una fuente declarada en config/sources.yaml.
- Los hechos observados del archivo (hash, bytes, páginas) se verifican con
  `imitatio source verify`.
"""

from __future__ import annotations

from datetime import date
from pathlib import Path, PurePosixPath
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

SOURCE_ID_PATTERN = r"^[A-Z][A-Z0-9]{1,7}$"
SHA256_PATTERN = r"^[0-9a-f]{64}$"

RightsStatus = Literal["pending", "allowed", "assumed_allowed", "denied", "unknown"]
SourceCategory = Literal[
    "edition",
    "apparatus",
    "manuscript_facsimile",
    "manuscript",
    "study",
    "article",
    "translation",
    "reference",
]
Priority = Literal["P0", "P1", "P2", "P3"]
UsageStatus = Literal["active", "not_used_for_now"]


class Imprint(BaseModel):
    model_config = ConfigDict(extra="forbid")

    place: str | None = None
    publisher: str | None = None
    year: str | None = None

    @field_validator("year")
    @classmethod
    def _year_is_digits(cls, value: str | None) -> str | None:
        if value is not None and not value.isdigit():
            raise ValueError("imprint.year debe ser una cadena de dígitos o null")
        return value


class SourceFile(BaseModel):
    """Archivo original registrado. Inmutable una vez verificado."""

    model_config = ConfigDict(extra="forbid")

    file_id: str = Field(pattern=r"^[A-Z][A-Z0-9]{1,7}-F\d{3}$")
    # Ruta canónica verificada (copia en corpus/.../original/ si existe; si no,
    # el original en PDFs/).
    path: str
    # Original recibido en el intake inmutable PDFs/ (ADR-007 revisado, Q-20).
    intake_path: str | None = None
    bytes: int = Field(gt=0)
    sha256: str = Field(pattern=SHA256_PATTERN)
    page_count: int | None = Field(default=None, gt=0)

    @field_validator("path", "intake_path")
    @classmethod
    def _relative_posix_path(cls, value: str | None) -> str | None:
        if value is None:
            return None
        pure = PurePosixPath(value.replace("\\", "/"))
        if pure.is_absolute() or ".." in pure.parts:
            raise ValueError("file.path/intake_path debe ser una ruta relativa al proyecto sin '..'")
        return pure.as_posix()


class Rights(BaseModel):
    """Estados independientes de autorización (PROJECT_SPEC.md §38.2)."""

    model_config = ConfigDict(extra="forbid")

    local_storage: RightsStatus = "pending"
    local_processing: RightsStatus = "pending"
    external_api_processing: RightsStatus = "pending"
    public_metadata: RightsStatus = "pending"
    public_transcription: RightsStatus = "pending"
    public_facsimile: RightsStatus = "pending"


class Source(BaseModel):
    model_config = ConfigDict(extra="forbid")

    source_id: str = Field(pattern=SOURCE_ID_PATTERN)
    category: SourceCategory
    type: str
    priority: Priority
    # `active`: la fuente entra en el alcance de trabajo actual.
    # `not_used_for_now`: registrada pero fuera de uso por decisión del responsable.
    usage_status: UsageStatus = "active"
    role: str | None = None
    title: str | None = None
    creator: str | None = None
    contributor: str | None = None
    editor: str | None = None
    edition_statement: str | None = None
    imprint: Imprint = Field(default_factory=Imprint)
    languages: list[str] = Field(default_factory=list)
    related_witnesses: list[str] = Field(default_factory=list)
    bibliographic_status: str = "pending_verification"
    file: SourceFile
    rights: Rights = Field(default_factory=Rights)
    notes: list[str] = Field(default_factory=list)

    @field_validator("related_witnesses")
    @classmethod
    def _witness_ids(cls, values: list[str]) -> list[str]:
        for value in values:
            if not value.startswith("W-"):
                raise ValueError(f"related_witnesses debe usar identificadores W-*: {value!r}")
        return values

    @model_validator(mode="after")
    def _file_belongs_to_source(self) -> "Source":
        if not self.file.file_id.startswith(f"{self.source_id}-"):
            raise ValueError(
                f"file_id {self.file.file_id!r} no corresponde a {self.source_id!r}"
            )
        return self


class UnavailableSource(BaseModel):
    model_config = ConfigDict(extra="forbid")

    source_id: str = Field(pattern=SOURCE_ID_PATTERN)
    description: str
    priority: Priority | None = None
    reason: str | None = None


class SourcesRegistry(BaseModel):
    model_config = ConfigDict(extra="forbid")

    schema_version: int = 1
    updated: date
    intake_root: str = "PDFs"
    sources: list[Source]
    not_available: list[UnavailableSource] = Field(default_factory=list)

    @field_validator("sources")
    @classmethod
    def _unique_source_ids(cls, sources: list[Source]) -> list[Source]:
        seen: set[str] = set()
        for source in sources:
            if source.source_id in seen:
                raise ValueError(f"source_id duplicado: {source.source_id}")
            seen.add(source.source_id)
        return sources

    @field_validator("sources")
    @classmethod
    def _unique_file_ids(cls, sources: list[Source]) -> list[Source]:
        seen: set[str] = set()
        for source in sources:
            if source.file.file_id in seen:
                raise ValueError(f"file_id duplicado: {source.file.file_id}")
            seen.add(source.file.file_id)
        return sources

    @model_validator(mode="after")
    def _no_overlap_available_unavailable(self) -> "SourcesRegistry":
        available = {s.source_id for s in self.sources}
        unavailable = {s.source_id for s in self.not_available}
        overlap = available & unavailable
        if overlap:
            raise ValueError(f"source_id en disponibles y no disponibles: {sorted(overlap)}")
        return self

    def get(self, source_id: str) -> Source:
        for source in self.sources:
            if source.source_id == source_id:
                return source
        raise KeyError(source_id)

    def intake_path(self, source: Source, root: Path) -> Path:
        return Path(root) / source.file.path
