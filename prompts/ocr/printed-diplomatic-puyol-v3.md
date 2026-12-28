---
prompt_id: ocr.printed_diplomatic.puyol
version: "3.0.0"
date: 2026-12-28
status: active
model_role: printed_ocr
schema: schemas/transcription.schema.json
extends: prompts/ocr/printed-diplomatic-v3.md
applies_to: [PUA, PUV]
source_section: "PROJECT_SPEC.md §17.3, §17.6"
supersedes: prompts/ocr/printed-diplomatic-puyol-v2.md
---

Extensión para las páginas de Puyol —edición del Aronensis (PUA) y *Variantes*
(PUV)— que se añade al prompt base `printed-diplomatic-v3.md`, enviado íntegro
antes de este bloque.

Notas marginales y a pie de página (EDR-005, Q-29):

- `text` y `lines` contienen solo el cuerpo principal. En PUV, el texto del
  aparato que constituye el contenido principal va en `text` y `lines` con sus
  líneas físicas; los encabezados también.
- No mezcles en `text` las notas marginales (izquierda, derecha, arriba, abajo
  o interlineales) ni las notas a pie de página.
- Coloca las notas marginales en `marginalia`: una entrada por bloque del mismo
  lado, con `side`, `text` (conservando sus saltos de línea internos) y
  `anchor` (comienzo de la línea del cuerpo a la que se alinea, o `null` si no
  es claro). Conserva el orden vertical de cada lado.
- Coloca las notas a pie en `footnotes`: una entrada por nota, con `label` y
  `text`, en orden de lectura. No dejes su texto en `text`.
- Las llamadas a notas del cuerpo (letras voladas, etc.) permanecen en el
  cuerpo; su texto no se copia allí.
- No pierdas ninguna nota ni la adjudiques a otro lado. Si una nota es dudosa,
  conserva el texto y anótalo en `notes`.
- No incluyas números de página ni signaturas en `marginalia`.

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
