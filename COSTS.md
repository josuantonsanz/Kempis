# COSTS.md — Cupo de API, tarifas y control de consumo

> Última actualización: 2026-12-28
> Estado: sin llamadas a API realizadas. Consumo acumulado: **0 tokens**.
> Preparación del piloto (2026-12-28): mapas de página, 43 imágenes a 300 ppp
> y estimación técnica de cupo; el adaptador está implementado pero **ninguna
> llamada real está autorizada**.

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

- **Consulta informativa (2026-12-28, no activa):** la documentación oficial de
  OpenAI consultada durante la preparación del piloto indicaba para
  `gpt-5.6-terra`: entrada **$2 / 1M**, entrada cacheada **$0.2 / 1M**, salida
  **$12 / 1M** (y tarifas superiores si la entrada supera 272 000 tokens).
  Son cifras solo para planificación: **no** se han activado en
  `config/pricing.yaml` (`status: pending_authorization`, tarifas `null`) ni
  constituyen autorización de gasto. Al autorizarse una ejecución real se
  verificará la tarifa vigente, se anotará aquí con fecha y URL, y se activará
  `config/pricing.yaml`; hasta entonces el modo `--real` se rechaza.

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
Preparado y estimado; **no ejecutado**.

### 4.1 Páginas preparadas (43) y estimación técnica de cupo

Mapas en `manifests/page-maps/` (preparados mecánicamente, pendientes de
revisión visual humana) e imágenes a 300 ppp en `data/images/`:

| Fuente | Páginas del piloto | Rango PDF (página impresa) |
|---|---:|---|
| HIR | 10 | PDF 58–67 (pp. 3–12; caps. I–III) |
| PUA | 11 | PDF 73–83 (pp. 1–11; caps. I–III) |
| PUV | 22 | PDF 156–171 + 192–197 (pp. 68–89; aparato caps. I–III) |
| **Total** | **43** | |

PUV: los 20 escaneos duplicados del aparato (PDF 172–191) y los 10 de la
introducción (PDF 47–51 y 59–63) quedan excluidos. Las pp. 1–5 de la
introducción están mapeadas (primarias PDF 29–33) pero fuera del piloto y no
incluidas en esta estimación.

Estimación conservadora (`imitatio ocr estimate`, 1 llamada por página,
`detail: original`, `max_output_tokens: 12000/página`; `reports/` es local e
ignorado):

| Fuente | Imagen (tokens) | Texto (tokens) | Entrada | Salida (techo) | Total (techo) |
|---|---:|---:|---:|---:|---:|
| HIR | 33 228 | 23 490 | 56 718 | 120 000 | 176 718 |
| PUA | 124 476 | 25 586 | 150 062 | 132 000 | 282 062 |
| PUV | 88 205 | 51 172 | 139 377 | 264 000 | 403 377 |
| **Total** | **245 909** | **100 248** | **346 157** | **516 000** | **862 157** |

- Techo total: **862 157 tokens = 8.62 % del cupo diario** de 10 000 000.
- A las tarifas informativas del §2 (sin caché), el techo absoluto sería
  ≈ **$6.88** de planificación (entrada $0.69 + salida techo $6.19). La salida
  real suele ser menor que el techo; el consumo real se registrará con el
  `usage` de la API. **Esto no es una autorización de gasto.**

### 4.2 Propuesta de muestra inicial (15 páginas)

Antes de procesar las 43 páginas se propone medir con una muestra
representativa de 5 páginas por fuente (primeras del piloto):

- HIR PDF 58–62 (pp. impresas 3–7; cap. I y comienzo del II).
- PUA PDF 73–77 (pp. impresas 1–5; cap. I y comienzo del II).
- PUV PDF 156–160 (pp. impresas 68–72; apertura del aparato, cap. I).

Techo de la muestra: **308 181 tokens** (entrada 128 181 + salida techo
180 000) = **3.08 % del cupo diario**; ≈ **$2.42** a tarifas informativas sin
caché. Las 28 páginas restantes (HIR PDF 63–67, PUA PDF 78–83, PUV PDF
161–171 + 192–197) tienen un techo de 553 976 tokens.

**Condiciones para ejecutar:** autorización expresa del responsable, límite
`--max-tokens` y `--max-usd`, tarifas activas registradas aquí y en
`config/pricing.yaml`, clave API disponible y coordinación de la clave común
(Q-07). Después se prevé una extracción estructurada de variantes y una
revisión de discrepancias (roles `variant_extraction` y `discrepancy_review`),
aún no estimadas.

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
- **2026-12-28** — Preparación del piloto: mapas de página HIR/PUA/PUV
  (preparados mecánicamente, pendientes de revisión humana), 43 imágenes a
  300 ppp y estimación técnica de 862 157 tokens techo (8.62 % del cupo
  diario). Adaptador de API implementado con `dry-run` por defecto, proveedor
  simulado, caché, cupo y presupuesto; `config/pricing.yaml` sigue
  `pending_authorization`. **0 llamadas reales, 0 tokens consumidos.** La
  propuesta de muestra inicial (15 páginas, techo 308 181 tokens) queda a la
  espera de autorización expresa (ADR-010).
