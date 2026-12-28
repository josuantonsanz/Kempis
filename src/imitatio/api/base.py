"""Interfaz abstracta de proveedores de visión y tipos de petición/respuesta.

La lógica filológica no depende de un proveedor concreto (PROJECT_SPEC.md
§10.4). Cada proveedor devuelve siempre una `ProviderResponse` cuando la
llamada HTTP se completó (aunque el estado sea `incomplete` o `refusal`, porque
esos casos también consumen tokens); los errores de transporte/HTTP se elevan
como `ProviderError`.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True)
class VisionRequest:
    model: str
    system_prompt: str
    user_text: str
    image_bytes: bytes
    image_mime_type: str
    image_sha256: str
    response_schema: dict[str, Any]
    schema_name: str = "ocr_transcription"
    detail: str = "original"
    max_output_tokens: int = 12000
    reasoning_effort: str | None = None
    store: bool = False
    include_image: bool = True


@dataclass
class ProviderResponse:
    provider: str
    requested_model: str
    response_model: str | None
    response_id: str | None
    status: str
    output_text: str | None
    input_tokens: int
    output_tokens: int
    cached_tokens: int
    raw: dict[str, Any] = field(default_factory=dict)
    attempts: int = 1
    elapsed_ms: int = 0
    error: str | None = None

    @property
    def total_tokens(self) -> int:
        return self.input_tokens + self.output_tokens


class ProviderError(RuntimeError):
    """Error de transporte o de HTTP del proveedor (no es una respuesta válida)."""

    def __init__(
        self,
        message: str,
        *,
        attempts: int = 0,
        status_code: int | None = None,
        raw: dict[str, Any] | None = None,
    ) -> None:
        super().__init__(message)
        self.attempts = attempts
        self.status_code = status_code
        self.raw = raw or {}


class VisionProvider(ABC):
    """Proveedor capaz de transcribir una imagen a JSON estructurado."""

    name: str

    @abstractmethod
    def transcribe_vision(self, request: VisionRequest) -> ProviderResponse:
        raise NotImplementedError
