---
prompt_id: ocr.printed_diplomatic.hirsche
version: "2.0.0"
date: 2026-12-28
status: deprecated
model_role: printed_ocr
schema: schemas/transcription.schema.json
extends: prompts/ocr/printed-diplomatic-v2.md
applies_to: [HIR]
source_section: "PROJECT_SPEC.md §17.2, §17.6"
supersedes: prompts/ocr/printed-diplomatic-hirsche-v1.md
---

Extensión para las páginas de la edición de Hirsche (se añade al prompt base
`printed-diplomatic-v2.md`, que se envía íntegro antes de este bloque).

Conserva cuidadosamente la disposición de cada línea.

Registra las sangrías, las líneas vacías y los grupos tipográficos.

No reorganices las líneas para producir una disposición rítmica que consideres
mejor.

No confundas una línea física con una unidad sintáctica.

Conserva las notas marginales separadas del cuerpo latino.

Puntuación y ritmo (Hirsche; EDR-002/EDR-003, Q-17/Q-18):

- Según la introducción de Hirsche, los signos de pausa (coma, punto, punto y
  coma, dos puntos, flexa y otros) marcan la división rítmica además de su
  valor sintáctico.
- Etiqueta cada signo visible como `orthographic`, `rhythm_pause` o `ambiguous`
  según su función en el impreso. No clasifiques como `orthographic` un signo
  que el impreso usa para marcar pausa, ni al revés.
- Convierte cada signo visible a su valor moderno en `punctuation.text`
  (normalmente coma, punto y coma o punto) sin alterar `text`.
- No deduzcas divisiones rítmicas a partir de mayúsculas, sangrías o saltos de
  línea por sí solos.
- Registra en `notes` las convenciones de Hirsche que no puedan deducirse con
  certeza de la página visible; no las inventes.
