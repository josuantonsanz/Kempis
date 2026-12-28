"""Control del cupo diario de API (límite duro de 10M tokens/día).

Reglas confirmadas por el responsable del proyecto (2026-12-28):

- La unidad son tokens de **entrada + salida** (`includes: [input, output]`).
- El «día» es el de la zona horaria configurada en
  `config/models.yaml` → `providers.<provider>.quota.timezone`
  (Europe/Madrid): el cupo se reinicia a las 24:00 hora local.
- La clave API es común con otros proyectos del responsable; la concurrencia
  la coordina él (Q-07). Este módulo solo contabiliza lo consumido por este
  proyecto.
- Límite duro: nunca se supera.

El consumo se registra en un libro JSONL local (por defecto
`logs/api_usage.jsonl`) con entradas como:

    {"date": "2026-12-28", "timestamp_utc": "...", "input_tokens": 100,
     "output_tokens": 50, "total_tokens": 150, "model": "gpt-5.6-terra",
     "run_id": "...", "provider": "openai"}

`date` es la fecha local en la zona horaria del cupo.
"""

from __future__ import annotations

import json
import threading
from dataclasses import dataclass
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from imitatio.core.config import ConfigError, load_models_config

DEFAULT_TIMEZONE = "UTC"
_LEDGER_LOCK = threading.Lock()


@dataclass(frozen=True)
class QuotaStatus:
    provider: str
    window: str
    unit: str
    limit: int
    used_today: int
    enforcement: str
    timezone: str = DEFAULT_TIMEZONE
    includes: tuple[str, ...] = ("input", "output")

    @property
    def remaining(self) -> int:
        return max(self.limit - self.used_today, 0)

    @property
    def exceeded(self) -> bool:
        return self.used_today >= self.limit

    def as_dict(self) -> dict[str, Any]:
        return {
            "provider": self.provider,
            "window": self.window,
            "unit": self.unit,
            "includes": list(self.includes),
            "limit": self.limit,
            "used_today": self.used_today,
            "remaining": self.remaining,
            "exceeded": self.exceeded,
            "enforcement": self.enforcement,
            "timezone": self.timezone,
        }


class QuotaExceeded(ConfigError):
    """Se intentó superar el cupo diario duro de la API."""


def get_provider_quota(root: Path, provider: str = "openai") -> dict[str, Any]:
    models_cfg = load_models_config(root)
    providers = models_cfg.get("providers") or {}
    if provider not in providers:
        raise ConfigError(f"Proveedor no configurado en config/models.yaml: {provider}")
    quota = (providers[provider] or {}).get("quota") or {}
    for key in ("window", "unit", "limit", "enforcement"):
        if key not in quota:
            raise ConfigError(f"Falta providers.{provider}.quota.{key} en config/models.yaml")
    if str(quota["window"]) != "daily":
        raise ConfigError(
            f"Solo se admite window: daily en providers.{provider}.quota (actual: {quota['window']!r})"
        )
    return quota


def quota_timezone(quota: dict[str, Any]) -> ZoneInfo:
    name = str(quota.get("timezone") or DEFAULT_TIMEZONE)
    try:
        return ZoneInfo(name)
    except (ZoneInfoNotFoundError, ValueError) as exc:
        raise ConfigError(f"Zona horaria inválida en la configuración del cupo: {name!r}") from exc


def local_date_at(instant: datetime, tz: ZoneInfo) -> date:
    """Fecha local (en `tz`) de un instante dado. `naive` se interpreta como UTC."""
    if instant.tzinfo is None:
        instant = instant.replace(tzinfo=timezone.utc)
    return instant.astimezone(tz).date()


def quota_includes(quota: dict[str, Any]) -> tuple[str, ...]:
    includes = quota.get("includes") or ["input", "output"]
    return tuple(str(item) for item in includes)


def _ledger_path(root: Path, models_cfg: dict[str, Any]) -> Path:
    configured = (
        (models_cfg.get("execution_policy") or {}).get("logging") or {}
    ).get("usage_ledger", "logs/api_usage.jsonl")
    return Path(root) / configured


def _used_tokens_for_date(ledger: Path, day: str) -> int:
    if not ledger.is_file():
        return 0
    used = 0
    with _LEDGER_LOCK:
        with ledger.open("r", encoding="utf-8") as fh:
            for line_no, line in enumerate(fh, start=1):
                line = line.strip()
                if not line:
                    continue
                try:
                    entry = json.loads(line)
                except json.JSONDecodeError as exc:
                    raise ConfigError(
                        f"Línea {line_no} inválida en {ledger}: {exc}"
                    ) from exc
                if entry.get("date") == day:
                    total = entry.get("total_tokens")
                    if total is None:
                        # Compatibilidad: entradas que solo detallan input/output
                        total = int(entry.get("input_tokens", 0)) + int(entry.get("output_tokens", 0))
                    used += int(total)
    return used


def quota_status(
    root: Path,
    provider: str = "openai",
    *,
    day: date | None = None,
    now: datetime | None = None,
) -> QuotaStatus:
    """Estado del cupo para `day` o, si es None, para hoy en la zona configurada."""
    models_cfg = load_models_config(root)
    quota = get_provider_quota(root, provider)
    tz = quota_timezone(quota)
    if day is None:
        day = local_date_at(now or datetime.now(timezone.utc), tz)
    ledger = _ledger_path(root, models_cfg)
    used = _used_tokens_for_date(ledger, day.isoformat())
    return QuotaStatus(
        provider=provider,
        window=str(quota["window"]),
        unit=str(quota["unit"]),
        limit=int(quota["limit"]),
        used_today=used,
        enforcement=str(quota["enforcement"]),
        timezone=str(tz),
        includes=quota_includes(quota),
    )


def check_quota(
    root: Path,
    requested_tokens: int,
    *,
    provider: str = "openai",
    day: date | None = None,
    now: datetime | None = None,
) -> None:
    """Lanza QuotaExceeded si la petición supera el cupo restante del día.

    `requested_tokens` es la estimación de tokens de entrada + salida.
    """
    if requested_tokens < 0:
        raise ValueError("requested_tokens no puede ser negativo")
    status = quota_status(root, provider, day=day, now=now)
    if status.exceeded or status.used_today + requested_tokens > status.limit:
        raise QuotaExceeded(
            f"La petición de {requested_tokens:,} tokens supera el cupo diario de "
            f"{status.limit:,} ({status.used_today:,} usados, {status.remaining:,} restantes; "
            f"zona horaria {status.timezone})."
        )


def record_usage(
    root: Path,
    *,
    model: str,
    input_tokens: int,
    output_tokens: int,
    run_id: str,
    provider: str = "openai",
    now: datetime | None = None,
    extra: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Registra una entrada de consumo en el libro JSONL y devuelve la entrada.

    `total_tokens` = input_tokens + output_tokens (regla Q-06). La fecha se
    asigna en la zona horaria del cupo. No comprueba el cupo: el llamador debe
    invocar `check_quota` antes de la llamada real y `record_usage` después.
    """
    if input_tokens < 0 or output_tokens < 0:
        raise ValueError("input_tokens y output_tokens no pueden ser negativos")
    models_cfg = load_models_config(root)
    quota = get_provider_quota(root, provider)
    tz = quota_timezone(quota)
    instant = now or datetime.now(timezone.utc)
    if instant.tzinfo is None:
        instant = instant.replace(tzinfo=timezone.utc)
    entry: dict[str, Any] = {
        "date": local_date_at(instant, tz).isoformat(),
        "timestamp_utc": instant.astimezone(timezone.utc).replace(microsecond=0).isoformat(),
        "timezone": str(tz),
        "provider": provider,
        "model": model,
        "run_id": run_id,
        "input_tokens": int(input_tokens),
        "output_tokens": int(output_tokens),
        "total_tokens": int(input_tokens) + int(output_tokens),
    }
    if extra:
        for key, value in extra.items():
            if key not in entry:
                entry[key] = value

    ledger = _ledger_path(root, models_cfg)
    ledger.parent.mkdir(parents=True, exist_ok=True)
    with _LEDGER_LOCK:
        with ledger.open("a", encoding="utf-8", newline="\n") as fh:
            fh.write(json.dumps(entry, ensure_ascii=False) + "\n")
    return entry
