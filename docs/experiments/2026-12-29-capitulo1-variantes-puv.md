# Capítulo 1 de PUV — extracción en dos pasadas y conversión a variantes

## Alcance
Páginas del aparato de PUV del capítulo 1 del Libro I: PDF 156–157 (aparato
del título del libro, preliminar) y PDF 158–163 (aparato del capítulo). Se
completan las 8 páginas con dos runs de dos pasadas v3:

- `puv-variants-2pass-20261229-03`: PDF 158 y 160 (98 924 tokens, $0,139878),
  ya descrito en `2026-12-29-extraccion-variantes-puv.md`.
- `puv-chapter1-variants-20261229-01`: PDF 156, 157, 159, 161, 162 y 163
  (239 850 tokens, $0,500902; 6 llamadas de segmentación + 56 de unidades).

Todo con `gpt-5.6-terra` rol `variant_extraction`, prompts
`puyol-segments-v2.md` y `puyol-variant-unit-v3.md`.

## Conversión a esquemas definitivos
`src/imitatio/extraction/variants.py` + `scripts/convert_puv_variants.py`:

- Mapea el lema al `passage_id` HIR (`IC-B01-CNNN-UUU`) por coincidencia de
  tokens o, si existe, por marcador local numérico (`2)`, `9)`…) cruzado con la
  alineación fina PUA→sección. Si el lema es ambiguo o no hay evidencia
  suficiente, la entrada queda en `pending.jsonl` y **no** se inventa
  `passage_id`.
- Resuelve siglas y nombres con `config/witnesses.yaml`; las siglas
  desconocidas generan atestación con `witness_id: null` y nota.
- Conserva colectivas literales (`ceteri`, `ceteri codices`,
  `Les autres mss.`) como atestaciones colectivas sin expandir.
- Las omisiones generan `text: null` y `presence: omitted`.
- Genera `commentary` separado, con enlace a variante y pasaje cuando constan.
- Todo queda `review_status: needs_review`, `human_reviewed: false`.
- Validación estricta contra `variant.schema.json`, `attestation.schema.json`
  y `commentary.schema.json`. Se corrigió el patrón de `witness_id` de
  `attestation.schema.json` a `^W-[A-Z0-9]+$` para admitir los IDs del catálogo
  (`W-AVEN1`, `W-PARIS1`, etc.).

## Resultados de la conversión (capítulo 1, dos runs)
| Run | Variantes | Lecturas | Atestaciones | Comentarios | Pendientes |
|---|---:|---:|---:|---:|---:|
| `puv-variants-2pass-20261229-03` (PDF 158, 160) | 11 | 25 | 90 | 16 | 2 |
| `puv-chapter1-variants-20261229-01` (PDF 156, 157, 159, 161–163) | 21 | 73 | 236 | 28 | 11 |
| **Total capítulo 1** | **32** | **98** | **326** | **44** | **13** |

- 0 errores de esquema tras la conversión; 0 siglas desconocidas en la pasada
  v3 (las pocas siglas ajenas al catálogo quedan como cadenas literales en
  `literal_attribution` y notas).
- Las variantes con pasaje mapeado se reparten entre `IC-B01-C001-U001` y
  `IC-B01-C001-U002`.
- Los 13 pendientes corresponden sobre todo al aparato del título (PDF 156–157)
  y a lemas que no coinciden limpiamente con HIR por variantes/OCR
  (`modicum curare`, `gaudium est`, etc.). Se conservan íntegros en
  `pending.jsonl` para revisión; no se les asignó un pasaje falso.

## Consumo acumulado del día
| Fecha | Tokens | USD |
|---|---:|---:|
| Experimentos iniciales (4 runs) | 268 954 | 0,610667 |
| Capítulo 1 (run `puv-chapter1-variants-20261229-01`) | 239 850 | 0,500902 |
| **Total 2026-12-29** | **508 804** | **1,111569** |

Cupo restante al cerrar este bloque: **9 491 196 / 10 000 000 tokens**.

## Fronteras de página (hallazgo 2026-12-29, Q-30)
La extracción trabaja página a página. La pasada 1 cubre el 100 % del texto
OCR de cada página, pero algunas unidades semánticas se parten entre páginas:

- **PDF 158 → 159:** comentario cortado en `… de la manière` / `suivante Fl et
  GHK…` (ambos textos se conservan por separado).
- **PDF 160 → 161:** `… Quæ lectio mire facit ad scopum` continúa en
  `autoris, docentiis disciplinas…`; salen dos `commentary_only` sin enlace.
- **PDF 163 → 164:** caso más grave: `21) sequentes suam sensualitatem = suam
  sequentes sensuali-` / `tatem, m1; sequentes suam voluntatem…, x4.`; se
  generan dos registros `uncertain`; la lectura de `m1` queda troceada y su
  atribución degradada, aunque el texto literal siga en los artefactos.

Mitigación pendiente de aplicar (Q-30): auditar todas las fronteras y
reprocesar solo las afectadas con contexto de ambas páginas, sin completar por
suposición. El proceso completo y la extrapolación a los cuatro libros están en
`docs/PUV_VARIANTS_PIPELINE.md`.

## Limitaciones y siguientes pasos
- Ninguna variante, atestación ni comentario está revisado por humanos.
- Los `passage_id` se apoyan en la segmentación HIR provisional y en nuestra
  alineación; cuando esté disponible el texto de referencia limpio del
  responsable habrá que revalidar/migrar la numeración.
- Las entradas pendientes del aparato del título necesitarán un tratamiento
  propio (paratexto/título) o quedar fuera de las variantes de cuerpo.
- Siguiente paso natural: repetir la extracción por capítulos (u hojas) en
  bloques con topes, revisar muestras y ampliar la cobertura al resto del
  Libro I.
