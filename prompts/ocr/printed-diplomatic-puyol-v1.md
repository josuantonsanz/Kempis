---
prompt_id: ocr.printed_diplomatic.puyol
version: "1.0.0"
date: 2026-12-28
status: deprecated          # sustituido por v2 (EDR-002, Q-17)
model_role: printed_ocr
schema: schemas/transcription.schema.json
extends: prompts/ocr/printed-diplomatic-v1.md
applies_to: [PUA, PUV]
source_section: "PROJECT_SPEC.md §17.3"
---

Extensión para las páginas de Puyol —edición del Aronensis (PUA) y *Variantes*
(PUV)— que se añade al prompt base `printed-diplomatic-v1.md`, enviado íntegro
antes de este bloque.

Presta especial atención a las siglas alfanuméricas en cursiva.

No confundas números con letras.

No conviertas una sigla desconocida en una sigla válida por
simple plausibilidad.

Conserva expresiones como ceteri, ceteri codices, omnes,
excepté y les autres manuscrits literalmente.

No expandas grupos de testimonios.

No conviertas todavía el aparato en una interpretación crítica.

Conserva los signos de igualdad, los puntos y coma y las
delimitaciones entre lecturas.
