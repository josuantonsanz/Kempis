# OPEN_QUESTIONS.md — Cuestiones abiertas

> Última actualización: 2026-12-29
> Ninguna cuestión de este documento debe resolverse por suposición de un
> agente. Las decisiones filológicas y de alcance corresponden al responsable
> del proyecto. Cuando se resuelve una cuestión se anota la respuesta con fecha
> y, si procede, se abre o actualiza ADR/EDR.

## Leyenda

- **Tipo:** `filológica` · `bibliográfica` · `técnica` · `derechos` · `alcance`
- **Prioridad:** `alta` · `media` · `baja`
- **Estado:** `abierta` · `en espera del responsable` · `resuelta (fecha)`

## Índice

| ID | Título | Tipo | Prioridad | Estado |
|---|---|---|---|---|
| Q-01 | Asignación del identificador `ADV` (ADG / ADP) | técnica / alcance | alta | **resuelta 2026-12-28** |
| Q-02 | Alcance real de PUV (884 pp. frente a «muestra») | bibliográfica | alta | **resuelta 2026-12-28** |
| Q-03 | Fuentes ausentes: LUP, DEL, MSA, MSV | alcance | media | abierta |
| Q-04 | Fuentes extra: POH, ROS | alcance | media | **resuelta 2026-12-28** |
| Q-05 | Estados de derechos (`rights`) de las 8 fuentes | derechos | alta | **resuelta 2026-12-28** |
| Q-06 | Interpretación del cupo diario de 10M tokens | técnica / alcance | alta | **resuelta 2026-12-28** |
| Q-07 | Clave API común con proyectos hermanos | técnica / alcance | alta | **resuelta 2026-12-28** |
| Q-08 | ¿Se puede enviar material de las fuentes a la API? | derechos / técnica | media | **resuelta 2026-12-28** |
| Q-09 | Correspondencia de MSK con W-KEMP y signatura actual | bibliográfica | media | abierta (parcial) |
| Q-10 | Identidad editorial de ADP (Pickering) | bibliográfica | baja | abierta |
| Q-11 | Datos de impresión de ROS (1658, Lugduni, Elzeviriana) | bibliográfica | baja | abierta |
| Q-12 | Ejemplar concreto de POH (vol. II, 1904) | bibliográfica | baja | abierta |
| Q-13 | PUA: edición completa y relación con PUV | bibliográfica | media | abierta |
| Q-14 | Correspondencia página impresa ↔ página PDF | técnica | alta | parcial: mapas HIR/PUA/PUV preparados y usados en el piloto (pendientes de revisión humana); falta MSK |
| Q-15 | Catálogo de identificadores internos de testimonios (W-*) | técnica | media | parcial: 67 testigos PUV con W-*; pendiente verificación humana |
| Q-16 | Tabla de correspondencia de sistemas de siglas | filológica | alta | parcial: siglas PUV catalogadas (ADR-012); faltan HIR/otros editores |
| Q-17 | Política ortográfica y de puntuación de la edición (EDR-002) | filológica | alta | **resuelta 2026-12-28** |
| Q-18 | División rítmica y control MSK (EDR-003) | filológica | alta | **resuelta 2026-12-28** (puntos residuales) |
| Q-19 | Criterio para aparato negativo (EDR-004) | filológica | media | abierta |
| Q-20 | Ratificación de ADR-007 (originales en `PDFs/`) | técnica | media | **resuelta 2026-12-28** |
| Q-21 | Ejemplar de Hirsche: editio altera 1891 frente a 1874 | bibliográfica / editorial | alta | **resuelta 2026-12-28** |
| Q-22 | Alcance del piloto OCR y OCR del manuscrito | alcance | alta | **resuelta 2026-12-28** |
| Q-23 | Catálogos bibliográficos para verificar las fichas | bibliográfica | media | abierta |
| Q-24 | Licencia, visibilidad y publicación del repositorio | alcance / derechos | media | **resuelta 2026-12-28** |
| Q-25 | Versión mínima de Python (3.12 frente a 3.13) | técnica | baja | abierta |
| Q-26 | Papel de la capa OCR preexistente en la evaluación | técnica | media | abierta |
| Q-27 | Convención de identificadores para futuras fuentes | técnica | baja | abierta |
| Q-28 | Obtención de la introducción de Puyol (apartados III, VII, IX) | alcance | media | abierta |
| Q-29 | Representación diplomática de marcas de Hirsche, acentos y s alta | filológica | media | **resuelta 2026-12-28** (EDR-005; segunda pasada elegida en prueba A/B) |
| Q-30 | Unidades de PUV que cruzan fronteras de página (variantes/comentarios partidos) | técnica / filológica | alta | mitigada 2026-12-29 (validación mecánica EDR-007 hecha; revisión humana pendiente) |

---

## Resueltas (respuestas del responsable del proyecto, 2026-12-28)

### Q-01 — Asignación del identificador `ADV` — RESUELTA

- **Respuesta:** Hay **dos** impresos del De Advocatis (ADG, 1833; ADP, 1851).
  Por ahora se dejan **sin usar** (`usage_status: not_used_for_now`). `ADV` no
  se asigna a ninguno; el identificador queda reservado y sin uso.
- **Aplicado en:** `config/sources.yaml` (ADG, ADP, `not_available.ADV`),
  `PROJECT_SPEC.md` (enmienda y §3.2), fichas de corpus, manifiestos.

### Q-02 — Alcance real de PUV — RESUELTA

- **Respuesta:** El ejemplar PUV es el **completo** (884 pp., ed. 1898);
  incluye las páginas impresas 1–5 y 68–72.
- **Aplicado en:** `config/sources.yaml`, `PROJECT_SPEC.md` (§3.3, §33.3),
  ficha `corpus/apparatus/PUV/`.

### Q-04 — Fuentes extra: POH, ROS — RESUELTA

- **Respuesta:** POH y ROS las añadió el responsable como **fuentes extra** de
  contraste; no figuran en la tabla original de la especificación.
- **Aplicado en:** `config/sources.yaml` (notas), `PROJECT_SPEC.md` (§3.2),
  fichas `corpus/editions/{POH,ROS}/`.

### Q-05 — Derechos (`rights`) — RESUELTA

- **Respuesta:** «Todos los libros son usables, llevan ya años de publicación.»
  Se autoriza el uso de todas las fuentes en todos los ámbitos registrados
  (`local_storage`, `local_processing`, `external_api_processing`,
  `public_metadata`, `public_transcription`, `public_facsimile` = `allowed`).
- **Nota:** la autorización se registra por fuente y por uso; si en el futuro
  se incorpora una fuente nueva, sus derechos volverán a `pending` hasta nueva
  autorización.
- **Aplicado en:** `config/sources.yaml`, `manifests/rights/rights.json`,
  `PROJECT_SPEC.md` (enmienda).

### Q-06 — Interpretación del cupo diario de 10M — RESUELTA

- **Respuesta:** El cupo cuenta **tokens de entrada + salida**. La zona horaria
  es la del responsable (**Europe/Madrid**; el sistema local está en Romance
  Standard Time, UTC+01:00). El cupo se **reinicia a las 24:00** (medianoche
  local).
- **Aplicado en:** `config/models.yaml` (`includes`, `timezone`,
  `reset_local_time`), `src/imitatio/core/quota.py` (`record_usage`,
  `quota_status`), `COSTS.md`, ADR-006.

### Q-07 — Clave API común — RESUELTA

- **Respuesta:** Se usa la **clave común** a los proyectos del responsable; él
  mismo se encarga de que varios proyectos no la usen a la vez.
- **Implicación:** el libro de consumo local de IMITATIO registra solo el
  consumo de IMITATIO; no es un contador de cuenta. No se lanzan ejecuciones
  simultáneas con otros proyectos.
- **Aplicado en:** `config/models.yaml`
  (`shared_key_with_other_projects`, `concurrency_coordinated_by`), ADR-006,
  `COSTS.md`.

### Q-08 — Envío de material a la API — RESUELTA

- **Respuesta:** Al estar autorizado el uso de todas las fuentes (Q-05), se
  puede enviar imágenes/texto derivado a la API. Se mantiene la regla
  metodológica **image-first**: la primera lectura visual no recibe el OCR
  preexistente del PDF (ADR-004).

### Q-21 — Ejemplar de Hirsche (1891) — RESUELTA

- **Respuesta:** La edición de Hirsche de **1891** (editio altera, correcta et
  aucta) es la buena; se usa como texto base. No se requiere la de 1874.
- **Aplicado en:** `PROJECT_SPEC.md` v1.0.1 (encabezado, enmienda, §3.2, §3.3,
  §5.4), EDR-001, `config/project.yaml`, `config/sources.yaml`, ficha HIR,
  `manifests/`.

### Q-22 — Piloto OCR y OCR del manuscrito — RESUELTA

- **Respuesta:** El piloto se hará sobre el **Libro I, capítulos 1–3**, con
  fuentes impresas (HIR, PUA, PUV). **No se hará OCR del manuscrito** (MSK).
- **Estado de ejecución:** 2026-12-28: mapas de página HIR/PUA/PUV preparados
  (pendientes de revisión humana; Q-14), 43 páginas renderizadas a 300 ppp,
  estimación técnica de 862 157 tokens techo (8.62 % del cupo diario) y
  adaptador implementado (`dry-run` por defecto, simulado, caché, cupo y
  presupuesto; ADR-010). Tarifas oficiales verificadas y activadas
  (`config/pricing.yaml`). Con autorización expresa del responsable se ejecutó
  la **muestra inicial de 15 páginas** (HIR PDF 58–62, PUA PDF 73–77, PUV PDF
  156–160) en el run `20261228-pilot-sample15-01` con `--max-tokens 320000
  --max-usd 3.00`: 15/15 procesadas secuencialmente, 0 fallidas, **167 268
  tokens** (entrada 117 027 + salida 50 241; 20 221 cacheados) y **$0.800548
  USD**. Después, con la autorización del responsable para seguir transcribiendo
  («puedes continuar […] mejor seguir transcribiendo», 2026-12-28), se ejecutó
  el run `20261228-pilot-rest28-01` con `--max-tokens 560000 --max-usd 4.50`:
  43 páginas planificadas (15 aciertos de caché, 28 nuevas) y 0 fallos,
  **280 118 tokens** (entrada 197 108 + salida 83 010; 41 851 cacheados) y
  **$1.315004 USD**. **Acumulado del piloto (43 páginas, 43 llamadas reales):
  447 386 tokens (4.474 % del cupo diario; restante 9 552 614) y $2.115552
  USD.** Las 28 páginas nuevas quedaron `needs_review` por los avisos
  automáticos (`lines`/`punctuation.signs` vacíos), y las 15 cacheadas se
  recalcularon igualmente como `needs_review`; **las 43 páginas están pendientes
  de revisión humana** y se muestran solo en la página experimental
  `publication/web/experimentos/muestra-ocr-piloto.html`, marcada como lectura
  mecánica sin revisar. Criterios de representación de Q-29 resueltos en
  EDR-005; **reprocesado v3 con segunda pasada ejecutado** en el run
  `20261228-pilot-v3-pass2-01` (43/43 páginas, 0 fallos, 583 202 tokens,
  $2.945733 USD; 120 notas marginales, 36 a pie, 0 s altas; todas
  `needs_review`).
- **Aplicado en:** `config/project.yaml` (`pilot`, `manuscript_ocr: false`),
  `config/ocr.yaml`, `config/models.yaml` (`manuscript_transcription.enabled:
  false`), `PROJECT_SPEC.md` (enmienda), `ROADMAP.md`.

### Q-17 — Política ortográfica y de puntuación de la edición (EDR-002) — RESUELTA

- **Respuesta:** La grafía de HIR se conserva sin modernizar. La lectura
  editorial usa **puntuación moderna** (coma, punto, punto y coma, dos puntos,
  interrogación, exclamación). El OCR de GPT-5.6 Terra convierte cada signo
  visible a su valor moderno y lo etiqueta como `orthographic`,
  `rhythm_pause` o `ambiguous`; la capa visible L3 (`text`) se conserva aparte
  y sin alterar. No se añaden signos no visibles; si hay duda se conserva el
  visible y se marca revisión humana.
- **Aplicado en:** `docs/decisions/EDR-002-orthography.md` (aceptada),
  `config/ocr.yaml` (`rules.punctuation`), `config/project.yaml`
  (`punctuation_policy`, `punctuation_functions`),
  `prompts/ocr/printed-diplomatic-v2.md` y extensiones `-v2` (los `-v1` quedan
  `deprecated`), `schemas/transcription.schema.json` (campo `punctuation`),
  `PROJECT_SPEC.md` (§14.5, §17).

### Q-18 — División rítmica y control MSK (EDR-003) — RESUELTA (puntos residuales)

- **Respuesta:** El manuscrito MSK **no se toca ni se colaciona ahora**: el
  responsable lo colacionará en la aplicación cuando exista la interfaz de
  trabajo. El facsímil se publicará cuando exista esa interfaz. Hasta entonces
  la división rítmica de Hirsche se conserva y etiqueta (pausas/signos según
  EDR-002), sin presentarla como documentada en el manuscrito; estado por
  defecto `not_examined`.
- **Punto residual:** si el control se hará sobre todo el Libro I o una muestra
  se decidirá al colacionar en la aplicación.
- **Aplicado en:** `docs/decisions/EDR-003-rhythmic-division.md` (aceptada),
  `config/project.yaml` (`manuscript_collation_now: false`,
  `facsimile_publication`, `rhythm_policy`), `config/ocr.yaml` (`msk`),
  `PROJECT_SPEC.md` §16.7–§16.8.

### Q-20 — Originales en `PDFs/` y copias en `corpus/` (ADR-007) — RESUELTA

- **Respuesta:** Copiar los PDFs que se van a usar dentro de
  `corpus/<categoría>/<ID>/original/`, manteniendo `PDFs/` como intake
  inmutable. Se copiaron y verificaron por SHA-256 HIR, PUA, PUV, MSK, POH y
  ROS; ADG (108,8 MB, límite de GitHub) y ADP quedan solo en `PDFs/` por ahora.
- **Aplicado en:** `docs/decisions/ADR-007-originals-in-place-intake.md`
  (revisado), `config/sources.yaml` (`file.path` copia canónica,
  `file.intake_path` intake), `.gitignore` (excepción
  `corpus/**/original/*.pdf`), `corpus/**/metadata.yaml` y `README.md`,
  `schemas/source.schema.json`, `PROJECT_SPEC.md` §5.5/§39.1.

### Q-24 — Licencia, visibilidad y publicación del repositorio — RESUELTA

- **Respuesta:** Repositorio **público** con licencia de atribución:
  **CC BY 4.0** para contenido, edición, metadatos y documentación (`LICENSE`)
  y **MIT** para el código (`LICENSE-MIT.txt`). Sitio estático en GitHub Pages
  con dominio `kempis.glosasdeguardia.es` (CNAME ya existente), generado con
  `imitatio web build` sin Node.js, con estado del proyecto, estado vacío
  honesto de la edición y carpeta `experimentos/` para pruebas HTML del
  responsable.
- **Aplicado en:** `docs/decisions/ADR-009-public-repo-static-site.md`,
  `LICENSE`, `LICENSE-MIT.txt`, `pyproject.toml`, `config/publication/web.yaml`,
  `src/imitatio/publication/web.py`, `publication/web/`,
  `.github/workflows/pages.yml` (despliegue en Pages; el origen por rama no
  admite `/publication/web`), `PROJECT_SPEC.md` (§29.6, §36.7, §38.3, §39.1),
  este documento y `README.md`.

---

## Abiertas

### Q-03 — Fuentes ausentes: LUP, DEL, MSA, MSV

- **Contexto.** No hay archivo en `PDFs/` para `LUP` (Tiburzio Lupo), `DEL`
  (Delaissé), `MSA` (facsímil del Aronensis) ni `MSV` (facsímil del De
  Advocatis). Siguen en `not_available` de `config/sources.yaml`.
- **Pregunta.** ¿Se prevé obtener alguno de esos materiales o se mantienen fuera
  del alcance por ahora? (El responsable ya indicó que de De Advocatis solo hay
  dos impresos, ADG y ADP, por ahora sin usar.)
- **Estado.** Abierta (prioridad media).

### Q-09 — Correspondencia de MSK con W-KEMP, offset y signatura actual

- **Contexto.** El facsímil de 1885 (Ruelens) reproduce el autógrafo «preserved
  in the Royal Library at Brussels». El responsable indica que **el facsímil
  comienza unas páginas más adelante** del inicio del PDF (tras la introducción
  de Ruelens).
- **Pendiente.** Determinar el desplazamiento exacto (primera página del
  facsímil) en el mapa de páginas (`corpus/manuscripts/MSK/foliation.yaml`,
  `manifests/page-maps/`) y confirmar la signatura actual (p. ej. KBR 5855-61)
  con verificación bibliográfica.
- **Estado.** Abierta (parcialmente informada).

### Q-10 — Identidad editorial de ADP (Pickering)

- **Contexto.** La portada de `ADP` solo dice «Londini Apud Guil. Pickering
  1851»; no nombra editor. (Fuente sin usar por ahora, Q-01.)
- **Pregunta.** ¿Quién preparó esta impresión y qué relación tiene con ADG?
- **Estado.** Abierta (prioridad baja).

### Q-11 — Datos de impresión de ROS (1658, Lugduni, Elzeviriana)

- **Contexto.** El ejemplar muestra «Lugduni, Ex Officina Elzeviriana. 1658»,
  con prefacio de Rosweyde fechado en 1630; Hirsche habla de ediciones
  Rosweydianas de 1617/1626.
- **Pregunta.** ¿Es una reedición? ¿Cómo se cita?
- **Estado.** Abierta (prioridad baja).

### Q-12 — Ejemplar concreto de POH (vol. II, 1904)

- **Contexto.** Portada: «Opera omnia … volumen alterum», Pohl, Friburgo,
  Herder, 1904; el escaneo muestra signatura de biblioteca con «1902».
- **Pregunta.** Confirmar la descripción y paginación del ejemplar.
- **Estado.** Abierta (prioridad baja).

### Q-13 — PUA: edición completa y relación con PUV

- **Contexto.** Puyol, *De imitatione Christi libri quatuor … ad fidem codicis
  aronensis recognovit* (París, Retaux-Bray, 1886), 584 pp.
- **Pregunta.** ¿Es la edición completa con el texto del Aronensis? ¿Qué
  páginas contienen la introducción metodológica (prioridad: apartados III, VII,
  IX)?
- **Estado.** Abierta (prioridad media).

### Q-14 — Correspondencia página impresa ↔ página PDF

- **Contexto.** La CLI usa páginas **PDF** 1-based.
- **Pregunta.** Para PUV, ¿qué páginas PDF corresponden a las páginas impresas
  1–5 y 68–72? Para MSK, ¿en qué página PDF empieza el facsímil? Para las
  demás fuentes, ¿dónde empieza el Libro I, cap. I? Se obtendrá un mapa en
  `manifests/page-maps/` con revisión visual.
- **Preparación 2026-12-28 (mapas mecánicos, pendientes de revisión visual
  humana):** definidos en `config/page-maps.yaml` y generados en
  `manifests/page-maps/` (`imitatio page-map build|show`);
  `identification.status: machine_prepared_pending_review`,
  `human_reviewed: false`.
  - **HIR:** Libro I, caps. 1–3 en PDF 58–67 (pp. impresas 3–12): cap. I
    PDF 58–60 (pp. 3–5), cap. II PDF 61–63 (pp. 6–8), cap. III PDF 64–67
    (pp. 9–12). Portadilla PDF 56 y hoja en blanco PDF 57 fuera del piloto;
    PDF 68 abre el cap. IV.
  - **PUA:** Libro I, caps. 1–3 en PDF 73–83 (pp. impresas 1–11): cap. I
    PDF 73–76 (pp. 1–4), cap. II PDF 76–78 (pp. 4–6), cap. III PDF 79–83
    (pp. 7–11). PDF 84 abre el cap. IV.
  - **PUV:** aparato del Libro I, caps. 1–3 en PDF primarios 156–171 +
    192–197 (pp. impresas 68–89; 22 páginas; la p. 89 / PDF 197 cierra el
    cap. III y abre el cap. IV). PDF 172–191 son 20 escaneos duplicados de
    las pp. 72–83, excluidos. Introducción pp. 1–5: primarias PDF 29–33;
    duplicados PDF 47–51 y 59–63; queda fuera del piloto de caps. 1–3 (la
    p. 85 / PDF 193 no muestra número en la capa de texto y se asigna por
    continuidad).
  - **MSK:** offset del facsímil aún sin determinar; no se toca (Q-09/Q-18).
- **Estado.** Parcial (prioridad alta): HIR/PUA/PUV mapeados mecánicamente y
  usados en las 43 páginas del piloto ya procesadas; falta la revisión visual
  humana de los mapas y el offset de MSK (Q-09). Las páginas concretas usadas
  constan en los manifiestos de los runs, pero no se ha declarado
  `human_reviewed` para ningún mapa.

### Q-15 — Catálogo de identificadores internos de testimonios (W-*)

- **Contexto.** `config/witnesses.yaml` recoge ya los 15 identificadores
  provisionales de `PROJECT_SPEC.md` §3.4 con su sigla de Puyol (`a1`…`s4`).
- **Pregunta.** Confirmar la convención `W-*` y los nombres editoriales que
  faltan cuando se verifique el apartado «Documents collationnés» de Puyol.
- **Estado.** Abierta (prioridad media).

### Q-16 — Tabla de correspondencia de sistemas de siglas

- **Contexto.** Puyol, Hirsche, Lupo y De Gregory usan sistemas de siglas
  distintos. No existe aún catálogo validado.
- **Pregunta.** ¿Qué fuentes se cotejan y en qué orden? (TASK-0008.)
- **Estado.** Abierta (prioridad alta).

### Q-19 — Criterio para aparato negativo (EDR-004)

- **Contexto.** Ver `docs/decisions/EDR-004-negative-apparatus.md`.
- **Pregunta.** Confirmar los criterios de cobertura documental para permitir
  `negative_if_supported`.
- **Estado.** Abierta (prioridad media).

### Q-23 — Catálogos bibliográficos para verificar las fichas

- **Contexto.** Las fichas de `config/sources.yaml` y `BIBLIOGRAPHY.md`
  proceden de la portada visible del ejemplar (`pending_verification`).
- **Pregunta.** ¿Qué catálogos (BNF, ICCU, WorldCat, etc.) se usan para
  verificar títulos, editores, años y signaturas?
- **Estado.** Abierta (prioridad media).

### Q-25 — Versión mínima de Python (3.12 frente a 3.13)

- **Contexto.** `PROJECT_SPEC.md` exige Python ≥ 3.12; el entorno local tiene
  3.13.9.
- **Pregunta.** ¿Se fija 3.12 como mínimo (como está) o 3.13?
- **Estado.** Abierta (prioridad baja).

### Q-26 — Papel de la capa OCR preexistente en la evaluación

- **Contexto.** El texto preexistente de los PDFs es de calidad desigual.
- **Pregunta.** ¿Se compara el OCR visual contra el texto preexistente como
  baseline en la evaluación, y con qué métricas (CER/WER/siglas)?
- **Estado.** Abierta (prioridad media).

### Q-27 — Convención de identificadores para futuras fuentes

- **Contexto.** Se añadieron `ADG`, `ADP`, `POH`, `ROS`. `POH` y `ROS` quedan
  como extra confirmados (Q-04); `ADG`/`ADP` por ahora sin usar (Q-01).
- **Pregunta.** ¿Se mantiene la convención de derivar del editor/imprenta para
  futuras fuentes?
- **Estado.** Abierta (prioridad baja).

### Q-28 — Introducción de Puyol (apartados III, VII, IX)

- **Contexto.** Hito 3 de la hoja de ruta.
- **Pregunta.** Localizar en PUA/PUV los apartados III, VII y IX y confirmar el
  orden de transcripción.
- **Estado.** Abierta (prioridad media).

### Q-29 — Representación diplomática de marcas de Hirsche, acentos y s alta — RESUELTA

- **Contexto.** Observado por el responsable del proyecto (2026-12-28) al
  revisar la muestra inicial del piloto OCR en la página experimental: en
  Hirsche aparecen marcas que a veces el modelo representa como s griega
  (`ſ`), `b` o `4` según el caso; también plantea cómo tratar los acentos en
  general y la s alta (`ſ`) donde aparece; en Puyol hay notas marginales
  (izquierda/derecha) y notas a pie mezcladas con el cuerpo; y las palabras
  partidas con guion al final de línea necesitan corrección.
- **Respuesta del responsable (2026-12-28):**
  - La s alta o larga (`ſ`) se normaliza siempre a `s` minúscula; si algún día
    se necesita la forma alta, se pasará entonces.
  - Los acentos y diacríticos se dejan tal como aparecen.
  - Las marcas de Hirsche, cuando aparezca lo que aparezca (a veces parece `4`
    o `b`), se representan con el marcador único `⟨marca⟩` para poder
    marcarlas y revisarlas después.
  - En Puyol, las notas marginales y a pie de página se separan del cuerpo y
    se guardan en campos propios.
  - Para los guiones de final de línea, se prueba si funciona mejor corregirlos
    en la misma pasada o en una segunda pasada correctora.
- **Decisión registrada:** `docs/decisions/EDR-005-ocr-conventions.md`;
  prompts v3, esquema de respuesta 2.0.0 y `processing_version:
  printed-diplomatic-v3`.
- **Prueba A/B (2026-12-28, `q29-ab-guiones-20261228`):** 3 páginas (HIR 64,
  PUA 73, PUV 156) × 2 variantes, 6 llamadas, 0 errores de esquema, 84 276
  tokens y $0.453399. La variante B (segunda pasada con la transcripción previa
  como apoyo) conservó mejor acentos y ligaduras `æ`, el número de página y las
  líneas físicas de PUV 156 (A devolvió `lines: []`); ambas separaron las 7
  notas marginales y las 3 notas a pie de PUA 73 y resolvieron los guiones en
  `reading_text`. **Estrategia adoptada: segunda pasada correctora.**
- **Ampliación 2026-12-28 (continuaciones entre corchetes en HIR):** el
  responsable observa en HIR 65 que `esse ni-` continúa en `[titur.` al margen
  derecho de la línea siguiente y que `Quis...` va después; no es una nota
  marginal. Se añade la regla al prompt de Hirsche 3.1.0: conservar el fragmento
  en `text`/`lines` y reordenarlo en `reading_text` tras la línea anterior.
  **Validado** en la prueba HIR `20261228-hir-v31-textonly-01` (10 páginas,
  segunda pasada sin imagen, concurrencia 2): 0 corchetes en `reading_text`,
  corchetes recuperados en HIR 62/64/66. Residual: algunas `æ` → `ae` en HIR 64.
- **Estado.** Resuelta (prioridad media): convenciones EDR-005 adoptadas y
  estrategia de guiones decidida. Los 43 artefactos v2 existentes se conservan
  sin modificar; la integración de la segunda pasada en el runner y el
  reprocesado de las 43 páginas requieren nueva autorización y estimación.

### Q-30 - Unidades de PUV que cruzan fronteras de página - MITIGADA (revisión humana pendiente)

- **Contexto.** Detectado por el responsable (2026-12-29) al revisar la
  extracción de variantes: una entrada de variante o una explicación puede
  empezar al final de una página de PUV y continuar al principio de la
  siguiente. La extracción inicial procesaba página a página.
- **Comprobación en el capítulo 1 (2026-12-29):**
  - La pasada 1 cubre el 100 % del texto OCR de cada página: no se pierden
    caracteres.
  - Pero sí se parten unidades semánticas: PDF 158→159 (`… de la manière` /
    `suivante Fl et GHK…`), PDF 160→161 (`… ad scopum` / `autoris,
    docentiis…`) y sobre todo PDF 163→164:
    `21) sequentes suam sensualitatem = suam sequentes sensuali-` /
    `tatem, m1; … x4.`
  - En el caso 163→164 se generan dos registros `uncertain`; la lectura de
    `m1` queda troceada (`tatem`) y se degrada la atribución, aunque el texto
    literal siga en los artefactos.
- **Mitigación aplicada en el Libro I (2026-12-29, EDR-006):**
  1. **Auditoría de las 109 fronteras** entre las 110 páginas primarias del
     aparato (`manifests/audits/puv-book1-page-boundaries.json`):
     **39 `reprocess`**, **1 `unresolved_missing_scan_pages`** (PDF 278→280;
     falta el impreso 131), **1 `separate_entries`** (PDF 357→358, lista
     `Explicit liber primus`), **68 `not_split`**, 0 ambiguas y 0 páginas sin
     segmentos. El orden de auditoría es por página impresa: se registra que
     PDF 279 (impreso 133) precede al PDF 280 (impreso 132) en el escaneo; la
     secuencia lógica es 278 (130) → [falta 131] → 280 (132) → 279 (133) →
     282 (134). Los mapas de página PUV llevan la nota corregida.
  2. **Reproceso con contexto de ambas páginas** (run
     `puv-boundary-corrections-20261229-01`, 39/39 llamadas `completed`,
     0 errores de esquema, **185 755 tokens** y **$0.510330 USD**; autorización
     marco, `--max-tokens 400000 --max-usd 3.00`, concurrencia 6), con las
     reglas de unión EDR-005 (guion) o salto de línea literal, sin completar
     texto. Unidades compuestas especiales: 235→236 (S011+S012+S001) y
     289→290 (S016+S001), con criterio de auditoría documentado y explícito,
     no revisión humana. Las fronteras 278→280 y 357→358 no se unen.
  3. **Superposición trazable:** `data/variants/book-01/puv-boundary-corrections-20261229-01/`
     declara **79 `call_id` originales sustituidos** (sin duplicados) y aporta
     15 variantes, 70 lecturas, 225 atestaciones, 25 comentarios, 8 pendientes
     sin mapeo y 1 pendiente explícito del hueco, todos `needs_review`. El
     cargador `load_converted_variants` omite las entradas originales
     sustituidas y la web ya usa la capa corregida. Los artefactos originales
     no se modifican.
  4. **Total vigente del Libro I:** 887 variantes, 2 397 lecturas, 6 551
     atestaciones, 388 comentarios y 204 pendientes (frente a 889 / 2 364 /
     6 431 / 411 / 216 antes de Q-30).
  5. **Extracciones futuras:** aplicar la misma auditoría de fronteras o usar
     tramos solapados que no corten unidades; dejar siempre en
     `pending`/`uncertain` lo no resuelto.
- **Estado.** Mitigación técnica aplicada e integrada (EDR-006). Queda
  pendiente la **revisión humana** de las correcciones y de los artefactos y
  la laguna irreducible de la página impresa 131 (pendiente explícito
  `unresolved_missing_scan_pages`, sin costura ni invención).
- **Validación cruzada mecánica posterior (EDR-007, 2026-12-29):**
  `scripts/validate_book1_cross_audit.py` generó
  `manifests/audits/book-01-hir-pua-puv-cross-audit.json` con **556 casos**
  HIR↔PUA: **265** cubiertos por variantes PUV activas (58 ambos lados, 122
  solo HIR, 85 solo PUA), **57** candidatos en entradas pendientes sin mapeo,
  **3** menciones en comentarios, **211** no reportadas y **20** mecánicas. La
  hipótesis «HIR = PUA + variantes PUV» queda en `partial_not_confirmed`; no
  se corrige ni se reasigna nada automáticamente. La revisión humana de los
  556 casos, la concordancia con el texto limpio de referencia y la laguna de
  la página 131 siguen pendientes.

---

## Discrepancias detectadas entre la especificación y el intake (2026-12-28)

| # | Especificación | Observado en `PDFs/` | Resolución |
|---|---|---|---|
| D-01 | PUV: muestra con pp. 1–5 y 68–72 (§3.3) | Volumen completo de 884 pp. (1898) | **Resuelta** (Q-02): PUV completo; spec actualizada |
| D-02 | ADV «Edición del De Advocatis» | Dos impresos: ADG (1833) y ADP (1851); sin facsímil MSV | **Resuelta** (Q-01): sin usar por ahora; `ADV` sin asignar |
| D-03 | Hirsche 1874 (ejemplo §5.4) | Editio altera, 1891 | **Resuelta** (Q-21): 1891 es la buena; spec actualizada |
| D-04 | Tabla de fuentes §3.2 | Existen además POH (1904) y ROS (1658) | **Resuelta** (Q-04): fuentes extra añadidas por el responsable |
| D-05 | LUP, DEL, MSA, MSV mencionadas | Ausentes del intake | Abierta (Q-03) |
| D-06 | Facsímil MSK desde el inicio del PDF (§3.3) | El facsímil empieza unas páginas más adelante (tras la introducción) | Anotada en spec y MSK; offset exacto pendiente (Q-09, Q-14) |

## Historial

- **2026-12-28** — Creación del documento tras la inspección de los 8 PDFs.
- **2026-12-28** — Respuestas del responsable a Q-01, Q-02, Q-04, Q-05, Q-06,
  Q-07, Q-08, Q-21 y Q-22; documentación y `PROJECT_SPEC.md` (v1.0.1)
  actualizados.
- **2026-12-28** — Respuestas del responsable a Q-17, Q-18, Q-20 y Q-24
  (puntuación moderna etiquetada, MSK sin colacionar ahora, copias verificadas
  en `corpus/`, repositorio público CC BY 4.0 + MIT con sitio estático);
  `PROJECT_SPEC.md` v1.0.2, ADR-007 revisado, ADR-009, EDR-002/003 aceptadas.
- **2026-12-28** — Preparación del piloto: mapas de página HIR/PUA/PUV
  (Q-14 parcial, máquina, pendientes de revisión humana), 43 imágenes a
  300 ppp, estimación de 862 157 tokens techo y adaptador de API implementado
  (ADR-010). Sin llamadas reales en ese momento; Q-22 a la espera de
  autorización expresa y coordinación de la clave común (Q-07).
- **2026-12-28** — Tarifas activadas y muestra inicial del piloto OCR
  ejecutada (15 páginas; run `20261228-pilot-sample15-01`; 167 268 tokens,
  $0.800548 USD). Artefactos mecánicos pendientes de revisión humana; las 28
  páginas restantes requieren nueva autorización expresa.
- **2026-12-28** — Resto del piloto OCR ejecutado (28 páginas nuevas; run
  `20261228-pilot-rest28-01`; 15 aciertos de caché; 280 118 tokens,
  $1.315004 USD). Acumulado: 43 páginas, 447 386 tokens, $2.115552 USD; todas
  en estado mecánico `needs_review`, pendientes de revisión humana.
- **2026-12-28** — El responsable observa marcas de Hirsche (`ſ`, `b`, `4`),
  acentos y s alta al revisar la página experimental; se registra **Q-29** como
  cuestión filológica abierta, pospuesta hasta avanzar en la transcripción. Se
  muestra la transcripción mecánica de las 43 páginas en
  `publication/web/experimentos/muestra-ocr-piloto.html` (experimento, no
  edición publicada).
- **2026-12-28** — **Q-29 resuelta:** el responsable decide normalizar la s
  alta a `s`, conservar acentos, representar las marcas de Hirsche como
  `⟨marca⟩`, separar las notas de Puyol en `marginalia`/`footnotes` y probar la
  corrección de guiones en una pasada o en segunda pasada. Se adopta EDR-005,
  prompts v3 y esquema de respuesta 2.0.0. La prueba A/B
  `q29-ab-guiones-20261228` (84 276 tokens, $0.453399) favorece la segunda
  pasada.
- **2026-12-28** — **Siglas PUV (Q-15/Q-16, ADR-012):** OCR de las páginas
  introductorias de PUV PDF 44–45, 66–69 y 103–104 (run
  `puv-intro-sigles-20261228-02`, 51 348 tokens, $0.237686). Catálogo
  `config/witnesses.yaml` ampliado a 67 testigos / 68 siglas de Puyol, todos
  `pending_verification`; alias `p1`/`u1`, discrepancias tipográficas y libros
  presentes anotados; codificación de variantes en ADR-012.
- **2026-12-28** — **Reprocesado v3 del piloto (segunda pasada EDR-005):**
  integrada la opción `--previous-run` en el runner; run
  `20261228-pilot-v3-pass2-01` autorizado y completado (43/43 páginas, 0
  fallos, 583 202 tokens, $2.945733 USD; todas `needs_review`, 120 notas
  marginales y 36 a pie). Página experimental actualizada con la versión v3.
- **2026-12-29** — Abierta **Q-30**: unidades de PUV partidas entre páginas;
  documentada en `docs/PUV_VARIANTS_PIPELINE.md` y
  `docs/experiments/2026-12-29-capitulo1-variantes-puv.md`. Pendiente
  auditoría de fronteras y reproceso con contexto de ambas páginas.
- **2026-12-29** — **Q-30 mitigada en el Libro I (EDR-006):** auditoría de las
  109 fronteras (39 `reprocess`, 1 hueco 278→280, 1 `separate_entries`, 68
  `not_split`), reproceso con contexto de ambas páginas (run
  `puv-boundary-corrections-20261229-01`, 39/39, 185 755 tokens, $0.510330),
  superposición de 79 `call_id` y total vigente de 887 variantes / 2 397
  lecturas / 6 551 atestaciones / 388 comentarios / 204 pendientes. Queda
  pendiente la revisión humana.
- **2026-12-29** — **Auditoría cruzada HIR↔PUA + variantes PUV (EDR-007):**
  556 casos en el Libro I (265 cubiertos por PUV activo, 57 candidatos en
  pendientes, 3 menciones en comentarios, 211 no reportadas, 20 mecánicas);
  hipótesis `partial_not_confirmed`, 556 casos `needs_review`. Sin llamadas a
  la API.
