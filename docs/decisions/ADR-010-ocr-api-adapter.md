# ADR-010 — Adaptador de OCR visual desacoplado, con salida estricta y ejecución gobernada

- **Estado:** aceptada (implementación de TASK-0005)
- **Fecha:** 2026-12-28
- **Responsable:** desarrollo asistido; decisiones de gasto reservadas al responsable del proyecto
- **Sustituye a:** —

## Contexto
El piloto OCR (Libro I, caps. 1–3; HIR, PUA, PUV; sin MSK) necesita una capa
que construya peticiones de visión a GPT-5.6 Terra y que cumpla de forma
auditable las reglas de `PROJECT_SPEC.md` §37 y `AGENTS.md` §4: cupo diario
duro de 10M tokens (entrada + salida, Europe/Madrid, reinicio 24:00), clave
compartida coordinada por el responsable, `dry-run` por defecto, estimación
previa, caché, registro de consumo, presupuesto por ejecución y
responsabilidad editorial humana.

## Problema
¿Cómo enviar páginas a la API sin acoplar la lógica filológica al proveedor ni
permitir que un descuido provoque gasto no autorizado o pierda trazabilidad?

## Alternativas
1. Llamadas directas a OpenAI desde el runner de OCR con la clave en el código.
2. Usar un SDK pesado y guardar la respuesta cruda completa, incluido el
   razonamiento privado.
3. Interfaz propia de proveedor (`VisionProvider`) con implementación OpenAI
   Responses basada en la biblioteca estándar, proveedor simulado, esquema
   estricto separado, tarifas activables solo explícitamente y libro de
   consumo propio.

## Decisión (opción 3, 2026-12-28)
- **Interfaz de proveedor** (`imitatio.api.base`): `VisionRequest` y
  `ProviderResponse` tipadas; `ProviderError` para errores de transporte/HTTP.
  `VisionProvider` es abstracta. Cualquier proveedor futuro puede
  implementarse sin tocar el runner.
- **Proveedor OpenAI** (`imitatio.api.openai_responses`): POST JSON a
  `https://api.openai.com/v1/responses` con `urllib` (sin dependencias nuevas
  de red), imágenes enviadas como `input_image` con data URL base64 y
  `detail: original`, `reasoning.effort` según el rol, `store: false`,
  `max_output_tokens` del rol y salida estructurada `json_schema` con
  `strict: true`. La clave se lee de `OPENAI_API_KEY` o, si falta, del `.env`
  local; nunca se registra ni se imprime.
- **Trazabilidad y privacidad:** de la respuesta se conserva solo la salida
  observable (`message`/`output_text`/`refusal`, `usage`, `status`, `model`,
  `id`, `incomplete_details` y `error`); se descarta el razonamiento privado.
  Los reintentos son acotados (máximo 3, espera exponencial) y solo para
  errores transitorios (408, 409, 429, 500, 502, 503, 504); un 4xx no
  transitorio falla sin reintento. Las respuestas `status: incomplete` y los
  `refusal` se registran como fallo y consumen cupo.
- **Esquema estricto separado** (`schemas/ocr-response.schema.json`): el
  subconjunto que ve el modelo tiene todos los campos en `required`,
  opcionales anulables (`bbox`, `reason`, `proposed_expansion`, `note`) y
  `additionalProperties: false`, como exige Strict Structured Outputs. El
  runner añade después los metadatos editoriales (`transcription_id`,
  `source_id`, `file_id`, `pdf_page`, `engine`, `review_status`) y valida el
  artefacto completo contra `schemas/transcription.schema.json`. Las
  comprobaciones semánticas (intervalos dentro de `text`, coincidencia de
  `visible`/`lines[].text`) son avisos que marcan `needs_review`; nunca se
  corrige el texto del modelo.
- **Tarifas fuera del código** (`config/pricing.yaml`, referenciado desde
  `config/models.yaml`): mientras `status` no sea `active` y las tarifas por
  millón no estén completas, el modo real se rechaza. El cálculo de coste
  distingue entrada no cacheada, entrada cacheada y salida.
- **Ejecución gobernada** (`imitatio.ocr.runner`, CLI `imitatio ocr run`):
  - `dry-run` es el modo por defecto: no escribe archivos ni llama a la API.
  - `--simulated` usa `SimulatedProvider`: 0 tokens, 0 coste, artefactos
    marcados como no procesados y sin tocar la caché real ni el libro de
    consumo.
  - `--real` exige simultáneamente `--authorized-by`, `--max-tokens`,
    `--max-usd`, tarifas activas y clave API; comprueba que el techo estimado
    de las páginas pendientes cabe en el presupuesto y en el cupo diario
    restante, y vuelve a comprobar cupo y presupuesto antes de cada llamada.
  - Cada llamada real registra el consumo en `logs/api_usage.jsonl` mediante
    `record_usage` (entrada + salida, fecha local de Madrid) y guarda
    petición (sin imagen ni clave), respuesta observable, transcripción
    validada y manifiesto del run en `data/ocr-runs/<run_id>/`. No se
    sobrescribe un `run_id` existente.
  - Caché en `data/ocr-cache/<sha256>.json`; la clave incluye hash de imagen,
    modelo solicitado, parámetros, `prompt_id`, versión y hash del prompt,
    hash del esquema, versión de procesamiento y contexto documental
    (fuente, página PDF, página impresa y capítulos). Un acierto de caché no
    consume cupo ni llama a la API; tras un fallo o un `incomplete` no se
    escribe caché y el run se detiene (`stopped_on_error`) para revisión
    humana, sin marcar las páginas restantes como procesadas.
  - Concurrencia: una sola petición secuencial por run; la coordinación de la
    clave compartida entre proyectos sigue siendo del responsable (Q-07).

## Justificación
Separa extracción, interpretación y decisión editorial; permite probar todo el
pipeline sin red ni coste; impide por construcción llamadas reales accidentales
y hace reproducible y reanudable una ejecución pagada. No guardar el
razonamiento privado mantiene los artefactos publicables y auditables.

## Consecuencias
- **Primera ejecución real supervisada (2026-12-28):** con autorización expresa
  del responsable y `config/pricing.yaml` activo (tarifa oficial verificada,
  Standard contexto corto), se ejecutó la muestra inicial de 15 páginas (5 HIR,
  5 PUA, 5 PUV) en el run `20261228-pilot-sample15-01` con `--max-tokens
  320000 --max-usd 3.00`: 15/15 páginas procesadas secuencialmente, 0 fallos,
  **167 268 tokens** (entrada 117 027 + salida 50 241; 20 221 cacheados) y
  **$0.800548 USD**; el adaptador OpenAI quedó validado contra el servicio real.
  El consumo quedó en 1.673 % del cupo diario (restante 9 832 732 tokens).
- **Segundo run del piloto (2026-12-28):** con la autorización del responsable
  para seguir transcribiendo se ejecutó `20261228-pilot-rest28-01` con
  `--max-tokens 560000 --max-usd 4.50`: 43 páginas planificadas, 15 aciertos de
  caché y 28 llamadas nuevas, 0 fallos, **280 118 tokens** (entrada 197 108 +
  salida 83 010; 41 851 cacheados) y **$1.315004 USD**. Acumulado del piloto:
  43 páginas, 43 llamadas reales, **447 386 tokens** (4.474 % del cupo diario;
  restante 9 552 614) y **$2.115552 USD**.
- **Calidad y revisión:** en el primer run 8 páginas quedaron `completed` y 7
  `needs_review`. Una comprobación posterior detectó `lines: []` en 8 páginas
  con texto visible y `punctuation.signs: []` en 14 de 15 pese a haber signos
  de puntuación en `text`; se añadieron avisos automáticos para futuros runs,
  sin modificar los artefactos del primer run. En el segundo run las 28 páginas
  nuevas quedaron `needs_review` y las 15 cacheadas se recalcularon igualmente
  como `needs_review`. **Las 43 páginas del piloto requieren revisión humana** y
  solo se muestran en la página experimental
  `publication/web/experimentos/muestra-ocr-piloto.html`, marcada como lectura
  mecánica sin revisar; no se publican como texto aprobado de la edición.
- Para ejecutar de nuevo hace falta: (1) autorización expresa del responsable
  para el nuevo run, (2) presupuesto en tokens y USD, (3) tarifas activas
  vigentes registradas en `COSTS.md`, (4) confirmar que la clave compartida no
  está en uso por otro proyecto (Q-07).
- El techo de tokens usa una estimación conservadora de texto (1 token por
  cada 3 caracteres) y `max_output_tokens` por página como techo de salida;
  los importes reales se registrarán con el `usage` devuelto por la API.
- Los mapas de página que alimentan el runner son `machine_prepared_pending_review`
  (`human_reviewed: false`); la revisión visual humana no se declara hecha.
- Los artefactos de `data/ocr-runs/` y la caché son derivados no versionados;
  las transcripciones generadas quedan en estado mecánico (`machine_processed`
  o `needs_review`) y no son texto aprobado.
