# ADR-006 — Cupo diario duro de 10M de tokens para GPT-5.6 Terra

- **Estado:** aceptada (decisión del responsable del proyecto, 2026-12-28)
- **Fecha:** 2026-12-28
- **Responsable:** Responsable del proyecto
- **Sustituye a:** —

## Contexto
El proyecto prevé usar la API de GPT-5.6 Terra para OCR visual, extracción
estructurada, revisión de discrepancias, paleografía experimental y asistencia
de traducción (PROJECT_SPEC.md §10, §37).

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
- `imitatio quota status` muestra límite, consumo local y restante.
- Antes de implementar TASK-0005 (adaptador del proveedor) debe existir un
  contador real de tokens que aplique este límite.
- La unidad se interpreta como tokens (entrada + salida facturables); confirmar
  con el proveedor si la medida oficial difiere.
