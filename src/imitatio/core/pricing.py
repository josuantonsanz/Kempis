"""Tarifas de modelos y cálculo de coste estimado (USD).

Las tarifas no se codifican en el código: se leen de `config/pricing.yaml`
(referenciado desde `config/models.yaml`). Mientras el estado no sea `active`
y las tarifas sean numéricas, cualquier ejecución real debe rechazarse.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime
from pathlib import Path
from typing import Any

from imitatio.core.config import ConfigError, load_models_config, load_yaml


class PricingError(ConfigError):
    """Tarifas ausentes, pendientes de autorización o inválidas."""


@dataclass(frozen=True)
class ModelPricing:
    provider: str
    model: str
    currency: str
    unit_tokens: int
    input_per_million: float
    cached_input_per_million: float
    output_per_million: float
    effective_date: str | None
    source_url: str | None
    status: str

    def _per_token(self, per_million: float) -> float:
        return per_million / float(self.unit_tokens)

    def estimate_cost(
        self,
        *,
        input_tokens: int,
        output_tokens: int,
        cached_input_tokens: int = 0,
    ) -> float:
        """Coste en USD (o en la moneda configurada, aquí USD).

        `cached_input_tokens` es un subconjunto de `input_tokens`: la parte
        cacheada se factura a tarifa reducida y el resto a tarifa de entrada.
        """
        if input_tokens < 0 or output_tokens < 0 or cached_input_tokens < 0:
            raise ValueError("Los tokens no pueden ser negativos")
        if cached_input_tokens > input_tokens:
            raise PricingError(
                "cached_input_tokens no puede superar input_tokens "
                f"({cached_input_tokens} > {input_tokens})"
            )
        uncached = input_tokens - cached_input_tokens
        return (
            uncached * self._per_token(self.input_per_million)
            + cached_input_tokens * self._per_token(self.cached_input_per_million)
            + output_tokens * self._per_token(self.output_per_million)
        )


def load_pricing_config(root: Path) -> dict[str, Any]:
    models_cfg = load_models_config(Path(root))
    rel = (models_cfg.get("execution_policy") or {}).get(
        "pricing_ref", "config/pricing.yaml"
    )
    data = load_yaml(Path(root) / rel)
    if not isinstance(data, dict):
        raise PricingError("La configuración de tarifas debe ser un mapeo YAML")
    return data


def get_model_pricing(root: Path, provider: str, model: str) -> ModelPricing:
    """Devuelve tarifas activas; falla si están pendientes o incompletas."""
    data = load_pricing_config(root)
    if str(data.get("status")) != "active":
        raise PricingError(
            "Las tarifas no están autorizadas/activas en config/pricing.yaml "
            f"(status={data.get('status')!r}). No se puede ejecutar una llamada real "
            "ni calcular un presupuesto en USD hasta registrarlas en COSTS.md."
        )
    try:
        provider_cfg = data["providers"][provider]
        model_cfg = provider_cfg["models"][model]
        currency = str(provider_cfg["currency"])
        unit_tokens = int(provider_cfg["unit_tokens"])
        input_rate = model_cfg["input_per_million"]
        cached_rate = model_cfg["cached_input_per_million"]
        output_rate = model_cfg["output_per_million"]
    except (KeyError, TypeError, ValueError) as exc:
        raise PricingError(
            f"Tarifas incompletas para {provider}/{model} en config/pricing.yaml: {exc}"
        ) from exc
    if currency != "USD":
        raise PricingError("Solo se admite moneda USD en config/pricing.yaml")
    if unit_tokens != 1_000_000:
        raise PricingError("unit_tokens debe ser 1000000 en config/pricing.yaml")
    for label, value in (
        ("input_per_million", input_rate),
        ("cached_input_per_million", cached_rate),
        ("output_per_million", output_rate),
    ):
        if not isinstance(value, (int, float)) or isinstance(value, bool) or value < 0:
            raise PricingError(
                f"Tarifa {label} inválida para {provider}/{model}: {value!r}"
            )
    raw_effective_date = model_cfg.get("effective_date")
    if isinstance(raw_effective_date, (date, datetime)):
        # YAML interpreta las fechas ISO como date; se normalizan a texto ISO
        # para que el plan y los manifiestos sean JSON serializables.
        effective_date = raw_effective_date.isoformat()
    elif raw_effective_date is None:
        effective_date = None
    else:
        effective_date = str(raw_effective_date)
    return ModelPricing(
        provider=provider,
        model=model,
        currency=currency,
        unit_tokens=unit_tokens,
        input_per_million=float(input_rate),
        cached_input_per_million=float(cached_rate),
        output_per_million=float(output_rate),
        effective_date=effective_date,
        source_url=model_cfg.get("source_url"),
        status=str(data.get("status")),
    )
