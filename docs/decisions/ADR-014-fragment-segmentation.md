# ADR-014 — Segmentación provisional en fragmentos y concordancia HIR↔PUA

- **Estado:** aceptada como propuesta mecánica provisional
- **Fecha:** 2026-12-29
- **Responsable:** desarrollo asistido; criterios editoriales del responsable

## Contexto
El Libro I está transcrito mecánicamente (run `20261228-book1-ocr-v1-01`) y
exportado a TEI por capítulos (ADR-013). Antes de extraer variantes de PUV y de
revisar en la interfaz local hace falta numerar unidades de trabajo (párrafos o
fragmentos) y concordar la base HIR con PUA sin inventar contenido ni declarar
revisión humana.

## Decisión

### Unidades canónicas (base HIR)
- Los objetos `Passage` de L4 se numeran `IC-B01-CNNN-UUU`
  (`schemas/passage.schema.json`), donde `NNN` es el capítulo 1–25 y `UUU` la
  sección romana visible de HIR (o la primera unidad del capítulo si el OCR no
  conserva el marcador `I.`). El texto visible se conserva íntegro, incluido el
  marcador de sección, y se valida contra el esquema.
- La segmentación HIR separa el aparato crítico de Hirsche (`Confer ad`,
  `Argumentum`, `Dispositio`) del cuerpo y lo almacena aparte en los metadatos
  de capítulo. En las páginas de apertura, la cola de cuerpo y el aparato que
  preceden a `Cap. X.` se atribuyen al capítulo anterior.

### Fragmentos PUA
- Los fragmentos PUA (`data/structured/book-01/fragments/PUA/`) se cortan por
  número de versículo visible (arábigo o superíndice) y, cuando consta, por
  marcador de sección romano visible. Cada registro conserva su número de
  versículo, marcador, páginas PDF y `aligned_passage_id` (nulo si no hubiera
  alineación; en el Libro I actual todos los versículos están emparejados).
- Los fragmentos PUA no son todavía objetos `Passage` independientes: la
  numeración canónica es la de la base HIR.

### Alineación y concordancia
- La alineación HIR→PUA es automática, por programación dinámica con similitud
  Dice de tokens normalizados solo para comparación (minúsculas, diacríticos
  eliminados, `æ/œ` expandidas, sin puntuación, cifras, superíndices ni
  `⟨marca⟩`). Permite relaciones uno-a-uno y uno-a-varios (`one_to_many`:
  una sección HIR con varios versículos PUA); HIR y PUA sin pareja se listan
  explícitamente.
- La normalización de comparación no altera el texto original ni sustituye a
  N0/N1/N2 documentales.

### Estado y trazabilidad
- Todo se marca `machine_prepared_pending_review`, `human_reviewed: false`.
- Los textos completos y la concordancia detallada van a
  `data/structured/book-01/` (ignorado por Git); el resumen trazable sin textos
  completos va a `manifests/fragments/book-01.json`.
- Reproducible con `scripts/build_book1_fragments.py` y pruebas sin API ni
  coste (`tests/unit/test_segments.py`).

## Consecuencias
- La extracción de variantes PUV puede referirse ya a `passage_id` HIR
  `IC-B01-CNNN-UUU` y anclar cada variante a versículos PUA mediante la
  concordancia.
- Los límites de fragmento son mecánicos y deberán revisarse humanamente; una
  sección HIR puede contener varios párrafos/versículos y los marcadores OCR
  pueden faltar o estar mal leídos (se conserva la incertidumbre en los
  metadatos).
- No se ha tocado MSK ni se ha extraído PUV todavía.
