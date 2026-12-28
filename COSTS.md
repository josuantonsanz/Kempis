# COSTS.md — Cupo de API, tarifas y control de consumo

> Última actualización: 2026-12-28
> Estado: sin llamadas a API realizadas. Consumo acumulado: **0 tokens**.

## 1. Límite duro conocido

| Proveedor | Modelo | Ventana | Unidad | Límite | Zona horaria / reinicio | Cumplimiento | Origen del dato |
|---|---|---|---|---:|---|---|---|
| openai | gpt-5.6-terra | diaria | tokens de **entrada + salida** | **10 000 000 (10M)** | **Europe/Madrid**, reinicio a las **24:00** hora local | **duro — no sobrepasar** | Responsable del proyecto, 2026-12-28 (Q-06) |

- El cupo es **global del proyecto**: cubre pruebas, OCR, extracción,
  validación, traducción, investigación, reintentos y cualquier otro uso.
- Se registra en `config/models.yaml` → `providers.openai.quota`
  (`includes: [input, output]`, `timezone: Europe/Madrid`,
  `reset_local_time: "24:00"`).
- `imitatio quota status` muestra el límite configurado, la zona horaria y el
  consumo registrado en el libro de contabilidad local
  (`logs/api_usage.jsonl`, si existe).
- Las entradas del libro llevan la fecha local de Madrid (`date`), la marca UTC
  (`timestamp_utc`), `input_tokens`, `output_tokens` y
  `total_tokens = input + output`.
- **Clave común (Q-07):** la `OPENAI_API_KEY` es la misma que usan otros
  proyectos del responsable; él mismo coordina que no se ejecuten a la vez. El
  libro local de IMITATIO solo contabiliza el consumo de IMITATIO, no el total
  de la cuenta.
- **No hay aprobación automática de gasto.** Cualquier llamada real requiere
  coordinación previa con el responsable y estimación de consumo.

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

**Alcance acordado (Q-22, 2026-12-28):** Libro I, **capítulos 1–3**, sobre
fuentes impresas (HIR, PUA, PUV). **Sin OCR del manuscrito** (MSK excluido).
Aún no ejecutado: requiere mapa de páginas (Q-14) y adaptador de API.

Antes de cualquier procesamiento masivo se medirá el coste real de:

- 5 páginas de HIR (Libro I, capítulos 1–3).
- 5 páginas de PUA (Libro I, capítulos 1–3).
- 5 páginas de PUV (aparato; incluidas las páginas impresas 1–5 y 68–72).
- Una extracción estructurada de variantes.
- Una revisión de discrepancias.

(Muestra manuscrita: **no incluida**; sin OCR del manuscrito.)

El presupuesto global se obtendrá de estos datos. **No se usarán estimaciones
hipotéticas como autorización de gasto.**

## 5. Libro de consumo

| Fecha | Run ID | Tarea | Modelo | Páginas | Tokens entrada | Tokens salida | Tokens caché | Coste (USD) | Autorización |
|---|---|---|---|---|---|---|---:|---|---|---:|---|
| — | — | — | — | — | 0 | 0 | 0 | 0 | — |

## 6. Registro de decisiones

- **2026-12-28** — El responsable del proyecto informa del cupo diario de 10M
  para la API de GPT-5.6 Terra. Se registra como límite duro en
  `config/models.yaml`, `AGENTS.md` y este documento. No se ha realizado
  ninguna llamada a la API.
- **2026-12-28** — Aclaraciones del responsable (Q-06, Q-07): el cupo cuenta
  tokens de entrada + salida; zona horaria Europe/Madrid con reinicio a las
  24:00; clave común con otros proyectos, coordinada por el responsable. Se
  actualiza el código (`imitatio.core.quota`) y la configuración.
- **2026-12-28** — Alcance del piloto (Q-22): Libro I, capítulos 1–3; sin OCR
  del manuscrito. Ver §4.
