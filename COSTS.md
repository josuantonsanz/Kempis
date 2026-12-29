# COSTS.md — Cupo de API, tarifas y control de consumo

> Última actualización: 2026-12-29
> Estado: piloto OCR, OCR del Libro I completo, **extracción de variantes PUV
> del Libro I completo** (110 páginas de aparato) y **corrección Q-30 de
> fronteras de página** procesados mecánicamente; todo sigue pendiente de
> revisión humana.
> Consumo acumulado: **11 396 527 tokens** y **$39.060928 USD** estimados con
> `usage` real.
> Consumo del día 2026-12-29: **6 239 475 tokens** (entrada 5 433 518 + salida
> 805 957; caché 4 898 039) y **$11.722050 USD**;
> cupo restante: **3 760 525 de 10 000 000 tokens** (62.395 % consumido).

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
- **Autorización marco (2026-12-28):** el responsable indicó que no se le pida
  autorización para cada llamada de IA; si hay presupuesto y cupo, se ejecuta.
  Se mantienen la estimación previa, los límites de tokens/USD por ejecución,
  el cupo diario duro y el registro de consumo; los procesos masivos que no
  quepan en el cupo restante o en el presupuesto estimado se consultan antes.

## 2. Tarifas

No se codifican precios de forma permanente en el código. La tabla activa en
`config/pricing.yaml` es la siguiente, fechada y verificable:

| Fecha de consulta | Modelo | Entrada (no cacheada) | Entrada cacheada | Salida | Fuente |
|---|---|---|---|---|---|
| 2026-12-28 | gpt-5.6-terra | $2.00 / 1M | $0.20 / 1M | $12.00 / 1M | <https://platform.openai.com/docs/pricing> (sección Standard, contexto corto) |

- **Activación (2026-12-28):** el responsable autorizó la ejecución de la
  muestra inicial de 15 páginas del piloto. Se verificó la tarifa oficial
  vigente para `gpt-5.6-terra` (Standard, contexto corto, peticiones de hasta
  272 000 tokens de entrada), se registró aquí y se activó
  `config/pricing.yaml` (`status: active`). La cifra coincide con la consulta
  informativa previa: entrada **$2 / 1M**, entrada cacheada **$0.20 / 1M**,
  salida **$12 / 1M**.
- **Contexto largo:** por encima de 272 000 tokens de entrada en una petición
  aplican tarifas superiores ($4 / $0.40 / $18 por 1M). No afecta a ninguna
  petición del piloto (una página a 300 ppp ≈ 2 000–12 000 tokens de imagen
  más prompt); el calculador de costes solo modela la tarifa estándar de
  contexto corto.
- La autorización de gasto es **específica del run** con `--max-tokens` y
  `--max-usd`; no es una autorización general para futuros runs.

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
**Piloto completo de 43 páginas procesado mecánicamente** el 2026-12-28 en dos
runs autorizados por el responsable (ver §4.2, §4.3 y §5): 15 páginas iniciales
y 28 restantes (estas con 15 aciertos de caché). **Todas las páginas quedan
pendientes de revisión humana.**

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

### 4.2 Muestra inicial ejecutada (15 páginas)

El responsable autorizó una muestra representativa de 5 páginas por fuente
(primeras del piloto):

- HIR PDF 58–62 (pp. impresas 3–7; cap. I y comienzo del II).
- PUA PDF 73–77 (pp. impresas 1–5; cap. I y comienzo del II).
- PUV PDF 156–160 (pp. impresas 68–72; apertura del aparato, cap. I).

Techo de la muestra: **308 181 tokens** (entrada 128 181 + salida techo
180 000) = **3.08 % del cupo diario**; ≈ **$2.42** a tarifas del §2 sin caché
(techo exacto **$2.416362**). Límites autorizados del run:
`--max-tokens 320000 --max-usd 3.00`.

**Resultado del run `20261228-pilot-sample15-01` (2026-12-28, `completed`):**
15 páginas procesadas secuencialmente, 15 llamadas reales, 0 fallidas,
0 cacheadas; artefactos en `data/ocr-runs/20261228-pilot-sample15-01/`
(ignorado por Git) y 15 entradas en `logs/api_usage.jsonl`.

| Fuente | Páginas | Entrada | Salida | Caché | Total tokens | Coste (USD) |
|---|---:|---:|---:|---:|---:|---:|
| HIR | 5 | 24 679 | 19 640 | 6 316 | 44 319 | 0.273669 |
| PUA | 5 | 64 475 | 16 741 | 6 180 | 81 216 | 0.318718 |
| PUV | 5 | 27 873 | 13 860 | 7 725 | 41 733 | 0.208161 |
| **Total** | **15** | **117 027** | **50 241** | **20 221** | **167 268** | **0.800548** |

- Consumo real: **167 268 tokens = 1.673 % del cupo diario** y **54.28 %** del
  techo de tokens autorizado/estimado (308 181). Coste real estimado:
  **$0.800548 USD**, frente al techo de $2.416362; la salida real (50 241) fue
  muy inferior al techo (180 000).
- Estado mecánico en el manifiesto del run: 8 páginas `completed` y 7
  `needs_review` (avisos de validación semántica por intervalos de línea que
  no coinciden con `text`). **Ninguna página está revisada por humanos ni es
  texto aprobado.**
- **Observación posterior al run:** 8 páginas marcadas `completed` traen
  `lines: []` pese a contener texto visible, y 14 de 15 traen
  `punctuation.signs: []` pese a contener signos de puntuación en `text` (solo
  HIR PDF 58 trae signos, 23). Se añadieron avisos automáticos para ambos
  casos (`needs_review` en futuras ejecuciones); no se alteraron los artefactos
  del run. En consecuencia, **las 15 páginas de la muestra requieren revisión
  humana**.
### 4.3 Continuación ejecutada (28 páginas restantes)

Con la autorización del responsable («puedes continuar […] mejor seguir
transcribiendo», 2026-12-28), se ejecutó el run `20261228-pilot-rest28-01`
sobre las 43 páginas del piloto: las 15 anteriores se reutilizaron de caché
(0 tokens, 0 llamadas) y se transcribieron las 28 restantes:

- HIR PDF 63–67 (pp. impresas 8–12).
- PUA PDF 78–83 (pp. impresas 6–11).
- PUV PDF 161–171 + 192–197 (pp. impresas 73–89, aparato).

Techo pendiente de las 28 páginas: **553 976 tokens** (entrada 217 976 + salida
techo 336 000) y **$4.467952**; límites autorizados del run:
`--max-tokens 560000 --max-usd 4.50`.

**Resultado del run `20261228-pilot-rest28-01` (2026-12-28, `completed`):**
43 páginas planificadas: **15 cacheadas**, **28 nuevas** (`needs_review` con
los avisos semánticos nuevos), 0 fallidas, 0 no procesadas. Artefactos en
`data/ocr-runs/20261228-pilot-rest28-01/` (ignorados por Git).

| Fuente | Páginas nuevas | Entrada | Salida | Caché | Total tokens | Coste (USD) |
|---|---:|---:|---:|---:|---:|---:|
| HIR | 5 | 24 679 | 25 626 | 6 316 | 50 305 | 0.345502 |
| PUA | 6 | 77 370 | 14 840 | 9 270 | 92 210 | 0.316134 |
| PUV | 17 | 95 059 | 42 544 | 26 265 | 137 603 | 0.653369 |
| **Total** | **28** | **197 108** | **83 010** | **41 851** | **280 118** | **1.315004** |

- Consumo real del run: **280 118 tokens** (entrada 197 108 + salida 83 010) =
  **2.801 % del cupo diario** y **50.56 %** del techo pendiente (553 976).
  Coste real estimado: **$1.315004 USD**, frente al techo de $4.467952.
- Estado mecánico: las 28 páginas nuevas quedaron `needs_review` por los avisos
  automáticos (`lines` vacío y/o `punctuation.signs` vacío); las 15 páginas
  cacheadas también se recalcularon como `needs_review` en los artefactos de
  este run. **Ninguna página está revisada por humanos ni es texto aprobado.**
- **Acumulado del piloto (43 páginas, 43 llamadas reales, 2 runs):**
  **447 386 tokens** (entrada 314 135 + salida 133 251; 62 072 cacheados) =
  **4.474 % del cupo diario**, y **$2.115552 USD** estimados; el techo conjunto
  era 862 157 tokens y $6.884314.
- Las 43 páginas están disponibles en la página experimental
  `publication/web/experimentos/muestra-ocr-piloto.html` (texto mecánico, sin
  revisión humana y sin corregir).

### 4.4 Prueba A/B Q-29 (convenciones EDR-005)

El responsable aprobó (2026-12-28) una prueba acotada para comparar dos formas
de aplicar las convenciones EDR-005 y resolver los guiones de final de línea,
con topes de **125 000 tokens** y **1,00 USD**:

- **Variante A (una pasada):** prompt v3 completo sobre HIR PDF 64, PUA PDF 73
  y PUV PDF 156 (3 llamadas).
- **Variante B (segunda pasada):** mismo prompt v3 sobre las mismas páginas,
  añadiendo como apoyo la transcripción previa v2 del piloto (ya pagada), con
  la imagen como autoridad (3 llamadas).

Resultado del experimento `q29-ab-guiones-20261228` (`completed`, 6 llamadas):

| Variante | Llamadas | Entrada | Salida | Caché | Total tokens | Coste (USD) |
|---|---:|---:|---:|---:|---:|---:|
| A — una pasada | 3 | 26 321 | 13 252 | 2 554 | 39 573 | 0.207069 |
| B — segunda pasada | 3 | 27 635 | 17 068 | 7 642 | 44 703 | 0.246331 |
| **Total experimento** | **6** | **53 956** | **30 320** | **10 196** | **84 276** | **0.453399** |

- 6/6 respuestas `completed`, 0 errores de esquema; techo estimado 120 112
  tokens / $0.840224; consumo real 84 276 tokens / $0.453399.
- **Resultado cualitativo:** B conserva mejor los acentos y ligaduras impresas
  (HIR: 3 letras no ASCII y 3 `æ` frente a 1 y 2 en A; PUA: 27 letras no ASCII
  frente a 20), conserva el número de página y devuelve 30 líneas en PUV 156
  (A devolvió `lines: []`), mientras que ambas separan correctamente las 7
  notas marginales y 3 notas a pie de PUA 73. B tiene más coste (incluye el
  texto previo como entrada), pero recupera buena parte de la fidelidad. Se
  registra **segunda pasada** como estrategia preferida (EDR-005); su
  integración en el runner y el reprocesado de las 43 páginas requieren nueva
  autorización y estimación.
- Artefactos locales del experimento en
  `data/ocr-experiments/q29-ab-guiones-20261228/` (ignorados por Git).

### 4.5 Estimación del reprocesado de 43 páginas con segunda pasada

La segunda pasada EDR-005 está integrada en el runner
(`imitatio ocr run --previous-run <run>`). El dry-run sobre el run
`20261228-pilot-rest28-01` estimó, para las 43 páginas:

- **Techo: 945 162 tokens** (entrada 429 162 + salida techo 516 000) =
  **9.452 % del cupo diario**, y **$7.050324 USD** a las tarifas activas.

### 4.6 Reprocesado v3 con segunda pasada ejecutado (43 páginas)

Con autorización expresa del responsable («Si, ejecuta, sin problema»), se
ejecutó el run `20261228-pilot-v3-pass2-01` con `--previous-run
20261228-pilot-rest28-01 --max-tokens 950000 --max-usd 7.10`:

- 43/43 páginas procesadas secuencialmente, **0 fallidas**, 43 `needs_review`
  (0 `completed`): avisos automáticos en 17 páginas con `lines` vacío y 26 con
  `punctuation.signs` vacío.
- **583 202 tokens** (entrada 386 453 + salida 196 749; 104 534 cacheados) y
  **$2.945733 USD**; techo 945 162 tokens / $7.050324.
- Resultado mecánico: 718 líneas, **120 notas marginales**, **36 notas a pie**,
  0 s altas sin normalizar; 0 errores de validación de esquema.
- Acumulado local: **1 114 864 tokens** (11.149 % del cupo diario; restante
  8 885 136) y **$5.514684 USD**; 92 llamadas reales, 0 fallidas.
- Artefactos en `data/ocr-runs/20261228-pilot-v3-pass2-01/` (ignorados por
  Git). La página experimental `publication/web/experimentos/muestra-ocr-piloto.html`
  se actualizó con esta versión (lectura derivada, `text` diplomático y notas
  separadas), marcada como mecánica sin revisión humana.

### 4.7 Prueba HIR v3.1 text-only con concurrencia 2

Autorizada por el responsable («Si, prueba»), run
`20261228-hir-v31-textonly-01`: 10 páginas HIR, prompt de Hirsche 3.1.0,
segunda pasada sin imagen (`--text-only`), `--previous-run
20261228-pilot-rest28-01`, `--concurrency 2`, límites `--max-tokens 165000
--max-usd 1.55`.

- 10/10 páginas, 0 fallidas, 10 `needs_review`; **92 802 tokens** (entrada
  34 578 + salida 58 224; 23 256 cacheados) y **$0.725983 USD**; techo 164 753
  tokens / $1.529506.
- Verificación: los corchetes de continuación se conservan en `text` y se
  reordenan en `reading_text` (0 corchetes en `reading_text`; recuperados en
  HIR 62, 64 y 66). Casos HIR 64 y 65 revisados: `obscuris rebus?`,
  `necessariis :`, `in conspectu tuo:`, `simplicatus fuerit⟨marca⟩`,
  `non dissipatur⟨marca⟩`, `esse nititur.` y `Quis...` en línea siguiente.
- Acumulado local: **1 207 666 tokens** (12.077 % del cupo diario; restante
  8 792 334) y **$6.240667 USD**; 102 llamadas reales, 0 fallidas.
- Residual observado en HIR 64: algunas ligaduras `æ` se escriben como `ae`
  (`saepe`, `curae`, `aeternum`), aunque HIR 65 sí conserva `æ`; queda para
  revisión humana/posible ajuste de prompt.

### 4.8 OCR de páginas introductorias de PUV (siglas, documentos, tableau)

Run `puv-intro-sigles-20261228-02` (8 páginas: PDF 44–45, 66–69, 103–104) con
prompt/schema `puv-intro-sigles-v1`: **51 348 tokens** (entrada 37 849 + salida
13 499) y **$0.237686 USD**, 8/8 `completed`, 0 errores de esquema. La primera
llamada del intento anterior (PDF 43, fallo de serialización corregido) consumió
5 078 tokens y **$0.011986**. Acumulado: 1 264 092 tokens (12.641 % del cupo;
restante 8 735 908) y $6.490339; 111 entradas en el libro local.

### 4.9 Variantes PUV del Libro I completo (2026-12-29)

Tras los experimentos y el capítulo 1 (§6), se extrajeron las 102 páginas
restantes del aparato de PUV del Libro I en cinco lotes con
`scripts/extract_puv_variants_two_pass.py --concurrency 6`, dos pasadas v3 y
conversión mecánica (`--max-tokens 3500000 --max-usd 25.00` por lote):

| Lote | Páginas | Páginas PDF | Llamadas | Entrada | Salida | Caché | Tokens | Coste (USD) |
|---|---:|---|---:|---:|---:|---:|---:|---:|
| `puv-book1-variants-20261229-b1` | 22 | 164–171, 192–205 | 311 | 1 041 715 | 143 995 | 945 608 | 1 185 710 | 2.109276 |
| `puv-book1-variants-20261229-b2` | 20 | 206–219, 230–235 | 288 | 964 851 | 140 219 | 876 896 | 1 105 070 | 2.033917 |
| `puv-book1-variants-20261229-b3` | 21 | 236–243, 264–267, 278–280, 282–287 | 296 | 990 197 | 138 488 | 899 800 | 1 128 685 | 2.022610 |
| `puv-book1-variants-20261229-b4` | 15 | 288–297, 308–312 | 234 | 784 798 | 110 440 | 716 568 | 895 238 | 1.605054 |
| `puv-book1-variants-20261229-b5` | 24 | 313–315, 326–331, 344–358 | 320 | 1 068 994 | 161 219 | 968 512 | 1 230 213 | 2.329294 |
| **Total b1–b5** | **102** | | **1 449** | **4 850 555** | **694 361** | **4 407 384** | **5 544 916** | **10.100151** |

- Todos los lotes `completed`, 0 llamadas fallidas, 0 errores de esquema.
- Conversión acumulada b1–b5: **857 variantes, 2 266 lecturas, 6 105
  atestaciones, 367 comentarios y 203 pendientes** (todos `needs_review`).
  Con el capítulo 1: **889 variantes, 2 364 lecturas, 6 431 atestaciones, 411
  comentarios y 216 pendientes** repartidos en 25 capítulos.
- Cobertura: 102 páginas de los lotes + 6 de `puv-chapter1-variants-20261229-01`
  + 2 de `puv-variants-2pass-20261229-03` = **110 páginas primarias del aparato
  de PUV del Libro I** (PDF 156–358), sin duplicados ni huecos respecto al mapa
  de páginas.
- **Total del día 2026-12-29:** 268 954 (experimentos) + 239 850 (capítulo 1) +
  5 544 916 (b1–b5) = **6 053 720 tokens** y **$11.211720 USD**; 1 971
  entradas en `logs/api_usage.jsonl` (389 del 2026-12-28 y 1 582 del 2026-12-29).
  Cupo restante: 3 946 280 tokens.
- **Pendiente antes de cerrar el Libro I:** validación formal HIR = PUA +
  variantes PUV; revisión humana.

### 4.10 Corrección Q-30 de fronteras de página de PUV (2026-12-29)

Antes de cerrar la extracción se auditó el Libro I completo y se reprocesaron
las unidades partidas entre páginas con contexto de ambas páginas (sin
modificar los artefactos originales).

- **Auditoría:** `manifests/audits/puv-book1-page-boundaries.json` (script
  `scripts/audit_puv_page_boundaries.py`, módulo
  `src/imitatio/extraction/boundaries.py`). 109 fronteras entre las 110 páginas
  primarias del aparato, ordenadas por página impresa: **39 `reprocess`**
  (37 detectadas por la heurística + 235→236 y 289→290 reclasificadas con
  criterios de auditoría documentados), **1 `unresolved_missing_scan_pages`**
  (PDF 278→280: falta la página impresa 131; no se une texto a través del
  hueco), **1 `separate_entries`** (PDF 357→358, entradas `Explicit liber
  primus`), **68 `not_split`**, 0 ambiguas y 0 páginas sin segmentos. La
  auditoría registra la anomalía de orden del escaneo: PDF 279 (impreso 133)
  precede al PDF 280 (impreso 132); la secuencia impresa correcta es
  278 (130) → [falta 131] → 280 (132) → 279 (133) → 282 (134).
- **Reproceso:** `scripts/reprocess_puv_page_boundaries.py --real
  --authorized-by "Josua Anton Sanz (responsable) - autorizacion marco
  2026-12-28, Q-30 boundaries" --max-tokens 400000 --max-usd 3.00 --concurrency
  6 --write-audit`, run `puv-boundary-corrections-20261229-01` (dos pasadas,
  prompt v3, modelo `gpt-5.6-terra`): **39/39 llamadas `completed`**, 0 fallos,
  0 errores de esquema, 0 aciertos de caché; **185 755 tokens** (entrada
  150 664, salida 35 091, caché 117 828) y **$0.510330 USD**. Las unidades
  compuestas especiales fueron 235→236 (S011+S012+S001) y 289→290 (S016+S001).
- **Conversión con superposición:** `scripts/convert_puv_variants.py --run-id
  puv-boundary-corrections-20261229-01` escribe
  `data/variants/book-01/puv-boundary-corrections-20261229-01/` y un manifiesto
  con `supersedes_call_ids`: **79 `call_id` originales sustituidos** (sin
  duplicados) por **15 variantes, 70 lecturas, 225 atestaciones y 25
  comentarios** corregidos, más **8 pendientes** sin mapeo de lema y **1
  pendiente explícito** por el hueco 278→280. Todos los registros corregidos
  quedan en `needs_review`; el cargador
  (`load_converted_variants`) omite automáticamente las entradas originales
  sustituidas.
- **Total vigente del Libro I tras la superposición:** **887 variantes,
  2 397 lecturas, 6 551 atestaciones, 388 comentarios y 204 pendientes** (frente
  a 889 / 2 364 / 6 431 / 411 / 216 antes de Q-30; se retiraron 17 variantes,
  37 lecturas, 105 atestaciones, 48 comentarios y 21 pendientes originales).
  Queda como lacuna irreducible el hueco de la página impresa 131 (pendiente
  explícito `unresolved_missing_scan_pages`).
- **Total del día 2026-12-29 actualizado:** 6 053 720 + 185 755 =
  **6 239 475 tokens** y **$11.722050 USD**; 2 010 entradas en
  `logs/api_usage.jsonl` (389 del 2026-12-28 y 1 621 del 2026-12-29). Cupo
  restante: **3 760 525 tokens**. Acumulado local del proyecto:
  **11 396 527 tokens** y **$39.060928 USD**.
- **Pendiente:** revisión humana de los artefactos y de las correcciones;
  validación formal HIR = PUA + variantes PUV.

Después se prevé una revisión humana de los artefactos (incluidos los criterios
de Q-29 sobre marcas de Hirsche, acentos y s alta) y una revisión de
discrepancias (rol `discrepancy_review`), aún no estimada.

(Muestra manuscrita: **no incluida**; sin OCR del manuscrito.)

El presupuesto global se obtendrá de estos datos. **No se usarán estimaciones
hipotéticas como autorización de gasto.**

## 5. Libro de consumo

| Fecha | Run ID | Tarea | Modelo | Páginas | Tokens entrada | Tokens salida | Tokens caché | Coste (USD) | Autorización |
|---|---|---|---|---|---|---|---:|---|---|---:|---|
| 2026-12-28 | `20261228-pilot-sample15-01` | Muestra inicial piloto OCR (5 HIR + 5 PUA + 5 PUV) | gpt-5.6-terra | 15 | 117 027 | 50 241 | 20 221 | 0.800548 | Responsable del proyecto, expresa y específica del run (`--max-tokens 320000`, `--max-usd 3.00`) |
| 2026-12-28 | `20261228-pilot-rest28-01` | Resto del piloto OCR (28 páginas nuevas; 15 cacheadas) | gpt-5.6-terra | 28 nuevas (43 planificadas) | 197 108 | 83 010 | 41 851 | 1.315004 | Responsable del proyecto, continuación autorizada (`--max-tokens 560000`, `--max-usd 4.50`) |
| 2026-12-28 | `q29-ab-guiones-20261228` | Prueba A/B Q-29: 3 páginas × 2 variantes | gpt-5.6-terra | 6 llamadas | 53 956 | 30 320 | 10 196 | 0.453399 | Responsable del proyecto, prueba acotada autorizada (`--max-tokens 125000`, `--max-usd 1.00`) |
| 2026-12-28 | `20261228-pilot-v3-pass2-01` | Piloto OCR v3 con segunda pasada EDR-005 (43 páginas) | gpt-5.6-terra | 43 llamadas | 386 453 | 196 749 | 104 534 | 2.945733 | Responsable del proyecto, ejecución autorizada (`--max-tokens 950000`, `--max-usd 7.10`) |
| 2026-12-28 | `20261228-hir-v31-textonly-01` | Prueba HIR v3.1 text-only (10 páginas), concurrencia 2 | gpt-5.6-terra | 10 llamadas | 34 578 | 58 224 | 23 256 | 0.725983 | Responsable del proyecto, prueba autorizada (`--max-tokens 165000`, `--max-usd 1.55`) |

Total local de IMITATIO: **1 207 666 tokens** de entrada + salida (entrada
789 122, salida 418 544; 200 058 cacheados) y **$6.240667 USD** estimados
(102 llamadas reales, 0 fallidas) solo para las ejecuciones iniciales listadas
en esta tabla. Las ejecuciones posteriores del 2026-12-29 se detallan en
§4.6–§4.10 y §6; el acumulado local vigente está en la cabecera
(**11 396 527 tokens** y **$39.060928 USD**). El libro local no contabiliza el
uso de otros proyectos que comparten la clave (Q-07).

## 6. Registro de decisiones

- **2026-12-28** — El responsable del proyecto informa del cupo diario de 10M
  para la API de GPT-5.6 Terra. Se registra como límite duro en
  `config/models.yaml`, `AGENTS.md` y este documento. En ese momento no se
  había realizado ninguna llamada a la API (muestra ejecutada después, ver
  entrada final).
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
  `pending_authorization`. **En ese momento: 0 llamadas reales, 0 tokens
  consumidos.** La propuesta de muestra inicial (15 páginas, techo 308 181
  tokens) quedó a la espera de autorización expresa (ADR-010).
- **2026-12-28** — **Activación de tarifas y muestra inicial ejecutada:**
  verificado el precio oficial vigente de `gpt-5.6-terra` (Standard, contexto
  corto) y activado `config/pricing.yaml`; autorización expresa del responsable
  para la muestra de 15 páginas con `--max-tokens 320000 --max-usd 3.00`.
  Run `20261228-pilot-sample15-01` completado: 15/15 páginas, 0 fallos,
  167 268 tokens (117 027 entrada, 50 241 salida, 20 221 cacheados) y
  $0.800548 USD; cupo restante 9 832 732 tokens. 8 páginas `completed` y 7
  `needs_review` en el manifiesto; una comprobación posterior detectó `lines`
  o `punctuation.signs` vacíos en parte de los artefactos, por lo que **las 15
  páginas quedan pendientes de revisión humana** y no se publican como texto de
  la edición (sí en la página experimental marcada como mecánica). La
  autorización no es general para futuros runs.
- **2026-12-28** — **Resto del piloto ejecutado (28 páginas):** con la
  autorización del responsable para seguir transcribiendo, run
  `20261228-pilot-rest28-01` con `--max-tokens 560000 --max-usd 4.50`; 43
  planificadas (15 cacheadas, 28 nuevas), 0 fallos, 280 118 tokens y
  $1.315004 USD. Acumulado del piloto: 447 386 tokens (4.474 % del cupo;
  restante 9 552 614) y $2.115552 USD. Las 43 páginas quedan en estado mecánico
  `needs_review` (avisos de `lines`/`punctuation.signs` vacíos) y pendientes de
  revisión humana; publicadas solo como experimento web claramente marcado.
  Se registra Q-29 (marcas de Hirsche, acentos y s alta) como criterio
  pendiente del responsable.
- **2026-12-28** — **Convenciones EDR-005 y prueba A/B Q-29:** el responsable
  decide normalizar la s alta a `s`, conservar acentos, representar las marcas
  de Hirsche como `⟨marca⟩`, separar notas marginales/a pie de Puyol y probar
  la corrección de guiones en una pasada o en segunda pasada. Experimento
  `q29-ab-guiones-20261228`: 6 llamadas, 0 errores de esquema, 84 276 tokens y
  $0.453399; la segunda pasada (B) conserva mejor acentos, ligaduras y líneas.
  Acumulado: 531 662 tokens (5.317 % del cupo; restante 9 468 338) y $2.568951.
  Integración de la segunda pasada en el runner (`--previous-run`) y
  reprocesado de 43 páginas ejecutado: run `20261228-pilot-v3-pass2-01`,
  43/43 páginas, 0 fallos, 583 202 tokens y $2.945733 USD. Acumulado:
  1 114 864 tokens (11.149 % del cupo; restante 8 885 136) y $5.514684.
  Todas las páginas siguen `needs_review` y pendientes de revisión humana;
  publicadas solo en la página experimental marcada como mecánica.
- **2026-12-28** — **Prueba HIR v3.1 text-only con concurrencia 2:** run
  `20261228-hir-v31-textonly-01`, 10 páginas, 92 802 tokens y $0.725983;
  valida la regla de corchetes de continuación (0 corchetes en `reading_text`,
  recuperados en HIR 62/64/66), la segunda pasada sin imagen y la concurrencia.
  Acumulado: 1 207 666 tokens (12.077 % del cupo; restante 8 792 334) y
  $6.240667. HIR 64 conserva algunas ligaduras `æ` como `ae` (revisión humana).
- **2026-12-28** — **OCR del Libro I completo (HIR/PUA/PUV):** run
  `20261228-book1-ocr-v1-01` con autorización marco del responsable
  (`--scope book1 --concurrency 6 --max-tokens 6100000 --max-usd 46.00`);
  278 páginas (HIR 79, PUA 89, PUV 110), 0 fallos, 0 sin procesar. Consumo:
  2 456 429 tokens de entrada, 1 436 531 de salida, 723 717 cacheados;
  **3 892 960 tokens** y **$20,848539 USD**. Acumulado del día 2026-12-28:
  5 157 052 tokens (51,571 % del cupo) y $27,338878 USD; 389 registros en
  `logs/api_usage.jsonl`. El cupo se reinició a 0 a las 24:00 Europe/Madrid;
  2026-12-29 comienza con 10 000 000 disponibles. 275 páginas `needs_review`
  y 3 `completed`; todas pendientes de revisión humana. Avisos mecánicos:
  75 páginas sin `lines` (HIR 5, PUA 1, PUV 69) y 141 sin
  `punctuation.signs` (HIR 24, PUA 8, PUV 109); 0 errores de esquema. No se
  publica como texto editorial.
- **2026-12-29** — **Experimentos de extracción de variantes de PUV (dos
  páginas: PDF 158 y 160):** cuatro runs autorizados por la autorización marco
  (`variant_extraction`, `gpt-5.6-terra`):
  `puv-variants-exp-20261229-01` (una pasada, 4 llamadas, 30 881 tokens,
  $0,174515); `puv-variants-2pass-20261229-01` (dos pasadas v1, 13 llamadas,
  42 894 tokens, $0,114284); `puv-variants-2pass-20261229-02` (dos pasadas v2,
  28 llamadas, 96 255 tokens, $0,181990); `puv-variants-2pass-20261229-03`
  (dos pasadas v3 con segmentos v2 en caché, 26 llamadas nuevas, 98 924
  tokens, $0,139878). **Total del día: 268 954 tokens (2,690 % del cupo;
  restante 9 731 046) y $0,610667 USD**; 0 errores de esquema, 0 siglas
  desconocidas en la versión v3. Detalle en
  `docs/experiments/2026-12-29-extraccion-variantes-puv.md`.
- **2026-12-29** — **Variantes de PUV del capítulo 1 (6 páginas restantes):**
  run `puv-chapter1-variants-20261229-01` con dos pasadas v3 sobre PDF 156,
  157, 159, 161, 162 y 163 (autorización marco; `--max-tokens 1500000
  --max-usd 8.00`): **239 850 tokens** y **$0,500902 USD** (6 llamadas de
  segmentación y 56 de unidades). Convertido a `variant`/`attestation`/
  `commentary`: 21 variantes, 73 lecturas, 236 atestaciones, 28 comentarios y
  11 pendientes sin `passage_id` inventado. **Acumulado del día: 508 804
  tokens (5,088 % del cupo; restante 9 491 196) y $1,111569 USD.** Detalle en
  `docs/experiments/2026-12-29-capitulo1-variantes-puv.md`.
- **2026-12-29** — **Variantes PUV del Libro I completo (lotes b1–b5):**
  102 páginas restantes del aparato (PDF 164–358 primarias, sin los duplicados
  ya excluidos por el mapa) con dos pasadas v3,
  `--concurrency 6`, autorización marco; 5 lotes `puv-book1-variants-20261229-b1`
  a `-b5`, 1 449 llamadas, 0 fallos, 0 errores de esquema; **5 544 916
  tokens** (entrada 4 850 555, salida 694 361, caché 4 407 384) y
  **$10.100151 USD**. Conversión: 857 variantes, 2 266 lecturas, 6 105
  atestaciones, 367 comentarios, 203 pendientes. **Total del día 2026-12-29:
  6 053 720 tokens (60,537 % del cupo; restante 3 946 280) y $11.211720 USD**;
  acumulado local del proyecto 11 210 772 tokens y $38.550598 USD. Detalle en
  §4.9; pendiente auditoría Q-30 y revisión humana.
- **2026-12-29** — **Corrección Q-30 de fronteras de página de PUV:** auditoría
  de las 109 fronteras del Libro I (39 `reprocess`, 1 hueco de escaneo
  278→280, 1 `separate_entries`, 68 `not_split`; anomalía de orden 279/280
  documentada) y reproceso del run `puv-boundary-corrections-20261229-01`
  (39/39 llamadas, 0 errores, 185 755 tokens, $0.510330 USD; autorización marco,
  `--max-tokens 400000 --max-usd 3.00`, concurrencia 6). Conversión con
  superposición: 79 `call_id` sustituidos por 15 variantes, 70 lecturas, 225
  atestaciones, 25 comentarios y 9 pendientes (8 sin mapeo + 1 hueco de
  página). Total vigente del Libro I: 887 variantes, 2 397 lecturas, 6 551
  atestaciones, 388 comentarios y 204 pendientes. **Total del día 2026-12-29:
  6 239 475 tokens (62,395 % del cupo; restante 3 760 525) y $11.722050 USD**;
  acumulado local 11 396 527 tokens y $39.060928 USD. Detalle en §4.10; todo
  `needs_review`.
