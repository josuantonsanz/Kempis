# COSTS.md — Cupo de API, tarifas y control de consumo

> Última actualización: 2026-12-28
> Estado: sin llamadas a API realizadas. Consumo acumulado: **0 tokens**.

## 1. Límite duro conocido

| Proveedor | Modelo | Ventana | Límite | Unidad | Cumplimiento | Origen del dato |
|---|---|---|---:|---|---|---|
| openai | gpt-5.6-terra | diaria | **10 000 000 (10M)** | tokens | **duro — no sobrepasar** | Informado por el responsable del proyecto el 2026-12-28 |

- El cupo es **global del proyecto**: cubre pruebas, OCR, extracción,
  validación, traducción, investigación, reintentos y cualquier otro uso.
- Se registra en `config/models.yaml` → `providers.openai.quota`.
- `imitatio quota status` muestra el límite configurado y el consumo registrado
  en el libro de contabilidad local (`logs/api_usage.jsonl`, si existe).
- **No hay aprobación automática de gasto.** Cualquier llamada real requiere
  autorización expresa del responsable y estimación previa.
- La unidad se interpreta como tokens (entrada + salida facturables) según la
  información recibida; confirmar si el proveedor mide de otro modo.

## 2. Tarifas

No se codifican precios de forma permanente en el código. Cuando se autoricen
llamadas reales, se anotará aquí la tabla de tarifas fechada y verificable
(fuente: documentación oficial del proveedor).

| Fecha de consulta | Modelo | Entrada (no cacheada) | Entrada cacheada | Salida | Fuente |
|---|---|---|---|---|---|
| pendiente | gpt-5.6-terra | pendiente | pendiente | pendiente | pendiente |

## 3. Reglas de ejecución de pago (resumen de §37 de PROJECT_SPEC.md)

Toda ejecución de pago debe:

1. Calcular una estimación (páginas, modelo, configuración, tokens previsibles).
2. Indicar límite de gasto y permitir ejecución de prueba (`--dry-run`).
3. Registrarse (run ID, modelo, prompt, hash de entrada, parámetros, tokens
   consumidos, coste estimado, tiempo, errores, intentos).
4. Detenerse al alcanzar el límite autorizado o el cupo diario.
5. Usar caché (hash de imagen + modelo + parámetros + versión de prompt + hash
   de esquema + versión de procesamiento + contexto documental).
6. Ser reanudable sin repetir llamadas exitosas innecesarias.
7. No eliminar resultados anteriores al repetir una ejecución.

Fórmula estimativa:

```text
coste =
  tokens_entrada_no_cacheados × tarifa_entrada
+ tokens_entrada_cacheados × tarifa_cache
+ tokens_salida_facturables × tarifa_salida
+ costes_adicionales
```

## 4. Presupuesto del piloto

Antes de cualquier procesamiento masivo se medirá el coste real de:

- 5 páginas de Hirsche.
- 5 páginas de Puyol (Aronensis).
- 5 páginas de las Variantes de Puyol.
- Una extracción estructurada.
- Una revisión de discrepancias.
- Una muestra manuscrita (Bruxellensis).

El presupuesto global se obtendrá de estos datos. **No se usarán estimaciones
hipotéticas como autorización de gasto.**

## 5. Libro de consumo

| Fecha | Run ID | Tarea | Modelo | Páginas | Tokens entrada | Tokens salida | Tokens caché | Coste (USD) | Autorización |
|---|---|---|---|---|---:|---:|---:|---:|---|
| — | — | — | — | — | 0 | 0 | 0 | 0 | — |

## 6. Registro de decisiones

- **2026-12-28** — El responsable del proyecto informa del cupo diario de 10M
  para la API de GPT-5.6 Terra. Se registra como límite duro en
  `config/models.yaml`, `AGENTS.md` y este documento. No se ha realizado
  ninguna llamada a la API.
