---
prompt_id: ocr.printed_diplomatic.hirsche
version: "3.0.0"
date: 2026-12-28
status: active
model_role: printed_ocr
schema: schemas/transcription.schema.json
extends: prompts/ocr/printed-diplomatic-v3.md
applies_to: [HIR]
source_section: "PROJECT_SPEC.md §17.2, §17.6"
supersedes: prompts/ocr/printed-diplomatic-hirsche-v2.md
---

Extensión para las páginas de la edición de Hirsche (se añade al prompt base
`printed-diplomatic-v3.md`, que se envía íntegro antes de este bloque).

Conserva cuidadosamente la disposición de cada línea.

Registra las sangrías, las líneas vacías y los grupos tipográficos.

No reorganices las líneas para producir una disposición rítmica que consideres
mejor.

No confundas una línea física con una unidad sintáctica.

Conserva las notas marginales separadas del cuerpo latino, en `marginalia`
según el esquema.

Marca tipográfica de Hirsche (EDR-005, Q-29):

- En esta edición aparece una marca tipográfica especial de Hirsche (un signo
  de pausa o de lectura que a veces parece `4`, `b` o un gancho). Represéntala
  siempre exactamente como `⟨marca⟩` (U+27E8, la palabra `marca`, U+27E9), tanto
  en `text` como en `reading_text`.
- No la sustituyas por `4`, `b`, `?`, `f`, `ſ` ni por ningún otro carácter, y no
  la confundas con números o letras reales de la página.
- No incluyas `⟨marca⟩` en `punctuation.signs` ni la sustituyas por un signo
  moderno en `punctuation.text`; si necesitas advertir algo sobre ella,
  regístralo en `notes`.
- Recuerda la convención general: toda s alta o larga se escribe como `s`
  minúscula; los acentos y diacríticos se conservan tal como aparecen.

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
