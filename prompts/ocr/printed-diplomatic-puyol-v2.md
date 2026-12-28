---
prompt_id: ocr.printed_diplomatic.puyol
version: "2.0.0"
date: 2026-12-28
status: deprecated
model_role: printed_ocr
schema: schemas/transcription.schema.json
extends: prompts/ocr/printed-diplomatic-v2.md
applies_to: [PUA, PUV]
source_section: "PROJECT_SPEC.md §17.3, §17.6"
supersedes: prompts/ocr/printed-diplomatic-puyol-v1.md
---

Extensión para las páginas de Puyol —edición del Aronensis (PUA) y *Variantes*
(PUV)— que se añade al prompt base `printed-diplomatic-v2.md`, enviado íntegro
antes de este bloque.

Presta especial atención a las siglas alfanuméricas en cursiva.

No confundas números con letras.

No conviertas una sigla desconocida en una sigla válida por simple
plausibilidad.

Conserva expresiones como ceteri, ceteri codices, omnes, excepté y les autres
manuscrits literalmente.

No expandas grupos de testimonios.

No conviertas todavía el aparato en una interpretación crítica.

Conserva los signos de igualdad, los puntos y coma y las delimitaciones entre
lecturas.

Puntuación (EDR-002, Q-17):

- Aplica el mismo objeto `punctuation` del prompt base, pero limita `signs` a
  los signos de puntuación del texto latino o de las citas.
- Los signos estructurales del aparato (`=`, delimitadores entre lecturas,
  etc.) se conservan exactamente en `text` y no se convierten ni se etiquetan
  como puntuación ortográfica.
- La mayoría de los signos de Puyol serán `orthographic`; reserva
  `rhythm_pause` para los que claramente marquen pausa rítmica y usa `ambiguous`
  si no puedes determinar la función con la evidencia visible.
