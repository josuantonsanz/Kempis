"""Proveedor OpenAI Responses API con salida estructurada.

Usa la librería estándar (urllib) para no añadir dependencias y permite
inyectar un transporte y una función de espera para las pruebas (sin red).
Nunca registra la clave API.
"""

from __future__ import annotations

import base64
import json
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any, Callable, Protocol

from imitatio.api.base import (
    ProviderError,
    ProviderResponse,
    VisionProvider,
    VisionRequest,
)

DEFAULT_BASE_URL = "https://api.openai.com/v1/responses"
RETRYABLE_STATUS = {408, 409, 429, 500, 502, 503, 504}

Transport = Callable[[str, dict[str, str], bytes, float], tuple[int, bytes]]


class SleepFn(Protocol):
    def __call__(self, seconds: float) -> None: ...


def urllib_transport(
    url: str, headers: dict[str, str], body: bytes, timeout: float
) -> tuple[int, bytes]:
    """Transporte HTTP real (POST JSON). Devuelve (status, cuerpo)."""
    request = urllib.request.Request(url, data=body, headers=headers, method="POST")
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            return int(response.status), response.read()
    except urllib.error.HTTPError as exc:
        return int(exc.code), exc.read()


def resolve_api_key(root: Path, env_var: str = "OPENAI_API_KEY") -> str | None:
    """Lee la clave de la variable de entorno o, si falta, del `.env` local."""
    import os

    value = os.environ.get(env_var)
    if value:
        return value.strip()
    env_path = Path(root) / ".env"
    if not env_path.is_file():
        return None
    for raw_line in env_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, val = line.split("=", 1)
        if key.strip() != env_var:
            continue
        val = val.strip()
        if len(val) >= 2 and val[0] == val[-1] and val[0] in {"'", '"'}:
            val = val[1:-1]
        return val or None
    return None


def _filter_response(data: dict[str, Any]) -> dict[str, Any]:
    """Conserva solo la salida observable; descarta razonamiento privado."""
    output: list[dict[str, Any]] = []
    for item in data.get("output") or []:
        if not isinstance(item, dict) or item.get("type") != "message":
            continue
        contents: list[dict[str, Any]] = []
        for content in item.get("content") or []:
            if not isinstance(content, dict):
                continue
            if content.get("type") == "output_text":
                contents.append({"type": "output_text", "text": content.get("text")})
            elif content.get("type") == "refusal":
                contents.append({"type": "refusal", "refusal": content.get("refusal")})
        output.append(
            {"type": "message", "role": item.get("role", "assistant"), "content": contents}
        )
    raw: dict[str, Any] = {
        "id": data.get("id"),
        "status": data.get("status"),
        "model": data.get("model"),
        "usage": data.get("usage"),
        "output": output,
    }
    if data.get("incomplete_details") is not None:
        raw["incomplete_details"] = data.get("incomplete_details")
    if data.get("error") is not None:
        raw["error"] = data.get("error")
    return raw


def parse_openai_response(
    data: dict[str, Any],
    request: VisionRequest,
    *,
    attempts: int,
    elapsed_ms: int,
) -> ProviderResponse:
    """Convierte la respuesta JSON de la API en `ProviderResponse`."""
    if not isinstance(data, dict):
        raise ProviderError("La respuesta de la API no es un objeto JSON", attempts=attempts)

    texts: list[str] = []
    refusal: str | None = None
    for item in data.get("output") or []:
        if not isinstance(item, dict) or item.get("type") != "message":
            continue
        for content in item.get("content") or []:
            if not isinstance(content, dict):
                continue
            if content.get("type") == "output_text":
                text = content.get("text")
                if isinstance(text, str):
                    texts.append(text)
            elif content.get("type") == "refusal":
                refusal = str(content.get("refusal") or "refusal")

    status = str(data.get("status") or "unknown")
    error: str | None = None
    if refusal is not None:
        status = "refusal"
        error = refusal
    elif status == "incomplete":
        details = data.get("incomplete_details") or {}
        reason = details.get("reason") if isinstance(details, dict) else None
        error = f"Respuesta incompleta: {reason or 'motivo desconocido'}"

    usage = data.get("usage") if isinstance(data.get("usage"), dict) else {}

    def _int(value: Any) -> int:
        try:
            return max(int(value), 0)
        except (TypeError, ValueError):
            return 0

    input_tokens = _int(usage.get("input_tokens"))
    output_tokens = _int(usage.get("output_tokens"))
    input_details = usage.get("input_tokens_details")
    cached_tokens = 0
    if isinstance(input_details, dict):
        cached_tokens = _int(input_details.get("cached_tokens"))

    return ProviderResponse(
        provider="openai",
        requested_model=request.model,
        response_model=data.get("model") if isinstance(data.get("model"), str) else None,
        response_id=data.get("id") if isinstance(data.get("id"), str) else None,
        status=status,
        output_text="".join(texts) if texts else None,
        input_tokens=input_tokens,
        output_tokens=output_tokens,
        cached_tokens=cached_tokens,
        raw=_filter_response(data),
        attempts=attempts,
        elapsed_ms=elapsed_ms,
        error=error,
    )


class OpenAIResponsesProvider(VisionProvider):
    name = "openai"

    def __init__(
        self,
        api_key: str,
        *,
        base_url: str = DEFAULT_BASE_URL,
        transport: Transport | None = None,
        sleep: SleepFn = time.sleep,
        max_retries: int = 3,
        backoff_base: float = 2.0,
        timeout: float = 300.0,
    ) -> None:
        if not api_key:
            raise ProviderError("Falta la clave API (OPENAI_API_KEY) para el proveedor openai")
        self._api_key = api_key
        self._base_url = base_url
        self._transport = transport or urllib_transport
        self._sleep = sleep
        self._max_retries = max(int(max_retries), 0)
        self._backoff_base = max(float(backoff_base), 0.0)
        self._timeout = float(timeout)

    def __repr__(self) -> str:  # nunca mostrar la clave
        return f"OpenAIResponsesProvider(base_url={self._base_url!r})"

    def _build_payload(self, request: VisionRequest) -> dict[str, Any]:
        user_content: list[dict[str, Any]] = [
            {"type": "input_text", "text": request.user_text}
        ]
        if request.include_image:
            b64 = base64.b64encode(request.image_bytes).decode("ascii")
            user_content.append(
                {
                    "type": "input_image",
                    "image_url": f"data:{request.image_mime_type};base64,{b64}",
                    "detail": request.detail,
                }
            )
        payload: dict[str, Any] = {
            "model": request.model,
            "max_output_tokens": request.max_output_tokens,
            "store": request.store,
            "input": [
                {
                    "role": "system",
                    "content": [{"type": "input_text", "text": request.system_prompt}],
                },
                {
                    "role": "user",
                    "content": user_content,
                },
            ],
            "text": {
                "format": {
                    "type": "json_schema",
                    "name": request.schema_name,
                    "strict": True,
                    "schema": request.response_schema,
                }
            },
        }
        if request.reasoning_effort:
            payload["reasoning"] = {"effort": request.reasoning_effort}
        return payload

    def transcribe_vision(self, request: VisionRequest) -> ProviderResponse:
        body = json.dumps(self._build_payload(request), ensure_ascii=False).encode("utf-8")
        headers = {
            "Authorization": f"Bearer {self._api_key}",
            "Content-Type": "application/json",
            "Accept": "application/json",
        }
        last_error = "Error desconocido"
        total_attempts = self._max_retries + 1
        for attempt in range(1, total_attempts + 1):
            started = time.monotonic()
            try:
                status_code, response_body = self._transport(
                    self._base_url, headers, body, self._timeout
                )
            except Exception as exc:  # error de red/timeout
                last_error = f"Error de red: {exc}"
                if attempt < total_attempts:
                    self._sleep(self._backoff_base * (2 ** (attempt - 1)))
                    continue
                raise ProviderError(last_error, attempts=attempt) from exc
            elapsed_ms = int((time.monotonic() - started) * 1000)
            try:
                data = json.loads(response_body.decode("utf-8")) if response_body else {}
            except (UnicodeDecodeError, json.JSONDecodeError):
                data = {}
            if status_code >= 400 or status_code < 200:
                message = f"HTTP {status_code}"
                if isinstance(data, dict):
                    err = data.get("error")
                    if isinstance(err, dict) and err.get("message"):
                        message = f"{message}: {err['message']}"
                    elif isinstance(err, str) and err:
                        message = f"{message}: {err}"
                last_error = message
                if status_code in RETRYABLE_STATUS and attempt < total_attempts:
                    self._sleep(self._backoff_base * (2 ** (attempt - 1)))
                    continue
                raise ProviderError(
                    last_error,
                    attempts=attempt,
                    status_code=status_code,
                    raw={"status": status_code},
                )
            if not isinstance(data, dict):
                raise ProviderError(
                    "La respuesta de la API no es un objeto JSON",
                    attempts=attempt,
                    status_code=status_code,
                )
            return parse_openai_response(
                data, request, attempts=attempt, elapsed_ms=elapsed_ms
            )
        raise ProviderError(last_error, attempts=total_attempts)
