# DECISIONS.md — Índice de decisiones arquitectónicas y editoriales

Cada decisión importante se documenta individualmente en `docs/decisions/`.
No se borran las decisiones obsoletas: se marcan como superadas.

- **ADR** = Architecture Decision Record.
- **EDR** = Editorial Decision Record.

## Arquitectura

| ID | Título | Estado | Fecha |
|---|---|---|---|
| [ADR-001](docs/decisions/ADR-001-local-first.md) | Arquitectura local-first | Aceptada (especificación) | 2026-12-28 |
| [ADR-002](docs/decisions/ADR-002-sqlite.md) | SQLite como estado editorial operativo | Aceptada; implementación diferida | 2026-12-28 |
| [ADR-003](docs/decisions/ADR-003-documentary-layers.md) | Capas documentales L0–L10 y normalización reversible | Aceptada (especificación) | 2026-12-28 |
| [ADR-004](docs/decisions/ADR-004-image-first-ocr.md) | OCR image-first e independiente del texto preexistente | Aceptada (especificación) | 2026-12-28 |
| [ADR-005](docs/decisions/ADR-005-stand-off-variants.md) | Variantes y anclajes en posición externa (stand-off) | Aceptada (especificación) | 2026-12-28 |
| [ADR-006](docs/decisions/ADR-006-api-daily-quota.md) | Cupo diario duro de 10M de tokens para GPT-5.6 Terra (entrada + salida, Europe/Madrid, reinicio 24:00) | Aceptada (decisión del responsable, Q-06/Q-07) | 2026-12-28 |
| [ADR-007](docs/decisions/ADR-007-originals-in-place-intake.md) | Intake inmutable en `PDFs/` y copias verificadas en `corpus/.../original/` | Aceptada (revisada, Q-20) | 2026-12-28 |
| [ADR-008](docs/decisions/ADR-008-python-uv-stack.md) | Python + uv como único stack de desarrollo | Aceptada (instrucción del responsable) | 2026-12-28 |
| [ADR-009](docs/decisions/ADR-009-public-repo-static-site.md) | Repositorio público con licencia de atribución y sitio estático en GitHub Pages | Aceptada (Q-24) | 2026-12-28 |
| [ADR-010](docs/decisions/ADR-010-ocr-api-adapter.md) | Adaptador de OCR visual desacoplado, con salida estricta y ejecución gobernada | Aceptada (TASK-0005; ejecución real supervisada del piloto completo de 43 páginas) | 2026-12-28 |
| [ADR-011](docs/decisions/ADR-011-local-review-ui.md) | Interfaz local de revisión y mesa de trabajo editable (texto + imagen, roles, orden, variantes, zoom y MSK; capa local sin tocar originales) | Aceptada (prototipo ampliado 2026-12-30) | 2026-12-28 |
| [ADR-012](docs/decisions/ADR-012-puyol-witness-encoding.md) | Codificación de los 67 testigos / 68 siglas de Puyol y de sus variantes | Aceptada como propuesta; catálogo pendiente de verificación humana | 2026-12-28 |
| [ADR-013](docs/decisions/ADR-013-tei-subset.md) | Subconjunto TEI mínimo para las transcripciones del Libro I (títulos, argumento, marcas rítmicas, líneas, páginas, notas, incertidumbre, aparato) | Aceptada; esquema, validador y exportador iniciales implementados | 2026-12-28 |
| [ADR-014](docs/decisions/ADR-014-fragment-segmentation.md) | Segmentación provisional en fragmentos (`IC-B01-CNNN-UUU` HIR) y concordancia automática HIR↔PUA | Aceptada como propuesta mecánica provisional, pendiente de revisión humana | 2026-12-29 |
| [ADR-015](docs/decisions/ADR-015-fine-alignment.md) | Alineación fina HIR↔PUA: sección HIR como división principal y filas finas por división PUA, sin alterar el texto de HIR | Aceptada como propuesta mecánica provisional, pendiente de revisión humana | 2026-12-29 |
| [ADR-016](docs/decisions/ADR-016-public-reader-site.md) | Lector público minimalista del Libro I en GitHub Pages: Puyol/Hirsche, índice de capítulos, texto central, Info con testigos y aparato en popover sin enlaces a PDF | Aceptada (decisión del responsable) | 2026-12-30 |
| [ADR-017](docs/decisions/ADR-017-multibook-pipeline.md) | Pipeline multi-libro (Libros I–IV) y mapas de página de los Libros II–IV sin API | Aceptada (fase previa al OCR) | 2026-12-30 |

## Edición

| ID | Título | Estado | Fecha |
|---|---|---|---|
| [EDR-001](docs/decisions/EDR-001-hirsche-base-text.md) | Texto base: edición de Karl Hirsche, ejemplar de 1891 (editio altera) | Aceptada; ejemplar de 1891 confirmado (Q-21) | 2026-12-28 |
| [EDR-002](docs/decisions/EDR-002-orthography.md) | Ortografía y puntuación de la edición | Aceptada (Q-17): grafía fiel, puntuación moderna etiquetada | 2026-12-28 |
| [EDR-003](docs/decisions/EDR-003-rhythmic-division.md) | División rítmica: manuscrito, Hirsche y castellano | Aceptada con puntos residuales (Q-18) | 2026-12-28 |
| [EDR-004](docs/decisions/EDR-004-negative-apparatus.md) | Aparato negativo solo si está respaldado | Propuesta condicional | 2026-12-28 |
| [EDR-005](docs/decisions/EDR-005-ocr-conventions.md) | Convenciones de transcripción OCR: s alta→s, acentos, marcas de Hirsche como `⟨marca⟩`, notas de Puyol separadas y `reading_text` | Aceptada (Q-29; segunda pasada elegida en prueba A/B) | 2026-12-28 |
| [EDR-006](docs/decisions/EDR-006-puv-page-boundaries.md) | Unidades de PUV partidas entre páginas (Q-30): auditoría por página impresa, reproceso con ambas páginas y superposición trazable sin modificar originales | Mitigación técnica aplicada (Libro I; revisión humana pendiente) | 2026-12-29 |
| [EDR-007](docs/decisions/EDR-007-cross-audit-hir-pua-puv.md) | Auditoría cruzada HIR ↔ PUA + variantes PUV (Libro I): comparación normalizada por capítulo y clasificación trazable de diferencias sin corregir lecturas | Auditoría mecánica aplicada (Libro I; hipótesis parcial, revisión humana pendiente) | 2026-12-29 |
| [EDR-008](docs/decisions/EDR-008-puv-verse-alignment.md) | Referencia del aparato PUV a capítulos/títulos/versículos de Puyol, orden de imprenta y agrupación en la mesa de trabajo | Aceptada como criterio mecánico (Libro I; revisión humana pendiente) | 2026-12-30 |
| [EDR-009](docs/decisions/EDR-009-paginated-edition-apparatus.md) | Edición por secciones y aparato crítico tradicional (Puyol, primera entrega): capítulo → secciones de corrido, variantes inline en popover, leyenda y descripciones breves de testigos | Aceptada como criterio mecánico y borrador de solo lectura (revisada 2026-12-30; revisión humana pendiente) | 2026-12-30 |

## Decisiones operativas registradas fuera de ADR/EDR

- **2026-12-28** — El registro canónico de fuentes es `config/sources.yaml`; los
  hechos de archivo se verifican con `imitatio source verify`.
- **2026-12-28** — Los documentos bibliográficos solo consignan datos observados
  en portada/ejemplar con estado "pendiente de verificación"; los desconocidos
  quedan como `null`/`unknown`.
- **2026-12-28** — La clave `OPENAI_API_KEY` se guarda únicamente en `.env`
  local (ignorado por Git), tomada de un proyecto hermano del responsable.
- **2026-12-28** — Los identificadores `POH` y `ROS` corresponden a fuentes
  **extra** añadidas por el responsable (Q-04 resuelta); `ADG` y `ADP` son los
  dos impresos del De Advocatis registrados pero **sin usar por ahora**
  (`usage_status: not_used_for_now`; Q-01 resuelta); `ADV` queda reservado sin
  asignar. Ver `config/sources.yaml` y `OPEN_QUESTIONS.md`.
- **2026-12-28** — Todo el desarrollo se hace en **Python + uv** (ADR-008),
  por instrucción expresa del responsable del proyecto.
- **2026-12-28** — **Derechos (Q-05):** el responsable autoriza el uso de todas
  las fuentes registradas en todos los ámbitos (`allowed`): almacenamiento y
  procesamiento local, envío a API, metadatos, transcripción y facsímil
  públicos. Fuentes nuevas partirán de `pending`.
- **2026-12-28** — **Cupo de API (Q-06/Q-07):** tokens de entrada + salida;
  día local Europe/Madrid con reinicio a las 24:00; clave común con otros
  proyectos del responsable, que coordina su uso no simultáneo. Ver ADR-006.
- **2026-12-28** — **Piloto OCR (Q-22):** Libro I, capítulos 1–3, fuentes
  impresas (HIR, PUA, PUV); **sin OCR del manuscrito** (MSK queda como
  facsímil de control/consulta visual). Acordado el alcance; las 43 páginas del
  piloto se procesaron mecánicamente el 2026-12-28 en dos runs, pendientes de
  revisión humana.
- **2026-12-28** — **PUV completo (Q-02)** y **HIR 1891 como texto base
  (Q-21)**, con `PROJECT_SPEC.md` actualizado a v1.0.1.
- **2026-12-28** — **Repositorio GitHub `Kempis`**: repositorio remoto bajo
  `josuantonsanz/Kempis` para ir subiendo el proyecto; los originales `PDFs/`,
  `.env` y derivados siguen ignorados por Git. Visibilidad y licencia
  definitivas pendientes (Q-24).
- **2026-12-28** — La clave `OPENAI_API_KEY` (común, tomada de un proyecto
  hermano) está solo en `.env` local (ignorado). En el momento de ese registro
  no se había realizado ninguna llamada; después se ejecutaron los dos runs
  autorizados del piloto (ver entradas finales).
- **2026-12-28** — **Puntuación y ritmo (Q-17/Q-18; EDR-002/003):** la grafía
  de HIR se conserva; la lectura editorial usa puntuación moderna y cada signo
  visible se etiqueta `orthographic` / `rhythm_pause` / `ambiguous` (capa L3
  intacta, sin signos inventados). MSK no se toca ni se colaciona ahora: lo
  hará el responsable en la aplicación; el facsímil espera a la interfaz.
- **2026-12-28** — **Copias verificadas (Q-20; ADR-007 revisado):** HIR, PUA,
  PUV, MSK, POH y ROS se copiaron byte a byte y verificados por SHA-256 en
  `corpus/<categoría>/<ID>/original/` (versionadas). `PDFs/` sigue siendo el
  intake inmutable. ADG/ADP siguen solo en `PDFs/`.
- **2026-12-28** — **Repositorio público y sitio (Q-24; ADR-009):** repo
  público, contenido y documentación CC BY 4.0, código MIT; sitio estático
  de aire Bootstrap clásico circa 2010 (2.3: contenedor de 940 px, barra gris
  con degradado, enlaces azules `#0088cc`, tablas rayadas, «well», etiquetas y
  botones con degradado), con responsive actual (flex/grid y media queries) y
  mejora progresiva en `site.js` (menú móvil, filtro de fuentes y sección
  actual), generado por `imitatio web build` en `publication/web/`, publicado
  por GitHub Pages (origen GitHub Actions: `.github/workflows/pages.yml`) en
  <https://kempis.glosasdeguardia.es>, con `experimentos/` propio del
  responsable que el generador no borra. `estilo-neobrutalista.md` se conserva
  como referencia histórica de una propuesta anterior no aplicada.
- **2026-12-28** - `docs/LLM_UI_SMELLS.md` se incorpora al repositorio como
  guía de diseño de interfaces (texto de dominio público); el sitio web sigue
  sus reglas.
- **2026-12-28** - **Mapas de página (Q-14, preparación del piloto):** se
  definen en `config/page-maps.yaml` y se generan en `manifests/page-maps/`.
  Son mapas preparados mecánicamente (`machine_prepared_pending_review`,
  `human_reviewed: false`): HIR PDF 58–67 (pp. 3–12), PUA PDF 73–83
  (pp. 1–11) y PUV PDF 156–171 + 192–197 (pp. 68–89, 22 páginas primarias,
  con 30 escaneos duplicados excluidos); para PUV se mapean además las
  pp. 1–5 de introducción (primarias PDF 29–33) y sus copias. El offset del
  facsímil de MSK sigue pendiente y MSK no se toca (Q-09/Q-18).
- **2026-12-28** - **Preparación técnica del piloto OCR:** se renderizan 43
  páginas a 300 ppp en `data/images/` (HIR 10, PUA 11, PUV 22) y se genera
  una estimación técnica local de cupo (techo de 862 157 tokens = 8.62 % del
  cupo diario; sin llamadas). Se implementa TASK-0005 según ADR-010
  (`dry-run` por defecto, proveedor simulado, `--real` con autorización,
  presupuesto, cupo, caché y registro, tarifas en `config/pricing.yaml`).
  En ese momento ninguna llamada real estaba autorizada.
- **2026-12-28** — **Tarifas activas y muestra inicial del piloto OCR:**
  verificada la tarifa oficial vigente de `gpt-5.6-terra` (Standard, contexto
  corto: $2 / $0.20 / $12 por 1M) y activado `config/pricing.yaml` con
  autorización expresa y específica del responsable para la muestra de 15
  páginas (HIR PDF 58–62, PUA PDF 73–77, PUV PDF 156–160) con
  `--max-tokens 320000 --max-usd 3.00`. Run `20261228-pilot-sample15-01`
  completado: 15/15 páginas, 0 fallos, 167 268 tokens (1.673 % del cupo diario),
  $0.800548 USD; 8 `completed`/7 `needs_review`. Comprobación posterior:
  `lines` vacío en 8 páginas y `punctuation.signs` vacío en 14 de 15, por lo
  que las 15 páginas requieren revisión humana; se añadieron avisos automáticos
  para futuros runs. Las 28 páginas restantes quedaron pendientes de nueva
  autorización.
- **2026-12-28** — **Resto del piloto OCR y página experimental:** con la
  autorización del responsable para seguir transcribiendo, se ejecutó el run
  `20261228-pilot-rest28-01` (`--max-tokens 560000 --max-usd 4.50`): 43 páginas
  planificadas, 15 aciertos de caché, 28 llamadas nuevas, 0 fallos, 280 118
  tokens y $1.315004 USD. Acumulado del piloto: 43 páginas, 43 llamadas reales,
  447 386 tokens (4.474 % del cupo diario) y $2.115552 USD; todas las páginas
  quedan `needs_review` y pendientes de revisión humana. Se publica la
  transcripción mecánica sin corregir en la página experimental
  `publication/web/experimentos/muestra-ocr-piloto.html` (generada por
  `scripts/build_ocr_experiment.py`), marcada como no perteneciente a la
  edición. Se registra Q-29 (marcas de Hirsche, acentos y s alta) como criterio
  filológico pendiente del responsable.
- **2026-12-28** — **Autorización marco de llamadas IA:** el responsable indica
  que no se le pida autorización para cada llamada de IA; si hay presupuesto y
  cupo, puede ejecutarse. Se conservan la estimación previa, los topes por
  ejecución, el cupo diario duro y el registro; los procesos masivos que no
  quepan en el presupuesto/cupo se consultan antes.
- **2026-12-28** — **Concurrencia modesta del OCR:** el runner admite
  `--concurrency` 1–8 (por defecto 1, secuencial), con reserva previa de cupo
  y presupuesto por llamada en vuelo, comprobación de cupo con las reservas y
  bloqueo del libro de consumo; al primer fallo deja de programar páginas
  nuevas. Sin llamadas reales nuevas; coste 0. Ver `ocr/runner.py` y
  `core/quota.py`.
- **2026-12-28** — **Convenciones EDR-005 y prueba A/B Q-29:** el responsable
  decide normalizar la s alta a `s`, conservar acentos y diacríticos, usar
  `⟨marca⟩` para las marcas de Hirsche, separar notas marginales/a pie de Puyol
  y probar la corrección de guiones en una pasada o en segunda pasada. Se
  activan prompts v3 y esquema de respuesta 2.0.0. La prueba
  `q29-ab-guiones-20261228` (6 llamadas, 84 276 tokens, $0.453399; 0 errores de
  esquema) muestra que la segunda pasada conserva mejor acentos, ligaduras `æ`,
  número de página y líneas físicas. Se adopta la segunda pasada; su
  integración en el runner (`--previous-run`, integrada) y el reprocesado de
  las 43 páginas se ejecutó con autorización expresa: run
  `20261228-pilot-v3-pass2-01`, 43/43 páginas, 0 fallos, 583 202 tokens y
  $2.945733 USD; todas `needs_review`, 120 notas marginales y 36 a pie.
- **2026-12-28** — **HIR v3.1 text-only y concurrencia:** prueba autorizada
  `20261228-hir-v31-textonly-01` (10 páginas HIR, `--previous-run
  20261228-pilot-rest28-01 --text-only --concurrency 2`; 92 802 tokens,
  $0.725983). Valida la regla de corchetes de continuación y la segunda pasada
  sin imagen; todas `needs_review`.

## Plantilla para nuevas decisiones

```markdown
# ADR-NNN / EDR-NNN — Título

- Estado: propuesta | aceptada | superada
- Fecha: YYYY-MM-DD
- Responsable:
- Sustituye a:

## Contexto
## Problema
## Alternativas
## Decisión
## Justificación
## Consecuencias
```
