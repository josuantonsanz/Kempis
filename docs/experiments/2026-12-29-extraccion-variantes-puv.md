# Experimento 2026-12-29 — Extracción estructurada de variantes de PUV

## Objetivo
Probar cómo transformar «por tramitos» el OCR del aparato de variantes de
Puyol (PUV, Libro I) en datos codificados, usando `gpt-5.6-terra` con el rol
`variant_extraction`, sin inventar lecturas y conservando la literalidad y la
procedencia.

## Diseño experimental
Se probaron dos enfoques sobre las páginas PUV PDF 158 y 160 (pp. impresas
70–72, capítulo I):

1. **Una pasada** (`scripts/extract_puv_variants_experiment.py`, esquema
   `schemas/puv-apparatus-chunk.schema.json`):
   - página completa (2 llamadas);
   - página 160 troceada por líneas en 2 tramos de ~1.000 caracteres
     (2 llamadas).
2. **Dos pasadas** (`scripts/extract_puv_variants_two_pass.py`):
   - pasada 1: aislar unidades textuales literales (`puv-segments.schema.json`);
   - pasada 2: transformar cada unidad aislada en lema, lecturas, atribuciones y
     comentario (`puv-variant-unit.schema.json`), con el catálogo de siglas.
   - pruebas con prompts v2 y v3 de pasada 2; la pasada 2 v2/v3 procesó todas
     las unidades no-encabezado para no perder variantes escondidas en
     comentarios.

## Ejecuciones y consumo (2026-12-29)
| Run | Enfoque | Llamadas | Tokens | USD | Observación |
|---|---|---:|---:|---:|---|
| `puv-variants-exp-20261229-01` | una pasada | 4 | 30.881 | 0,174515 | 2 páginas + 2 tramos; 0 errores de esquema |
| `puv-variants-2pass-20261229-01` | dos pasadas v1 | 13 | 42.894 | 0,114284 | 2 segmentación + 11 unidades |
| `puv-variants-2pass-20261229-02` | dos pasadas v2 | 28 | 96.255 | 0,181990 | 2 segmentación (cobertura exacta 100 %) + 26 unidades |
| `puv-variants-2pass-20261229-03` | dos pasadas v3 | 26 | 98.924 | 0,139878 | segmentos v2 en caché; prompts v3 de unidad |
| **Total** | | | **268.954** | **0,610667** | cupo restante tras pruebas: 9.731.046/10.000.000 |

Los artefactos crudos están en `data/ocr-experiments/<run-id>/` (ignorados por
Git); el consumo está registrado en `logs/api_usage.jsonl` y `COSTS.md`.

## Resultados principales

### Una pasada
- 0 errores de esquema; 0 siglas desconocidas; 26 entradas y 51 lecturas en el
  conjunto de las 4 llamadas (incluye duplicados entre página y tramos).
- Con la página completa: 8 entradas / 21 lecturas en PDF 158 y 8 / 17 en
  PDF 160; 2 `source_span` no localizables literalmente (por diferencias de
  salto/corte).
- El troceado arbitrario por líneas perjudicó: cortó entradas y comentarios a
  mitad; el segundo tramo de PDF 160 quedó solo en comentarios/traducciones
  (0 lecturas) y el primero perdió la lectura base de una entrada.
- El modelo ya capturó bien lema, lecturas, siglas explícitas, colectivas
  (`ceteri codices`, `Les autres mss.`) y omisiones (`Manque dans x3`).

### Dos pasadas
- **Pasada 1 v1** (sin instrucciones reforzadas): clasificó erróneamente una
  entrada numerada en prosa como comentario y perdió cobertura (77,5 % exacta en
  PDF 160 por líneas en blanco añadidas por el modelo).
- **Pasada 1 v2** (prompt `puyol-segments-v2.md`): cobertura literal **100 %**
  en ambas páginas, 0 errores de esquema, clasificación correcta de las
  entradas numeradas y de las continuaciones con `=`.
- **Pasada 2 v2**: 36 lecturas; 0 siglas desconocidas; 0 omisiones de cita
  literal; capturó la continuación `= Les autres mss. portent…` dentro de la
  entrada; pero convirtió una propuesta de anotador en lectura de testigo y no
  extrajo como omisión la evidencia «Le mot, exterius, manque encore dans…».
- **Pasada 2 v3** (`puyol-variant-unit-v3.md`): 12 `variant_entry`, 8
  `commentary_only` y 6 `translation_example`; 34 lecturas; **0 siglas
  desconocidas, 0 citas de fuente o evidencia no localizables, 0 errores de
  esquema**; la evidencia de omisión en comentario se codifica como lectura
  `omission` (con nombres no catalogados solo en `literal_attribution` y
  `notes`), y las conjeturas de anotadores quedan como `commentary_only`
  (`correction_proposal`) sin atribuirles lectura de testigo.

## Conclusiones provisionales
- La página completa es una unidad de trabajo razonable (≈2.000–2.100
  caracteres); si se trocea, debe hacerse por límites de entrada, no por líneas
  arbitrarias.
- El enfoque de dos pasadas con prompts v2/v3 produce resultados más
  controlados y auditables que una pasada, con coste muy bajo (≈0,14 USD por
  dos páginas).
- Aún no se ha convertido la salida experimental al modelo definitivo
  `variant.schema.json` + `attestation.schema.json` +
  `commentary.schema.json` ni se ha asignado `passage_id` contra el texto de
  referencia limpio; tampoco se ha validado humanamente ninguna lectura.
- Los nombres de testigos ajenos al catálogo (`Clarom., Guelf., Gottweig. 3,
  Schyrensis, Taurinensis`) se conservan literalmente sin inventar siglas.

## Siguientes pasos
1. Fijar el prompt de dos pasadas v3 como base experimental y probar varias
   páginas más (distintos capítulos, páginas con entradas partidas).
2. Diseñar la conversión de las unidades codificadas a variantes, atestaciones
   y comentarios definitivos, con IDs estables y `review_status:
   needs_review`.
3. Alinear los lemas de PUV con el texto de referencia limpio del responsable
   cuando esté disponible para asignar `passage_id` (`IC-B01-CNNN-UUU`).
4. Decidir el troceado definitivo (página o entrada) y la política de caché.
