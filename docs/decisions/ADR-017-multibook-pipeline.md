# ADR-017 — Pipeline multi-libro y mapas de página de los Libros II–IV

- **Estado:** aceptada (decisión del responsable: generalizar antes de OCR,
  2026-12-30)
- **Fecha:** 2026-12-30
- **Responsable:** decisión operativa del responsable del proyecto; desarrollo
  asistido

## Contexto

El pipeline de OCR, segmentación, alineación, variantes y mapas de página estaba
fijado al Libro I (`book-01`, prefijo `IC-B01`, capítulos 1–25 y rutas
`book1`). El responsable pidió generalizarlo y preparar los mapas de los
Libros II–IV **antes** de lanzar cualquier OCR con API.

## Decisión

- **Catálogo único de libros** (`src/imitatio/core/books.py`):
  - Libro I: `book-01`, `IC-B01`, 25 capítulos.
  - Libro II: `book-02`, `IC-B02`, 12 capítulos.
  - Libro III: `book-03`, `IC-B03`, 59 capítulos.
  - Libro IV: `book-04`, `IC-B04`, 18 capítulos.
  Los números de capítulo de II–IV se contrastaron con el índice impreso de HIR;
  los datos de cada libro se guardan en `data/<tipo>/book-0N/` y los resúmenes
  versionados en `manifests/fragments/book-0N*.json`.
- **Núcleo y pipeline con `book`:** se generalizaron `alignment/segments.py`
  (límite de capítulos, encabezados HIR/PUA de los cuatro libros, `book` en
  registros PUA), `alignment/apparatus.py` (índice PUA, pasajes HIR, runs y
  resolución PUV por libro), `extraction/variants.py` (conversión y corrección
  de fronteras por libro), `ocr/estimate.py` y `ocr/runner.py` (`scope`
  `book1`..`book4`), y los scripts de fragmentos, alineación fina, conversión
  PUV y exportación TEI con `--book` (por defecto 1 para no alterar el Libro I).
- **Auditoría y reproceso de fronteras PUV:** `audit_puv_page_boundaries.py` y
  `reprocess_puv_page_boundaries.py` aceptan `--book`, descubren los runs de
  segmentos del libro y usan el mapa PUV filtrado por libro; los criterios
  manuales de Q-30 del Libro I solo se aplican al Libro I.
- **Mapas de página II–IV (sin API).** Nuevo
  `scripts/build_books_page_maps.py`: conserva las entradas del Libro I y añade
  HIR, PUA y PUV de los Libros II–IV desde la capa de texto de los PDFs
  originales. Los rangos usados son:
  - HIR: II PDF 138–181, III 182–353, IV 354–419 (índices desde 420).
  - PUA: II 163–212, III 213–410, IV 411–482 (índices desde 483).
  - PUV: II 359–463, III 464–816, IV 817–872; ERRATA 873–874 excluidas.
  Los mapas resultantes quedan `machine_prepared_pending_review` /
  `human_reviewed: false`; incluyen portadillas, páginas en blanco, capítulos
  por libro, escaneos duplicados PUV detectados por similitud y notas de
  revisión. Todos los capítulos 1..N están presentes en los tres mapas para
  II–IV.
- **Sin llamadas a API.** Esta fase no ejecuta OCR ni extracción de variantes;
  solo prepara código y mapas. Los futuros runs deberán respetar el cupo diario
  de 10 M de tokens, hacer `dry-run`/estimación previa y fijar límites por run.

## Consecuencias

- `imitatio page-map build` valida y publica los tres mapas con los cuatro
  libros; `imitatio ocr estimate`/`ocr run --scope book2` (etc.) ya pueden
  seleccionar las páginas de cada libro cuando existan imágenes.
- Los scripts conservan sus nombres históricos `build_book1_*`, pero aceptan
  `--book` para los cuatro libros; queda pendiente renombrarlos si se desea.
- La mesa de trabajo local y el lector público siguen orientados al Libro I en
  su interfaz; se adaptarán cuando existan datos OCR de los Libros II–IV.
- Pruebas nuevas en `tests/unit/test_books.py` (catálogo, scopes y cobertura de
  capítulos de mapas) además de las pruebas existentes del Libro I.
