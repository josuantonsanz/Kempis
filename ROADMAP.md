# ROADMAP.md — Fases, hitos y tareas

> Última actualización: 2026-12-30
> Detalle operativo diario en `STATUS.md`. La especificación manda: `PROJECT_SPEC.md` §35 y §45.

## Hitos tangibles (recomendación de `ideas_iniciales.md`)

| Hito | Resultado tangible | Estado |
|---:|---|---|
| 1 | Todos los libros registrados, con sus páginas extraídas y localizables. | En curso (registro de fuentes y hashes hecho; extracción de imágenes iniciada; mapas de página pendientes) |
| 2 | Una página de cada tipo documental transcrita por Terra y comparada con el original. | Piloto de 43 páginas procesado mecánicamente con Terra (HIR/PUA/PUV); comparación con el original y revisión humana pendientes |
| 3 | Introducción de Puyol digitalizada y catálogo completo de testimonios. | No iniciado (catálogo inicial de 14 testimonios en `config/witnesses.yaml`) |
| 4 | Primeras cinco páginas del aparato convertidas en datos consultables. | No iniciado |
| 5 | Primer capítulo de Hirsche y Puyol alineado automáticamente. | No iniciado |
| 6 | Primer capítulo contrastado con el facsímil del Bruxellensis. | No iniciado (contraste visual; sin OCR del manuscrito) |
| 7 | Primer aparato crítico generado automáticamente y revisado. | No iniciado |
| 8 | Primer capítulo bilingüe compuesto en PDF. | No iniciado |
| 9 | Primera edición digital interactiva. | No iniciado |
| 10 | Libro I completo. | No iniciado |

## Plan operativo acordado (2026-12-28): Libro I, TEI, variantes e interfaz

Orden de trabajo acordado con el responsable (autorización marco para llamadas
IA dentro de cupo y presupuesto; sin autorización por llamada):

1. **Siglas de PUV y catálogo de testigos.** OCR de las páginas introductorias
   necesarias (PDF 44–45 = pp. VI–VII, listas de siglas; PDF 66–69 = pp. 8–11,
   «Documents collationnés»; PDF 103–104 = pp. 35–36, «Tableau des mss»).
   Extraer la tabla completa de siglas de Puyol, nombres, bibliotecas,
   signaturas y libros presentes; resolver concordancias y alias (p. ej. `p1`/
   `u1` para Aven. 2); dejar estado `pending_verification`/`machine_extracted`.
   Codificar cada testigo con `witness_id` estable, `siglum` literal de Puyol,
   `siglum_system: puyol_1898`, alias y procedencia, y las variantes con los
   esquemas `variant`/`attestation`/`commentary` (atestaciones explícitas,
   expresiones colectivas sin expandir, excepciones, omisiones, presencia
   desconocida).
2. **Mapa de página y renderizado del Libro I completo**: HIR PDF 56–137
   (texto 58–136; 137 en blanco), PUA PDF 71–162 (texto 73–161; 162 en blanco),
   PUV primarios PDF 156–358 (110 páginas primarias; duplicados excluidos;
   falta la p. impresa 131 en el ejemplar). **[x] Mapa generado y validado
   (pendiente de revisión humana); [x] imágenes renderizadas a 300 ppp**
   (HIR 82, PUA 92, PUV 110 páginas registradas; incluye portadillas/blancos
   del mapa). Ámbito OCR `book1` añadido al runner/estimate: 278 páginas
   (HIR 79, PUA 89, PUV 110), techo 6 084 553 tokens / $45.529106.
3. **Subconjunto TEI mínimo**: **[x] diseño y esquema**
   (`docs/decisions/ADR-013-tei-subset.md`, `schemas/tei-imitatio.rng`,
   `publication/tei.py` con validador y constructor); cubre título, subtítulo,
   argumento, marcas rítmicas múltiples, saltos de línea y página, capítulos,
   notas, abreviaturas, incertidumbre y aparato. **[x] exportar por capítulo y
   fuente** (`scripts/export_book1_tei.py`, exportación derivada en
   `exports/book-01/tei/`; HIR/PUA/PUV 25 capítulos, 0 errores de validación).
4. **OCR del Libro I de HIR y PUA** por capítulos con prompts v3/v3.1 y segunda
   pasada text-only; usar `--concurrency 6` cuando el presupuesto lo permita;
   guardar artefactos y TEI por capítulo. **[x] primera pasada completa** del
   Libro I (HIR/PUA/PUV, 278 páginas, run `20261228-book1-ocr-v1-01`,
   3 892 960 tokens / $20,848539; 275 `needs_review`); **[ ] segunda pasada
   text-only / revisión humana** para páginas con avisos (`lines` o
   `punctuation.signs` vacíos).
5. **Limpieza, párrafos y fragmentos**: detectar párrafos/unidades, asignar
   fragmentos numerados estables y concordarlos HIR↔PUA (con revisión humana y
   sin inventar contenido). **[x] primera segmentación y concordancia mecánica
   provisional** (ADR-014): 64 fragmentos HIR `IC-B01-CNNN-UUU`, 534
   fragmentos PUA por versículo (excluidos encabezados de página), 0 sin pareja
   (similitud 0,84–1,00). **[x] alineación fina (ADR-015):** dentro de cada
   sección HIR se proyectan las divisiones PUA en 534 filas (0 desajustes de
   concatenación, 1 fila sin HIR por posible duplicado OCR) y la comparativa
   web muestra sección → filas finas HIR/PUA; **[ ] revisión humana y
   refinamiento**.
6. **Variantes de PUV del Libro I**: extracción estructurada con prompt que
   explicite la estructura esperada y el catálogo completo de siglas; una o
   varias pasadas con validación; codificación en variantes, atestaciones y
   comentarios. **[x] experimentos iniciales (2026-12-29)** sobre PDF 158 y 160:
   una pasada vs. dos pasadas (segmentación literal + transformación por
   unidad; prompts v1–v3), 268 954 tokens / $0,610667; dos pasadas v3 con 0
   errores de esquema, 0 siglas desconocidas y 34 lecturas en dos páginas
   (informe `docs/experiments/2026-12-29-extraccion-variantes-puv.md`).
   **[x] conversión inicial a `variant`/`attestation`/`commentary`**
   (`src/imitatio/extraction/variants.py`, `scripts/convert_puv_variants.py`;
   capítulo 1 completo: 8 páginas PUV, 32 variantes, 98 lecturas, 326
   atestaciones, 44 comentarios, 13 pendientes sin `passage_id`; ver
   `docs/experiments/2026-12-29-capitulo1-variantes-puv.md`). **[x] Libro I
   completo extraído y convertido (2026-12-29)**: 110/110 páginas primarias
   del aparato; extracción inicial 889 variantes, 2 364 lecturas, 6 431
   atestaciones, 411 comentarios y 216 pendientes (`needs_review`); lotes
   b1–b5 con 5 544 916 tokens / $10.100151 (ver `COSTS.md` §4.9).
   **[x] Auditoría de fronteras de página PUV y corrección Q-30 (EDR-006,
   2026-12-29):** 109 fronteras auditadas (39 `reprocess`, 1 hueco 278→280,
   1 `separate_entries`, 68 `not_split`), run
   `puv-boundary-corrections-20261229-01` (39/39, 185 755 tokens /
   $0.510330), 79 `call_id` originales sustituidos mediante superposición
   trazable; capa vigente con EDR-008 (2026-12-30): **1 066 variantes, 2 860
   lecturas, 7 951 atestaciones, 388 comentarios y 11 pendientes** (antes de
   EDR-008: 887 / 2 397 / 6 551 / 388 / 204). **[ ]** revisar muestras
   y revalidar `passage_id` con el texto de referencia limpio cuando esté
   disponible; falta la revisión humana de las correcciones y del aparato.
   Guía de proceso y extrapolación a los cuatro libros:
   `docs/PUV_VARIANTS_PIPELINE.md`.
7. **Colación y comprobación del Libro I por fragmentos**: alinear HIR–PUA de
   forma independiente, contrastar con PUV, revisar discrepancias (posible
   pasada de IA por fragmento); conservar evidencia, no confundir silencio con
   acuerdo y mantener revisión humana final. **[x] Auditoría cruzada mecánica
   HIR↔PUA + variantes PUV (EDR-007, 2026-12-29):**
   `manifests/audits/book-01-hir-pua-puv-cross-audit.json`; **556 casos**:
   265 cubiertos por PUV activo (58 ambos lados, 122 solo HIR, 85 solo PUA;
   180 con lectura HIR respaldada), 57 candidatos en pendientes sin mapeo,
   3 menciones en comentarios, 211 no reportadas (153 de forma próxima) y
   20 mecánicas; hipótesis `partial_not_confirmed`. **[ ]** revisión humana
   de los 556 casos y contraste con el texto limpio de referencia.
8. **Interfaz de escritorio**: prototipo local ya iniciado (`imitatio review
   serve`, ADR-011); **[x] ampliado** para mostrar las páginas del Libro I y los
   fragmentos HIR↔PUA (`IC-B01-CNNN-UUU`) junto a las imágenes HIR/PUA, con
   aparato crítico separado y panel MSK reservado; **[x] mesa de trabajo local
   editable (2026-12-30):** dos paneles (texto HIR/PUA/notas/variantes PUV
   editable y reordenable a la izquierda; página del PDF con zoom/arrastre y
   MSK con zoom a la derecha), capa de eventos local append-only sin modificar
   originales; falta el recorte automático por coordenadas de fragmento (los
   artefactos OCR no las guardan todavía); **[x] página web experimental**
   `publication/web/experimentos/libro-i.html` a dos columnas por capítulos
   (HIR/PUA, aparato PUV desplegable y 887 variantes PUV vigentes del Libro I
   a la altura de su fragmento, con superposición Q-30 y 204 pendientes
   visibles, sin revisión humana); **[x] experimento minimalista «Hirsche en
   verso»** (`publication/web/experimentos/hirsche-verso.html`: 25 capítulos,
   64 estancias, 1 506 líneas contadas, 536 notas marginales de Aronensis y
   190 de De Advocatis; borrador mecánico sin revisión humana); **[ ]** mostrar
   los fragmentos TEI numerados, edición/revisión y estado de verificación.
   **[x] offset inicial MSK identificado** (PDF 30 índice, PDF 31 Libro I
   cap. I; Libro I PDF 31–72; Libro II PDF 73; texto hasta PDF 260),
   **25 capítulos del Libro I acotados visualmente** en `foliation.yaml` y
   **visor local MSK** con navegación por página y salto a capítulo;
   **[ ]** foliación, capítulos de Libros II–IV, verificación humana de
   posiciones y publicación web del facsímil.

## Fases de `PROJECT_SPEC.md` §35

### Fase 0 — Fundación — **completada en lo esencial**
- [x] Crear repositorio y estructura de directorios (96 directorios; Git inicializado; remoto GitHub `Kempis`).
- [x] Extraer `PROJECT_SPEC.md` desde `ideas_iniciales.md` y aplicar enmiendas (v1.0.1 y v1.0.2).
- [x] Crear documentación inicial (`AGENTS.md`, `ROADMAP.md`, `STATUS.md`, `CHANGELOG.md`, `DECISIONS.md`, `CONTRIBUTING.md`, `GLOSSARY.md`, `BIBLIOGRAPHY.md`, `OPEN_QUESTIONS.md`, `COSTS.md`, `README.md`).
- [x] Configurar entorno reproducible (`uv`, `pyproject.toml`, `uv.lock`, Python ≥3.12).
- [x] Configurar Git (`.gitignore`, rama `main`, remoto `origin`).
- [x] Configurar `.env` local con la clave común de API (no versionado).
- [x] Registrar fuentes disponibles con SHA-256, bytes y páginas (`config/sources.yaml`, `imitatio source verify --all`).
- [x] Configuración inicial (`config/*.yaml`, perfiles de publicación).
- [x] Prompts versionados iniciales (`prompts/`).
- [x] Esquemas iniciales (`schemas/`).
- [x] CLI local mínima + pruebas sin API (`imitatio`, `pytest`).
- [x] Manifiestos inventariables (`imitatio manifests build`: inventario, derechos, testimonios, bibliografía).
- [x] Stack único Python + uv (ADR-008, instrucción del responsable).
- [x] Política de originales (ADR-007) y de cupo de API (ADR-006 con aclaraciones Q-06/Q-07).
- [x] Resolver identificadores `ADV` / fuentes nuevas: `ADG`/`ADP` sin usar por ahora; `POH`/`ROS` extra (Q-01, Q-04).
- [x] Derechos de las 8 fuentes autorizados en todos los ámbitos (Q-05).
- [x] Texto base confirmado: Hirsche 1891 (Q-21).
- [x] Alcance del piloto acordado: Libro I, caps. 1–3; sin OCR del manuscrito (Q-22).
- [x] ADR-007 revisado (Q-20): copias verificadas en `corpus/.../original/`.
- [ ] Completar fichas bibliográficas verificadas con catálogos (Q-23).
- [x] Licencia y visibilidad (Q-24, ADR-009): repositorio público CC BY 4.0 + MIT y sitio estático en GitHub Pages (`kempis.glosasdeguardia.es`).
- [x] Criterios editoriales de puntuación y ritmo (Q-17/Q-18, EDR-002/003): grafía fiel, puntuación moderna etiquetada; MSK sin colacionar ahora.

### Fase 1 — Ingesta — **iniciada**
- [x] Registro de archivos (8 PDFs) y hashes SHA-256.
- [x] Copias verificadas en `corpus/<categoría>/<ID>/original/` de las fuentes en uso (Q-20).
- [x] Extracción de metadatos PDF básicos (`pdfinfo`, `imitatio source inspect`).
- [x] Comando `imitatio images extract` (render PNG/TIFF con manifiesto).
- [x] Comando `imitatio embedded-ocr extract` (texto preexistente separado).
- [ ] Extracción de imágenes incrustadas originales sin recompresión (si procede).
- [ ] Miniaturas para interfaz.
- [~] Mapas de página (`manifests/page-maps/`): HIR, PUA y PUV preparados mecánicamente (`config/page-maps.yaml` → `imitatio page-map build`; `machine_prepared_pending_review`, pendientes de revisión visual humana), con PUV pp. 1–5 y 68–89 y duplicados excluidos. Falta el inicio del facsímil en MSK (Q-09, Q-14).
- [ ] Inventario completo de páginas y estados de tratamiento.
- [ ] Detectores de duplicados entre fuentes.
- [x] Derechos de las 8 fuentes registrados y autorizados (Q-05).

### Fase 2 — OCR — **piloto completo procesado mecánicamente; pendiente de revisión humana**
- [x] Adaptador de API con cupo duro de 10M tokens/día (entrada + salida, Europe/Madrid, reinicio 24:00), caché, dry-run, proveedor simulado y registro (TASK-0005, ADR-010). Validado contra la API real en el piloto de 43 páginas.
- [x] Estimación técnica del piloto: 43 páginas renderizadas a 300 ppp; techo de 862 157 tokens (8,62 % del cupo diario); muestra de 15 páginas (techo 308 181 tokens).
- [x] Tarifas oficiales verificadas y activadas (`config/pricing.yaml`, 2026-12-28).
- [ ] Comparación de OCR (preexistente vs. Terra).
- [ ] Primer gold standard (TASK-0004, TASK-0006).
- [~] OCR piloto (TASK-0007): Libro I, capítulos 1–3 (HIR, PUA, PUV); sin OCR del manuscrito. **43 páginas procesadas mecánicamente en dos runs v2** (`20261228-pilot-sample15-01` y `20261228-pilot-rest28-01`; 43 llamadas, 0 fallos; 447 386 tokens, $2.115552 USD), todas `needs_review` y pendientes de revisión humana.
- [x] Convenciones EDR-005 (Q-29): s alta→`s`, acentos conservados, marcas de Hirsche como `⟨marca⟩`, notas de Puyol en `marginalia`/`footnotes`, `reading_text`; prompts v3 y esquema 2.0.0 activos.
- [x] Prueba A/B Q-29 (`q29-ab-guiones-20261228`): 3 páginas × 2 variantes, 6 llamadas, 84 276 tokens, $0.453399; la segunda pasada conserva mejor acentos, ligaduras, líneas y número de página. Estrategia adoptada: segunda pasada.
- [x] Integrar la segunda pasada EDR-005 en el runner: `imitatio ocr run --previous-run <run>` añade la transcripción previa como apoyo, incluye su hash en la clave de caché y presupuesta los tokens extra.
- [x] Reprocesar las 43 páginas del piloto con v3 y segunda pasada EDR-005: run `20261228-pilot-v3-pass2-01` (43/43, 0 fallos, 583 202 tokens, $2.945733; todas `needs_review`). Página experimental actualizada con lectura derivada, `text` y notas separadas.
- [x] Concurrencia modesta en el runner: `imitatio ocr run --concurrency N` (1–8), reserva de cupo/presupuesto y parada al primer fallo; probada con proveedor simulado/fake (sin llamadas reales).
- [x] Prueba HIR v3.1 text-only con concurrencia 2 (`20261228-hir-v31-textonly-01`): corchetes de continuación recuperados y reordenados; segunda pasada sin imagen validada. Falta recomponer la página experimental y decidir si se reprocesan las 43 páginas en text-only.
- [ ] Revisión humana de los artefactos v3 y promoción a L3; después, extracción de variantes.

### Fase 3 — Metodología de Puyol — **planificada**
- [ ] Digitalizar introducción (prioridad apartados III, VII, IX).
- [ ] Catálogo de testimonios y sistemas de siglas (catálogo inicial en `config/witnesses.yaml`).
- [ ] Reglas documentadas del aparato y expresiones colectivas.
- [ ] Fichas metodológicas y pruebas (TASK-0008).

### Fase 4 — Extracción de variantes — **planificada**
- [ ] Esquemas de entradas, lecturas, atestaciones, comentarios (TASK-0009).
- [ ] Páginas 68–72 de PUV; validación contra los 13 casos del capítulo I.
- [ ] Validación de siglas y continuidad entre páginas (PUV completo, Q-02).

### Fase 5 — Ediciones continuas — **planificada**
- [ ] Transcribir Hirsche (capítulo I) y Puyol Aronensis (capítulo I).
- [ ] Identificar unidades y miembros rítmicos.
- [ ] Normalizar (N0–N4) y alinear (TASK-0010).

### Fase 6 — Facsímil — **planificada**
- [ ] Registrar MSK; mapa folios↔Hirsche (offset tras la introducción de Ruelens); localizar Libro I, cap. I.
- [ ] Contraste visual con Hirsche (TASK-0011); **sin OCR automático del manuscrito** (Q-22).

### Fase 7 — Auditoría — **planificada**
- [ ] Colación independiente HIR–PUA; contraste con PUV; evidencia MSK.
- [ ] Interfaz de revisión; detección de discrepancias (TASK-0012, TASK-0013).

### Fase 8 — Publicación piloto — **planificada**
- [ ] Aparato, traducción provisional, TEI, PDF bilingüe, edición HTML (TASK-0014).

### Fase 9 — Libro I — **planificada**
- [ ] Procesamiento progresivo y revisión por capítulos (requiere autorización de coste y alcance).

### Fase 10 — Obra completa — **planificada**
- [ ] Libros II–IV, concordancias, índices, introducción definitiva y publicación completa.

## Tareas de `PROJECT_SPEC.md` §45

| Tarea | Descripción | Estado |
|---|---|---|
| TASK-0001 | Fundación del repositorio | **Completada** |
| TASK-0002 | Registro de fuentes (Source, SourceFile, hash, verificación, mapa de páginas) | **Parcial**: modelos, registro, hash, verificación; mapas de página HIR/PUA/PUV preparados mecánicamente (pendientes de revisión humana; MSK pendiente) y duplicados internos de PUV registrados. Falta detector de duplicados entre fuentes |
| TASK-0003 | Extracción de imágenes (PDF→imágenes, OCR preexistente, manifiestos) | **Parcial**: renderizado + texto preexistente + manifiestos. Faltan miniaturas, imágenes incrustadas y informe de páginas |
| TASK-0004 | Esquema de OCR | **Parcial**: `transcription.schema.json` y `ocr-response.schema.json` 2.0.0 (estricto; `reading_text`, `marginalia`, `footnotes`) listos y validados con datos reales; faltan modelos Pydantic |
| TASK-0005 | Adaptador GPT-5.6 Terra (interfaz, caché, costes, cupo) | **Implementado y validado en real** (ADR-010): interfaz de proveedor, OpenAI Responses, simulado, dry-run, salida estructurada, presupuesto, cupo y caché. Ejecución real: piloto de 43 páginas en 2 runs (447 386 tokens, $2.115552 USD) |
| TASK-0006 | Muestra de referencia (gold standard) | Pendiente |
| TASK-0007 | OCR piloto (con autorización): Libro I, caps. 1–3; sin manuscrito | **Parcial**: 43/43 páginas reprocesadas con v3 y segunda pasada EDR-005 (run `20261228-pilot-v3-pass2-01`; 583 202 tokens, $2.945733; 43 `needs_review`, 120 marginalia, 36 footnotes, 0 s altas). Pendiente revisión humana y promoción a L3 |
| TASK-0008 | Introducción de Puyol | Pendiente |
| TASK-0009 | Extracción de variantes | Pendiente |
| TASK-0010 | Texto continuo | Pendiente |
| TASK-0011 | Facsímil (control visual, sin OCR del manuscrito) | Pendiente |
| TASK-0012 | Primera auditoría | Pendiente |
| TASK-0013 | Interfaz mínima | Pendiente |
| TASK-0014 | Publicación piloto | Pendiente |
