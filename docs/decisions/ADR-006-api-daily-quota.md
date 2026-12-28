# ADR-006 — Cupo diario duro de 10M de tokens para GPT-5.6 Terra

- **Estado:** aceptada (decisión del responsable del proyecto, 2026-12-28;
  aclaraciones de Q-06 y Q-07 incorporadas el 2026-12-28)
- **Fecha:** 2026-12-28
- **Responsable:** Responsable del proyecto
- **Sustituye a:** —

## Contexto
El proyecto prevé usar la API de GPT-5.6 Terra para OCR visual, extracción
estructurada, revisión de discrepancias y asistencia de traducción
(PROJECT_SPEC.md §10, §37). La sección de paleografía manuscrita queda
deshabilitada (Q-22).

## Problema
Existe un **cupo diario de 10 000 000 (10M) de tokens** en la API de
GPT-5.6 Terra que **no se puede sobrepasar**, compartido por todos los usos:
pruebas, OCR y demás procesos del proyecto.

## Alternativas
1. No llevar control y confiar en el límite del proveedor.
2. Cupo duro configurado, con estimación previa, modo dry-run por defecto y
   registro local de consumo.

## Decisión
Adoptar el cupo diario de **10M de tokens** como **límite duro** del proyecto,
compartido entre todas las tareas. Se registra en
`config/models.yaml` → `providers.openai.quota` y se documenta en
`AGENTS.md` y `COSTS.md`.

### Aclaraciones del responsable (2026-12-28, respuestas a Q-06 y Q-07)

- **Unidad:** tokens de **entrada + salida** (`includes: [input, output]`).
  `total_tokens = input_tokens + output_tokens` en el libro de consumo.
- **Día y reinicio:** el «día» es el de la zona horaria del responsable,
  **Europe/Madrid** (el sistema local está en Romance Standard Time, UTC+01:00);
  el cupo **se reinicia a las 24:00** hora local (medianoche local).
  Configurado como `timezone: Europe/Madrid` y `reset_local_time: "24:00"`.
- **Clave común:** la `OPENAI_API_KEY` es común con otros proyectos del
  responsable, que coordina que no se usen a la vez. El libro de consumo local
  (`logs/api_usage.jsonl`) registra solo el consumo de IMITATIO; **no** es un
  contador del total de la cuenta. No lanzar ejecuciones simultáneas con otros
  proyectos.
- **Caché:** se registra aparte en las entradas del libro cuando el proveedor
  la reporte; a efectos del cupo se contabiliza lo que el proveedor facture
  como entrada + salida.

Reglas asociadas:
- Sin autorización expresa no se realizan llamadas reales a la API.
- Toda ejecución debe poder ejecutarse en `dry-run`, estimar consumo y tener
  límite de gasto.
- Las respuestas se cachean por hash de imagen + modelo + parámetros + prompt +
  esquema + versión de procesamiento.
- Se registra el consumo real de tokens y el modelo; el límite de 10M/día no
  se supera nunca.
- Los precios en USD no se codifican de forma permanente.

## Justificación
Evitar consumo no controlado, hacer reproducibles y auditables las ejecuciones
y proteger la sostenibilidad del proyecto.

## Consecuencias
- `imitatio quota status` muestra límite, unidad, zona horaria, consumo local
  del día y restante (calcula el día en Europe/Madrid).
- `imitatio.core.quota` implementa `quota_status`, `check_quota` (bloquea si
  la petición supera el restante) y `record_usage` (fecha local de Madrid y
  `total_tokens = input + output`). Dependencia `tzdata` añadida para que la
  zona horaria funcione también en Windows.
- Antes de implementar TASK-0005 (adaptador del proveedor) debe existir un
  contador real de tokens que aplique este límite; `check_quota` y
  `record_usage` son la base.
- Las tarifas en USD se consultarán y anotarán en `COSTS.md` con fecha cuando
  se autoricen llamadas reales.
