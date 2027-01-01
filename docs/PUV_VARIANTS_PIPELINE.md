# Pipeline de extracción de variantes de PUV (Puyol) y extrapolación a los cuatro libros

> Estado: proceso experimental en marcha (2026-12-29). Todo el texto y las
> variantes son borradores mecánicos `needs_review`; ninguna lectura está
> revisada por humanos. La mitigación Q-30 de fronteras de página está
> aplicada en el Libro I (EDR-006). Este documento es una guía operativa
> reproducible.

## 1. Objetivo
Convertir el aparato de variantes de Puyol (PUV) en datos estructurados y
trazables (`variant`, `attestation`, `commentary`, con `passage_id` HIR y
referencias a página/imagen) sin inventar lecturas, testigos ni atribuciones.

## 2. Piezas del pipeline

| Fase | Script/módulo | Entrada | Salida |
|---|---|---|---|
| Mapas de página | `scripts/build_book1_page_maps.py` | PDF PUV + OCR/texto | `config/page-maps.yaml`, `manifests/page-maps/PUV.json` |
| Imágenes OCR | `imitatio images extract PUV --pages ... --dpi 300` | PDF PUV | `data/images/PUV/300dpi/` |
| OCR diplomático | `imitatio ocr run --scope book1 ... --concurrency 6` | imágenes PUV | `data/ocr-runs/<run>/pages/PUV-P####.json` |
| Catálogo de siglas | `scripts/build_puv_witness_catalog.py` | OCR páginas introductorias | `config/witnesses.yaml` (67 testigos/68 siglas) |
| Segmentación + transformación | `scripts/extract_puv_variants_two_pass.py` | OCR PUV, prompts v2/v3, esquemas | `data/ocr-experiments/<run>/segments|variants/*.json` |
| Conversión definitiva | `scripts/convert_puv_variants.py` + `src/imitatio/extraction/variants.py` | salida pasada 2 | `data/variants/book-01/<run>/{variants,attestations,commentaries,pending}.jsonl` |
| Auditoría de fronteras (Q-30) | `scripts/audit_puv_page_boundaries.py` + `src/imitatio/extraction/boundaries.py` | segmentos, OCR y mapa PUV | `manifests/audits/puv-book1-page-boundaries.json` |
| Corrección de fronteras (Q-30) | `scripts/reprocess_puv_page_boundaries.py` + `scripts/convert_puv_variants.py` | auditoría + segmentos de ambas páginas | `data/ocr-experiments/<run>/boundary_units.json` + `data/variants/book-01/<run>/` con `supersedes_call_ids` |
| Publicación experimental | `scripts/build_book1_web.py` + `publication/book1_page.py` | fragmentos + variantes con superposición | `publication/web/experimentos/libro-i.html` |

## 3. Extracción en dos pasadas

1. **Pasada 1 — segmentación** (`prompts/extraction/puyol-segments-v2.md`,
   `schemas/puv-segments.schema.json`): aísla unidades literales
   (`variant_unit`, `commentary`, `translation_example`, `chapter_heading`,
   `page_marker`). Exige cobertura literal exacta del texto OCR de la página.
2. **Pasada 2 — transformación** (`prompts/extraction/puyol-variant-unit-v3.md`,
   `schemas/puv-variant-unit.schema.json`): convierte cada unidad no-encabezado
   en lema, lecturas, siglas/nombres explícitos, colectivas, omisiones y
   comentario. El catálogo completo de siglas se incluye en el prompt.
3. **Conversión** (`scripts/convert_puv_variants.py`): valida contra
   `variant.schema.json`, `attestation.schema.json` y
   `commentary.schema.json`. Resuelve siglas con `config/witnesses.yaml`,
   conserva colectivas literales, omite `passage_id` si el mapeo no es seguro y
   deja la entrada en `pending.jsonl`.

## 4. Lotes, concurrencia y control de gasto

- El script de dos pasadas admite `--concurrency 1-8` (usado 6 en los lotes del
  Libro I), `--max-tokens` y `--max-usd` por ejecución, caché por hash
  (`data/ocr-cache/variants/`) y registro en `logs/api_usage.jsonl`.
- El cupo diario duro es de 10 000 000 tokens/día (entrada + salida, incluidos
  cacheados) en Europe/Madrid; antes de lanzar un lote comprobar
  `uv run imitatio quota status`.
- Estrategia observada en el Libro I (capítulo 1, 8 páginas): ~42 000
  tokens/página y ~$0,08/página con dos pasadas v3; la pasada 1 de 6 páginas
  costó 18 140 tokens y la pasada 2 (56 unidades) 221 710 tokens.
- Los lotes se organizan por capítulos/rangos de páginas con topes propios; el
  límite de seguridad del script es el techo teórico (`input_est + max_output`
  por llamada) y el consumo real se registra tras cada respuesta.
- `--max-output-tokens`: usar 4 000–5 000 en lotes grandes (máximo observado en
  capítulo 1: 2 698 tokens de salida).

### Secuencia reproducida por lote
```powershell
uv run python scripts/extract_puv_variants_two_pass.py --stage segments \
  --pages "<lista>" --real --authorized-by "<responsable / autorización marco>" \
  --max-tokens 3500000 --max-usd 25.00 --run-id "<lote>" --concurrency 6

uv run python scripts/extract_puv_variants_two_pass.py --stage variants \
  --unit-prompt prompts/extraction/puyol-variant-unit-v3.md \
  --pages "<lista>" --real --authorized-by "<...>" \
  --max-tokens 3500000 --max-usd 25.00 --run-id "<lote>" --concurrency 6

uv run python scripts/convert_puv_variants.py --run-id "<lote>"
```

## 5. Fronteras de página — mitigación Q-30 (EDR-006)

La extracción inicial trabaja **página a página**. La pasada 1 cubre el 100 %
del texto OCR de cada página, pero las unidades semánticas que cruzan una
frontera quedan partidas:

- Ejemplo PDF 158→159: `… de la manière` / `suivante Fl et GHK…`.
- Ejemplo PDF 160→161: comentario `… ad scopum` / `autoris, docentiis…`;
  quedan dos `commentary_only` separados y sin relación.
- Ejemplo PDF 163→164: `21) sequentes suam sensualitatem = suam sequentes
  sensuali-` / `tatem, m1; … x4.`; se generan dos `uncertain`, la lectura de
  `m1` queda troceada y se degrada su atribución aunque el texto literal se
  conserve.

### 5.1 Procedimiento aplicado en el Libro I (2026-12-29)

1. **Auditar todas las fronteras por página impresa.**
   `scripts/audit_puv_page_boundaries.py` recorre las páginas primarias del
   aparato ordenadas por `printed_page`, localiza el último segmento con texto
   de una página y el primero de la siguiente, y clasifica cada frontera
   (`not_split`, `reprocess`, `unresolved_missing_scan_pages`,
   `separate_entries`, `ambiguous_keep_pending`). Registra las anomalías de
   orden del escaneo: en el Libro I, PDF 279 (impreso 133) precede al PDF 280
   (impreso 132); el orden lógico es 278 (130) → [falta 131] → 280 (132) →
   279 (133) → 282 (134). El único hueco real es 130→132 (falta el impreso
   131). Regenerar con:
   `uv run python scripts/audit_puv_page_boundaries.py`.
   El resultado del Libro I es **109 fronteras**: 39 `reprocess`, 1 hueco de
   escaneo, 1 `separate_entries` (PDF 357→358, lista `Explicit liber primus`),
   68 `not_split`, 0 ambiguas.
2. **Reprocesar solo lo afectado con contexto de ambas páginas.**
   `scripts/reprocess_puv_page_boundaries.py` construye para cada frontera
   `reprocess` una unidad literal con los segmentos de ambas páginas
   (`merge_boundary_components`: unión EDR-005 si hay guion de partición; si
   no, salto de línea literal) y ejecuta la pasada 2 (prompt v3) con ese texto
   unido. Es `dry-run` por defecto; `--real` exige `--authorized-by`,
   `--max-tokens` y `--max-usd`; usa caché, cupo y registro. No modifica los
   artefactos originales: escribe un run nuevo con `boundary_units.json`,
   manifiesto, llamadas y respuestas. Dos fronteras se reclasifican con
   criterio de auditoría documentado (no revisión humana): 235→236
   (S011+S012+S001) y 289→290 (S016+S001).
3. **Convertir con superposición.** `scripts/convert_puv_variants.py` detecta
   `boundary_units.json` y usa `convert_boundary_run`, que reutiliza la
   conversión normal, añade la procedencia de ambas páginas en los campos
   `notes` permitidos y escribe el manifiesto con `supersedes_call_ids`. Las
   fronteras sin solución se guardan como pendientes explícitos
   (`page_boundary_unresolved`, `status: pending_verification`) y no sustituyen
   entradas originales. El cargador `load_converted_variants` filtra las filas
   originales derivadas de los `call_id` sustituidos antes de cargar la capa
   corregida; `scripts/build_book1_web.py` lo usa.
4. **Resultado del Libro I.** Run
   `puv-boundary-corrections-20261229-01`: 39/39 llamadas, 0 errores de
   esquema, 185 755 tokens / $0.510330. Capa de corrección: 15 variantes,
   70 lecturas, 225 atestaciones, 25 comentarios, 8 pendientes sin mapeo y
   1 pendiente de hueco; 79 `call_id` originales sustituidos. Total vigente:
   **887 variantes, 2 397 lecturas, 6 551 atestaciones, 388 comentarios y
   204 pendientes** en la conversión del 2026-12-29. Actualización 2026-12-30
   (EDR-008): la referencia contextual de aparato (`apparatus_reference`:
   capítulo, título/versículo, orden) reconvierte los ocho runs con
   `uv run python scripts/convert_puv_variants.py --all` (sin API) y deja la
   capa vigente en **1 066 variantes, 2 860 lecturas, 7 951 atestaciones, 388
   comentarios y 11 pendientes**; el agrupado por versículos de Puyol se usa en
   la mesa de trabajo local. Todos `needs_review`.
5. **Límite conocido.** El hueco de la página impresa 131 no se cose ni se
   completa: permanece como pendiente `unresolved_missing_scan_pages`.

### 5.2 Regla para extracciones futuras (Libros II–IV)

- Aplicar la misma auditoría de fronteras después de la extracción o, mejor,
  usar tramos solapados / pares de páginas que no corten unidades.
- No unir nunca a través de páginas impresas ausentes; no fusionar listas de
  entradas `Explicit`/`Incipit` separadas.
- Dejar en `pending`/`uncertain` cualquier frontera no resuelta y conservar
  siempre los artefactos originales sin modificar.

## 6. Validación cruzada HIR ↔ PUA + variantes PUV (EDR-007)

Con la capa PUV vigente (superposición Q-30) puede comprobarse mecánicamente la
hipótesis «HIR = PUA + variantes PUV» a nivel de palabras, sin puntuación ni
correcciones:

```bash
uv run python scripts/validate_book1_cross_audit.py
```

El módulo `src/imitatio/validation/cross_audit.py` alinea por capítulo los
tokens normalizados solo para comparación (N1/N2 mínimo, sin `⟨marca⟩`,
cifras, superíndices, puntuación ni ruido estructural; guiones unidos) y
contrasta cada lado no vacío de cada diferencia con lemas/bases y lecturas de
las variantes PUV activas del mismo `passage_id`, exigiendo lectura exacta o al
menos un token de contexto adyacente. Las entradas pendientes se buscan aparte
como candidatos y los comentarios como mención documental separada.

Resultados actuales (`manifests/audits/book-0N-hir-pua-puv-cross-audit.json`,
2027-01-01):

- **Libro I:** **556 casos**; **323** cubiertos por variantes PUV activas (94
  ambos lados, 127 solo HIR, 102 solo PUA; 58,1 % del total y 60,3 % de los no
  mecánicos), **0** candidatos en pendientes, **3** menciones en comentarios,
  **210** no reportadas (153 de forma superficial próxima), **20** mecánicas
  (17 `ocr_join_split`, 2 `pua_duplicate_fragment`, 1 `paratext`).
- **Libro II (tras limpiar duplicados):** **387 casos**; **264** cubiertos por
  variantes PUV activas (60 ambos lados, 107 solo HIR, 97 solo PUA; 68,2 % del
  total y 70,0 % de los no mecánicos), **2** candidatos en pendientes, **3**
  menciones en comentarios, **108** no reportadas (69 de forma superficial
  próxima), **10** mecánicas (`ocr_join_split`).
- **Conjunto I+II:** 943 diferencias, 587 cubiertas por PUV activo (62,2 %
  del total y 64,3 % de las no mecánicas), 318 no reportadas (33,7 %); la
  hipótesis queda en **`partial_not_confirmed`** en ambos
  libros y todos los casos en `needs_review` (`human_reviewed: false`). La
  revisión humana y la concordancia con el texto limpio de referencia siguen
  pendientes; las propuestas de anclaje P1 del Libro I no se han aplicado aún.

## 7. Extrapolación a los cuatro libros de la *Imitatio*

Lo ya construido es específico del Libro I en los mapas (`book == 1`) y en la
numeración (`IC-B01-...`). Para los Libros II–IV:

1. **Fuentes y mapas:** crear `page-maps` de HIR/PUA/PUV para Libros II–IV
   (capítulos según la obra; PUV tiene aparato de los cuatro libros en el mismo
   volumen). Comprobar páginas, duplicados y saltos de numeración.
2. **OCR e imágenes:** renderizar a 300 ppp las páginas de texto HIR/PUA y las
   páginas primarias del aparato PUV; OCR solo de fuentes impresas (MSK sigue
   sin OCR ni colación; Q-22).
3. **Segmentación/concordancia:** extender `segments.py`, `fine.py` y los
   scripts de Libro I para aceptar `book` y capítulos variables; generar
   `IC-B<NN>-C<CH>-U<UU>` y filas finas equivalentes.
4. **Extracción PUV:** aplicar exactamente las dos pasadas v3 por lotes, con
   auditoría de fronteras de página (Q-30), catálogo de siglas y conversión a
   `variant`/`attestation`/`commentary` incluyendo `book` en `passage_id`.
5. **Validación:** conservar todos los `pending` y avisos; aplicar la auditoría
   cruzada EDR-007; revisar muestras humanas; no mezclar libros en la misma
   numeración.
6. **Publicación:** crear/adaptar la página experimental por libro o una
   navegación común (capítulo → sección HIR → filas finas + variantes PUV),
   siempre marcada como borrador mecánico sin revisión humana.

Coste orientativo: el Libro I tiene 110 páginas primarias de aparato PUV y se
estimó en ~4,5 M tokens (con dos pasadas v3 y caché de prompts); los tres
libros restantes se estimarán cuando existan sus mapas y longitud reales. El
límite diario de 10 M tokens obliga a trocear en varios días si el total
supera el cupo disponible.

### 7.1 Libro II: extracción PUV completada (2026-12-30)

- OCR del Libro II completado: run `20261230-book2-ocr-v1-06` (153 páginas
  HIR/PUA/PUV, 0 fallos). Fragmentos y alineación fina locales generados con
  `--book 2` (28 secciones HIR, 331 fragmentos PUA, 300 filas finas).
- **Páginas primarias del aparato PUV del Libro II:** 62
  (`PDF 359–368, 372–377, 388–391, 402–421, 442–463`; sin duplicados).
- **Dry-run de la pasada 1:** 62 llamadas de segmentación planificadas, techo
  **438 241 tokens / $3.976482 USD**; sin llamadas ni escritura.
- **Ejecución real por lotes (dos pasadas v2/v3, concurrencia 6):**

  | Lote | Páginas | Llamadas | Tokens | USD |
  |---|---|---:|---:|---:|
  | `puv-book2-variants-20261230-b1` | PDF 359–391 (20) | 20 + 300 | 1 214 248 | $2.126874 |
  | `puv-book2-variants-20261230-b2` | PDF 402–421 (20) | 20 + 312 | 1 262 362 | $2.184909 |
  | `puv-book2-variants-20261230-b3` | PDF 442–463 (22) | 22 + 291 | 1 198 446 | $2.217598 |
  | `puv-book2-boundary-corrections-20261230-01` | 22 fronteras | 22 | 106 548 | $0.298965 |

  Todos los lotes terminaron con **0 errores de esquema**; total PUV Libro II:
  **3 781 604 tokens / $6.828346 USD**. La segmentación produjo 903 unidades
  de pasada 2 (300 + 312 + 291); la unidad `PUV-P0443-page__S002` (2487
  caracteres) y algunos fragmentos muy breves se procesaron según el esquema.
- **Corrección del mapa PUV (2027-01-01):** los PDF **362–368** son escaneos
  duplicados de páginas del Libro I (primarios PDF **352–358**, cap. 25), pero
  estaban marcados como Libro II; el generador ahora detecta duplicados entre
  rangos de libro y los marca `is_duplicate: true`, `book: 1`,
  `primary_pdf_page: 352..358`. El duplicado PDF 378 se resuelve también al
  primario 358. Se corrigieron los números impresos **376→186, 416→206,
  419→209** con evidencia de la capa de texto original y de la imagen
  renderizada. Duplicados PUV en el mapa: 259.
- **Auditoría de fronteras (`manifests/audits/puv-book-02-page-boundaries.json`):**
  54 fronteras en orden lógico tras excluir los duplicados; **22 `reprocess`**,
  0 huecos de escaneo, 0 `separate_entries` y 32 `not_split`. Las 22 unidades
  reprocesadas coinciden con el run de correcciones ya ejecutado.
- **Capa PUV vigente del Libro II** (tras reconvertir los cuatro runs con
  `convert_puv_variants.py --book 2 --all --ocr-run 20261230-book2-ocr-v1-06`,
  omitiendo llamadas de páginas duplicadas/ajenas): **618 variantes, 3 294
  atestaciones, 139 comentarios y 64 pendientes**; 43 `call_id` sustituidos
  por correcciones de frontera; 92 llamadas de b1 omitidas por corresponder a
  los PDF 362–368 duplicados del Libro I. Todos los registros quedan
  `needs_review` / `machine_prepared_pending_review`, sin revisión humana. El
  lector público ya muestra las variantes ancladas del Libro II (418 entradas
  PUA y 327 HIR en `data/reader.json`).
- **Cuota diaria al cierre (2026-12-30):** 5 953 212 tokens consumidos,
  **4 046 788 restantes**.

## 8. Comprobaciones antes de dar un libro por extraído
- [ ] `imitatio quota status` y presupuesto del lote registrados.
- [ ] Pasada 1 con cobertura literal 100 % por página (o avisos explícitos).
- [ ] Pasada 2 completada; 0 errores de esquema; 0 siglas desconocidas no
      documentadas (las desconocidas se guardan literales).
- [ ] Conversión validada contra los tres esquemas definitivos.
- [x] Auditoría de fronteras de página (Q-30) hecha y afectadas reprocesadas
      (Libro I; EDR-006); repetir en cada libro nuevo.
- [ ] Auditoría cruzada HIR ↔ PUA + variantes PUV (EDR-007) ejecutada y casos
      revisados humanamente (Libro I: mecánica hecha, 556 casos pendientes).
- [ ] `pending.jsonl` revisado y explicado.
- [ ] Página web regenerada; `uv run pytest` en verde.
- [ ] `STATUS.md`, `CHANGELOG.md`, `COSTS.md` y este documento actualizados.
