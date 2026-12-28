"""Control del cupo diario de API (límite duro de 10M tokens/día).

El cupo se lee de config/models.yaml. El consumo se registra en un libro
JSONL local (por defecto logs/api_usage.jsonl) con entradas como:
    {"date": "2026-12-28", "total_tokens": 1234, "run_id": "..."}
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Any

from imitatio.core.config import ConfigError, load_models_config


@dataclass(frozen=True)
class QuotaStatus:
    provider: str
    window: str
    unit: str
    limit: int
    used_today: int
    enforcement: str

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
            "limit": self.limit,
            "used_today": self.used_today,
            "remaining": self.remaining,
            "exceeded": self.exceeded,
            "enforcement": self.enforcement,
        }


def get_provider_quota(root: Path, provider: str = "openai") -> dict[str, Any]:
    models_cfg = load_models_config(root)
    providers = models_cfg.get("providers") or {}
    if provider not in providers:
        raise ConfigError(f"Proveedor no configurado en config/models.yaml: {provider}")
    quota = providers[provider].get("quota") or {}
    for key in ("window", "unit", "limit", "enforcement"):
        if key not in quota:
            raise ConfigError(f"Falta providers.{provider}.quota.{key} en config/models.yaml")
    return quota


def _ledger_path(root: Path, models_cfg: dict[str, Any]) -> Path:
    configured = (
        (models_cfg.get("execution_policy") or {}).get("logging") or {}
    ).get("usage_ledger", "logs/api_usage.jsonl")
    return Path(root) / configured


def _used_tokens_for_date(ledger: Path, day: str) -> int:
    if not ledger.is_file():
        return 0
    used = 0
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
                used += int(entry.get("total_tokens", 0))
    return used


def quota_status(
    root: Path, provider: str = "openai", *, day: date | None = None
) -> QuotaStatus:
    models_cfg = load_models_config(root)
    quota = get_provider_quota(root, provider)
    day = day or datetime.now(timezone.utc).date()
    ledger = _ledger_path(root, models_cfg)
    used = _used_tokens_for_date(ledger, day.isoformat())
    return QuotaStatus(
        provider=provider,
        window=str(quota["window"]),
        unit=str(quota["unit"]),
        limit=int(quota["limit"]),
        used_today=used,
        enforcement=str(quota["enforcement"]),
    )


def check_quota(
    root: Path, requested_tokens: int, *, provider: str = "openai", day: date | None = None
) -> None:
    """Lanza QuotaExceeded si la petición supera el cupo restante del día."""
    if requested_tokens < 0:
        raise ValueError("requested_tokens no puede ser negativo")
    status = quota_status(root, provider, day=day)
    if status.exceeded or status.used_today + requested_tokens > status.limit:
        raise QuotaExceeded(
            f"La petición de {requested_tokens:,} tokens supera el cupo diario de "
            f"{status.limit:,} ({status.used_today:,} usados, {status.remaining:,} restantes)."
        )


class QuotaExceeded(ConfigError):
    """Se intentó superar el cupo diario duro de la API."""
