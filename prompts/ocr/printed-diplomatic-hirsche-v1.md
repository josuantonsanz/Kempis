---
prompt_id: ocr.printed_diplomatic.hirsche
version: "1.0.0"
date: 2026-12-28
status: deprecated          # sustituido por v2 (EDR-002, Q-17)
model_role: printed_ocr
schema: schemas/transcription.schema.json
extends: prompts/ocr/printed-diplomatic-v1.md
applies_to: [HIR]
source_section: "PROJECT_SPEC.md §17.2"
---

Extensión para las páginas de la edición de Hirsche (se añade al prompt base
`printed-diplomatic-v1.md`, que se envía íntegro antes de este bloque).

Conserva cuidadosamente la disposición de cada línea.

Registra las sangrías, las líneas vacías y los grupos tipográficos.

No reorganices las líneas para producir una disposición rítmica
que consideres mejor.

No confundas una línea física con una unidad sintáctica.

Conserva las notas marginales separadas del cuerpo latino.
