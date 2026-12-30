# ADR-015 — Alineación fina HIR↔PUA (secciones HIR y filas por división PUA)

- **Estado:** aceptada como propuesta mecánica provisional
- **Fecha:** 2026-12-29
- **Responsable:** desarrollo asistido; criterios editoriales del responsable

## Contexto
En la comparativa a dos columnas, HIR presentaba cada capítulo en 2–4 bloques
grandes (secciones romanas), mientras PUA mostraba muchos versículos numerados.
Para facilitar la comparación el responsable propuso conservar la **sección de
HIR como división principal** y trasladar las **divisiones más finas de PUA** al
texto de HIR, de modo que ambas columnas avancen casi verso a verso sin perder
los bloques mayores.

## Decisión

### Jerarquía
1. **Capítulo** (`Cap. 1`–`25`).
2. **Sección de HIR** (`IC-B01-CNNN-UUU`, marcador romano visible, 2–4 por
   capítulo): división principal común.
3. **Fila fina** (`IC-B01-CNNN-UUU-FNNN`): una fila por fragmento/versículo de
   PUA dentro de la sección; a la izquierda su corte literal de HIR y a la
   derecha el texto y número de PUA.

### Procedimiento
- `src/imitatio/alignment/fine.py` tokeniza HIR y PUA solo para comparación
  (minúsculas, diacríticos eliminados, `æ/œ` expandidas, sin cifras,
  superíndices, puntuación ni `⟨marca⟩`) y alinea las secuencias con
  `difflib.SequenceMatcher`.
- Los inicios de cada fragmento PUA se proyectan sobre tokens de HIR y se
  convierten en cortes de carácter en el texto original de HIR. Los cortes son
  contiguos: la concatenación de las filas reproduce **exactamente** el texto
  original de la sección (comprobación automática `concat_matches_original`).
- No se reescribe, completa ni normaliza el texto de HIR ni el de PUA. Si un
  fragmento PUA no tiene tokens HIR alineables, la fila queda con HIR vacío y
  se marca para revisión (actualmente 1 fila en el Libro I, asociada a un
  probable duplicado OCR en PUA cap. 25).
- Se excluyen encabezados de página de PUA que podían colarse como versos
  (`Caput. xvi. 42 DE IMITATIONE CHRISTI`, `60 DE IMITATIONE CHRISTI`, etc.).

### Salidas y estado
- `data/structured/book-01/fine/chapter-NNN.json` (ignorado por Git): secciones
  con filas, textos literales, páginas, similitud y estado.
- `manifests/fragments/book-01-fine.json`: resumen versionado sin textos.
- Todo es `machine_prepared_pending_review`, `human_reviewed: false`.
- `scripts/build_book1_fine_alignment.py` es reproducible sin API ni coste;
  `scripts/build_book1_web.py` y `publication/web/experimentos/libro-i.html`
  muestran la jerarquía sección → filas finas, y la mesa de trabajo local
  (ADR-011) muestra también Hirsche agrupado por sección y fragmento fino,
  con cada fila como tarjeta editable e identificador `HIR:<fine_id>`. En esa
  capa editable se ocultan los números de línea y marcas de sección y se
  recortan los espacios extremos; la concatenación exacta con el original se
  conserva en el campo `raw_text` y en los archivos fuente de `fine/`.

## Consecuencias
- La comparativa web y la extracción de variantes pueden referirse a la vez a
  la sección HIR (`passage_id`) y a la fila fina (`fine_id`).
- Los cortes son automáticos y aproximados en variantes textuales; deberán
  revisarse humanamente. La fila sin HIR y los duplicados OCR de PUA quedan
  visibles en la página y en los avisos del manifiesto.
- No se toca MSK ni se modifica el texto de las fuentes.
