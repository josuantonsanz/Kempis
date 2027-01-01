# STATUS.md — Estado actual del proyecto

> Última actualización: 2026-12-30
> Fase actual: **Fase 0 — Fundación (completada en lo esencial)** · **Fase 1 — Ingesta (iniciada)** · **Fase 2 — OCR (piloto de 43 páginas y Libro I completo HIR/PUA/PUV procesados mecánicamente con v3/v3.1; pendiente revisión humana)**
> Próximo hito: revisión visual humana de mapas y artefactos v3, promoción a L3
> y segmentación en párrafos/fragmentos (sin MSK).

## 1. Resumen ejecutivo

- Especificación `PROJECT_SPEC.md` **v1.0.2**: texto original más enmiendas
  aprobadas por el responsable el 2026-12-28 (v1.0.1: Hirsche 1891, PUV
  completo, De Advocatis sin usar, fuentes extra POH/ROS, MSK sin OCR, piloto
  Libro I caps. 1–3, derechos, cupo y clave común; v1.0.2: puntuación moderna
  etiquetada, copias verificadas en `corpus/`, repositorio público y sitio
  estático).
- Estructura de directorios creada (96 carpetas; contenido vacío con `.gitkeep`
  donde procede).
- Documentación operativa: `AGENTS.md`, `README.md`, `ROADMAP.md`,
  `STATUS.md`, `CHANGELOG.md`, `DECISIONS.md` (+ 15 ADR y 7 EDR en
  `docs/decisions/`), `OPEN_QUESTIONS.md` (30 cuestiones: 14 resueltas;
  Q-30 mitigada en lo técnico con revisión humana pendiente; auditoría cruzada
  del Libro I aplicada mecánicamente, EDR-007),
  `COSTS.md`, `BIBLIOGRAPHY.md`, `GLOSSARY.md`, `CONTRIBUTING.md`,
  `docs/LLM_UI_SMELLS.md` (guía de diseño del sitio).
- **Licencia y visibilidad (Q-24, ADR-009):** repositorio
  `josuantonsanz/Kempis` **público**; contenido y documentación **CC BY 4.0**
  (`LICENSE`), código **MIT** (`LICENSE-MIT.txt`).
- Paquete Python `imitatio` (Python ≥ 3.12, gestionado con **uv**; ADR-008:
  todo con Python y uv, sin Node.js) con CLI Typer: `init`, `status`,
  `source list|verify|inspect`, `images extract`, `embedded-ocr extract`,
  `page-map build|show`, `ocr estimate`, `ocr run`, `quota status`,
  `manifests build`, `web build`.
- **Pruebas: 219 passed** con `uv run pytest` (sin API, sin red, sin coste).
- **Preparación del piloto OCR (2026-12-28):** mapas de página HIR, PUA y PUV
  en `manifests/page-maps/` (preparados mecánicamente,
  `machine_prepared_pending_review`, `human_reviewed: false`; Q-14 parcial);
  43 páginas renderizadas a 300 ppp en `data/images/` (HIR PDF 58–67, 10;
  PUA PDF 73–83, 11; PUV PDF 156–171 + 192–197, 22; 30 escaneos duplicados
  de PUV excluidos). Estimación técnica local: techo de **862 157 tokens**
  (346 157 entrada + 516 000 salida techo) = **8,62 % del cupo diario**;
  propuesta de muestra inicial de 15 páginas (5 HIR + 5 PUA + 5 PUV): techo
  de 308 181 tokens (3,08 %). **Piloto OCR completo procesado mecánicamente
  el 2026-12-28 en dos runs autorizados por el responsable:** muestra inicial
  de 15 páginas (run `20261228-pilot-sample15-01`: 15 llamadas, 0 fallos,
  167 268 tokens, $0.800548 USD) y 28 páginas restantes (run
  `20261228-pilot-rest28-01`: 15 aciertos de caché y 28 llamadas nuevas, 0
  fallos, 280 118 tokens, $1.315004 USD; límites `--max-tokens 560000
  --max-usd 4.50`). **Acumulado: 43 páginas, 43 llamadas reales, 447 386 tokens
  (4,474 % del cupo diario) y $2.115552 USD**; todas las páginas quedan en
  estado mecánico `needs_review` (avisos de `lines`/`punctuation.signs` vacíos)
  y **pendientes de revisión humana**. Publicadas solo como experimento web
  marcado como mecánico (`publication/web/experimentos/muestra-ocr-piloto.html`,
  43 páginas). **Convenciones EDR-005 (Q-29, 2026-12-28):** s alta → `s`,
  acentos conservados, marcas de Hirsche → `⟨marca⟩`, notas marginales/a pie de
  Puyol separadas (`marginalia`/`footnotes`) y `reading_text` derivado con
  guiones resueltos; prompts v3 y esquema de respuesta 2.0.0 activos. Prueba
  A/B `q29-ab-guiones-20261228` (3 páginas × 2 variantes, 6 llamadas, 84 276
  tokens, $0.453399, 0 errores de esquema): la **segunda pasada** conserva
  mejor acentos, ligaduras `æ`, número de página y líneas físicas; estrategia
  adoptada e **integrada en el runner** (`imitatio ocr run --previous-run
  <run>`). **Reprocesado v3 ejecutado** (run `20261228-pilot-v3-pass2-01`,
  autorización expresa): 43/43 páginas, 0 fallos, 43 `needs_review`, **583 202
  tokens** (entrada 386 453 + salida 196 749; 104 534 cacheados) y
  **$2.945733 USD** (techo 945 162 / $7.050324); 0 errores de esquema, 718
  líneas, 120 notas marginales y 36 notas a pie; 0 s altas sin normalizar.
  Adaptador de API implementado y validado con datos reales (TASK-0005,
  ADR-010): `dry-run` por defecto,
  proveedor simulado, `--real` con autorización expresa, presupuesto, cupo,
  caché y registro; tarifas en `config/pricing.yaml` **activas** (fechadas,
  tarifa oficial 2026-12-28).
- **Originales:** 8 PDFs en `PDFs/` (intake inmutable) y copias verificadas
  byte a byte de las 6 fuentes en uso (HIR, PUA, PUV, MSK, POH, ROS) en
  `corpus/<categoría>/<ID>/original/`, versionadas en Git (Q-20, ADR-007
  revisado). `imitatio source verify --all` → **8/8 OK**.
- **Cupo de API:** límite duro diario de **10 000 000 de tokens de entrada +
  salida**; día local **Europe/Madrid** con reinicio a las **24:00**; clave
  común con proyectos hermanos coordinada por el responsable (Q-06, Q-07).
  El 2026-12-28 se consumieron **5 157 052 tokens** (51,571 % del cupo diario;
  389 registros en `logs/api_usage.jsonl`; $27,338878 USD acumulados). El cupo
  se reinició a 0 a las 24:00 Europe/Madrid del 2026-12-28. El 2026-12-29 se
  han consumido **6 239 475 tokens** (62,395 %; 1 621 registros del día;
  $11.722050 USD), con **3 760 525 restantes**. Acumulado local del proyecto:
  11 396 527 tokens y $39.060928 USD; 2 010 registros en `logs/api_usage.jsonl`.
- **OCR del Libro I completo (2026-12-28/29):** run
  `20261228-book1-ocr-v1-01` con `--scope book1 --concurrency 6`
  (`--max-tokens 6100000 --max-usd 46.00`): 278 páginas (HIR 79, PUA 89,
  PUV 110), 0 fallos, 0 sin procesar; **3 892 960 tokens** (entrada 2 456 429,
  salida 1 436 531, cacheados 723 717) y **$20,848539 USD** (techo 6 084 553 /
  $45,529106); 0 errores de esquema; 275 páginas `needs_review` (3
  `completed`), todas pendientes de revisión humana. Limitación mecánica: 75
  páginas sin `lines` (HIR 5, PUA 1, PUV 69) y 141 sin
  `punctuation.signs` (HIR 24, PUA 8, PUV 109); el texto de lectura sí está
  presente en las 278 páginas. Exportado TEI por fuente y capítulo
  (`exports/book-01/tei/`, ignorado por Git; HIR/PUA/PUV 25 capítulos cada
  uno, 0 errores del subconjunto).
- **Fragmentos y concordancia HIR↔PUA (ADR-014, 2026-12-29):**
  `scripts/build_book1_fragments.py` + `src/imitatio/alignment/segments.py`;
  64 fragmentos HIR `IC-B01-CNNN-UUU` validados contra
  `schemas/passage.schema.json`, 63 bloques de aparato crítico HIR separados
  del cuerpo, **534 fragmentos PUA** por versículo (excluidos encabezados de
  página con número que se habían colado como versos), 64 emparejamientos
  `one_to_many`, 0 HIR/PUA sin pareja (similitud Dice 0,844–1,00, media
  0,9313). Todo `machine_prepared_pending_review`, `human_reviewed: false`;
  textos completos en `data/structured/book-01/` (ignorados por Git), resumen
  en `manifests/fragments/book-01.json`.
- **Alineación fina HIR↔PUA (ADR-015, 2026-12-29):**
  `scripts/build_book1_fine_alignment.py` + `src/imitatio/alignment/fine.py`;
  la sección de HIR sigue siendo la división principal (64 secciones, 2–4 por
  capítulo) y dentro se proyectan las divisiones PUA: **534 filas finas**,
  0 desajustes de concatenación (los cortes de HIR reproducen exactamente el
  texto original), 1 fila sin HIR (probable duplicado OCR en PUA cap. 25),
  similitud media 0,9294. Resumen versionado en
  `manifests/fragments/book-01-fine.json`; datos completos en
  `data/structured/book-01/fine/`. La comparativa web
  `publication/web/experimentos/libro-i.html` muestra ya sección → filas finas
  HIR/PUA.
- **Interfaz local de revisión ampliada (ADR-011, 2026-12-29):** `imitatio
  review serve` sirve por defecto las 278 páginas del Libro I (con los runs del
  piloto prevaleciendo donde existen) y un panel «Fragmentos HIR↔PUA» que lee
  `data/structured/book-01/` (`/api/book1/chapters`,
  `/api/book1/chapters/<n>`), muestra las imágenes HIR y PUA del fragmento,
  el texto HIR, los versículos PUA concordados, la similitud y el aparato
  crítico HIR separado; botones para abrir la página HIR/PUA en el visor de
  páginas. Panel MSK sigue reservado y sin facsímil. Reiniciar el servidor si
  estaba en marcha para cargar la nueva versión.
- **Mesa de trabajo local editable (ADR-011, 2026-12-30):** la interfaz
  `imitatio review serve` se reorganiza en dos paneles: a la izquierda texto
  por capítulos y secciones de HIR, fragmentos PUA, notas (aparato HIR y notas
  PUA) y variantes PUV activas; a la derecha la página del PDF con pestañas,
  zoom/arrastre y botón MSK con zoom y navegación por página/capítulo del
  Libro I. El texto, el rol (`main_text`, `note`, `page_number`, `heading`,
  `other`, `excluded`), el orden (↑/↓), el lema/lecturas de variantes y el
  estado de revisión son editables; todo se guarda como eventos append-only en
  la capa local `data/reviews/book-01/workbench_events.jsonl` (ignorada por
  Git), sin modificar originales. Endpoints nuevos
  `GET /api/workbench/book1/chapters/<n>`,
  `POST /api/workbench/book1/events` y
  `GET /api/workbench/book1/events?chapter=<n>`; pruebas
  `tests/unit/test_review_workbench.py`. Limitación: el visor muestra la página
  completa, no un recorte automático del fragmento, porque los artefactos OCR
  no guardan coordenadas de línea/fragmento. Al enfocar una variante se carga
  su página PUV; sus testigos explícitos se editan como etiquetas (quitar/añadir
  del catálogo de Puyol, `set_witnesses`) sin tocar las atestaciones originales.
  Borrar números de línea/sección en el texto editable no afecta a los
  identificadores, la concordancia ni los originales. **Dividir aquí** parte un
  fragmento o nota en la posición del cursor en dos partes (la segunda con ID
  derivado `~S01` y rol propio); «Restaurar» en cualquiera de las partes deshace
  la división y recupera el original. Corregido el salto de scroll al escribir
  (autoGrow ya no colapsa el textarea) y reiniciado el scroll del visor al
  cambiar de página o fragmento. **Variantes agrupadas por versículo de Puyol
  (EDR-008, 2026-12-30):** la pestaña «Variantes PUV» muestra el título del
  capítulo y cada versículo Puyol como cabecera no editable con sus variantes
  debajo; el número `v.` de los fragmentos PUA es editable (`set_verse`) y se
  marca como «inferido» si el OCR no lo traía. La referencia contextual
  `apparatus_reference` (capítulo, título/versículo, orden) recupera la
  variante de título y la variante `1)` del cap. 24 y reconvierte la capa del
  Libro I sin API: **1 066 variantes, 2 860 lecturas, 7 951 atestaciones, 388
  comentarios y 11 pendientes** (cifra vigente; los recuentos 887/204 de los
  apartados anteriores son de la capa previa a EDR-008). Al seleccionar un
  fragmento HIR/PUA o una variante, el visor localiza la zona en la capa de
  texto con coordenadas de los PDFs (PyMuPDF), la resalta y se desplaza hasta
  ella; en Puyol, variantes y fragmentos finos de HIR usa un único rectángulo
  envolvente discreto (en secciones HIR sin alineación fina, bloques aproximados
  de párrafo) y, si no hay coincidencia suficiente, muestra la página completa.
  **Hirsche por sección y fragmento (ADR-015, 2026-12-30):** la pestaña Hirsche
  agrupa las cabeceras de sección y muestra debajo las tarjetas de los
  fragmentos finos HIR↔PUA (`HIR:<fine_id>`) editables, reordenables e
  independientes para el visor; sin alineación fina se conserva la sección.
  En la copia editable de HIR se quitan automáticamente los saltos de línea
  extremos, los números de línea y el marcador de inicio de sección; en PUA se
  quitan los números de versículo/línea y las marcas romanas de sección. La
  limpieza se reaplica al reproducir eventos locales antiguos para que no
  reintroduzcan números; el texto bruto original queda en `raw_text` y los
  archivos fuente no se modifican. La localización PUA usa líneas visuales de
  la columna central con similitud de caracteres, porque la capa de texto de
  su PDF es un OCR antiguo ruidoso.
- **Edición por secciones con aparato crítico (EDR-009, 2026-12-30):** nueva
  pestaña **Edición por secciones** en la mesa de trabajo local, de momento con
  **Puyol · Aronensis** (Hirsche reservado para la fase siguiente). Divide cada
  capítulo en secciones alineadas y muestra cada sección entera y de corrido,
  con líneas numeradas de nuevo siguiendo el texto; sin paginación por páginas.
  Las palabras o expresiones con variantes aparecen subrayadas y, al pasar el
  cursor o pulsar, un popover fijo muestra el aparato PUV tradicional
  (`N. lema] lectura testigos; om. testigos | comentario`) de ese tramo, sin
  bloques de aparato debajo del texto ni desbordes horizontales. En Puyol,
  Kempensis (`s2`) aparece primero cuando consta en la lectura; las lecturas
  base iguales al lema muestran solo sus testigos y las colectivas se conservan
  literales. Las variantes sin anclaje literal seguro van a un desplegable
  «Aparato sin anclar / revisar». En el panel derecho, encima del PDF, se puede
  consultar y filtrar el significado de cada sigla de testigo; al pasar el
  cursor o pulsar una entrada se abre un popover con su descripción breve
  determinista (tipo, biblioteca, signatura, libros contenidos y notas
  registradas, sin inventar datos ausentes). Vista derivada
  de solo lectura, recalculada con la capa local; endpoint
  `GET /api/workbench/book1/edition/<capítulo>?source=PUA`; pulsar una variante
  en el popover abre su página PUV en el visor. El Libro I queda en 1 066
  entradas de aparato: 830 ancladas (25 de título) y 236 sin anclar por lema no
  localizado, vacío o referencia ausente, sin inventar números.
- **Pipeline multi-libro y mapas II–IV (ADR-017, 2026-12-30, sin API):**
  `src/imitatio/core/books.py` centraliza los cuatro libros (25/12/59/18
  capítulos); segmentación, aparato PUV, conversión de variantes, estimación y
  runner OCR (`scope` `book1`..`book4`) y scripts de fragmentos, alineación
  fina, conversión y TEI aceptan `--book`. `scripts/build_books_page_maps.py`
  añadió los Libros II–IV a `config/page-maps.yaml` y
  `manifests/page-maps/*.json`: HIR 282 páginas (II–IV), PUA 320 y PUV 514 de
  rango con 296 primarias y duplicados PUV detectados; todos los capítulos
  1..N están representados y todo queda `machine_prepared_pending_review`.
  La mesa de trabajo local y la portada pública siguen centradas en el Libro I
  hasta que existan datos OCR de los demás libros. No se ha llamado a la API.
- **OCR del Libro II y robustez del runner (2026-12-30):** renderizadas en
  local las páginas de HIR/PUA/PUV del Libro II (41/50/62 primarias). Los
  primeros runs reales se vieron interrumpidos por cortes de red del proveedor
  (`Remote end closed connection without response`); el runner se reforzó para
  continuar tras fallos de página, reintentar las páginas fallidas en rondas
  con pausa (`page_retries: 2`, 30 s) y detenerse solo ante un cortacircuitos
  de fallos consecutivos o agotamiento de límites. Además, el proveedor OpenAI
  usa ahora streaming SSE (`stream: true`), que eliminó los cortes: el run
  `20261230-book2-ocr-v1-06` (concurrencia 6, streaming) terminó **153/153
  páginas, 0 fallos**, sin reintentos de ronda (`attempt_round: 1`), **1 952 453
  tokens** (entrada 1 221 101; salida 731 352; cacheados 543 621) y
  **$10.239908 USD**; 132 páginas `needs_review`, 1 `completed` y 20 en caché
  de runs previos, todas pendientes de revisión humana. Limitaciones mecánicas:
  48 páginas sin `lines` y 76 sin `punctuation.signs` (el texto sí está en las
  153). Fragmentos HIR↔PUA del Libro II (`--book 2`, sin API): 28 secciones
  HIR, 29 bloques de aparato HIR, 331 fragmentos PUA, 28 emparejados, 0 HIR sin
  pareja y 31 PUA sin pareja; alineación fina: 28 secciones, 300 filas, 0
  filas sin HIR, 0 desajustes de concatenación (similitud media 0,9266). Todo
  `machine_prepared_pending_review`, `human_reviewed: false`. Suite completa:
  **227 passed**.
- **Cuota de API del 2026-12-30 (hasta el cierre del OCR del Libro II):**
  consumidos **2 171 608 tokens** del cupo diario (incluye los intentos de red
  fallidos previos), **7 828 392 restantes**.
- **Interfaz multi-libro (2026-12-30):** la mesa de trabajo local incorpora
  selector de libro (Libro I y Libro II), rutas `/api/books` y
  `/api/workbench/book<n>/...` con capa de eventos propia por libro
  (`data/reviews/book-02/workbench_events.jsonl` para el Libro II) y prefijos
  `IC-B02`; se mantienen las rutas antiguas `book1`. El lector público regenerado
  en `publication/web/` incorpora selector de libro y `data/reader.json` con
  `books`: Libro I (25 capítulos, 1 066 variantes) y Libro II (12 capítulos, sin
  variantes PUV todavía; texto HIR/PUA visible). El servidor local se relanzó en
  `0.0.0.0:8765` tras los cambios. Suite completa: **229 passed** (`test_web.py`
  regenerado con Libro II y pruebas multi-libro nuevas).
- **Validación cruzada del Libro II (actualizada 2027-01-01, sin API):**
  informe `manifests/audits/book-02-hir-pua-puv-cross-audit.json`: **387
  casos** (PUV activo 264: 60 ambos lados, 107 solo HIR, 97 solo PUA;
  pendientes candidatos 2; comentarios 3; no reportadas 108; mecánicas 10),
  todo pendiente de revisión humana.
- **OCR del Libro IV completado (2027-01-01):** tres runs por fuente,
  183/183 páginas, 0 fallos (`20270101-book4-ocr-hir-01` 64 páginas,
  755 243 tokens / $4.858207; `...pua-01` 72, 1 411 855 / $6.604979;
  `...puv-01` 47, 561 785 / $3.429542). Total **2 728 883 tokens /
  $14.892728**; todo `needs_review` sin revisión humana. Cupo diario
  (2027-01-01, incluye los experimentos de anclaje): **2 812 738 consumidos**,
  **7 187 262 restantes**.
- **Mapa PUV corregido (2027-01-01):** PDF 362–368 marcados duplicados del
  Libro I (352–358), PDF 378 resuelto a 358, impresos 376→186, 416→206,
  419→209; duplicados PUV 259. Conversión Libro II limpia: **618 variantes,
  3 294 atestaciones, 139 comentarios, 64 pendientes**; 92 llamadas duplicadas
  omitidas. Auditoría Book II: 54 fronteras (22 reprocesadas, 0 huecos, 32 sin
  corte). Lector público regenerado (Libro II: 418/327 entradas).
- **Experimento de anclaje de variantes no ancladas (2027-01-01):** prompt,
  esquema y script nuevos; 14 llamadas gpt-5.6-terra de prueba (83 855 tokens /
  ~$0.198): 8/8 localizadas con cita literal en la primera muestra y 5/6 +
  1 cita solo normalizada en la muestra difícil. **Piloto Libro I completo:**
  run `variant-anchor-book1-20270101-01` sobre las **236 variantes no
  ancladas** del Libro I: 236 completadas, 0 errores de esquema; **234
  `located`** (223 alta, 11 media), **2 `not_found`** (baja confianza),
  **222 citas literales** y **14 no literales/solo normalizadas** (revisión
  obligatoria antes de aceptar); **63 propuestas cambian capítulo/versículo**
  respecto de la referencia mecánica (no aplicadas). Consumo: **1 671 721
  tokens / $3.903872 USD**; cupo diario consumido: **4 484 459**, restantes
  **5 515 541**. Cola de propuestas exportada con
  `scripts/build_variant_anchor_proposals.py`:
  `manifests/audits/book-01-variant-anchor-proposals.json` y
  `data/reviews/book-01/variant_anchor_proposals.jsonl` (236 propuestas:
  P1 43, P2 53, P3 140; sin modificar originales; todo `needs_review`). Ver
  `docs/OCR_REVIEW_PIPELINE.md` §4.1. La mesa local incorpora la pestaña
  **«Anclaje PUV»** con filtros y registro de decisiones append-only en
  `data/reviews/book-01/variant_anchor_decisions.jsonl`.
- **Segunda pasada P1 con HIR (2027-01-01):** prompt v2 + run
  `variant-anchor-book1-hir-20270101-01` sobre los 43 casos P1:
  39 `located` (35 alta, 4 media), 4 `not_found`, 34 citas literales;
  9 mejoras y 4 regresiones respecto de la primera pasada; 427 477 tokens /
  $0.925928. Cola y resumen en
  `data/reviews/book-01/variant_anchor_proposals_hir.jsonl` y
  `manifests/audits/book-01-variant-anchor-proposals-hir.json`; se conserva la
  primera pasada. Cupo restante: **5 088 064 tokens**.
- **Plan y cola de revisión OCR palabra a palabra del Libro I (2027-01-01):**
  `docs/PLAN_REVISION_OCR_LIBRO_I.md`; `scripts/build_ocr_review_queue.py`
  genera 210 casos y 379 recortes (P1 12, P2 41, P3 157) en
  `manifests/audits/book-01-ocr-review.json` y
  `data/reviews/book-01/ocr_review_cases.jsonl`; capa
  `review/ocr_review.py` para decisiones append-only. Primer caso
  `XVAL-B01-0001`: imagen PUA PDF 73 «QUI séquitur» frente a OCR «Ut
  sequitur», propuesta `ocr_error_pua` → `Qui` registrada sin aplicar ni
  declarar revisión humana. Los **12/12 casos P1** quedaron revisados:
  7 `ocr_error_pua` (`scirem`, `aliis`, `viam`, `experimur`, `dumtaxat`,
  `ut cum defeceris`, `resecare`) y 5 `unresolved` pendientes de PUV.
- **Letras voladas de Puyol (2027-01-01):** `cross_audit.py` clasifica como
  mecánicas `pua_footnote_marker` las letras a-e pegadas por OCR al final de
  palabra (8 casos en Libro I, 2 en Libro II); informes actualizados (Libro I
  321 PUV activo, 204 no reportadas; Libro II 264, 106). Cola OCR Libro I:
  204 casos, 367 recortes. Todo pendiente de revisión humana.
- **Libro IV en el pipeline local (2027-01-01, sin API):** fragmentos HIR
  47, bloques de aparato 45, PUA 325, emparejados 45 (2 HIR y 14 PUA sin
  pareja); alineación fina 45 secciones, 311 filas, 0 desajustes, similitud
  media 0,9269. `DEFAULT_RUNS` y lector público actualizados: **3 libros
  (I, II, IV), 55 capítulos**; Libro IV aún sin variantes PUV extraídas.
- **PUV del Libro II completada (2026-12-30; mapa corregido el 2027-01-01):**
  3 lotes de dos pasadas (`puv-book2-variants-20261230-b1/b2/b3`) y corrección
  de 22 fronteras (`puv-book2-boundary-corrections-20261230-01`): **3 781 604
  tokens / $6.828346 USD** (b1 1 214 248; b2 1 262 362; b3 1 198 446;
  fronteras 106 548). La conversión limpia (excluyendo las 92 llamadas de los
  PDF 362–368 duplicados del Libro I) deja **618 variantes, 3 294
  atestaciones, 139 comentarios y 64 pendientes**; 43 `call_id` sustituidos.
  Auditoría vigente: 54 fronteras (22 `reprocess`, 32 `not_split`, 0 huecos).
  Lector público regenerado (418 entradas PUA / 327 HIR en Libro II). Todo
  pendiente de revisión humana. Documentado en `docs/PUV_VARIANTS_PIPELINE.md`
  §7.1.
- **Lector público minimalista en GitHub Pages (ADR-016, 2026-12-30):** la
  portada de `publication/web/` se rehace como lector único del Libro I, con
  estilo sobrio de humanidades: columna central de lectura (≈ 1/3 de pantalla),
  índice de capítulos a la izquierda, selector **Puyol · Aronensis / Hirsche**,
  botón **Info** a la derecha (versiones, fuentes, 67 testigos con descripciones
  breves y licencia) y aparato crítico en popover al pasar el cursor sobre las
  palabras o expresiones con variantes. El texto se muestra por capítulos y
  secciones de corrido; las variantes sin anclaje literal no se subrayan y el
  popover no enlaza ni abre PDFs. `src/imitatio/publication/reader.py` genera
  `publication/web/data/reader.json` (25 capítulos, 805 variantes ancladas en
  Puyol y 672 en Hirsche; JSON versionado porque los derivados de `data/` están
  ignorados y CI conserva el JSON existente). Se mantienen intactos
  `publication/web/experimentos/`, `CNAME`, `.nojekyll` y `data/status.json`.
  Pruebas actualizadas en `tests/unit/test_web.py`.
- **Página web experimental del Libro I (2026-12-29):**
  `publication/web/experimentos/libro-i.html` (generada por
  `scripts/build_book1_web.py` con `src/imitatio/publication/book1_page.py`)
  muestra el Libro I completo (25 capítulos) a dos columnas: HIR (texto base) y
  versículos PUA concordados, con navegación por capítulos, aparato crítico de
  Hirsche separado y aparato PUV en OCR bruto desplegable. Se marca como
  borrador mecánico sin revisión humana; no es la edición publicada. Añadida
  tarjeta en el índice de experimentos y enlace desde la portada.
- **Experimento «Hirsche en verso» (2026-12-29):**
  `publication/web/experimentos/hirsche-verso.html` (generada por
  `scripts/build_book1_minimal_experiment.py` con
  `src/imitatio/publication/book1_verse.py`; sin API) presenta el Libro I como
  64 estancias y **1 506 líneas** contadas por capítulo (1…N), con los números
  impresos de Hirsche separados del cuerpo. Al margen izquierdo lleva **536
  notas de Aronensis** (diferencias de palabras frente al texto continuo PUA,
  Puyol 1886) y **190 notas de De Advocatis** (lecturas del aparato PUV
  atribuidas explícitamente a `W-ADV`/c1, 55 con anclaje aproximado; ADG/ADP
  siguen sin transcribir, Q-01). Sin revisión humana; no incluye pendientes de
  PUV ni edita puntuación o marcas de Hirsche. Tarjeta añadida al índice de
  experimentos.
- **Experimentos de extracción de variantes de PUV (2026-12-29):** probados
  sobre PDF 158 y 160 con `gpt-5.6-terra` (rol `variant_extraction`):
  `scripts/extract_puv_variants_experiment.py` (una pasada; página completa y
  tramos por líneas) y `scripts/extract_puv_variants_two_pass.py` (dos pasadas:
  segmentación literal + transformación por unidad; prompts v1–v3). Runs
  `puv-variants-exp-20261229-01`, `puv-variants-2pass-20261229-01/-02/-03`:
  **268 954 tokens y $0,610667** en total; cupo restante 9 731 046. La pasada 1
  v2 logra 100 % de cobertura literal exacta; la pasada 2 v3 produce 12
  entradas de variante, 8 de comentario y 6 de traducción, 34 lecturas, 0
  errores de esquema, 0 siglas desconocidas y 0 citas no localizables. Informe:
  `docs/experiments/2026-12-29-extraccion-variantes-puv.md`.
- **Conversión de variantes PUV y capítulo 1 completo (2026-12-29):**
  `src/imitatio/extraction/variants.py` + `scripts/convert_puv_variants.py`
  convierten las salidas de dos pasadas a `variant`/`attestation`/`commentary`
  validados, con `needs_review`; mapeo de lema/marcador local a `passage_id`
  HIR, pendientes sin `passage_id` inventado, siglas resueltas contra
  `config/witnesses.yaml` (patrón `witness_id` corregido a `^W-[A-Z0-9]+$`).
  Capítulo 1 completo (8 páginas PUV): run `puv-chapter1-variants-20261229-01`
  (6 páginas restantes, 239 850 tokens / $0,500902) + run anterior
  `puv-variants-2pass-20261229-03`; **32 variantes, 98 lecturas, 326
  atestaciones, 44 comentarios y 13 pendientes**. Informe:
  `docs/experiments/2026-12-29-capitulo1-variantes-puv.md`. Acumulado del día:
  508 804 tokens / $1,111569; cupo restante 9 491 196.
- **Variantes PUV del Libro I completo (2026-12-29):** los cinco lotes
  `puv-book1-variants-20261229-b1`…`b5` (102 páginas primarias restantes del
  aparato, PDF 164–358) terminaron `completed` con dos pasadas v3 y
  `--concurrency 6`: 1 449 llamadas, 0 fallos, 0 errores de esquema,
  **5 544 916 tokens** (entrada 4 850 555, salida 694 361, caché 4 407 384) y
  **$10.100151 USD**. Conversión acumulada: **857 variantes, 2 266 lecturas,
  6 105 atestaciones, 367 comentarios y 203 pendientes** (`needs_review`). Con
  el capítulo 1, la extracción inicial del Libro I sumó **889 variantes,
  2 364 lecturas, 6 431 atestaciones, 411 comentarios y 216 pendientes** en
  25 capítulos; cobertura de las 110 páginas primarias del aparato sin huecos.
  Tras la corrección Q-30 (siguiente punto) el total vigente es **887
  variantes, 2 397 lecturas, 6 551 atestaciones, 388 comentarios y 204
  pendientes**. Detalle en `COSTS.md` §4.9–§4.10.
- **Variantes PUV en la comparativa web (2026-12-29):** `libro-i.html`
  regenerada con las **887 variantes** vigentes del Libro I **a la altura de su
  fila/fragmento** (lema, lecturas con tipo y atribución, colectivas literales,
  comentarios desplegables); las **204 entradas pendientes** quedan en un
  desplegable al final de su capítulo, incluidas las 8 correcciones de frontera
  sin mapeo y el hueco explícito 278→280. La tarjeta del índice de experimentos
  lo indica. Todo marcado como borrador mecánico sin revisión humana.
- **Visor local MSK (2026-12-29):** `imitatio review serve` incorpora visor
  del facsímil MSK (botón «Manuscrito (MSK)») con navegación por página PDF,
  renderizado bajo demanda desde el PDF original (`/api/msk`,
  `/media/msk/<n>`), sin OCR ni colación. Por defecto abre PDF 31 (Libro I,
  cap. I); la página seleccionada se conserva al cambiar de página HIR/PUA.
  Incluye selector «Ir a capítulo…» del Libro I (25 capítulos) y muestra, si
  la página tiene inicio de capítulo, título, línea/fracción aproximada,
  incipit y estado `pending_review`. No se ha publicado el facsímil en la web
  pública todavía.
- **Mitigación Q-30 - fronteras de página de PUV (2026-12-29):** auditoría
  mecánica de las 109 fronteras entre las 110 páginas primarias del aparato
  (`manifests/audits/puv-book1-page-boundaries.json`, EDR-006):
  **39 `reprocess`**, **1 `unresolved_missing_scan_pages`** (PDF 278→280;
  falta la página impresa 131; no se cose a través del hueco), **1
  `separate_entries`** (PDF 357→358, lista `Explicit liber primus`),
  **68 `not_split`**, 0 ambiguas. La auditoría ordena por página impresa y
  registra la anomalía del escaneo: PDF 279 (impreso 133) precede al PDF 280
  (impreso 132); el orden lógico es 278 (130) → [falta 131] → 280 (132) →
  279 (133) → 282 (134). Los mapas de página PUV llevan notas corregidas.
  Reproceso con contexto de ambas páginas (run
  `puv-boundary-corrections-20261229-01`, 39/39 llamadas `completed`, 0 errores
  de esquema, **185 755 tokens** y **$0.510330 USD**; autorización marco,
  `--max-tokens 400000 --max-usd 3.00`, concurrencia 6), incluida la unidad
  compuesta especial 235→236 (S011+S012+S001) y 289→290 (S016+S001). La
  conversión con superposición
  (`data/variants/book-01/puv-boundary-corrections-20261229-01/`) declara
  **79 `call_id` originales sustituidos** (sin duplicados) y aporta 15
  variantes, 70 lecturas, 225 atestaciones, 25 comentarios, 8 pendientes sin
  mapeo y 1 pendiente explícito del hueco, todos `needs_review`; el cargador
  `load_converted_variants` omite las entradas originales sustituidas. Los
  artefactos originales quedan intactos. El Libro I vigente suma **887
  variantes, 2 397 lecturas, 6 551 atestaciones, 388 comentarios y 204
  pendientes** (cifras de la conversión previa a EDR-008; la capa vigente
  2026-12-30 es 1 066 / 2 860 / 7 951 / 388 / 11). La validación cruzada
  mecánica HIR↔PUA↔PUV se realizó después (siguiente punto); queda pendiente
  la revisión humana. Proceso y
  extrapolación en `docs/PUV_VARIANTS_PIPELINE.md` y `OPEN_QUESTIONS.md`
  (Q-30).
- **Validación cruzada HIR↔PUA + variantes PUV del Libro I (EDR-007,
  2026-12-29):** `src/imitatio/validation/cross_audit.py` y
  `scripts/validate_book1_cross_audit.py` (sin API ni coste) generan
  `manifests/audits/book-01-hir-pua-puv-cross-audit.json` (actualizado el
  2026-12-30 con la capa EDR-008): **556 casos** en 25 capítulos y 64
  secciones; **323** cubiertos por variantes PUV activas (94 ambos lados, 127
  solo HIR, 102 solo PUA; lectura HIR respaldada en 221 casos y PUA en 196;
  niveles de coincidencia 54 exacta / 233 contexto / 130 contexto_uno), **0**
  candidatos en entradas pendientes, **3** menciones en comentarios, **210** no
  reportadas (153 con forma superficial próxima, sin afirmar OCR/ortografía) y
  **20** mecánicas (17 `ocr_join_split`, 2 `pua_duplicate_fragment`, 1
  `paratext`). Ruido excluido
  solo para comparación: 1 marcador romano en HIR, 36 en PUA, 34 letras de
  nota OCR sueltas en PUA y 1 encabezado corrido PUA. La hipótesis queda en
  **`partial_not_confirmed`**; los 556 casos están en `needs_review`
  (`human_reviewed: false`) y la puntuación queda fuera de alcance. Detalle,
  método y límites en `docs/decisions/EDR-007-cross-audit-hir-pua-puv.md` y
  `docs/PUV_VARIANTS_PIPELINE.md` §6.
- **Sitio estático:** `imitatio web build` genera `publication/web/`
  (aire Bootstrap clásico circa 2010: contenedor de 940 px, barra gris con
  degradado, enlaces azules `#0088cc`, tablas rayadas, «well» y botones con
  degradado; responsive actual con flex/grid y mejora progresiva en `site.js`
  para menú móvil, filtro de fuentes y sección actual) con estado real, fuentes,
  estado vacío honesto de la edición, `CNAME` y `.nojekyll`. Incluye
  `experimentos/` (prueba de puntuación EDR-002, espacio de pruebas del
  responsable, índice con tarjetas y página `muestra-ocr-piloto.html` con las
  43 páginas del piloto en lectura mecánica sin revisar: HIR v3.1 text-only +
  PUA/PUV v3, lectura derivada primero y detalles técnicos plegados; generada
  por `scripts/build_ocr_experiment.py`).
  Publicado por GitHub Pages (origen «GitHub Actions»:
  `.github/workflows/pages.yml` ejecuta `imitatio web build` y despliega
  `publication/web/`) en <https://kempis.glosasdeguardia.es>.
  **Verificado en vivo (2026-12-28):** HTTPS 200 con certificado aprobado
  (caduca 2027-03-28) y `https_enforced: true`; portada, `styles.css`,
  `data/status.json`, `CNAME`, `experimentos/`, `experimentos.css` y
  `experimentos.js` responden 200. Flujo de despliegue: build 15 s, deploy
  16 s.

## 2. Fuentes del intake (hechos observados y verificados)

| ID | Archivo canónico (`file.path`) | Año portada | Bytes | Páginas | Prioridad | Uso |
|---|---|---|---:|---:|---|---|
| HIR | `corpus/editions/HIR/original/Hirsche - Kempensis.pdf` | 1891 (editio altera) | 7 646 924 | 431 | P0 | **Texto base** (Q-21) |
| PUA | `corpus/editions/PUA/original/Puyol - Aronensis.pdf` | 1886 | 39 352 636 | 584 | P0 | Activo |
| PUV | `corpus/apparatus/PUV/original/Variantes_du_livre_De_imitatione_Christi.pdf` | 1898 | 27 189 644 | 884 | P0 | Activo; **completo** (Q-02) |
| MSK | `corpus/manuscripts/MSK/original/C. brusselensis.pdf` | 1885 | 14 710 922 | 270 | P0 | Facsímil de control visual; **sin OCR ni colación ahora** |
| ADG | `PDFs/De Gregory - De Advocatis.pdf` (sin copia) | 1833 | 108 818 463 | 312 | P1 | **Sin usar por ahora** (Q-01) |
| ADP | `PDFs/Pickering - De-Advocatis.pdf` (sin copia) | 1851 | 6 748 709 | 359 | P1 | **Sin usar por ahora** (Q-01) |
| POH | `corpus/editions/POH/original/Pohl - Kempensis.pdf` | 1904 | 6 735 283 | 544 | P2 | Extra de contraste (Q-04) |
| ROS | `corpus/editions/ROS/original/Rosweydum - Kempensis.pdf` | 1658 | 9 393 620 | 275 | P2 | Extra de contraste (Q-04) |

- `PDFs/` es el intake inmutable (ignorado por Git). Cada fuente registra
  `file.path` y `file.intake_path` en `config/sources.yaml`; SHA-256 completos
  en `config/sources.yaml` y `manifests/sources/inventory.json`.
- **No disponibles** (`not_available`): `LUP`, `DEL`, `MSA`, `MSV`; `ADV`
  reservado sin asignar (Q-01, Q-03).
- **Derechos:** el responsable autorizó el 2026-12-28 el uso de todas las
  fuentes en todos los ámbitos (Q-05): `local_storage`, `local_processing`,
  `external_api_processing`, `public_metadata`, `public_transcription` y
  `public_facsimile` = `allowed`. Fuentes nuevas: `pending`.
- `MSK`: **offset inicial identificado (2026-12-29, pendiente de revisión
  humana):** PDF 30 = índice manuscrito (*Index capitulorum*), PDF 31 =
  inicio del Libro I, cap. I (`Incipit liber primus… Qui sequitur me…`),
  texto hasta PDF 260, PDF 261–267 en blanco, PDF 268–270 cubierta/cierre.
  **Libro I: PDF 31–72** (25 capítulos acotados visualmente en
  `foliation.yaml` → `book_i_chapters` con página, fracción vertical, línea
  aproximada e incipit; todos `pending_review`; páginas con dos capítulos:
  PDF 36 y 39); **Libro II comienza en PDF 73**. Foliación histórica,
  capítulos de Libros II–IV y verificación humana de posiciones siguen
  pendientes (Q-09, Q-14). Sin OCR ni colación automática (Q-18, Q-22).
  Registrado en `corpus/manuscripts/MSK/foliation.yaml` y `README.md`.

### Discrepancias especificación ↔ intake (detalle en `OPEN_QUESTIONS.md`)

| # | Discrepancia | Estado |
|---|---|---|
| D-01 | PUV: la spec hablaba de muestra; el ejemplar es completo (884 pp.) | **Resuelta** (Q-02) |
| D-02 | ADV: dos impresos (ADG 1833, ADP 1851); sin facsímil MSV | **Resuelta** (Q-01): sin usar por ahora; `ADV` sin asignar |
| D-03 | HIR: la spec ejemplificaba 1874; el ejemplar es 1891 | **Resuelta** (Q-21): 1891 es el texto base |
| D-04 | POH (1904) y ROS (1658) no estaban en la tabla §3.2 | **Resuelta** (Q-04): fuentes extra añadidas por el responsable |
| D-05 | LUP, DEL, MSA, MSV ausentes del intake | Abierta (Q-03) |
| D-06 | Facsímil MSK no empieza en la primera página del PDF | Anotada; offset pendiente (Q-09, Q-14) |

## 3. Qué está implementado (código)

| Módulo | Contenido | Estado |
|---|---|---|
| `core/config.py` | Detección de raíz (`IMITATIO_ROOT` o `config/project.yaml`), carga YAML | Hecho |
| `core/hashing.py` | SHA-256 de archivos y texto | Hecho |
| `core/paths.py` | Lista canónica de directorios + `ensure_project_dirs` | Hecho |
| `core/quota.py` | Cupo, zona horaria Europe/Madrid, libro JSONL, `check_quota`, `record_usage` (entrada + salida) | Hecho |
| `core/pricing.py` | Tarifas por millón desde `config/pricing.yaml`; solo con `status: active` calcula coste y permite ejecución real | Hecho |
| `models/source.py` | Modelos Pydantic v2: `Source`, `SourceFile` (con `path` e `intake_path`), `Rights`, `SourcesRegistry`; `usage_status` | Hecho |
| `ingest/registry.py` | Carga del registro, verificación real (bytes, SHA-256, páginas) | Hecho |
| `ingest/manifests.py` | Inventario, matriz de derechos, catálogo de testigos, bibliografía observada | Hecho |
| `ingest/page_maps.py` | Mapas de página curados (`config/page-maps.yaml` → `manifests/page-maps/<ID>.json`) con validación, duplicados y estado de revisión | Hecho |
| `images/pdf.py` | Inspección PDF, rangos de páginas, render PNG/TIFF con manifiesto, extracción de texto preexistente | Hecho |
| `api/base.py`, `api/openai_responses.py`, `api/simulated.py` | Interfaz de proveedor de visión; OpenAI Responses (salida estructurada estricta, imagen `detail: original`, reintentos acotados, sin razonamiento privado) y proveedor simulado | Hecho y validado contra el servicio real en el piloto de 43 páginas |
| `ocr/prompting.py`, `ocr/estimate.py` | Carga de prompt base + extensión y esquemas; estimación de tokens por parches (sin API) | Hecho |
| `ocr/runner.py` | Plan, `dry-run` por defecto, simulado, real con autorización/presupuesto/cupo, `--previous-run`, `--text-only`, `--concurrency` 1–8 con reserva de cupo/presupuesto por llamada en vuelo, caché, artefactos y manifiesto de run; avisos semánticos que marcan `needs_review` | Hecho |
| `publication/tei.py` | Subconjunto TEI mínimo (ADR-013): validador estructural sin dependencias externas y constructor de capítulos con cabecera, `<lb/>`, `<pb facs>`, notas y tipos de párrafo | Hecho |
| `scripts/export_book1_tei.py` | Exportación derivada del run OCR del Libro I a `exports/book-01/tei/<fuente>/chapter-NNN.xml` (por capítulo, con validación) | Hecho |
| `publication/web.py` + `publication/assets/{styles.css,site.js}` | Generador del sitio estático (estado, fuentes, edición, `data/status.json`, `CNAME`, `.nojekyll`), hoja de estilos de aire Bootstrap 2010 y mejora progresiva (menú móvil, filtro de fuentes, sección actual) | Hecho |
| `review/library.py`, `review/server.py` + `review/assets/{index.html,app.css,app.js}` | Interfaz local de revisión (prototipo de escritorio, `imitatio review serve`): imagen del PDF original + fragmentos provisionales/lectura/notas, zoom, texto diplomático y detalles plegables, panel reservado para MSK; solo lectura, sin API | Prototipo inicial |
| `cli/main.py` | Typer: `init`, `status`, `source …`, `images extract`, `embedded-ocr extract`, `page-map build|show`, `ocr estimate`, `ocr run`, `quota status`, `manifests build`, `web build` | Hecho |
| `scripts/ocr_q29_ab.py` | Experimento A/B Q-29 (una pasada vs. segunda pasada) con presupuesto, cupo, registro y artefactos propios | Hecho (6 llamadas reales, 84 276 tokens) |
| Resto de módulos (`extraction`, `normalization`, `alignment`, `collation`, `validation`, `review`, `bibliography`, `translation`, `database`) | Paquetes placeholder con docstring | Pendiente por fase |

### Datos derivados generados en `data/` (ignorados por Git)

- `data/images/HIR/300dpi/` — 82 páginas del Libro I (PDF 56–137; incluye las
  10 del piloto) + `manifest.json`.
- `data/images/PUA/300dpi/` — 92 páginas del Libro I (PDF 71–162; incluye las
  11 del piloto) + `manifest.json`.
- `data/images/PUV/300dpi/` — 119 páginas registradas (110 primarias del Libro I
  PDF 156–358, 15 de introducción y las 22 del piloto ya incluidas) +
  `manifest.json`; `data/images/PUV/150dpi/` conserva la prueba inicial de 2 páginas.
- `data/embedded-ocr/PUV/page-0001..0010.txt` + `manifest.json` (5 de 10 con texto).
- `data/embedded-ocr/HIR/page-0001..0002.txt` + `manifest.json`.
- `reports/costs/pilot-estimate-2026-12-28.json` (estimación local, ignorada).
- `data/ocr-runs/20261228-pilot-sample15-01/` — artefactos reales de la muestra
  inicial (manifiesto `run.json`, peticiones sin imagen, respuestas observables
  y 15 transcripciones mecánicas; ignorados por Git). En su momento: 8
  `completed`, 7 `needs_review`; hoy las 15 requieren revisión humana.
- `data/ocr-runs/20261228-pilot-rest28-01/` — artefactos reales del resto del
  piloto (43 páginas: 15 cacheadas y 28 nuevas; manifiesto, peticiones,
  respuestas y transcripciones validadas contra el esquema; ignorados por
  Git). Estado mecánico: 0 `completed`, 28 `needs_review`, 15 `cached`; al
  recalcularse los avisos, los 43 artefactos quedan `needs_review`. **Ninguna
  página revisada por humanos ni publicada como texto de la edición.**
- `data/ocr-runs/20261228-pilot-v3-pass2-01/` — artefactos reales del
  reprocesado v3 con segunda pasada EDR-005 (43 páginas; manifiesto,
  peticiones, respuestas y transcripciones validadas; ignorados por Git). 43
  `needs_review`; **ninguna revisada por humanos ni publicada como texto de la
  edición**.
- `data/ocr-runs/20261228-hir-v31-textonly-01/` — prueba HIR v3.1 text-only con
  concurrencia 2 (10 páginas; artefactos locales ignorados por Git); corchetes
  de continuación recuperados y reordenados en `reading_text`.
- `data/ocr-experiments/q29-ab-guiones-20261228/` — artefactos locales de la
  prueba A/B (manifiesto, peticiones, respuestas y salidas de las 6 llamadas;
  ignorados por Git).
- `data/ocr-runs/20261228-book1-ocr-v1-01/` — artefactos del OCR mecánico del
  Libro I (278 páginas; manifiesto, peticiones, respuestas y transcripciones
  validadas contra esquema; ignorados por Git). 275 `needs_review`, 3
  `completed`, 0 fallos; ninguna página revisada por humanos.
- `data/structured/book-01/` — fragmentos HIR/PUA, concordancia por capítulo y
  metadatos de capítulo (incluido aparato crítico HIR separado); derivados
  ignorados por Git. Resumen versionado en `manifests/fragments/book-01.json`.
- `data/ocr-cache/` — caché real por hash; ignorada por Git.
  `logs/api_usage.jsonl` — libro local de consumo (389 entradas; ignorado por
  Git).

No hay transcripciones revisadas en `data/transcriptions/` ni texto editorial
publicado; los artefactos del run son derivados mecánicos. Los manifiestos
registran SHA-256 del original y de cada derivado.

## 4. Configuración, prompts y esquemas

- `config/project.yaml` (stack Python+uv, rutas, políticas, perfil editorial,
  `punctuation_policy: modern_values_with_function_label`,
  `rhythm_policy: preserve_hirsche_and_tag_pauses`,
  `manuscript_collation_now: false`, `facsimile_publication:
  deferred_until_working_interface`, `repository_public: true`, licencias;
  `pilot`: Libro I caps. 1–3, `policies.manuscript_ocr: false`).
- `config/sources.yaml` (8 fuentes + `not_available`; única fuente de verdad de
  hashes, derechos, `usage_status`, `file.path` e `file.intake_path`).
- `config/witnesses.yaml` (**67 testigos / 68 siglas** de Puyol, extraídos del
  OCR de las páginas introductorias de PUV —PDF 44–45, 66–69, 103–104— con
  `scripts/build_puv_witness_catalog.py`): todos `pending_verification`;
  alias `p1`/`u1` → `W-AVEN2`, discrepancias tipográficas anotadas, libros
  presentes en orden impreso; ADR-012. Los 14 testimonios previos conservan
  sus identificadores y fuentes relacionadas.
- `config/models.yaml` (roles, `gpt-5.6-terra`, **cupo duro 10M/día** con
  `includes`, `timezone`, `reset_local_time`; rol `manuscript_transcription`
  deshabilitado; `printed_ocr` con `detail: original`, `max_output_tokens:
  12000` y `vision_tokenization`; `execution_policy` con `pricing_ref`,
  reintentos, timeout, `api_base_url`, caché y registro).
- `config/pricing.yaml` (**activo**, tarifas oficiales verificadas el
  2026-12-28: `gpt-5.6-terra`, Standard contexto corto, $2.00 entrada / $0.20
  entrada cacheada / $12.00 salida por 1M; la autorización de gasto es
  específica del run con `--max-tokens` y `--max-usd`, no general).
- `config/ocr.yaml`: `processing_version: printed-diplomatic-v3`; reglas
  EDR-005 (`long_s: normalize_to_s`, acentos `preserve_as_printed`, marcas de
  Hirsche `⟨marca⟩`, campos `marginalia`, `footnotes`, `reading_text`);
  `hyphenation_strategy: second_pass` integrada vía `previous_run`; prompts
  activos v3 (los v2 quedan `deprecated`); prompt de Hirsche **3.1.0** con
  reglas para continuaciones entre corchetes (no son notas marginales: se
  conservan en `text` y se reordenan en `reading_text`), validado en la prueba
  HIR text-only; `response_schema` 2.0.0. Segunda pasada sin imagen disponible
  con `--previous-run <run> --text-only` (probada con 10 páginas HIR y
  `--concurrency 2`: 92 802 tokens, $0.725983; corchetes recuperados en HIR
  62/64/66 y 0 corchetes en `reading_text`).
- `config/page-maps.yaml` (mapas curados página impresa ↔ PDF para HIR, PUA y
  PUV, con duplicados marcados; fuente de `manifests/page-maps/`).
- `config/ocr.yaml` (`processing_version: printed-diplomatic-v3`,
  `manuscript_ocr: false`, alcance del piloto, reglas EDR-005 y de puntuación
  EDR-002, reglas `msk` Q-18, `response_schema` 2.0.0 estricto).
  `config/normalization.yaml` (N0–N4), `config/collation.yaml`,
  `config/validation.yaml`.
- `config/publication/{devotional,bilingual,philological,complete,web}.yaml`
  (`web.yaml`: dominio, repo, carpeta de experimentos, licencias).
- **Prompts versionados** (frontmatter YAML + texto de `PROJECT_SPEC.md` §17):
  - `prompts/ocr/printed-diplomatic-v3.md` (base activa; EDR-005 y puntuación
    moderna etiquetada); `-v2.md` y `-v1.md` (`deprecated`).
  - `prompts/ocr/printed-diplomatic-hirsche-v3.md` (extensión Hirsche activa,
    marca `⟨marca⟩`); `-v2.md` y `-v1.md` (`deprecated`).
  - `prompts/ocr/printed-diplomatic-puyol-v3.md` (extensión Puyol activa,
    `marginalia`/`footnotes`); `-v2.md` y `-v1.md` (`deprecated`).
  - `prompts/extraction/puyol-variants-v1.md`.
  - `prompts/paleography/manuscript-diplomatic-v1.md` (`0.1.0-experimental`;
    solo referencia, no se usa por Q-22).
- **11 esquemas JSON Schema 2020-12** en `schemas/`: `source` (con
  `intake_path`), `page`, `page-map`, `transcription` (con objeto
  `punctuation` y funciones `orthographic`/`rhythm_pause`/`ambiguous`),
  `ocr-response` (subconjunto estricto de `transcription` que se envía al
  modelo: todos los campos en `required`, opcionales anulables y
  `additionalProperties: false`; incluye `reading_text`, `marginalia` y
  `footnotes` desde la versión 2.0.0), `passage`, `variant`, `attestation`,
  `commentary`, `decision`, `translation`.
- **Mapas de página generados** en `manifests/page-maps/{HIR,PUA,PUV}.json`
  (`imitatio page-map build`): HIR 82 páginas mapeadas / 10 del piloto
  (Libro I: PDF 56–137; texto 58–136; 137 en blanco); PUA 92 / 11 (Libro I:
  PDF 71–162; texto 73–161; 162 en blanco); PUV 145 / 22 del piloto + 30
  escaneos duplicados + 15 de introducción (Libro I: PDF primarios 156–358,
  110 páginas primarias; falta la p. impresa 131 en el ejemplar). Todos con
  `machine_prepared_pending_review` y `human_reviewed: false`. Generado con
  `scripts/build_book1_page_maps.py`; asignación de capítulos mecánica (HIR/PUA
  por aperturas; PUV por encabezados `CAP.` del OCR) y pendiente de revisión
  humana. Corregido un fallo de asignación en PUA (capítulos 152/153) y en PUV
  (VIS faltantes por falta de `import json`) el 2026-12-29: los tres mapas
  cubren los capítulos 1–25.
- **Imágenes del Libro I a 300 ppp:** HIR 82, PUA 92, PUV 110 páginas
  registradas en `data/images/{HIR,PUA,PUV}/300dpi/` (ignoradas por Git).
- **TEI mínimo (ADR-013):** `schemas/tei-imitatio.rng`,
  `publication/tei.py` (validador/constructor) y `tests/unit/test_tei_subset.py`;
  exportador por capítulo pendiente de los resultados OCR.
- **Ámbito OCR `book1`:** `build_plan`/`estimate_pilot` aceptan
  `scope="book1"` (278 páginas, techo 6 084 553 tokens / $45.529106); el run
  `20261228-book1-ocr-v1-01` está en marcha con `--concurrency 6`.
- **Fichas de fuentes** en `corpus/`: 8 disponibles (`metadata.yaml` +
  `README.md`) y 4 provisionales `not_available` (`LUP`, `DEL`, `MSA`, `MSV`);
  copias verificadas en `corpus/**/original/` (HIR, PUA, PUV, MSK, POH, ROS);
  `corpus/manuscripts/MSK/foliation.yaml` vacío (`not_collected`);
  `corpus/inbox/README.md`.
- **Manifiestos generados** por `imitatio manifests build`:
  `manifests/sources/inventory.json`, `manifests/rights/rights.json`,
  `manifests/witnesses/witnesses.json`,
  `manifests/bibliography/bibliography.json`.
- **Sitio estático** generado por `imitatio web build` en `publication/web/`:
  `index.html`, `styles.css`, `site.js`, `data/status.json`, `CNAME`,
  `.nojekyll` y `experimentos/{index.html,experimentos.css,experimentos.js}`
  (la carpeta `experimentos/` no la toca el generador).

## 5. Decisiones registradas

| ID | Decisión | Estado |
|---|---|---|
| ADR-001 | Arquitectura local-first | Aceptada (especificación) |
| ADR-002 | SQLite como estado editorial operativo | Aceptada; implementación diferida |
| ADR-003 | Capas L0–L10 y normalización reversible | Aceptada (especificación) |
| ADR-004 | OCR image-first, texto preexistente separado | Aceptada (especificación) |
| ADR-005 | Variantes stand-off, intervalos 0-based fin exclusivo | Aceptada (especificación) |
| ADR-006 | Cupo diario duro 10M tokens (entrada + salida, Europe/Madrid, reinicio 24:00; clave común coordinada) | Aceptada (responsable, Q-06/Q-07) |
| ADR-007 | Intake inmutable en `PDFs/` + copias verificadas versionadas en `corpus/.../original/` | Aceptada (revisada, Q-20) |
| ADR-008 | Python + uv como único stack | Aceptada (responsable) |
| ADR-009 | Repositorio público (CC BY 4.0 + MIT) y sitio estático en GitHub Pages | Aceptada (Q-24) |
| ADR-010 | Adaptador de OCR visual desacoplado, salida estricta y ejecución gobernada (dry-run, simulado, presupuesto, cupo, caché) | Aceptada (TASK-0005; ejecución real supervisada del piloto completo de 43 páginas) |
| EDR-001 | Hirsche texto base; ejemplar de 1891 (editio altera) | Aceptada (Q-21 resuelta) |
| EDR-002 | Grafía fiel de HIR; lectura editorial con puntuación moderna etiquetada (`orthographic`/`rhythm_pause`/`ambiguous`); capa L3 intacta | Aceptada (Q-17) |
| EDR-003 | División rítmica; MSK sin tocar ni colacionar ahora; facsímil diferido a la interfaz | Aceptada con puntos residuales (Q-18) |
| EDR-004 | Aparato negativo condicionado | Propuesta condicional (Q-19) |
| EDR-005 | Convenciones OCR: s alta→s, acentos, marcas de Hirsche `⟨marca⟩`, notas de Puyol separadas, `reading_text`; segunda pasada para guiones | Aceptada (Q-29; prueba A/B hecha) |

## 6. Tareas TASK-0001 … 0007

- **TASK-0001 — Fundación:** completada (repositorio, estructura, docs,
  configuración, `.env` local, Git y remoto GitHub `Kempis`).
- **TASK-0002 — Registro de fuentes:** completada en lo esencial; copias
  verificadas en `corpus/` (Q-20); mapas de página HIR/PUA/PUV preparados
  mecánicamente (pendientes de revisión humana) y duplicados internos de PUV
  registrados; faltan el offset de MSK, la detección de duplicados entre
  fuentes y la verificación bibliográfica con catálogos.
- **TASK-0003 — Imágenes y OCR preexistente:** implementado render PDF→PNG/TIFF
  con manifiesto y extracción separada del texto preexistente; faltan
  miniaturas, extracción de imágenes incrustadas e informe de páginas.
- **TASK-0004 — Esquema de OCR:** `transcription.schema.json` y
  `ocr-response.schema.json` (estricto para el modelo) listos con pruebas;
  faltan modelos Pydantic y validación con datos reales.
- **TASK-0005 — Adaptador GPT-5.6 Terra:** implementado según ADR-010
  (interfaz de proveedor, OpenAI Responses, salida estructurada, registro de
  costes, presupuesto, cupo, caché, `dry-run` por defecto y proveedor
  simulado). **Validado contra la API real** en el piloto autorizado de 43
  páginas (2026-12-28, 2 runs; 447 386 tokens, $2.115552 USD); cualquier run
  nuevo exige autorización expresa.
- **TASK-0006 — Gold standard:** pendiente.
- **TASK-0007 — OCR piloto:** **43 páginas reprocesadas con v3 y segunda
  pasada EDR-005** (run `20261228-pilot-v3-pass2-01`; 583 202 tokens,
  $2.945733 USD) tras dos runs v2 (447 386 tokens, $2.115552 USD). Acumulado
  del piloto: 1 030 588 tokens, $5.061285; con la prueba A/B total local
  1 114 864 tokens y $5.514684 (92 llamadas reales, 0 fallidas). **Las 43
  páginas están pendientes de revisión humana** (`needs_review`); la página
  experimental web muestra la versión v3 (lectura derivada, `text` y notas
  separadas) sin corregir.

## 7. Errores corregidos durante la fundación

- `hatchling` falló al construir el paquete porque faltaba `README.md` → creado.
- Prueba de hash: diferencia de fin de línea CRLF/LF en Windows → la prueba
  escribe bytes UTF-8 explícitos.
- `parse_page_range` aceptaba silenciosamente el rango vacío `"1,,2"` → ahora
  lanza `PageRangeError`.
- `.gitignore` inicial impedía re-incluir `.gitkeep` dentro de carpetas
  ignoradas → reescrito con patrón `dir/**` + excepciones.
- `zoneinfo` necesita `tzdata` en Windows para `Europe/Madrid` → añadido a
  `pyproject.toml`.
- Recuento de testimonios en documentación (decía 13) corregido a 14, que es
  lo que contiene `config/witnesses.yaml` y `manifests/witnesses/witnesses.json`.
- El `run()` de la CLI relanzaba `typer.Exit` fuera de Click y Python imprimía
  una traza al fallar una orden → ahora usa `sys.exit(2)` (salida limpia).
- En el esquema estricto de respuesta se sustituyó `const` por `enum` de un
  valor para máxima compatibilidad con Structured Outputs.

## 8. Cuestiones resueltas el 2026-12-28 (respuestas del responsable)

- **Q-01:** ADG y ADP (De Advocatis) por ahora sin usar; `ADV` sin asignar.
- **Q-02:** PUV es completo (884 pp.).
- **Q-04:** POH y ROS son fuentes extra añadidas por el responsable.
- **Q-05:** todas las fuentes son usables en todos los ámbitos.
- **Q-06:** cupo = tokens de entrada + salida; Europe/Madrid; reinicio 24:00.
- **Q-07:** clave común; el responsable coordina que no se use a la vez.
- **Q-08:** se puede enviar material a la API; se mantiene OCR image-first.
- **Q-17:** grafía de HIR sin modernizar; puntuación moderna con etiquetado
  `orthographic`/`rhythm_pause`/`ambiguous` (EDR-002).
- **Q-18:** MSK no se toca ni se colaciona ahora; lo hará el responsable en la
  aplicación; facsímil diferido a la interfaz (EDR-003).
- **Q-20:** copias verificadas de los PDFs en uso dentro de `corpus/` (ADR-007
  revisado).
- **Q-21:** Hirsche 1891 es la edición buena y texto base.
- **Q-22:** piloto = Libro I, caps. 1–3; **sin OCR del manuscrito**. Las 43
  páginas del piloto quedaron procesadas mecánicamente el 2026-12-28 (2 runs);
  pendientes de revisión humana.
- **Q-29:** convenciones EDR-005 decididas el 2026-12-28 (s alta→s, acentos
  conservados, marcas de Hirsche `⟨marca⟩`, notas de Puyol separadas, segunda
  pasada para guiones).
- **Q-24:** repositorio público CC BY 4.0 + MIT; sitio estático en
  `kempis.glosasdeguardia.es` (ADR-009).

## 9. Cuestiones abiertas prioritarias

1. **Q-14** — Correspondencia página impresa ↔ página PDF: mapas HIR/PUA/PUV
   preparados mecánicamente y usados en el piloto (pendientes de revisión
   visual humana); falta el offset de MSK.
2. **Q-19** — Criterio para aparato negativo (EDR-004).
3. **Q-16** — Tabla de correspondencia de siglas entre editores.
4. **Q-03 / Q-09 / Q-13 / Q-23** — Fuentes ausentes, offset de MSK, alcance de
   PUA y verificación bibliográfica con catálogos.
5. **Q-10 / Q-11 / Q-12 / Q-15 / Q-25 / Q-26 / Q-27 / Q-28** — cuestiones
   bibliográficas, técnicas y de alcance de prioridad media/baja.

## 10. Próximos pasos concretos (plan acordado 2026-12-28)

1. **Siglas PUV**: terminar OCR de intro (PDF 44–45, 66–69, 103–104), extraer
   catálogo completo de siglas/nombres/bibliotecas/signaturas y libros, y
   proponer la codificación de testigos y variantes (alias `p1`/`u1`, siglas
   literales, expresiones colectivas, excepciones, esquemas `variant`/
   `attestation`/`commentary`). Estado pendiente de verificación humana.
2. **Mapa y render del Libro I completo**: HIR PDF 58–137 (~80 pp), PUA PDF
   73–162 (~90 pp), PUV primarios PDF 156–358 (~111 pp, excluyendo duplicados);
   asignar capítulos 1–25, renderizar a 300 ppp y dejar
   `machine_prepared_pending_review`.
3. **Subconjunto TEI mínimo** y exportador por capítulo/fuente: título,
   subtítulo, argumento, marcas rítmicas, saltos de línea/página, capítulos,
   notas, abreviaturas e incertidumbres; validación con esquema.
4. **OCR Libro I HIR y PUA** por capítulos con prompts v3/v3.1 + segunda pasada
   text-only y `--concurrency 6` cuando el presupuesto lo permita; artefactos y
   TEI por capítulo.
5. **Párrafos y fragmentos**: segmentación, fragmentos numerados estables y
   concordancia HIR↔PUA con revisión humana.
6. **Variantes PUV del Libro I**: extracción estructurada multi-pasada con
   prompt que explicite la estructura esperada y el catálogo de siglas;
   codificación y validación.
7. **Colación y comprobación del Libro I** por fragmentos: HIR–PUA
   independiente, contraste PUV y revisión de discrepancias (posible pasada IA
   por fragmento).
8. **Interfaz de escritorio**: ampliar el prototipo local (`imitatio review
   serve`) con los fragmentos TEI numerados, imagen del PDF original y panel
   reservado para MSK; después edición/revisión.
9. **Revisión humana del piloto** (gold standard, ligaduras `æ`, avisos) y
   offset de MSK si se retoma (Q-09), sin tocar MSK ahora.

## 11. Limitaciones conocidas

- No se ha verificado ningún dato bibliográfico con catálogos externos.
- La capa de texto preexistente no se ha evaluado ni comparado todavía.
- Los modelos de datos `page`, `transcription`, `variant`, etc. existen como
  esquemas JSON, pero aún no como modelos Pydantic ni con datos reales.
- El sitio público muestra todavía el estado vacío de la edición: no hay
  transcripciones revisadas ni texto editorial que publicar.
- El adaptador de OpenAI está probado con transporte inyectado y se validó
  contra la API real en el piloto de 43 páginas (2026-12-28, 2 runs); el
  consumo real se obtuvo del campo `usage` de la API (447 386 tokens; 314 135 de
  entrada, 133 251 de salida, 62 072 cacheados). La salida real quedó muy por
  debajo del techo. La estimación de texto usa 3 caracteres/token y
  `max_output_tokens` como techo de salida.
- Los 43 artefactos del piloto son mecánicos y quedan `needs_review`: en el
  primer run, 8 `completed`/7 `needs_review`; una comprobación posterior
  detectó `lines: []` en 8 páginas con texto visible y `punctuation.signs: []`
  en 14 de 15. Se añadieron avisos automáticos para futuros runs: en el segundo
  run las 28 páginas nuevas quedaron `needs_review` y las 15 cacheadas se
  recalcularon igualmente como `needs_review`. Ninguna página es texto revisado
  o aprobado.
- Los mapas de página no han tenido revisión visual humana
  (`human_reviewed: false`).
- La introducción de PUV (pp. 1–5) está mapeada pero no renderizada ni
  estimada (queda fuera del piloto de caps. 1–3).
- La clave de API se probó con el piloto autorizado de 43 páginas (2 runs);
  no se ha lanzado ningún otro run real.
- En Windows, la consola puede mostrar mal algún carácter UTF-8 de salida de la
  CLI (p. ej. «—», tildes); los archivos se escriben siempre en UTF-8.
