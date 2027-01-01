# CHANGELOG.md — Historial de cambios

Formato: [Keep a Changelog](https://keepachangelog.com/es-ES/1.1.0/) adaptado.
Fechas en ISO 8601. Este historial registra sesiones de trabajo, no solo
versiones publicadas.

## [Sin versión de paquete] - 2027-01-01 - Revisión P1 del Libro I y marcado de letras voladas de Puyol

- `cross_audit.py`: nueva clase mecánica `pua_footnote_marker` para letras
  voladas de Puyol (a-e) pegadas por el OCR al final de una palabra
  (`facto/factoa`, `deceptio/deceptiob`, `conscientia/conscientiad`), excluidas
  de las diferencias léxicas. Informes actualizados: Libro I 556 casos, 321 PUV
  activo, 204 no reportadas, 28 mecánicas (8 `pua_footnote_marker`); Libro II
  387, 264 activo, 106 no reportadas, 12 mecánicas (2 nota); cola OCR del
  Libro I regenerada a 204 casos/367 recortes.
- Revisión visual de los **12/12 casos P1** del Libro I y registro en la capa
  local: 7 `ocr_error_pua` propuestos (`scirem`, `aliis`, `viam`, `experimur`,
  `dumtaxat`, `ut cum defeceris`, `resecare`) y 5 `unresolved` para comprobar
  en PUV (`quamdiu`/orden, orden de cláusulas, `reducere/recollegere`,
  `statim/hodie`, `solummodo/solum`). Sin aplicar correcciones al original;
  todo `human_reviewed: false`. Plan actualizado en
  `docs/PLAN_REVISION_OCR_LIBRO_I.md`.

## [Sin versión de paquete] - 2027-01-01 - Plan y cola de revisión OCR palabra a palabra del Libro I

- Nuevo `docs/PLAN_REVISION_OCR_LIBRO_I.md` con la taxonomía palabra a palabra
  (error OCR HIR/PUA, ortografía editorial, variante PUV, lectura externa de
  HIR, lectura propia de Puyol, alineación, sin cambio, unresolved).
- Nuevo `scripts/build_ocr_review_queue.py` (sin API): cola de 210 casos
  `unreported_variant` del Libro I, 379 recortes HIR/PUA en `data/crops/` y
  resumen `manifests/audits/book-01-ocr-review.json` (P1 12, P2 41, P3 157).
- Nuevo `src/imitatio/review/ocr_review.py` con decisiones append-only en
  `data/reviews/book-01/ocr_review_decisions.jsonl`. Primer caso revisado en
  imagen: `XVAL-B01-0001`, PUA OCR «Ut sequitur» → propuesta «Qui»
  (`ocr_error_pua`, sin aplicar ni marcar como revisión humana). Prueba nueva
  en `test_review_workbench.py`.

## [Sin versión de paquete] - 2027-01-01 - Segunda pasada de anclaje P1 del Libro I con contexto HIR

- Nuevo `prompts/extraction/puyol-variant-anchor-v2.md` y ampliación de
  `locate_unanchored_variants.py` para incluir secciones HIR del capítulo y
  validar citas también frente a HIR. Run
  `variant-anchor-book1-hir-20270101-01` sobre los 43 casos P1: 43/43
  completadas, 0 errores de esquema, 39 `located` (35 alta, 4 media), 4
  `not_found`, 34 citas literales; 9 mejoras y 4 regresiones respecto de la
  primera pasada; **427 477 tokens / $0.925928**. Exportadas a
  `manifests/audits/book-01-variant-anchor-proposals-hir.json` y
  `data/reviews/book-01/variant_anchor_proposals_hir.jsonl` mediante
  `build_variant_anchor_proposals.py --suffix hir`; la primera pasada se
  conserva. Cupo restante tras la pasada: **5 088 064 tokens**.

## [Sin versión de paquete] - 2027-01-01 - Pestaña de revisión de anclaje PUV en la mesa local

- Nueva pestaña **«Anclaje PUV»** en `imitatio review serve`: lista las
  propuestas de `data/reviews/book-0N/variant_anchor_proposals.jsonl` con
  filtros de prioridad (P1/P2/P3) y estado, enlace a páginas PUV/PUA y
  decisiones `accept`/`defer`/`reject`/`note` en
  `variant_anchor_decisions.jsonl` (append-only; no modifica originales).
- Nuevos `GET /api/workbench/book<n>/anchors` y
  `POST /api/workbench/book<n>/anchors/<proposal_id>/decision`; módulo
  `review/anchors.py`, estilos y pruebas nuevas en `test_review_workbench.py`
  (232 passed). Servidor local reiniciado.

## [Sin versión de paquete] - 2027-01-01 - Cola de propuestas de anclaje del Libro I

- Nuevo `scripts/build_variant_anchor_proposals.py` (sin API): exporta las
  propuestas del run `variant-anchor-book1-20270101-01` a
  `data/reviews/book-01/variant_anchor_proposals.jsonl` y al resumen
  versionado `manifests/audits/book-01-variant-anchor-proposals.json` sin
  modificar originales. 236 propuestas: prioridades **P1 43, P2 53, P3 140**;
  banderas 61 `changed_reference`, 33 `no_lexical_overlap`, 12
  `quote_not_literal`, 11 `confidence_not_high`, 2 `not_found`. Documentado en
  `docs/OCR_REVIEW_PIPELINE.md` §4.1; todo `needs_review` / `human_reviewed:
  false`.

## [Sin versión de paquete] - 2027-01-01 - Libro IV en el pipeline y anclaje piloto del Libro I

- **Libro IV en el pipeline local (sin API):** `build_book1_fragments.py` acepta
  varios `--run-id` (los tres runs OCR por fuente del Libro IV). Generados
  fragmentos del Libro IV: 47 HIR, 45 bloques de aparato, 325 PUA, 45
  emparejados, 2 HIR y 14 PUA sin pareja; alineación fina: 45 secciones,
  311 filas, 0 desajustes de concatenación (similitud media 0,9269). Añadidos
  los tres runs del Libro IV a `DEFAULT_RUNS`; lector público regenerado con
  **Libros I, II y IV** (3 libros, 55 capítulos; Libro IV sin variantes PUV
  todavía). `test_web.py` actualizado.
- **Anclaje piloto del Libro I (API, solo Libro I):** run
  `variant-anchor-book1-20270101-01` sobre 236 variantes no ancladas con
  `gpt-5.6-terra`: 236 completadas, 0 errores de esquema, 234 `located`
  (223 alta, 11 media) y 2 `not_found` (baja); 222 citas literales y 14 no
  literales/solo normalizadas (marcar para revisión); 63 propuestas cambian
  capítulo/versículo respecto de la referencia mecánica (no aplicadas).
  Consumo real: **1 671 721 tokens / $3.903872 USD**. Propuestas mecánicas
  pendientes de verificación humana; run en `data/ocr-experiments/`. Cupo
  diario tras el piloto: **4 484 459 consumidos, 5 515 541 restantes**.

## [Sin versión de paquete] - 2027-01-01 - Corrección del mapa PUV (duplicados interlibro), OCR del Libro IV y experimento de anclaje

- **Mapa PUV corregido:** `scripts/build_books_page_maps.py` detecta ahora
  duplicados entre rangos de libro; PDF 362–368 (escaneos duplicados de PDF
  352–358 del Libro I, cap. 25) quedan `is_duplicate: true`, `book: 1`,
  `primary_pdf_page: 352..358`; PDF 378 remite a 358. Corregidos números
  impresos 376→186, 416→206 y 419→209 con evidencia de capa de texto/imagen.
  Duplicados PUV: 259. `variants.py` y `apparatus.py` excluyen páginas
  duplicadas/ajenas del libro al convertir y resolver aparato; conversión del
  Libro II regenerada: **618 variantes, 3 294 atestaciones, 139 comentarios y
  64 pendientes** (92 llamadas de b1 omitidas); auditoría de fronteras: 54
  fronteras (22 reprocesadas, 0 huecos, 32 sin corte). Lector público
  actualizado (418 entradas PUA / 327 HIR en Libro II).
- **OCR del Libro IV completado (2027-01-01, tras reinicio de cupo):**
  `20270101-book4-ocr-hir-01` (64 páginas; 2 caché + 62 `needs_review`;
  755 243 tokens / $4.858207), `20270101-book4-ocr-pua-01` (72; 1 411 855 /
  $6.604979) y `20270101-book4-ocr-puv-01` (47; 561 785 / $3.429542);
  **183/183 páginas, 0 fallos**, total **2 728 883 tokens / $14.892728**.
- **Experimento de anclaje de variantes no ancladas (gpt-5.6-terra, API):**
  nuevos `prompts/extraction/puyol-variant-anchor-v1.md`,
  `schemas/puv-variant-anchor.schema.json`, rol `variant_anchor` y
  `scripts/locate_unanchored_variants.py` (dry-run, caché, cupo, límites y
  validación de cita literal). Pruebas reales con 14 casos del Libro II:
  8/8 localizados en la primera prueba (45 019 tokens / $0.108) y 5/6 con
  cita literal + 1 con cita normalizada no literal en la segunda (38 836
  tokens / $0.0898); las propuestas son mecánicas y requieren revisión
  humana. Hallazgo asociado: 63 variantes no ancladas procedían de los PDF
  362–368 duplicados del Libro I.
- **Validación cruzada Libro II actualizada** tras la limpieza del mapa:
  387 casos; PUV activo 264 (60 ambos lados, 107 solo HIR, 97 solo PUA),
  pendientes candidatos 2, comentarios 3, no reportadas 108, mecánicas 10.

## [Sin versión de paquete] - 2026-12-30 - Validación cruzada del Libro II (sin API); OCR del Libro IV detenido

- `validation/cross_audit.py` y `validate_book1_cross_audit.py` admiten
  `--book` (el Libro I conserva `build_book1_cross_audit`). Informe del Libro II
  en `manifests/audits/book-02-hir-pua-puv-cross-audit.json`: **387 casos**;
  PUV activo 262 (ambos lados 59, solo HIR 107, solo PUA 96), candidatos en
  pendientes 4, menciones en comentarios 3, no reportadas 108 y mecánicas 10
  (`ocr_join_split`). Todo `needs_review`, sin revisión humana.
- Se renderizaron localmente las páginas del Libro IV y se preparó su OCR por
  fuentes (HIR 64, PUA 72, PUV 47; techos 1 236 402 / 1 940 688 / 922 969
  tokens). El responsable ordenó detener el gasto de tokens cuando el run
  `20261230-book4-ocr-hir-01` llevaba 2 páginas y 19 519 tokens / $0.109108;
  quedó interrumpido, sin iniciar PUA ni PUV. Cupo diario consumido:
  **5 972 731 tokens**, restantes **4 027 269**.

## [Sin versión de paquete] - 2026-12-30 - Extracción PUV completa del Libro II y lector con aparato

- **Extracción PUV del Libro II (API, 3 lotes + corrección de fronteras):**
  - `puv-book2-variants-20261230-b1` (PDF 359–391): 20 segmentación + 300
    variantes, 1 214 248 tokens / $2.126874.
  - `puv-book2-variants-20261230-b2` (PDF 402–421): 20 + 312, 1 262 362
    tokens / $2.184909.
  - `puv-book2-variants-20261230-b3` (PDF 442–463): 22 + 291, 1 198 446
    tokens / $2.217598.
  - `puv-book2-boundary-corrections-20261230-01`: 22/22 fronteras, 106 548
    tokens / $0.298965.
  - Total: **3 781 604 tokens / $6.828346 USD**, 0 errores de esquema.
- **Auditoría y corrección de fronteras:** nuevo
  `manifests/audits/puv-book-02-page-boundaries.json` (61 fronteras: 22
  `reprocess`, 1 hueco de escaneo, 1 `separate_entries`, 37 `not_split`).
  `audit_puv_page_boundaries.py` interpola solo la posición de páginas sin
  número impreso o con número duplicado (`376`, `416`, `419`) sin tocar el
  mapa; prueba nueva en `test_boundaries.py`.
- **Capa convertida del Libro II:** 687 variantes, 3 696 atestaciones,
  151 comentarios y 80 pendientes; 43 `call_id` sustituidos. El lector
  público regenerado en `publication/web/data/reader.json` incluye ya el
  aparato del Libro II (417 entradas PUA y 327 HIR); `test_web.py`
  actualizado. Cuota diaria tras la extracción: 5 953 212 tokens consumidos,
  4 046 788 restantes.

## [Sin versión de paquete] - 2026-12-30 - Interfaz multi-libro (mesa local y lector público) y dry-run PUV del Libro II

- **Mesa de trabajo local multi-libro:** nuevo selector de libro (`Libro I` /
  `Libro II`) alimentado por `GET /api/books`; rutas genéricas
  `/api/books/<n>/chapters[/<cap>]` y `/api/workbench/book<n>/...` (se mantienen
  las rutas `book1`). `workbench.py` acepta `book`, usa prefijos `IC-B02-...`,
  carga variantes/finos de `data/<tipo>/book-02/` y guarda eventos en
  `data/reviews/book-02/workbench_events.jsonl` de forma aislada del Libro I.
  `library.py` añade `list_books`, `list_book_chapters` y `get_book_chapter`
  y compone también el run OCR del Libro II (`20261230-book2-ocr-v1-06`).
  Actualizados `app.js` e `index.html`; pruebas nuevas en
  `test_review_ui.py` y `test_review_workbench.py`.
- **Lector público multi-libro:** `reader.py` construye ahora `books` con los
  libros con fragmentos disponibles (Libro I con su aparato y Libro II sin
  variantes PUV todavía), manteniendo las claves de nivel superior del Libro I
  por compatibilidad. `site.js`, `index.html` y `styles.css` incorporan selector
  de libro, hash `#lib-2/cap-N/version` y aviso de ausencia de aparato; sitio
  regenerado en `publication/web/` (incluido `data/reader.json`). Pruebas
  actualizadas en `test_web.py`.
- **Dry-run PUV del Libro II (sin API):** documentado en
  `docs/PUV_VARIANTS_PIPELINE.md` §7.1; 62 páginas primarias, 62 llamadas de
  segmentación planificadas, techo 438 241 tokens / $3.976482; estimación
  orientativa de ambas pasadas ~3,4 M tokens / ~$6.1; ninguna llamada real.

## [Sin versión de paquete] - 2026-12-30 - OCR completo del Libro II en streaming y fragmentos HIR↔PUA

- El run `20261230-book2-ocr-v1-06` (streaming SSE, concurrencia 6) completó
  **153/153 páginas** del Libro II (HIR 41, PUA 50, PUV 62), **0 fallos** y 0
  reintentos de ronda: 132 `needs_review`, 1 `completed` y 20 en caché;
  **1 952 453 tokens** y **$10.239908 USD** (límites `3 400 000` / `$25.50`).
  Limitaciones mecánicas: 48 páginas sin `lines` y 76 sin `punctuation.signs`.
- Pipeline local del Libro II (sin API): fragmentos HIR↔PUA
  (`--book 2`, run anterior) = 28 secciones HIR, 29 bloques de aparato HIR,
  331 fragmentos PUA, 28 emparejados, 31 PUA sin pareja y 0 HIR sin pareja;
  alineación fina = 28 secciones, 300 filas, 0 desajustes (similitud media
  0,9266). Manifiestos nuevos `manifests/fragments/book-02.json` y
  `book-02-fine.json`, todo `machine_prepared_pending_review`.
- Cuota diaria consumida hasta ese punto: 2 171 608 tokens (7 828 392
  restantes). Suite: **227 passed**.

## [Sin versión de paquete] - 2026-12-30 - Streaming SSE en el proveedor OpenAI

- `src/imitatio/api/openai_responses.py`: las peticiones a la Responses API usan
  ahora `stream: true` con `Accept: text/event-stream` y lectura incremental de
  eventos SSE; la respuesta final se toma de `response.completed` (con
  reconstrucción del texto desde deltas si hiciera falta). Esto evita mantener
  conexiones inactivas largas durante respuestas lentas, posible causa de los
  cortes `Remote end closed connection without response`.
- Configurable con `execution_policy.stream: true` en `config/models.yaml`;
  `OpenAIResponsesProvider(..., stream=True)` por defecto. Pruebas nuevas en
  `tests/unit/test_openai_provider.py`; el Libro II se relanzó en streaming
  (`20261230-book2-ocr-v1-06`).

## [Sin versión de paquete] - 2026-12-30 - Reintentos OCR con pausa y continuación tras fallos de página

- `src/imitatio/ocr/runner.py`: los errores de página ya no detienen el run
  completo. Las páginas fallidas se reintentan en rondas adicionales tras una
  pausa configurable; las que se recuperan sustituyen su registro de fallo y se
  limpia el error temporal. Un cortacircuitos detiene el run tras
  `max_consecutive_page_errors` fallos consecutivos para no insistir durante
  una caída de red. Nuevos campos de manifiesto `retry_policy` y
  `attempt_round` por página; estados finales `completed`,
  `completed_with_errors` o `stopped_on_error` (límites/cortacircuitos).
- Nuevas opciones CLI `ocr run --page-retries` y `--retry-pause-seconds`, con
  valores por defecto en `config/models.yaml` (`page_retries: 2`,
  `page_retry_pause_seconds: 30.0`, `max_consecutive_page_errors: 3`).
- Pruebas actualizadas y nuevas en `tests/unit/test_ocr_runner.py` para
  continuación tras fallos, reintento con pausa y cortacircuitos.

## [Sin versión de paquete] - 2026-12-30 - Hirsche como versión por defecto en el lector público

- La portada pública abre por defecto la versión **Hirsche** (el selector
  mantiene Puyol disponible y el hash `#cap-N/pua` sigue permitiendo enlazar
  Puyol). Actualizados `assets/site.js`, `assets/index.html` y el sitio
  regenerado en `publication/web/`; prueba actualizada en `test_web.py`.

## [Sin versión de paquete] - 2026-12-30 - Pipeline multi-libro y mapas de página de los Libros II–IV (sin API)

- **Generalización multi-libro (ADR-017).** Nuevo catálogo
  `src/imitatio/core/books.py` (Libros I–IV: capítulos 25/12/59/18, slugs
  `book-01`..`book-04`, prefijos `IC-B01`..`IC-B04`). Se generalizaron
  `alignment/segments.py`, `alignment/apparatus.py`,
  `extraction/variants.py`, `ocr/estimate.py` (`scope` `book1`..`book4`),
  `ocr/runner.py` y los scripts de fragmentos, alineación fina, conversión PUV
  y TEI con `--book` (por defecto 1). El Libro I conserva su comportamiento.
- **Auditoría/reproceso PUV por libro.** `audit_puv_page_boundaries.py` y
  `reprocess_puv_page_boundaries.py` aceptan `--book`, descubren los runs de
  segmentos del libro y filtran el mapa PUV; los criterios manuales Q-30 del
  Libro I solo se aplican al Libro I.
- **Mapas de página de los Libros II–IV.** Nuevo
  `scripts/build_books_page_maps.py`, que conserva el Libro I y añade HIR
  (282 páginas en II–IV), PUA (320) y PUV (514 páginas de rango, 296
  primarias y duplicados detectados) a `config/page-maps.yaml` y
  `manifests/page-maps/*.json`. Todos los capítulos 1..N de cada libro están
  presentes en los tres mapas; estado `machine_prepared_pending_review`,
  `human_reviewed: false`, con notas de revisión. No se hizo ninguna llamada a
  la API.
- **Hirsche en el lector público.** La versión de Hirsche respeta los cortes
  de línea originales del texto; cada línea se muestra como bloque y, si no
  cabe, la continuación se indenta con sangría francesa (móvil y escritorio).
  Pruebas nuevas en `tests/unit/test_books.py` y actualizadas en
  `tests/unit/test_web.py`; `uv run pytest -o addopts="" -q`: **222 passed**.

## [Sin versión de paquete] - 2026-12-30 - Nueva portada pública: lector minimalista Puyol / Hirsche en GitHub Pages

- **Portada rehecha (ADR-016).** `publication/web/index.html` deja de ser la
  página de estado y pasa a ser un lector minimalista de humanidades con solo:
  selector de versión **Puyol · Aronensis / Hirsche**, índice lateral de los
  25 capítulos, texto limpio en una columna central (≈ 1 tercio de pantalla),
  botón **Info** a la derecha (versiones, fuentes, testigos con descripciones
  breves y licencia) y aparato crítico en popover sobre las palabras o
  expresiones subrayadas. El popover es solo texto: no hay clic ni enlace para
  abrir PDFs. La carpeta `experimentos/` no se toca.
- **Datos públicos del lector.** Nuevo `src/imitatio/publication/reader.py` que
  construye `publication/web/data/reader.json` (25 capítulos por secciones,
  párrafos, marcas de variantes, aparato compacto con Kempensis primero en
  Puyol y Aronensis primero en Hirsche, y los 67 testigos). Como los derivados
  de `data/` están ignorados por Git, el JSON se versiona y `imitatio web
  build` lo regenera cuando hay datos locales o conserva el versionado en CI.
  Para Hirsche se usa el texto limpio de los fragmentos finos por sección y se
  retira el marcador OCR `⟨marca⟩` del texto público.
- **CSS/JS nuevos.** `styles.css` y `site.js` propios, sin fuentes ni recursos
  externos, con rejilla de tres columnas en escritorio, índice horizontal en
  pantallas estrechas, popover fijo recolocado dentro de la ventana y panel Info
  con filtro de testigos. Los títulos de capítulo se normalizan a caja de frase
  (solo mayúscula inicial, conservando nombres propios como *Christi*) tanto en
  la cabecera como en el índice, y la columna central se amplía hasta 44 rem
  extendiéndose hacia la derecha. Pruebas actualizadas en
  `tests/unit/test_web.py`. `uv run pytest -o addopts="" -q`: **219 passed**.

## [Sin versión de paquete] - 2026-12-30 - Edición de Puyol por secciones de corrido, sin paginación

- **Capítulo → secciones, de corrido (EDR-009 revisado).** La pestaña pasa a
  llamarse **Edición por secciones**. Ya no se divide el texto en páginas: cada
  capítulo se agrupa por sus secciones alineadas HIR↔PUA (`hir_sections` /
  `aligned_passage_id`) y cada sección se muestra entera en un único bloque
  continuo, con sus líneas numeradas de nuevo siguiendo el texto. El endpoint
  de edición devuelve `sections` (con `lines` y `marks`) y `entries` en lugar de
  `pages`, y el resumen cuenta secciones. Se conservan las variantes inline con
  popover, la leyenda de siglas con descripciones breves y el desplegable de
  aparato sin anclar. Pruebas actualizadas en
  `tests/unit/test_review_workbench.py`; `uv run pytest -o addopts="" -q`:
  **219 passed**.

## [Sin versión de paquete] - 2026-12-30 - Edición paginada de Puyol: variantes inline, popover y leyenda de siglas

- **Aparato inline sin desbordes (EDR-009 revisado).** La edición paginada de
  Puyol ya no muestra el aparato debajo de cada página: las palabras o
  expresiones con variantes aparecen subrayadas en el texto y, al pasar el
  cursor o pulsar, un popover fijo muestra su aparato crítico tradicional
  (`N. lema] lectura testigos; om. testigos | comentario`). El popover se
  recoloca dentro de la ventana, tiene ancho y altura máximos con scroll
  vertical interno y no provoca overflow horizontal. Pulsar una entrada del
  popover abre la variante y su página PUV en el visor derecho.
- **Marcas exactas en el backend.** `src/imitatio/review/edition.py` conserva
  los tramos de carácter de cada lema anclado (`marks`: `start`, `end`,
  `variant_ids` por línea), fusiona solapamientos y reparte por líneas los lemas
  que cruzan saltos de línea. Las variantes sin anclaje literal seguro siguen
  en un desplegable «Aparato sin anclar / revisar» cerrado por defecto.
- **Leyenda de siglas de testigos.** En el panel derecho, encima del PDF, panel
  desplegable y filtrable con todas las siglas del catálogo de Puyol (sigla,
  nombre abreviado y nombre editorial); Kempensis (`s2`) aparece destacado y
  primero. Altura máxima con scroll propio para no invadir ni desbordar el
  visor.
- **Descripciones breves de testigos en popover.** La leyenda de siglas de la
  derecha muestra ahora, al pasar el cursor o pulsar una entrada, un popover
  con la descripción breve del testigo, generada de forma determinista desde
  `config/witnesses.yaml` y las páginas introductorias de PUV: tipo de testigo,
  biblioteca, signatura, libros contenidos y orden, notas registradas y aviso de
  verificación pendiente. Los testigos sin descripción localizada lo indican
  expresamente; no se añaden siglos, materiales ni procedencias no observados.
  El catálogo local (`/api/workbench/book1/witnesses`) expone los campos
  estructurados y `brief_description`; pruebas actualizadas en
  `tests/unit/test_review_workbench.py`.
- **Resumen y vista estrecha.** El resumen indica cuántas marcas subrayadas hay
  y avisa si el servidor no devuelve marcas (servidor antiguo sin reiniciar).
  En pantallas estrechas la edición paginada ocupa el ancho completo y el texto
  ya no queda comprimido por el visor.
- **Pruebas actualizadas** en `tests/unit/test_review_workbench.py` (marcas
  exactas, lema que cruza líneas, endpoint y presencia de popover/leyenda en los
  assets). `uv run pytest -o addopts="" -q`: **219 passed**.

## [Sin versión de paquete] - 2026-12-30 - Edición paginada de Puyol con aparato crítico tradicional

- **Nueva vista «Edición paginada» (EDR-009).** Dentro de `imitatio review
  serve`, pestaña nueva que muestra de momento **Puyol · Aronensis** (selector
  con Hirsche indicado como próximamente). Recompone el texto efectivo de la
  capa local en páginas y líneas de ancho fijo, con **números de línea nuevos y
  correlativos** siguiendo el texto (no los impresos originales), y debajo de
  cada página el aparato crítico PUV en formato tradicional
  (`N. lema] lectura testigos; om. testigos | comentario`). Las entradas de
  título usan `Título.`; las lecturas base iguales al lema muestran solo sus
  testigos; las omisiones se escriben `om.`; las colectivas se conservan
  literales y la falta de testigos se marca `[sin testigo]` sin inventar siglas.
- **Testigo preferente en Puyol.** Cuando Kempensis (`W-KEMP`, sigla `s2`)
  consta entre los testigos explícitos de una lectura, se coloca en primer
  lugar; si no consta, no se añade. La regla análoga para Hirsche (`W-ARON`,
  `a1`) queda para la fase siguiente.
- **Anclaje trazable y bloque sin anclar.** Cada variante se ancla al número de
  línea donde aparece su lema en el versículo paginado; si el lema no se
  localiza literalmente, es ambiguo, está vacío o falta la referencia, la
  entrada pasa a «Aparato sin anclar / revisar» con su motivo, sin número de
  línea inventado. En el Libro I: 1 066 entradas, 830 ancladas (25 de título) y
  236 sin anclar.
- **Nuevo módulo y API.** `src/imitatio/review/edition.py`; endpoint
  `GET /api/workbench/book1/edition/<capítulo>?source=PUA`; la vista recalcula
  el estado efectivo con los eventos locales (texto, lema, lecturas y
  testigos), es de solo lectura y no toca originales. Al pulsar una entrada del
  aparato se abre su página PUV en el visor derecho. Estilos de impresión
  añadidos en `app.css`.
- **Pruebas nuevas** en `tests/unit/test_review_workbench.py` (paginación,
  formato del aparato, testigo preferente, omisión, colectivas, bloque sin
  anclar, recálculo con ediciones locales y endpoint HTTP).
  `uv run pytest -o addopts="" -q`: **219 passed**.

## [Sin versión de paquete] - 2026-12-30 - PUA limpio y resaltado fiable en PUA; limpieza de eventos antiguos

- **PUA editable limpio.** `_clean_pua_editable_text` quita en la mesa de
  trabajo los números de versículo/línea y marcas romanas de sección al inicio
  de cada línea de los fragmentos PUA (`1`, `²`, `II`, `VI²⁹`, `V21`, etc.) y
  los espacios extremos; el texto bruto original queda en `raw_text` y los
  archivos de `data/structured/` no se modifican. El texto de los versículos
  de Puyol que muestra la pestaña de variantes se limpia igualmente para su
  lectura.
- **Eventos locales antiguos.** Al reproducir la capa local se vuelve a limpiar
  el texto de HIR y PUA (`set_text` y pass final), de modo que eventos
  guardados antes de esta limpieza no reintroducen números de línea o marcas
  de sección (p. ej. el `5` que quedaba en HIR `IC-B01-C001-U001-F002`). No se
  borra ningún evento local.
- **Localización PUA robusta.** La capa de texto del PDF de PUA tiene OCR
  antiguo muy ruidoso; para PUA se localizan líneas visuales de la columna
  central y se emparejan por similitud de caracteres (con `ſ`/`f`→`s`), con
  respaldo al emparejamiento exacto. Mejora la cobertura del recuadro en
  fragmentos PUA (cobertura de líneas ~95 % en auditoría local).
- Pruebas nuevas/actualizadas en `tests/unit/test_locate.py` y
  `tests/unit/test_review_workbench.py`.
  `uv run pytest -o addopts="" -q`: **215 passed**.

## [Sin versión de paquete] - 2026-12-30 - Mejor localización del resaltado con s alta/f

- `src/imitatio/review/locate.py`: la normalización de tokens para localizar
  en la capa de texto del PDF trata `ſ` (U+017F) y `f` (forma en que la capa
  de texto de HIR representa a veces la s alta: `fequitur`, `ftudium`,
  `noftrum`…) como `s`, de forma simétrica también en mayúscula. Solo afecta a
  la comparación de localización; no modifica el texto visible ni los datos.
  Mejora la cobertura de coincidencias (p. ej. HIR C001-U001-F003 pasa de
  0,70 a 1,00 de tokens emparejados).
- Prueba actualizada en `tests/unit/test_locate.py`.
  `uv run pytest -o addopts="" -q`: **213 passed**.

## [Sin versión de paquete] - 2026-12-30 - HIR editable sin números de línea ni marcas de sección

- En la mesa de trabajo, la copia editable de Hirsche se limpia automáticamente
  (`_clean_hir_editable_text`): quita espacios/saltos de línea al inicio y al
  final de cada fragmento, números de línea de Hirsche al comienzo de línea
  (incluidas líneas que solo contienen el número) y el marcador romano de
  inicio de sección en el primer fragmento (`I.`, `35 II.`, `1.`, etc.).
  El texto limpio queda como `text`/`original_text` editable y el texto bruto
  original se conserva en `raw_text`; los archivos de `data/structured/` no se
  modifican.
- Pruebas actualizadas y nueva prueba de limpieza en
  `tests/unit/test_review_workbench.py`.
  `uv run pytest -o addopts="" -q`: **213 passed**.

## [Sin versión de paquete] - 2026-12-30 - Hirsche por sección y fragmento fino + resaltado discreto

- La mesa de trabajo divide Hirsche según la alineación fina HIR↔PUA (ADR-015):
  cabecera no editable por **sección** (`IC-B01-CNNN-UUU`) y, debajo, tarjetas
  editables por **fragmento fino** (`HIR:<fine_id>`), con su propia página,
  rol, orden y restauración. Si no hay alineación fina se mantiene la sección
  como fragmento único. La concatenación de los fragmentos reproduce
  exactamente el texto de la sección.
- El resaltado del visor usa ahora el fragmento fino de HIR: un único
  rectángulo discreto por fragmento y página (mismo criterio que Puyol y
  variantes). Para secciones sin alineación fina se conserva la agrupación
  aproximada por bloques de párrafo (`merge_paragraph_boxes`); si no hay
  coincidencia de texto se muestra la página completa.
- Pruebas nuevas en `tests/unit/test_review_workbench.py` y
  `tests/unit/test_locate.py`. `uv run pytest -o addopts="" -q`: **212 passed**.

## [Sin versión de paquete] - 2026-12-30 - Resaltado por área aproximada en Puyol y variantes

- En Puyol (PUA) y en las variantes (PUV), las cajas localizadas se unen en un
  único rectángulo envolvente del área aproximada (`merge_highlight_boxes`);
  HIR conserva las cajas por línea. El estilo del resaltado es más sutil:
  fondo tenue, borde fino de 1 px y sin halo.
- Prueba nueva de unión de cajas en `tests/unit/test_locate.py`.
  `uv run pytest -o addopts="" -q`: **210 passed**.

## [Sin versión de paquete] - 2026-12-30 - Resaltado y desplazamiento al PDF en la mesa de trabajo

- Nuevo módulo `src/imitatio/review/locate.py`: localiza fragmentos HIR/PUA y
  variantes PUV en la capa de texto con coordenadas de los PDFs originales
  (PyMuPDF), comparando tokens normalizados solo para localización y
  devolviendo cajas normalizadas 0..1. Si no hay coincidencia suficiente o no
  hay capa de texto, devuelve lista vacía sin inventar coordenadas.
- `src/imitatio/review/workbench.py`: cada `page_link` de fragmentos HIR/PUA y
  variantes puede incluir `highlights`; las variantes usan el intervalo OCR del
  localizador (`char_start`/`char_end`) y los fragmentos su texto original, con
  indicio vertical para desambiguar coincidencias breves y caché de página y
  resultado. Cálculo local, sin API.
- Interfaz (`index.html`, `app.css`, `app.js`): escenario `viewer-stage` con
  capa de resaltado superpuesta a la imagen; al seleccionar un elemento se
  resaltan las cajas localizadas y el visor se desplaza hasta la zona; el zoom
  mantiene alineado el resaltado. MSK sigue teniendo su propio visor sin
  resaltado; si no hay cajas se conserva el comportamiento de página completa.
- Pruebas nuevas en `tests/unit/test_locate.py` y
  `tests/unit/test_review_workbench.py`; ADR-011 actualizada.
  `uv run pytest -o addopts="" -q`: **209 passed**.

## [Sin versión de paquete] - 2026-12-30 - Variantes PUV agrupadas por versículo de Puyol (EDR-008)

- Nueva capa de referencia de aparato (`src/imitatio/alignment/apparatus.py`,
  EDR-008): capítulo por encabezado `CAP.` y posición en página (con páginas
  mixtas), orden por página impresa/segmento, título y versículo de Puyol por
  marcador numérico/`—`/`Titre)` y anclaje a `passage_id`; los fragmentos PUA
  se cortan también por marcadores pegados (`VI²⁹`, `V21`, `III¹⁰`) y los
  números ausentes/no monótonos se marcan como inferidos. Campo opcional
  `apparatus_reference` en `schemas/variant.schema.json` y nota de trazabilidad
  en cada variante; los comentarios/ejemplos de traducción ya no generan
  variantes por lecturas de omisión.
- `scripts/convert_puv_variants.py --all` reconvierte los ocho runs del Libro I
  sin API con el contexto global: capa vigente **1 066 variantes, 2 860
  lecturas, 7 951 atestaciones, 388 comentarios y 11 pendientes** (antes
  887 / 2 397 / 6 551 / 388 / 204). En el cap. 24 se recuperan la variante de
  título (`Titre)`) y la variante `1)` `omnibus rebus respice`; el versículo 1
  agrupa `omnibus rebus respice`, `judicem stabis` y `muneribus non placatur`
  y `omnia mala tua scienti` pasa al versículo 2. Auditoría cruzada EDR-007
  regenerada: 323 casos cubiertos por PUV activo, 0 candidatos pendientes,
  210 no reportados y 20 mecánicos; hipótesis `partial_not_confirmed`.
- Mesa de trabajo: la pestaña **Variantes PUV** muestra título y versículos de
  Puyol (texto no editable) con las variantes de cada versículo debajo; el
  número `v.` de los fragmentos PUA es editable (`set_verse`, con indicación
  «inferido» si procede) y los versículos sin texto PUA se marcan como no
  localizados. Ayuda actualizada.
- Pruebas nuevas en `tests/unit/test_apparatus.py`,
  `tests/unit/test_variant_conversion.py` y
  `tests/unit/test_review_workbench.py` (grupos, número editable,
  restauración, referencia contextual y títulos).
  `uv run pytest -o addopts="" -q`: **205 passed**.

## [Sin versión de paquete] - 2026-12-30 - Mesa de trabajo: scroll estable al escribir y visor reiniciado

- Corregido el salto al escribir en un fragmento/nota: `autoGrow` ya no
  colapsa temporalmente la altura del textarea en cada pulsación ni deja su
  `scrollTop` desplazado; la línea del cursor permanece en su sitio y la lista
  no se mueve.
- Al cambiar de fragmento, de página PDF o de página MSK, el visor reinicia su
  desplazamiento arriba (`scrollTop`/`scrollLeft` a 0) en lugar de conservar el
  scroll de la página anterior.

## [Sin versión de paquete] - 2026-12-30 - Mesa de trabajo: dividir fragmentos

- Nuevo botón **Dividir aquí** en cada fragmento/nota de la mesa de trabajo:
  parte el texto en la posición del cursor en dos fragmentos locales; el
  segundo aparece justo debajo con ID derivado estable (`...~S01`), el mismo
  visor y rol editable (por ejemplo para separar un número de página del texto
  principal). «Restaurar» en cualquiera de las dos partes deshace la división y
  recupera el fragmento original. Nuevo evento local `split` con validación de
  punto de división; los originales no se modifican.
- `src/imitatio/review/workbench.py`: aplicación secuencial de eventos para
  soportar división y restaurar la división; validación sobre el estado
  efectivo (reordenaciones con fragmentos derivados incluidos).
- Pruebas nuevas en `tests/unit/test_review_workbench.py` (división, rol de la
  parte derivada, restauración y puntos inválidos).
  `uv run pytest -o addopts="" -q`: **198 passed**.

## [Sin versión de paquete] - 2026-12-30 - Mesa de trabajo: testigos de variantes y página al editar

- Al enfocar o editar cualquier campo de una variante PUV se carga su página
  PUV correspondiente en el visor derecho (zoom y arrastre).
- Edición de **testigos explícitos por lectura**: cada testigo aparece como
  etiqueta con botón × y selector «+ testigo…» con el catálogo de 67 testigos
  de Puyol; las expresiones colectivas se muestran aparte sin expandir. Nuevo
  evento local `set_witnesses` y endpoint `GET /api/workbench/book1/witnesses`;
  las atestaciones originales no se modifican y el cambio se restaura con
  «Restaurar».
- Ayuda de la mesa de trabajo: borrar números de línea o sección en el texto
  editable es seguro (solo afecta a la capa local; no cambia identificadores,
  concordancia ni originales).
- Pruebas nuevas en `tests/unit/test_review_workbench.py` para catálogo de
  testigos, `set_witnesses`, validación de testigos desconocidos/duplicados y
  restauración. `uv run pytest -o addopts="" -q`: **197 passed**.

## [Sin versión de paquete] - 2026-12-30 - Mesa de trabajo local editable (ADR-011)

- Reorganización de la interfaz local `imitatio review serve` en dos paneles:
  - izquierda: selector de capítulo, pestañas **Hirsche**, **Puyol ·
    Aronensis**, **Variantes PUV** y **Notas**; tarjetas con texto editable,
    rol (`main_text`, `note`, `page_number`, `heading`, `other`, `excluded`),
    orden ↑/↓, restauración y filtro «Mostrar solo texto principal».
  - derecha: página del PDF del fragmento seleccionado (pestañas si ocupa
    varias), zoom, arrastre y botón **MSK** con zoom y navegación por página y
    por capítulo del Libro I.
- Nueva capa local append-only en `data/reviews/book-01/workbench_events.jsonl`
  (ignorada por Git): ediciones de texto, roles, lema/lecturas y estado de
  revisión de variantes, orden y restauración. Los artefactos originales no se
  modifican. Nuevo `src/imitatio/review/workbench.py` con
  `build_workbench_chapter`, `record_workbench_event` y
  `list_workbench_events`.
- Servidor local: nuevos endpoints `GET /api/workbench/book1/chapters/<n>`,
  `POST /api/workbench/book1/events` (con validación) y
  `GET /api/workbench/book1/events?chapter=<n>`; se conservan los endpoints de
  lectura anteriores. `server.py` incorpora `do_POST`.
- Activos de la interfaz renovados (`assets/index.html`, `app.css`, `app.js`):
  visor con zoom/arrastre para página y MSK, edición y guardado en la capa
  local con aviso de estado. Limitación conocida: se muestra la página
  completa, no un recorte automático del fragmento, porque los artefactos OCR
  actuales no guardan coordenadas de línea/fragmento.
- Documentación: ADR-011 actualizado (mesa de trabajo editable), `DECISIONS.md`,
  `STATUS.md` y `ROADMAP.md`.
- Pruebas nuevas `tests/unit/test_review_workbench.py` (capítulo base, eventos,
  restauración, validación, API HTTP y originales intactos); actualizadas las
  aserciones de activos en `tests/unit/test_review_ui.py`.
  `uv run pytest -o addopts="" -q`: **196 passed**.

## [Sin versión de paquete] - 2026-12-29 - Experimento «Hirsche en verso» (variantes al margen)

- Nueva página experimental minimalista y autocontenida
  `publication/web/experimentos/hirsche-verso.html`: HIR del Libro I en líneas
  contadas por capítulo (1…N) y agrupadas en 64 estancias, con los números de
  línea impresos de Hirsche separados del cuerpo (`data-printed-line`). Margen
  izquierdo con **536 notas de Aronensis** (diferencias de palabras frente al
  texto continuo PUA) y **190 notas de De Advocatis** (lecturas del aparato PUV
  con atribución explícita a `W-ADV`/c1; 55 con anclaje aproximado; las
  ediciones ADG/ADP no se usan, Q-01). No incluye pendientes de PUV ni edita la
  puntuación o las marcas de Hirsche; todo es borrador mecánico sin revisión
  humana.
- Nuevos `src/imitatio/publication/book1_verse.py` y
  `scripts/build_book1_minimal_experiment.py` (sin API ni coste; 25 capítulos,
  64 estancias, 1 506 líneas). Tarjeta añadida al índice
  `publication/web/experimentos/index.html`.
- Pruebas nuevas `tests/unit/test_book1_verse.py` (líneas/numeración impresa,
  notas de Aronensis y Advocatis, renderizado y escapado).
  `uv run pytest -o addopts="" -q`: **193 passed**.

## [Sin versión de paquete] - 2026-12-29 - Auditoría cruzada HIR↔PUA + variantes PUV del Libro I

- Nuevo `src/imitatio/validation/cross_audit.py` y
  `scripts/validate_book1_cross_audit.py` (sin API ni coste): alineación por
  capítulo de tokens normalizados solo para comparación (N1/N2 mínimo, sin
  puntuación, cifras, superíndices, `⟨marca⟩` ni ruido estructural; guiones
  unidos) y contraste de cada lado no vacío de una diferencia con lemas/bases y
  lecturas de las variantes PUV activas del mismo `passage_id` (superposición
  Q-30 aplicada), exigiendo lectura exacta o al menos un token de contexto
  adyacente. Las entradas pendientes se buscan como candidatos y los
  comentarios como mención documental separada.
- Informe versionado `manifests/audits/book-01-hir-pua-puv-cross-audit.json`
  (estado `machine_audit_needs_review`, `human_reviewed: false`): **556 casos**
  en 25 capítulos y 64 secciones:
  **265** cubiertos por PUV activo (**58** ambos lados, **122** solo HIR, **85**
  solo PUA; lectura HIR respaldada en 180 casos y PUA en 143; niveles 28
  `exact_reading`, 216 `context`, 79 `context_one`), **57** candidatos en
  entradas pendientes sin mapeo, **3** menciones en comentarios, **211** no
  reportadas (153 con `surface_near`), **20** mecánicas (17 `ocr_join_split`,
  2 `pua_duplicate_fragment`, 1 `paratext`). Ruido excluido solo para
  comparación: 1 marcador romano HIR, 36 PUA, 34 letras de nota OCR PUA y 1
  encabezado corrido PUA. La hipótesis «HIR = PUA + variantes PUV» queda en
  **`partial_not_confirmed`**; todos los casos quedan `needs_review`.
- Nuevo `docs/decisions/EDR-007-cross-audit-hir-pua-puv.md`; actualizados
  `DECISIONS.md`, `STATUS.md` (pruebas 191), `ROADMAP.md`,
  `OPEN_QUESTIONS.md` (Q-30), `docs/PUV_VARIANTS_PIPELINE.md` (§6) y
  `CHANGELOG.md`.
- Pruebas nuevas `tests/unit/test_cross_audit.py` (tokenización/normalización,
  coincidencias con contexto y lectura exacta, comentarios conservadores y
  auditoría sintética de extremo a extremo). `uv run pytest -o addopts="" -q`:
  **191 passed**.

## [Sin versión de paquete] - 2026-12-29 - Corrección Q-30 de fronteras de página de PUV

- Nuevo `src/imitatio/extraction/boundaries.py` (clasificación y unión de
  componentes con reglas EDR-005) y `scripts/audit_puv_page_boundaries.py`:
  auditoría de las **109 fronteras** entre las 110 páginas primarias del
  aparato del Libro I, ordenadas por página impresa. Resultado
  `manifests/audits/puv-book1-page-boundaries.json`: **39 `reprocess`**,
  **1 `unresolved_missing_scan_pages`** (PDF 278→280, falta el impreso 131),
  **1 `separate_entries`** (PDF 357→358, `Explicit liber primus`),
  **68 `not_split`**, 0 ambiguas/páginas sin segmentos. Se registra la anomalía
  de orden del escaneo (PDF 279/impreso 133 precede al PDF 280/impreso 132) y
  se corrigen las notas de `config/page-maps.yaml` y
  `manifests/page-maps/PUV.json`.
- Nuevo `scripts/reprocess_puv_page_boundaries.py` (dry-run por defecto,
  `--real` con autorización, caché, cupo y topes) y run real
  `puv-boundary-corrections-20261229-01` (dos pasadas, prompt v3,
  `--max-tokens 400000 --max-usd 3.00 --concurrency 6`, autorización marco):
  **39/39 llamadas `completed`**, 0 errores de esquema, **185 755 tokens**
  (entrada 150 664, salida 35 091, caché 117 828) y **$0.510330 USD**.
  Unidades compuestas especiales: 235→236 (S011+S012+S001) y 289→290
  (S016+S001), con criterio de auditoría documentado (no revisión humana).
- `src/imitatio/extraction/variants.py`: nuevo `convert_boundary_run` (convierte
  la capa de corrección con trazabilidad de ambas páginas en `notes` y
  manifiesto de superposición) y `load_converted_variants` (omite variantes,
  atestaciones, comentarios y pendientes originales de los `call_id`
  sustituidos). `scripts/convert_puv_variants.py` detecta runs de fronteras;
  `scripts/build_book1_web.py` usa el cargador con superposición y muestra
  notas/pendientes de doble página.
- Overlay convertido en
  `data/variants/book-01/puv-boundary-corrections-20261229-01/`: **79
  `call_id` originales sustituidos** (sin duplicados) por **15 variantes,
  70 lecturas, 225 atestaciones y 25 comentarios** corregidos, más **8
  pendientes** sin mapeo y **1 pendiente explícito** `page_boundary_unresolved`
  (278→280). Todos `needs_review`; artefactos originales intactos.
- Total vigente del Libro I tras superposición: **887 variantes, 2 397
  lecturas, 6 551 atestaciones, 388 comentarios y 204 pendientes** (antes de
  Q-30: 889 / 2 364 / 6 431 / 411 / 216). `publication/web/experimentos/libro-i.html`
  regenerada; `uv run imitatio web build` actualizado.
- `docs/decisions/EDR-006-puv-page-boundaries.md`, `DECISIONS.md`,
  `OPEN_QUESTIONS.md` (Q-30 mitigada, revisión humana pendiente),
  `docs/PUV_VARIANTS_PIPELINE.md`, `COSTS.md` (§4.10 y totales del día),
  `STATUS.md` y `ROADMAP.md` actualizados. Cupo 2026-12-29: **6 239 475
  tokens**, **$11.722050 USD**, restante **3 760 525**; acumulado local
  **11 396 527 tokens** y **$39.060928 USD**.
- Pruebas nuevas: `tests/unit/test_boundaries.py` (clasificación, unión,
  orden impreso/anomalía de escaneo, marcadores) y ampliación de
  `tests/unit/test_variant_conversion.py` (`convert_boundary_run`, overlay y
  supersesión). `uv run pytest -o addopts="" -q`: **187 passed**.

## [Sin versión de paquete] - 2026-12-29 - Variantes PUV del Libro I completo y web regenerada

- Extracción de las 102 páginas primarias restantes del aparato de PUV del
  Libro I en cinco lotes `puv-book1-variants-20261229-b1`…`b5` (dos pasadas v3,
  `--concurrency 6`, autorización marco): 1 449 llamadas, 0 fallos, 0 errores
  de esquema, **5 544 916 tokens** y **$10.100151 USD**.
- Conversión mecánica acumulada: **857 variantes, 2 266 lecturas, 6 105
  atestaciones, 367 comentarios y 203 pendientes** (todos `needs_review`). Con
  el capítulo 1, el Libro I completo suma **889 variantes, 2 364 lecturas,
  6 431 atestaciones, 411 comentarios y 216 pendientes** en 25 capítulos.
- `publication/web/experimentos/libro-i.html`: regenerada con las 889 variantes
  a la altura de su fragmento; `imitatio web build` actualizado. Sin revisión
  humana; pendiente auditoría Q-30.
- `COSTS.md`, `STATUS.md`: totales del día 2026-12-29 (6 053 720 tokens /
  $11.211720; cupo restante 3 946 280) y acumulados.
- Pruebas: `uv run pytest` → **176 passed**.

## [Sin versión de paquete] - 2026-12-29 - Capítulos del Libro I acotados en MSK y selector en el visor

- `corpus/manuscripts/MSK/foliation.yaml`: los 25 inicios de capítulo del
  Libro I identificados visualmente (inicial decorada/rúbrica/incipit) con
  página PDF, fracción vertical y línea aproximada, todos `pending_review`.
  Libro I = PDF 31–72; Libro II comienza en PDF 73. Páginas con dos capítulos:
  PDF 36 (caps. 4 y 5) y PDF 39 (caps. 8 y 9).
- `review/library.py`, `review/assets/*`: `/api/msk` incluye los capítulos;
  el visor añade selector «Ir a capítulo…» y muestra en cada página los
  capítulos que empiezan, con posición aproximada, incipit y estado.
- `corpus/manuscripts/MSK/README.md`, `STATUS.md`, `ROADMAP.md`: actualizados.
- Pruebas: `uv run pytest` → **176 passed**.

## [Sin versión de paquete] - 2026-12-29 - Offset inicial MSK y visor local del manuscrito

- `corpus/manuscripts/MSK/foliation.yaml`, `metadata.yaml` y `README.md`:
  offset inicial identificado por inspección visual: PDF 30 = índice
  manuscrito; PDF 31 = Libro I, cap. I (`Incipit liber primus… Qui sequitur
  me…`); texto hasta PDF 260; PDF 261–267 en blanco; PDF 268–270
  cubierta/cierre. Foliación y correlación fina pendientes; sin OCR ni
  colación automática (Q-09, Q-14, Q-18, Q-22).
- `review/library.py`, `review/server.py`, `review/assets/`: visor local MSK
  (`/api/msk`, `/media/msk/<n>`) con navegación por página PDF y renderizado
  bajo demanda del PDF original; panel «Manuscrito (MSK)» operativo en
  `imitatio review serve`. No se publica el facsímil en la web pública.
- `tests/unit/test_review_ui.py` y `test_corpus_metadata.py`; `uv run pytest`:
  **176 passed**.

## [Sin versión de paquete] - 2026-12-29 - Documentado el riesgo de fronteras de página (Q-30) y el pipeline extrapolable

- `OPEN_QUESTIONS.md`: nueva **Q-30** sobre unidades de PUV que cruzan
  páginas; ejemplos comprobados en PDF 158→159, 160→161 y 163→164; mitigación
  propuesta de auditoría y reproceso con contexto de ambas páginas.
- `docs/PUV_VARIANTS_PIPELINE.md`: guía operativa del pipeline completo
  (mapas, OCR, catálogo de siglas, dos pasadas v3, concurrencia 6, topes,
  conversión, publicación) con extrapolación a los Libros II–IV y lista de
  comprobaciones.
- `docs/experiments/2026-12-29-capitulo1-variantes-puv.md`: añadido el
  hallazgo de fronteras de página.
- `scripts/extract_puv_variants_two_pass.py`: soporte de `--concurrency 1-8`
  con reserva de cupo/presupuesto y registro concurrente seguro.
- `STATUS.md` y `ROADMAP.md`: registrado Q-30 como pendiente antes de cerrar
  las variantes del Libro I.

## [Sin versión de paquete] - 2026-12-29 - Variantes PUV visibles en la comparativa web

- `scripts/build_book1_web.py` carga los directorios convertidos de
  `data/variants/book-01/`, asigna cada variante a su fila fina (por marcador
  local o lema) y añade las pendientes al capítulo.
- `src/imitatio/publication/book1_page.py` y
  `publication/web/experimentos/libro-i.html`: las 32 variantes del capítulo 1
  se muestran a la altura de su fragmento, con lema, lecturas, tipo, siglas o
  colectivas y comentarios desplegables; las 13 pendientes van en un
  desplegable final. Actualizada la tarjeta del índice de experimentos.
- `tests/unit/test_book1_page.py`: prueba de renderizado de variantes por fila
  y pendientes; `uv run pytest`: **175 passed**.

## [Sin versión de paquete] - 2026-12-29 - Conversión de variantes PUV y capítulo 1 completo

- Nuevo `src/imitatio/extraction/variants.py` y `scripts/convert_puv_variants.py`:
  conversión de las salidas de dos pasadas a `variant`/`attestation`/
  `commentary` validados contra los esquemas definitivos; resolución de siglas
  contra `config/witnesses.yaml`, colectivas literales, omisiones, comentarios
  separados, mapeo de lema/marcador local a `passage_id` HIR y pendientes sin
  inventar `passage_id`.
- `schemas/attestation.schema.json`: patrón de `witness_id` corregido a
  `^W-[A-Z0-9]+$` para los IDs reales del catálogo (`W-AVEN1`, etc.).
- Run `puv-chapter1-variants-20261229-01` (dos pasadas v3 sobre PDF 156, 157,
  159, 161, 162, 163): 239 850 tokens / $0,500902; convertido en 21 variantes,
  73 lecturas, 236 atestaciones, 28 comentarios y 11 pendientes. Con el run
  `puv-variants-2pass-20261229-03` completado el capítulo 1 (8 páginas PUV):
  32 variantes, 98 lecturas, 326 atestaciones, 44 comentarios, 13 pendientes.
- Informe `docs/experiments/2026-12-29-capitulo1-variantes-puv.md`; consumo
  acumulado del día en `COSTS.md` (508 804 tokens / $1,111569; cupo restante
  9 491 196).
- Pruebas `tests/unit/test_variant_conversion.py`; `uv run pytest`:
  **174 passed**.

## [Sin versión de paquete] - 2026-12-29 - Alineación fina HIR↔PUA y comparativa web por secciones

- `src/imitatio/alignment/fine.py` y `scripts/build_book1_fine_alignment.py`:
  proyección mecánica de las divisiones PUA sobre el texto literal de HIR dentro
  de cada sección (64 secciones, 534 filas finas, 0 desajustes de concatenación,
  1 fila sin HIR por probable duplicado OCR, similitud media 0,9294); salida en
  `data/structured/book-01/fine/` y resumen en
  `manifests/fragments/book-01-fine.json` (ADR-015).
- `src/imitatio/alignment/segments.py`: excluidos encabezados de página de PUA
  que se colaban como versos (p. ej. `60 DE IMITATIONE CHRISTI`); PUA pasa de
  538 a 534 fragmentos; títulos HIR de varias líneas recuperados.
- Comparativa web `publication/web/experimentos/libro-i.html`: estructura
  capítulo → sección HIR → filas finas HIR/PUA; actualizada tarjeta del índice
  de experimentos.
- Pruebas nuevas `tests/unit/test_fine_alignment.py` y de comparativa fina;
  `uv run pytest`: **170 passed**.

## [Sin versión de paquete] - 2026-12-29 - Experimentos de extracción de variantes de PUV (una y dos pasadas)

- Nuevo experimento de una pasada:
  `scripts/extract_puv_variants_experiment.py`,
  `prompts/extraction/puyol-apparatus-chunk-v1.md` y
  `schemas/puv-apparatus-chunk.schema.json`.
- Nuevo experimento de dos pasadas:
  `scripts/extract_puv_variants_two_pass.py`,
  `prompts/extraction/puyol-segments-v1.md`,
  `prompts/extraction/puyol-segments-v2.md`,
  `prompts/extraction/puyol-variant-unit-v1.md`,
  `prompts/extraction/puyol-variant-unit-v2.md`,
  `prompts/extraction/puyol-variant-unit-v3.md`,
  `schemas/puv-segments.schema.json` y
  `schemas/puv-variant-unit.schema.json`.
- Cuatro runs reales sobre PDF 158 y 160 (`puv-variants-exp-20261229-01`,
  `puv-variants-2pass-20261229-01/-02/-03`): 268 954 tokens y $0,610667;
  dos pasadas v3 con 0 errores de esquema, 0 siglas desconocidas, 0 citas no
  localizables y 34 lecturas; informe en
  `docs/experiments/2026-12-29-extraccion-variantes-puv.md`; consumo en
  `COSTS.md`.
- `tests/unit/test_prompts_schemas.py`: incluye los nuevos prompts y esquemas;
  `test_quota.py` deja de depender del consumo real del día en el libro de
  gasto; `uv run pytest`: **166 passed**.

## [Sin versión de paquete] - 2026-12-29 - Página web experimental del Libro I a dos columnas

- `src/imitatio/publication/book1_page.py` y `scripts/build_book1_web.py`:
  generan `publication/web/experimentos/libro-i.html` (25 capítulos, 64
  fragmentos HIR, 538 versículos PUA, 110 páginas de aparato PUV en OCR bruto),
  con dos columnas HIR/PUA por fragmento, navegación por capítulos, aparato
  crítico HIR separado y desplegables de PUV; todo marcado como borrador
  mecánico sin revisión humana.
- `publication/web/experimentos/index.html`: tarjeta de la nueva página;
  `web.py`: enlace desde la portada a la lectura experimental del Libro I.
- `tests/unit/test_book1_page.py` y `test_web.py`; `uv run pytest`:
  **157 passed**.

## [Sin versión de paquete] - 2026-12-29 - Interfaz local con páginas y fragmentos del Libro I

- `review/library.py`: runs por defecto con `20261228-book1-ocr-v1-01` y
  funciones `list_book1_chapters` / `get_book1_chapter` para leer
  `data/structured/book-01/` (HIR `IC-B01-CNNN-UUU`, versículos PUA,
  concordancia, imágenes asociadas y aparato crítico HIR).
- `review/server.py`: nuevos endpoints `/api/book1/chapters` y
  `/api/book1/chapters/<n>`.
- `review/assets/{index.html,app.js,app.css}`: panel «Fragmentos HIR↔PUA»,
  vista comparada con imagen HIR, imagen PUA y textos concordados, botones para
  abrir la página HIR/PUA en el visor de páginas; actualización al nuevo
  encabezado del Libro I.
- `tests/unit/test_review_ui.py`: prueba de biblioteca/API de fragmentos del
  Libro I; `uv run pytest`: **155 passed**.

## [Sin versión de paquete] - 2026-12-29 - Segmentación provisional y concordancia HIR↔PUA

- `src/imitatio/alignment/segments.py`: parseo HIR por secciones romanas con
  separación del aparato crítico y atribución de la cola previa a `Cap. X.` al
  capítulo anterior; parseo PUA por versículos visibles; alineación dinámica
  Dice de tokens normalizados para comparación.
- `scripts/build_book1_fragments.py`: 64 fragmentos HIR
  `IC-B01-CNNN-UUU` validados contra `schemas/passage.schema.json`, 63 bloques
  de aparato HIR, 538 fragmentos PUA, 64 emparejamientos `one_to_many`, 0 sin
  pareja (similitud 0,844–1,00). Salida detallada en
  `data/structured/book-01/` (ignorada por Git); resumen en
  `manifests/fragments/book-01.json`.
- `docs/decisions/ADR-014-fragment-segmentation.md`; pruebas
  `tests/unit/test_segments.py`; `uv run pytest`: **154 passed**.

## [Sin versión de paquete] - 2026-12-29 - OCR del Libro I completado y TEI exportado

- Run `20261228-book1-ocr-v1-01` completado: 278 páginas (HIR 79, PUA 89,
  PUV 110), 0 fallos, 3 892 960 tokens y $20,848539 USD; 275 `needs_review`
  y 3 `completed` (todas pendientes de revisión humana). Registrado en
  `COSTS.md`.
- Corregidos los mapas de página: PUA asignaba capítulos 152/153 por un
  intercambio de variables en `_pua_pages`; PUV no detectaba los encabezados
  `CAP.` por falta de `import json` (el `except` silencioso caía al texto del
  PDF). Ambos mapas cubren ahora los capítulos 1–25 (HIR 79, PUA 89, PUV 110
  páginas de texto/aparato).
- `scripts/export_book1_tei.py`: añade el aparato del título del libro
  (PUV PDF 156–157) al inicio del capítulo 1 como `p type="book_title_apparatus"`.
  Exportación del run: HIR 25 capítulos / 79 páginas, PUA 25 / 100 partes de
  página, PUV 25 / 132 partes de página; 0 errores de validación.
- `uv run pytest`: **148 passed**.

## [Sin versión de paquete] - 2026-12-28 - Libro I: mapas, render, TEI mínimo y ámbito OCR

- `scripts/build_book1_page_maps.py` amplía `config/page-maps.yaml` y
  `manifests/page-maps/`: HIR 82 pp. mapeadas (Libro I PDF 56–137, texto
  58–136), PUA 92 (PDF 71–162, texto 73–161), PUV 145 (Libro I: 110 primarios
  PDF 156–358; duplicados excluidos; falta p. impresa 131 en el ejemplar).
  Capítulos PUA/HIR asignados; PUV nuevos preliminares; todo
  `machine_prepared_pending_review`.
- Renderizadas a 300 ppp las páginas del Libro I: HIR 56–137, PUA 71–162 y los
  110 primarios PUV (más introducción ya existente).
- `ocr/estimate.py`, `ocr/runner.py`, `cli/main.py`: ámbito `--scope pilot|book1`
  (por defecto pilot). Estimación book1: 278 páginas, techo 6 084 553 tokens /
  $45.529106.
- Exportador `scripts/export_book1_tei.py` (por fuente y capítulo, salida
  `exports/book-01/tei/<fuente>/chapter-NNN.xml`; probado con el run piloto:
  0 errores de validación del subconjunto).
- TEI mínimo: `docs/decisions/ADR-013-tei-subset.md`,
  `schemas/tei-imitatio.rng`, `publication/tei.py` (validador estructural +
  constructor por capítulo) y `tests/unit/test_tei_subset.py`; cubre título,
  subtítulo, argumento, marcas rítmicas múltiples, `<lb/>`, `<pb/>`, capítulos,
  notas, abreviaturas, incertidumbre y aparato.
- Lanzado en segundo plano el OCR del Libro I `20261228-book1-ocr-v1-01`
  (`--scope book1 --concurrency 6 --max-tokens 6100000 --max-usd 46.00`).
- `uv run pytest`: **148 passed**.

## [Sin versión de paquete] - 2026-12-28 - Siglas de PUV: OCR de introducción y catálogo de testigos

- Rendercidas a 300 ppp las páginas introductorias de PUV PDF 43–45, 66–69 y
  103–104; OCR con prompt/schema `puv-intro-sigles-v1` (run
  `puv-intro-sigles-20261228-02`): 8 páginas, 51 348 tokens, $0.237686, 0
  errores de esquema (más 5 078 tokens del intento fallido por serialización
  de fecha, corregido).
- `scripts/build_puv_witness_catalog.py` genera `config/witnesses.yaml` con
  **67 testigos y 68 siglas** de Puyol (antes 14): `puyol_siglum`/`puyol_sigla`,
  nombres, bibliotecas, signaturas, secuencia de libros, `contains_book_i`,
  `witness_kind`, alias `p1`/`u1` → `W-AVEN2`, discrepancias `Flor. c2`/`e2`,
  `Pari. 1 q1`/`q2 Paris. 1`, `Bellovac. g3`; todo `pending_verification`.
- `docs/decisions/ADR-012-puyol-witness-encoding.md`: codificación de testigos
  y variantes (atestación explícita/colectiva/excepción, siglum literal,
  `siglum_system: puyol_1898`, presencia, no expandir `ceteri`, no confundir
  silencio con acuerdo). `manifests/witnesses/witnesses.json` regenerado.
- Pruebas nuevas `tests/unit/test_puv_witnesses.py`; `test_web` actualizado a
  67 testigos; `uv run pytest`: **145 passed**. `imitatio web build` y sitio
  actualizados.
- Acumulado local: 1 264 092 tokens (12,641 % del cupo; restante 8 735 908) y
  $6.490339 USD.

## [Sin versión de paquete] - 2026-12-28 - Prototipo de interfaz local de revisión (escritorio)

- `src/imitatio/review/library.py`: carga local de la composición HIR v3.1 +
  PUA/PUV v3, lista de páginas, detalle, fragmentos provisionales (bloques de
  lectura y unidades numeradas PUA), imágenes de página y aviso de manuscrito no
  disponible.
- `src/imitatio/review/server.py` + `assets/{index.html,app.css,app.js}`:
  servidor HTTP local de solo lectura con Python estándar; API `/api/pages`,
  `/api/page/...`, `/media/page/...`; interfaz con navegador de páginas, imagen
  del PDF original con zoom, fragmentos seleccionables, texto diplomático y
  detalles plegables, notas y panel reservado para MSK.
- `src/imitatio/cli/main.py`: `imitatio review serve [--host --port
  --no-browser --run-id ...]`.
- `tests/unit/test_review_ui.py`: pruebas de composición, fragmentos, API y
  servidor HTTP (sin API de pago). `uv run pytest`: **143 passed**.
- Documentación: ADR-011, README y STATUS.
- **Pendiente:** pipeline de Libro I (mapas de página, OCR completo, TEI por
  capítulo, fragmentos numerados y concordancia), extracción de variantes PUV y
  colación; la interfaz es el punto de partida para revisar todo eso.

## [Sin versión de paquete] - 2026-12-28 - Página de experimentos más clara y compuesta

- `scripts/build_ocr_experiment.py`: genera la página experimental combinando
  runs (por defecto `20261228-pilot-v3-pass2-01` + `20261228-hir-v31-textonly-01`,
  de modo que HIR usa v3.1 con corchetes corregidos y PUA/PUV usan v3). Presenta
  primero la lectura derivada, deja el texto diplomático y los detalles técnicos
  en desplegables, separa notas al margen/a pie, añade guía de lectura y
  reduce la exposición de run IDs y nombres de archivo.
- `publication/web/experimentos/index.html` y `experimentos.css`: nueva sección
  «Experimentos disponibles» con tarjetas (texto del piloto OCR y demostración
  de puntuación) y lenguaje más claro.
- Página regenerada en `publication/web/experimentos/muestra-ocr-piloto.html`
  con las 43 páginas (HIR v3.1 text-only + PUA/PUV v3); sigue marcada como
  borrador sin revisión humana.
- `uv run pytest`: **141 passed**.

## [Sin versión de paquete] - 2026-12-28 - Prueba HIR v3.1 text-only con concurrencia 2

- Run `20261228-hir-v31-textonly-01` (autorización del responsable): 10 páginas
  HIR, prompt Hirsche 3.1.0, `--previous-run 20261228-pilot-rest28-01
  --text-only --concurrency 2`, límites `--max-tokens 165000 --max-usd 1.55`.
  10/10 páginas, 0 fallidas, 10 `needs_review`, **92 802 tokens** (entrada
  34 578 + salida 58 224; 23 256 cacheados) y **$0.725983 USD** (techo 164 753
  / $1.529506).
- Validación: 0 corchetes en `reading_text` de las 10 páginas; corchetes
  recuperados en HIR 62, 64 y 66; casos HIR 65 (`in conspectu tuo:`,
  `simplicatus fuerit`, `non dissipatur`, `esse nititur.`, `Quis...` en línea
  siguiente) y HIR 64 (`obscuris rebus?`, `necessariis :`) correctos. Residual:
  HIR 64 convierte algunas `æ` en `ae` (`saepe`, `curae`, `aeternum`).
- Acumulado: **1 207 666 tokens** (12,077 % del cupo diario; restante 8 792 334)
  y **$6.240667 USD**; 102 llamadas reales, 0 fallidas.
- `COSTS.md`, `STATUS.md`, `OPEN_QUESTIONS.md`, `EDR-005` y `ROADMAP.md`
  actualizados. `uv run pytest`: **141 passed**. La página experimental sigue
  mostrando el run v3 anterior; el run HIR v3.1 es local hasta recomponerla.

## [Sin versión de paquete] - 2026-12-28 - Segunda pasada sin imagen (--text-only)

### Añadido
- `api/base.py` y `api/openai_responses.py`: `VisionRequest.include_image`
  (por defecto `True`); con `include_image=False` la petición solo lleva
  `input_text` (prompt + texto previo), sin `input_image` ni base64.
- `ocr/runner.py`: `build_plan`/`run_ocr` aceptan `text_only` (exige
  `previous_run`); el plan excluye los tokens de imagen, la clave de caché
  incluye `include_image`, y el manifiesto/petición registran `text_only`/
  `image_included` y `image_size_bytes: 0`.
- `cli/main.py`: opción `imitatio ocr run --previous-run <run> --text-only`.
- Pruebas nuevas: petición OpenAI sin `input_image` y segunda pasada text-only
  con proveedor fake (presupuesto reducido, `include_image=False`). `uv run
  pytest`: **141 passed**.
- Estimación local: HIR 10 páginas text-only con prompt Hirsche 3.1.0: techo
  164 753 tokens / $1.529506 (frente a 197 981 / $1.595962 con imagen); las 43
  páginas text-only: 703 523 tokens / $6.567046 (frente a 949 432 / $7.058864).
  **No ejecutado.**

## [Sin versión de paquete] - 2026-12-28 - Continuaciones entre corchetes de Hirsche (Q-29)

### Corregido
- Observado por el responsable en HIR 65: en Hirsche las continuaciones de
  línea pueden imprimirse entre corchetes `[` en el margen derecho de la línea
  siguiente (p. ej. `esse ni-` / `Quis ... [titur.`); no son notas marginales.
  El modelo las omitía o las unía mal en `reading_text`.
- `prompts/ocr/printed-diplomatic-hirsche-v3.md` pasa a versión **3.1.0** con
  reglas explícitas: conservar el fragmento entre corchetes en `text`/`lines`
  en su posición física y reordenarlo en `reading_text` tras la línea anterior,
  antes del texto principal de su línea (uniendo sin guion ni espacio si la
  línea anterior termina en guion).
- `config/ocr.yaml`: versión del prompt de Hirsche 3.1.0.
- `ocr/runner.py`: aviso semántico si en HIR queda un corchete sin reordenar en
  `reading_text` (`needs_review`).
- `docs/decisions/EDR-005-ocr-conventions.md` y `OPEN_QUESTIONS.md` (Q-29)
  actualizados.
- **Pendiente:** reprocesar las 10 páginas HIR con el prompt 3.1.0 (estimación
  y autorización expresa); los artefactos v3 existentes no se han modificado.
- `uv run pytest -o addopts="" -q`: **139 passed**.

## [Sin versión de paquete] - 2026-12-28 - Concurrencia modesta en el runner OCR

### Añadido
- `ocr/runner.py`: `run_ocr`/`execute_plan` aceptan `concurrency` (1–8; por
  defecto 1 = secuencial). El plan se ejecuta con `ThreadPoolExecutor`;
  antes de lanzar cada llamada real se reservan tokens y USD del peor caso y
  se comprueba el cupo incluyendo las llamadas en vuelo. Al primer fallo se
  dejan de programar páginas nuevas, se esperan las que ya estaban en vuelo y
  las restantes quedan `not_processed`. El manifiesto registra `concurrency` y
  conserva el orden determinista de páginas.
- `core/quota.py`: bloqueo de hilo para lectura y escritura del libro
  `logs/api_usage.jsonl`.
- `cli/main.py`: opción `imitatio ocr run --concurrency N` (1–8).
- Pruebas nuevas en `tests/unit/test_ocr_runner.py`: ejecución concurrente de
  4 páginas con máximo de 3 en vuelo, parada al primer fallo con 2 en vuelo y
  2 `not_processed`, validación de rango y dry-run de CLI. `uv run pytest`:
  **139 passed**.

### Documentación
- `README.md`, `STATUS.md`, `ROADMAP.md` y `DECISIONS.md` actualizados. Sin
  llamadas reales nuevas ni consumo adicional.

## [Sin versión de paquete] - 2026-12-28 - Piloto reprocesado con v3 y segunda pasada EDR-005 (43 páginas)

### Ejecución autorizada
- Run `20261228-pilot-v3-pass2-01` con `--previous-run
  20261228-pilot-rest28-01 --max-tokens 950000 --max-usd 7.10`
  (autorización expresa del responsable): 43/43 páginas, 0 fallidas, **583 202
  tokens** (entrada 386 453 + salida 196 749; 104 534 cacheados) y
  **$2.945733 USD** (techo 945 162 / $7.050324); 0 errores de esquema.
- Todas las páginas quedan `needs_review`: 17 con `lines` vacío y 26 con
  `punctuation.signs` vacío. Resultado mecánico: 718 líneas, **120 notas
  marginales**, **36 notas a pie**, 0 s altas sin normalizar. Ninguna página es
  texto revisado o aprobado.
- Página experimental `publication/web/experimentos/muestra-ocr-piloto.html`
  actualizada con el nuevo run: muestra la lectura derivada con palabras
  partidas reunidas, el `text` diplomático desplegable, las notas marginales y
  a pie separadas y los avisos; sigue marcada como mecánica sin revisión humana.
- `scripts/build_ocr_experiment.py`: soporte para `reading_text`, `marginalia`,
  `footnotes`, `previous_run` y nuevo run por defecto.
- Documentación actualizada (`COSTS.md` §4.5–4.6 y §5, `STATUS.md`,
  `ROADMAP.md`, `OPEN_QUESTIONS.md`, `DECISIONS.md`, EDR-005, `README.md`,
  `AGENTS.md`, `config/{project,ocr}.yaml`).
- Acumulado local: **1 114 864 tokens** (11,149 % del cupo diario; restante
  8 885 136) y **$5.514684 USD**; 92 llamadas reales, 0 fallidas.
- `uv run pytest -o addopts="" -q`: **136 passed**.

## [Sin versión de paquete] - 2026-12-28 - Segunda pasada EDR-005 integrada en el runner (sin ejecutar el piloto)

### Integración de la segunda pasada
- `ocr/runner.py`: `build_plan`/`run_ocr` aceptan `previous_run`; cargan la
  transcripción previa de `data/ocr-runs/<run>/pages/<ID>-P####.json`, envían
  su texto como apoyo en el mensaje de usuario (la imagen sigue siendo la
  autoridad), suman sus tokens al techo presupuestario y añaden
  `user_text_sha256` a la clave de caché. El manifiesto registra
  `previous_run`, `selection.pass: correction` y el artefacto previo por página.
- `cli/main.py`: nueva opción `imitatio ocr run --previous-run <run>` y aviso en
  el dry-run. `config/models.yaml`: `user_text_sha256` entre los campos de
  caché. `config/ocr.yaml`: integración marcada como
  `implemented_via_previous_run`.
- Pruebas nuevas en `tests/unit/test_ocr_runner.py` (contexto previo, clave de
  caché distinta, artefactos previos ausentes).
- Dry-run del reprocesado de las 43 páginas sobre
  `20261228-pilot-rest28-01`: techo **945 162 tokens** (entrada 429 162 +
  salida techo 516 000) y **$7.050324**. **No ejecutado**; requiere autorización
  expresa. `uv run pytest`: **136 passed**.

## [Sin versión de paquete] - 2026-12-28 - Convenciones EDR-005, prompts v3 y prueba A/B Q-29

### Convenciones y prompts
- `docs/decisions/EDR-005-ocr-conventions.md` (Q-29 resuelta): s alta/larga
  normalizada a `s`, acentos y diacríticos conservados tal como aparecen,
  marcas tipográficas de Hirsche representadas como `⟨marca⟩`, notas marginales
  y a pie de Puyol separadas en `marginalia`/`footnotes`, y `reading_text`
  derivado con las palabras partidas reunidas.
- Prompts activos v3: `prompts/ocr/printed-diplomatic-v3.md`,
  `printed-diplomatic-hirsche-v3.md` y `printed-diplomatic-puyol-v3.md`; los
  `-v2` pasan a `deprecated`.
- `schemas/transcription.schema.json` y `schemas/ocr-response.schema.json`
  (respuesta estricta 2.0.0): nuevos campos `reading_text`, `marginalia`
  (`side`, `text`, `anchor`) y `footnotes` (`label`, `text`).
- `config/ocr.yaml`: `processing_version: printed-diplomatic-v3`, reglas
  EDR-005 y `hyphenation_strategy: second_pass` (integración pendiente).
- `ocr/runner.py`: propaga los campos nuevos y avisa de s alta sin normalizar;
  `api/simulated.py` actualizado al esquema nuevo.
- `scripts/ocr_q29_ab.py`: experimento A/B con presupuesto, cupo, registro en
  `logs/api_usage.jsonl` y artefactos locales en `data/ocr-experiments/`.
  `.gitignore`: `data/ocr-experiments/**`.

### Experimento A/B Q-29 (autorización expresa del responsable)
- Run `q29-ab-guiones-20261228`: 3 páginas (HIR 64, PUA 73, PUV 156) × 2
  variantes (A una pasada; B segunda pasada con la transcripción v2 previa como
  apoyo), 6 llamadas, 0 errores de esquema, **84 276 tokens** (entrada 53 956 +
  salida 30 320; 10 196 cacheados) y **$0.453399**; techo 120 112 tokens /
  $0.840224. Ambas separaron las notas de PUA 73 (7 marginalia + 3 footnotes)
  y resolvieron los guiones; **B conservó mejor acentos, ligaduras `æ`, número
  de página y líneas físicas** (A devolvió `lines: []` en PUV 156). Estrategia
  adoptada: segunda pasada, pendiente de integrar en el runner.
- Acumulado local: **531 662 tokens** (5,317 % del cupo diario; restante
  9 468 338) y **$2.568951 USD**; 49 llamadas reales, 0 fallidas.

### Documentación y verificación
- `COSTS.md` (§4.4, §5, §6), `STATUS.md`, `ROADMAP.md`, `OPEN_QUESTIONS.md`,
  `DECISIONS.md`, `README.md` y `AGENTS.md` actualizados.
- `uv run pytest -o addopts="" -q`: **134 passed**.

## [Sin versión de paquete] - 2026-12-28 - Piloto OCR completo (43 páginas) y página experimental

### Ejecución real del resto del piloto
- Run `20261228-pilot-rest28-01` (autorización del responsable para seguir
  transcribiendo; `--max-tokens 560000 --max-usd 4.50`): 43 páginas
  planificadas, **15 aciertos de caché** y **28 llamadas nuevas** (HIR PDF
  63–67, PUA PDF 78–83, PUV PDF 161–171 + 192–197), 0 fallidas, **280 118
  tokens** (entrada 197 108 + salida 83 010; 41 851 cacheados) y **$1.315004
  USD**. Artefactos en `data/ocr-runs/20261228-pilot-rest28-01/` (ignorados
  por Git).
- Acumulado del piloto (43 páginas, 43 llamadas reales, 2 runs): **447 386
  tokens** (entrada 314 135 + salida 133 251; 62 072 cacheados) = **4,474 % del
  cupo diario** y **$2.115552 USD** estimados; cupo restante **9 552 614**.
- Estado mecánico: las 28 páginas nuevas quedaron `needs_review` por los
  avisos automáticos (`lines`/`punctuation.signs` vacíos) y las 15 cacheadas se
  recalcularon igualmente como `needs_review`. **Las 43 páginas requieren
  revisión humana**; ninguna es texto aprobado.
- Página experimental: `publication/web/experimentos/muestra-ocr-piloto.html`
  (43 páginas, texto diplomático sin corregir, avisos y estado mecánico),
  generada por `scripts/build_ocr_experiment.py` y enlazada desde
  `publication/web/experimentos/index.html`; marcada explícitamente como no
  perteneciente a la edición publicada.
- Q-29 registrada en `OPEN_QUESTIONS.md`: representación diplomática de marcas
  de Hirsche (`ſ`, `b`, `4`), acentos y s alta, observada por el responsable y
  pospuesta hasta avanzar en la transcripción.

### Documentación
- `COSTS.md` (§4.3, §5 y §6), `STATUS.md`, `ROADMAP.md`, `OPEN_QUESTIONS.md`
  (Q-22, Q-14, Q-29), `DECISIONS.md`, `ADR-010`, `README.md`, `AGENTS.md` y
  `config/{project,ocr}.yaml` actualizados al estado del piloto completo.

### Verificado
- `uv run pytest -o addopts="" -q`: **130 passed**.
- `imitatio quota status`: consumido 447 386 / restante 9 552 614.
- 43 artefactos validados contra `schemas/transcription.schema.json`: 0 errores
  de esquema.

## [Sin versión de paquete] - 2026-12-28 - Muestra inicial del piloto OCR ejecutada (15 páginas)

### Ejecución real autorizada
- Tarifa oficial de `gpt-5.6-terra` verificada el 2026-12-28 (Standard,
  contexto corto: $2.00 entrada / $0.20 entrada cacheada / $12.00 salida por
  1M) y `config/pricing.yaml` activado (`status: active`), con autorización
  específica del run (`--max-tokens 320000 --max-usd 3.00`).
- Run `20261228-pilot-sample15-01` completado: 15 páginas (HIR PDF 58–62, PUA
  PDF 73–77, PUV PDF 156–160), 15 llamadas reales secuenciales, 0 fallidas,
  **167 268 tokens** (entrada 117 027 + salida 50 241; 20 221 cacheados) y
  **$0.800548 USD** estimados con `usage`; 1.673 % del cupo diario (restante
  9 832 732). Artefactos en `data/ocr-runs/20261228-pilot-sample15-01/`,
  caché en `data/ocr-cache/` y 15 entradas en `logs/api_usage.jsonl` (todo
  ignorado por Git).
- Manifiesto del run: 8 páginas `completed`, 7 `needs_review`; ninguna
  revisada por humanos. Comprobación posterior: `lines: []` en 8 páginas con
  texto visible y `punctuation.signs: []` en 14 de 15 con signos de puntuación
  en `text`; las 15 páginas quedan pendientes de revisión humana. Las 28
  páginas restantes requieren nueva autorización expresa.

### Correcciones y avisos
- `core/pricing.py`: `effective_date` se normaliza a cadena ISO para que
  planes/manifiestos sean serializables en JSON.
- CLI `ocr run`: corregida la clave `pending_worst_case_cost_usd` en la
  comprobación de coste del dry-run.
- `ocr/runner.py`: avisos semánticos nuevos que marcan `needs_review` si hay
  texto visible con `lines` vacío o signos de puntuación con
  `punctuation.signs` vacío (no altera el texto del modelo).
- `.gitignore`: `data/ocr-cache/**` ignorado explícitamente.
- `config/project.yaml` y `config/ocr.yaml`: estado del piloto actualizado a
  `sample_executed_remaining_pending_authorization`.

### Documentación
- `COSTS.md`: tarifa activa, resultados reales de la muestra (§4.2), libro de
  consumo (§5) y registro de decisiones (§6).
- `STATUS.md`, `ROADMAP.md`, `OPEN_QUESTIONS.md` (Q-22 y Q-14), `DECISIONS.md`,
  `ADR-010`, `README.md`, `AGENTS.md` y el sitio web (`imitatio web build`):
  estado real tras la muestra, sin presentar artefactos como texto revisado.

### Experimento web
- `scripts/build_ocr_experiment.py`: genera la página experimental
  `publication/web/experimentos/muestra-ocr-piloto.html` desde los artefactos
  locales del run (texto diplomático escapado, avisos y estado mecánico).
- `publication/web/experimentos/index.html`: enlace a la muestra OCR, marcada
  explícitamente como texto mecánico pendiente de revisión humana y no
  perteneciente a la edición publicada.

### Verificado
- `uv run pytest -o addopts="" -q`: **130 passed** (sin API, sin red, sin
  coste).
- `imitatio quota status`: consumido 167 268 / restante 9 832 732.

## [Sin versión de paquete] - 2026-12-28 - Preparación del piloto OCR y adaptador de API (TASK-0005)

### Añadido — Mapas de página y estimación (Q-14)
- `config/page-maps.yaml`: mapas curados página impresa ↔ página PDF para HIR
  (PDF 58–67; pp. 3–12), PUA (PDF 73–83; pp. 1–11) y PUV (aparato: PDF
  primarios 156–171 + 192–197, pp. 68–89, 22 páginas; 30 escaneos duplicados
  excluidos; introducción pp. 1–5 en PDF 29–33).
- `schemas/page-map.schema.json`, `src/imitatio/ingest/page_maps.py`,
  `manifests/page-maps/{HIR,PUA,PUV}.json` (generados; estado
  `machine_prepared_pending_review`, `human_reviewed: false`) y CLI
  `imitatio page-map build|show`.
- `src/imitatio/ocr/prompting.py` (prompt base + extensión por fuente,
  carga de esquemas y hash), `src/imitatio/ocr/estimate.py` y CLI
  `imitatio ocr estimate`: estimación conservadora por parches de 32 px
  (`detail: original`), texto y techo `max_output_tokens`, sin llamadas a la
  API. Total del piloto: 43 páginas, 862 157 tokens techo (346 157 entrada +
  516 000 salida techo; 8,62 % del cupo diario).
- `config/models.yaml`: `printed_ocr` con `detail: original`,
  `max_output_tokens: 12000` y `vision_tokenization`; `execution_policy` con
  `pricing_ref`, reintentos, timeout, `api_base_url` y campos de caché.
- `schemas/ocr-response.schema.json`: subconjunto estricto de
  `transcription.schema.json` para Structured Outputs (todos los campos en
  `required`, opcionales anulables, `additionalProperties: false`).
- `config/ocr.yaml`: `processing_version` y `response_schema`.

### Añadido — Adaptador de API gobernado (ADR-010)
- `src/imitatio/core/pricing.py` y `config/pricing.yaml` (tarifas por millón;
  `pending_authorization` y valores `null` hasta autorización expresa).
- `src/imitatio/api/{base,openai_responses,simulated}.py`: interfaz
  `VisionProvider`, proveedor OpenAI Responses con `urllib` (imagen
  `input_image` data URL con `detail: original`, JSON Schema estricto,
  `reasoning.effort`, reintentos acotados, `usage` con tokens cacheados,
  respuestas `incomplete`/`refusal` registradas; descarta razonamiento
  privado; clave solo de entorno/`.env`) y proveedor simulado.
- `src/imitatio/ocr/runner.py` y CLI `imitatio ocr run`: dry-run por defecto
  (sin escritura ni llamadas), `--simulated` (0 tokens, sin caché real),
  `--real` con `--authorized-by`, `--max-tokens`, `--max-usd`, tarifas
  activas y clave; comprobación de cupo y presupuesto antes de cada llamada;
  registro en `logs/api_usage.jsonl`; manifiesto, peticiones sin imagen,
  respuestas observables y transcripciones validadas en `data/ocr-runs/`;
  caché por hash de imagen + modelo + parámetros + prompt + esquema +
  versión de procesamiento + contexto documental en `data/ocr-cache/`.
- Dependencia `jsonschema>=4.22` en `pyproject.toml`/`uv.lock`.
- Pruebas nuevas: `tests/unit/test_page_maps.py`,
  `tests/unit/test_ocr_estimate.py`, `tests/unit/test_ocr_runner.py`,
  `tests/unit/test_openai_provider.py` y comprobaciones en
  `tests/unit/test_prompts_schemas.py`.
- CLI: `run()` sale con `sys.exit(2)` en errores de configuración (antes
  imprimía traza de `typer.Exit`).

### Documentación
- `docs/decisions/ADR-010-ocr-api-adapter.md` y `DECISIONS.md`.
- `COSTS.md`: estimación del piloto, propuesta de muestra de 15 páginas
  (308 181 tokens techo; 3,08 % del cupo), consulta informativa de tarifas
  (no activas) y registro de 0 llamadas.
- `OPEN_QUESTIONS.md`: Q-14 parcial (mapas HIR/PUA/PUV preparados, pendientes
  de revisión humana; MSK pendiente) y estado de ejecución de Q-22.
- `STATUS.md`, `ROADMAP.md`, `README.md` actualizados (Fase 2 iniciada sin
  llamadas reales; TASK-0005 implementado).

### Verificado
- `uv run pytest -o addopts="" -q`: **127 passed** (sin API, sin red, sin
  coste).
- `uv run imitatio ocr run` (dry-run): 43 páginas, 0 llamadas; `--simulated`
  ejecutado en prueba y artefactos temporales eliminados; **0 tokens
  consumidos**.

## [Sin versión de paquete] - 2026-12-28 - Puntuación moderna, copias verificadas, repositorio público y sitio estático

### Añadido — Licencia, publicación y sitio web

- `LICENSE` (CC BY 4.0, texto oficial) para contenido, edición, metadatos y
  documentación; `LICENSE-MIT.txt` (MIT) para el código; `pyproject.toml`
  actualizado (`Content: CC BY 4.0; Code: MIT`).
- `docs/LLM_UI_SMELLS.md`: guía de diseño de interfaces incorporada al
  repositorio (antes `LLM_UI_SMELLS.md` en la raíz).
- `config/publication/web.yaml`: configuración del sitio (dominio
  `kempis.glosasdeguardia.es`, repo, rama `main`, `experimentos/`, licencias).
- `src/imitatio/publication/web.py` y
  `src/imitatio/publication/assets/{styles.css,site.js}`: generador del sitio
  estático, hoja de estilos propia de aire **Bootstrap clásico circa 2010
  (2.3)** —contenedor de 940 px, barra gris con degradado sutil, enlaces azules
  `#0088cc`, tablas rayadas, «well», etiquetas y botones con degradado,
  tipografía del sistema y sin recursos externos— y mejora progresiva en
  `site.js` (menú móvil, filtro de fuentes y sección actual). Responsive actual
  con flex/grid y media queries; la página funciona sin JavaScript. La
  propuesta neobrutalista anterior (`estilo-neobrutalista.md`) no se aplica.
- CLI `imitatio web build` (opción `--output`): genera
  `publication/web/{index.html,styles.css,site.js,data/status.json,CNAME,.nojekyll}`
  a partir de `config/`, `manifests/` y datos reales de `data/`; no borra ni
  sobrescribe `experimentos/`. Estado vacío honesto de la edición mientras no
  haya transcripciones revisadas. La portada incluye filtro de fuentes por
  texto y uso y navegación móvil desplegable.
- `publication/web/experimentos/`: página de prueba del etiquetado de
  puntuación EDR-002 (frase sintética, conmutador de capas visible/moderna),
  con el mismo aire Bootstrap 2010 y migas de pan, y espacio para nuevas
  pruebas HTML del responsable.
- `tests/unit/test_web.py`, `tests/unit/test_license_and_copies.py`.

### Añadido — Copias verificadas y decisiones editoriales

- Copias byte a byte verificadas por SHA-256 en
  `corpus/<categoría>/<ID>/original/` para HIR, PUA, PUV, MSK, POH y ROS
  (Q-20, ADR-007 revisado). `PDFs/` sigue siendo el intake inmutable.
  ADG/ADP permanecen solo en `PDFs/`.
- `config/sources.yaml`: `file.path` apunta a la copia canónica e
  `intake_path` al original en `PDFs/`. `SourceFile` y
  `schemas/source.schema.json` admiten `intake_path`. `.gitignore` permite
  versionar `corpus/**/original/*.pdf`.
- Prompts v2 activos con objeto `punctuation`: `printed-diplomatic-v2.md`,
  `printed-diplomatic-hirsche-v2.md`, `printed-diplomatic-puyol-v2.md`; los v1
  quedan `deprecated`.
- `schemas/transcription.schema.json`: campo `punctuation` (`policy:
  modern_values_with_function_label`, `text` derivado y `signs` con
  `orthographic` / `rhythm_pause` / `ambiguous`).
- `config/ocr.yaml`: política de puntuación (capa visible L3 intacta, lectura
  moderna etiquetada, sin signos inventados) y reglas de MSK (`ocr: false`,
  `collation: deferred_to_owner_in_app`, `facsimile_publication:
  deferred_until_working_interface`).
- `config/project.yaml`: `pilot`, `punctuation_policy`, `rhythm_policy`,
  `manuscript_collation_now: false`, `facsimile_publication`,
  `repository_public: true`, licencias, `web_publication`.

### Documentación y decisiones

- `PROJECT_SPEC.md` **v1.0.2**: enmiendas Q-17/Q-18/Q-20/Q-24; §5.5 (copias
  verificadas), §14.5 (puntuación moderna y etiquetado), §16.7–§16.8 (MSK sin
  tocar ni colacionar ahora), §17 (prompts v2), §29.6 (sitio estático),
  §36.7 (`imitatio web build`), §38.3 y §39.1.
- `docs/decisions/ADR-007-originals-in-place-intake.md` revisado (aceptada).
- `docs/decisions/ADR-009-public-repo-static-site.md` nueva (aceptada).
- `docs/decisions/EDR-002-orthography.md` y `EDR-003-rhythmic-division.md`
  aceptadas (Q-17/Q-18).
- `OPEN_QUESTIONS.md`: Q-17, Q-18, Q-20 y Q-24 resueltas; Q-22/Q-18
  actualizadas.
- `DECISIONS.md`, `AGENTS.md`, `README.md`, `STATUS.md`, `ROADMAP.md`
  actualizados (v1.0.2, licencia, sitio, 14 testimonios, no colación de MSK).

### Verificado

- `uv run pytest`: todas las pruebas en verde (sin API, sin red, sin coste).
- `uv run imitatio source verify --all`: 8/8 fuentes OK (6 en copia de
  `corpus/`, ADG y ADP en `PDFs/`).
- `uv run imitatio manifests build`: 4 manifiestos regenerados; 8 fuentes OK.
- `uv run imitatio web build`: sitio generado en `publication/web/`; edición no
  disponible (0 páginas transcritas); `experimentos/` preservado.
- Repositorio hecho público; GitHub Pages configurado con origen «GitHub
  Actions» y dominio `kempis.glosasdeguardia.es`: `.github/workflows/pages.yml`
  ejecuta `uv sync --frozen` e `imitatio web build` y despliega
  `publication/web/` (la API de Pages rechaza `/publication/web` como origen
  por rama; solo admite `/` o `/docs`).
- Primera ejecución del flujo en `main` (run 52352164859): build 15 s y deploy
  16 s, ambos en verde.
- Verificación en vivo (2026-12-28): <https://kempis.glosasdeguardia.es/>
  responde HTTPS 200 con certificado aprobado (caduca 2027-03-28) y
  `https_enforced: true`; también 200 para `styles.css`, `data/status.json`,
  `CNAME`, `experimentos/`, `experimentos.css` y `experimentos.js`.

### Pendiente / no incluido

- Ninguna llamada real a API (por diseño).
- Mapas de página (Q-14), adaptador de API (TASK-0005), gold standard
  (TASK-0006) y piloto OCR (TASK-0007, requiere autorización expresa).
- Publicación de la edición en el sitio (bloqueada por transcripciones
  revisadas inexistentes).
- Verificación bibliográfica con catálogos (Q-23).

## [0.1.0] — 2026-12-28 — Fundación, enmiendas del responsable y publicación en GitHub

### Añadido — Documentación

- `PROJECT_SPEC.md`: especificación maestra extraída íntegra de
  `ideas_iniciales.md` (4.776 líneas) y actualizada a **v1.0.1** con las
  enmiendas aprobadas por el responsable el 2026-12-28 (encabezado, §3.2,
  §3.3, §5.4, §33.3).
- `AGENTS.md`: instrucciones operativas, prohibiciones, deberes, **límite duro
  de API** (10M tokens de entrada + salida/día, Europe/Madrid, reinicio 24:00,
  clave común) y estado de uso de fuentes.
- `README.md`, `ROADMAP.md`, `STATUS.md`, `CHANGELOG.md`, `DECISIONS.md`,
  `COSTS.md`, `OPEN_QUESTIONS.md` (Q-01…Q-28 y discrepancias D-01…D-06),
  `BIBLIOGRAPHY.md`, `GLOSSARY.md`, `CONTRIBUTING.md`.
- `docs/decisions/`: ADR-001…ADR-008 y EDR-001…EDR-004 (ADR-006 y EDR-001
  actualizados con las aclaraciones del responsable).
- Prompts versionados en `prompts/`: OCR impreso base, extensiones Hirsche y
  Puyol, extracción de variantes de Puyol, paleografía manuscrita
  (`0.1.0-experimental`, solo referencia) y `prompts/README.md`.
- 9 esquemas JSON Schema 2020-12 en `schemas/` (source, page, transcription,
  passage, variant, attestation, commentary, decision, translation).

### Añadido — Configuración

- `config/project.yaml` (stack Python+uv, perfil editorial, `pilot`: Libro I,
  capítulos 1–3; `manuscript_ocr: false`), `config/sources.yaml` (8 fuentes +
  `not_available`; derechos `allowed`; `usage_status`), `config/witnesses.yaml`
  (14 testimonios `W-*` de §3.4), `config/models.yaml` (cupo duro de 10M
  tokens/día con `includes: [input, output]`, `timezone: Europe/Madrid`,
  `reset_local_time: "24:00"`; rol de transcripción manuscrita deshabilitado),
  `config/ocr.yaml`, `config/normalization.yaml`, `config/collation.yaml`,
  `config/validation.yaml`.
- Perfiles de publicación:
  `config/publication/{devotional,bilingual,philological,complete}.yaml`.
- Fichas de fuentes en `corpus/` (8 disponibles + 4 provisionales
  `not_available`), `corpus/inbox/README.md`,
  `corpus/manuscripts/MSK/foliation.yaml`.
- `.env.example`; `.env` local con `OPENAI_API_KEY` común (ignorado por Git;
  sin llamadas a API).
- `.gitignore` (originales, derivados, `.env`, `.venv`, cachés; `.gitkeep`
  preservado en carpetas estructurales).

### Añadido — Código, CLI y pruebas

- `pyproject.toml`, `uv.lock`, paquete `src/imitatio` (Python ≥ 3.12, uv;
  dependencias: pydantic, pyyaml, typer, pymupdf, pillow, tzdata).
- `imitatio.core`: `config`, `hashing`, `paths`, `quota` (cálculo del día en
  Europe/Madrid, `check_quota`, `record_usage` con entrada + salida).
- `imitatio.models.source`: modelos Pydantic v2 del registro de fuentes,
  incluido `usage_status`.
- `imitatio.ingest`: `registry` (carga y verificación) y `manifests`
  (inventario, derechos, testigos, bibliografía observada).
- `imitatio.images.pdf`: inspección, rangos `1-5,8`, render PNG/TIFF con
  manifiesto, extracción del texto preexistente separado.
- CLI Typer `imitatio`: `init`, `status`, `source list|verify|inspect`,
  `images extract`, `embedded-ocr extract`, `quota status`, `manifests build`.
- Estructura de 96 directorios con `.gitkeep` en los vacíos.
- Manifiestos generados: `manifests/sources/inventory.json`,
  `manifests/rights/rights.json`, `manifests/witnesses/witnesses.json`,
  `manifests/bibliography/bibliography.json`.
- Pruebas: **71 passed** con `uv run pytest` (sin API, sin red, sin coste):
  hashing, modelos y registro, cupo y zona horaria, rangos de páginas,
  manifiestos, prompts y esquemas, fichas de corpus, piloto y no-OCR de
  manuscrito, pipeline PDF y CLI.

### Enmiendas y decisiones del responsable (2026-12-28)

- **Q-01**: `ADG` (De Gregory, 1833) y `ADP` (Pickering, 1851), los dos impresos
  del De Advocatis, quedan registrados pero **sin usar por ahora**
  (`usage_status: not_used_for_now`); `ADV` queda reservado sin asignar.
- **Q-02**: `PUV` es el ejemplar **completo** de las *Variantes* (884 pp.,
  1898); se actualizan `PROJECT_SPEC.md` §3.3/§33.3 y la ficha.
- **Q-04**: `POH` (Pohl, 1904) y `ROS` (Rosweyde/Bollandus, 1658) son
  **fuentes extra** añadidas por el responsable; se registran en §3.2 y fichas.
- **Q-05**: derechos de las 8 fuentes = `allowed` en todos los ámbitos; el
  manifiesto de derechos los refleja.
- **Q-06**: cupo de 10M = tokens de **entrada + salida**, día **Europe/Madrid**,
  reinicio a las **24:00**; implementado en `config/models.yaml`,
  `imitatio.core.quota` y CLI; `tzdata` añadido.
- **Q-07**: clave API **común** con proyectos hermanos; el responsable coordina
  que no se usen a la vez; el libro local solo cuenta el consumo de IMITATIO.
- **Q-08**: autorizado el envío de material a la API; se mantiene OCR
  image-first (ADR-004).
- **Q-21**: la edición de Hirsche de **1891** (editio altera) es la buena y el
  texto base; se actualizan `PROJECT_SPEC.md` v1.0.1, EDR-001, `config/` y
  fichas.
- **Q-22**: piloto OCR = **Libro I, capítulos 1–3** (impresos HIR, PUA, PUV);
  **no se hace OCR del manuscrito** (MSK queda como facsímil de control
  visual). Alcance acordado, aún no ejecutado.
- **MSK**: el facsímil comienza unas páginas más adelante del inicio del PDF,
  tras la introducción de Ruelens (offset por fijar, Q-09/Q-14).
- **Repositorio GitHub**: `josuantonsanz/Kempis` (remoto `origin`, rama `main`);
  creado **privado** a la espera de decidir licencia y visibilidad (Q-24); se
  sube el proyecto sin `PDFs/`, `.env` ni derivados.

### Verificado

- `uv run imitatio source verify --all`: los 8 PDFs coinciden en bytes,
  SHA-256 y páginas.
- `uv run imitatio quota status`: límite 10 000 000, incluye input + output,
  zona Europe/Madrid, consumido 0, restante 10 000 000.
- `uv run imitatio manifests build`: 4 manifiestos regenerados; 8 fuentes OK.
- Pruebas de render y extracción de texto preexistente sobre HIR y PUV en
  `data/` (ignorado por Git).
- `git init -b main`, commit inicial y push a `origin/main`.

### Decisiones

- **ADR-006**: cupo diario duro de 10M tokens (aclaraciones Q-06/Q-07).
- **ADR-007**: originales permanecen in situ en `PDFs/` (operativa; pendiente
  de ratificar, Q-20).
- **ADR-008**: todo el desarrollo en Python + uv.
- **EDR-001**: Hirsche 1891 confirmado como texto base.

### Corregido

- `parse_page_range` rechaza ahora rangos vacíos por comas (`"1,,2"`).
- Prueba de hash independiente de los finales de línea de Windows (escribe
  bytes UTF-8 explícitos).
- `.gitignore` reescrito para no impedir el versionado de `.gitkeep`.
- `hatchling` falló al construir el paquete porque faltaba `README.md` → creado.

### Pendiente / no incluido

- Ninguna llamada real a API (por diseño).
- Mapas de página, miniaturas, imágenes incrustadas, informe de páginas.
- Adaptador de API (TASK-0005), gold standard (TASK-0006) y piloto OCR
  (TASK-0007, requiere autorización expresa).
- Validación bibliográfica con catálogos (Q-23).
- Modelos Pydantic y datos reales para page/transcription/variant/attestation/
  commentary/decision/translation (solo esquemas).
- Licencia y visibilidad definitiva del repositorio GitHub (Q-24).
