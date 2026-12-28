# OPEN_QUESTIONS.md — Cuestiones abiertas

> Última actualización: 2026-12-28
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
| Q-14 | Correspondencia página impresa ↔ página PDF | técnica | alta | abierta |
| Q-15 | Catálogo de identificadores internos de testimonios (W-*) | técnica | media | abierta |
| Q-16 | Tabla de correspondencia de sistemas de siglas | filológica | alta | abierta |
| Q-17 | Política ortográfica y de puntuación de la edición (EDR-002) | filológica | alta | abierta |
| Q-18 | División rítmica y control MSK (EDR-003) | filológica | alta | abierta |
| Q-19 | Criterio para aparato negativo (EDR-004) | filológica | media | abierta |
| Q-20 | Ratificación de ADR-007 (originales en `PDFs/`) | técnica | media | abierta |
| Q-21 | Ejemplar de Hirsche: editio altera 1891 frente a 1874 | bibliográfica / editorial | alta | **resuelta 2026-12-28** |
| Q-22 | Alcance del piloto OCR y OCR del manuscrito | alcance | alta | **resuelta 2026-12-28** |
| Q-23 | Catálogos bibliográficos para verificar las fichas | bibliográfica | media | abierta |
| Q-24 | Licencia, visibilidad y publicación del repositorio | alcance / derechos | media | abierta |
| Q-25 | Versión mínima de Python (3.12 frente a 3.13) | técnica | baja | abierta |
| Q-26 | Papel de la capa OCR preexistente en la evaluación | técnica | media | abierta |
| Q-27 | Convención de identificadores para futuras fuentes | técnica | baja | abierta |
| Q-28 | Obtención de la introducción de Puyol (apartados III, VII, IX) | alcance | media | abierta |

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
- **Estado de ejecución:** el alcance está acordado; aún no se ha ejecutado
  ninguna llamada. Antes hay que levantar el mapa de páginas (Q-14) e
  implementar el adaptador de API con `dry-run` y control de cupo (TASK-0005).
  Cada ejecución real se coordinará conforme a Q-07.
- **Aplicado en:** `config/project.yaml` (`pilot`, `manuscript_ocr: false`),
  `config/ocr.yaml`, `config/models.yaml` (`manuscript_transcription.enabled:
  false`), `PROJECT_SPEC.md` (enmienda), `ROADMAP.md`.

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
- **Estado.** Abierta (prioridad alta; bloquea el piloto).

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

### Q-17 — Política ortográfica y de puntuación de la edición (EDR-002)

- **Contexto.** Ver `docs/decisions/EDR-002-orthography.md`.
- **Pregunta.** ¿Se conserva la ortografía de Hirsche tal cual (opción 3
  propuesta) y cómo se tratan mayúsculas, ligaduras, abreviaturas y puntuación?
- **Estado.** Abierta (prioridad alta).

### Q-18 — División rítmica y control MSK (EDR-003)

- **Contexto.** Ver `docs/decisions/EDR-003-rhythmic-division.md`. Sin OCR del
  manuscrito (Q-22), el control MSK se hará por consulta visual del facsímil.
- **Pregunta.** Confirmar los niveles propuestos (`documented_in_manuscript`…
  `not_examined`) y el alcance del control MSK (¿todo el Libro I? ¿muestra?).
- **Estado.** Abierta (prioridad alta).

### Q-19 — Criterio para aparato negativo (EDR-004)

- **Contexto.** Ver `docs/decisions/EDR-004-negative-apparatus.md`.
- **Pregunta.** Confirmar los criterios de cobertura documental para permitir
  `negative_if_supported`.
- **Estado.** Abierta (prioridad media).

### Q-20 — Ratificación de ADR-007 (originales en `PDFs/`)

- **Contexto.** Ver `docs/decisions/ADR-007-originals-in-place-intake.md`. Los
  originales no se movieron ni copiaron.
- **Pregunta.** ¿Se ratifica mantener los originales solo en `PDFs/` (ignorado
  por Git) o se desea además una copia verificada en `corpus/.../original/`?
- **Estado.** Abierta (prioridad media).

### Q-23 — Catálogos bibliográficos para verificar las fichas

- **Contexto.** Las fichas de `config/sources.yaml` y `BIBLIOGRAPHY.md`
  proceden de la portada visible del ejemplar (`pending_verification`).
- **Pregunta.** ¿Qué catálogos (BNF, ICCU, WorldCat, etc.) se usan para
  verificar títulos, editores, años y signaturas?
- **Estado.** Abierta (prioridad media).

### Q-24 — Licencia, visibilidad y publicación del repositorio

- **Contexto.** El repositorio se ha creado en GitHub como `Kempis`
  (`josuantonsanz/Kempis`, rama `main`); de momento se creó **privado** para no
  publicar sin decisión expresa. `pyproject.toml` declara
  `license = Proprietary` de forma provisional.
- **Pregunta.** ¿Qué licencia tendrá el código y los datos derivados? ¿Se hace
  público el repositorio? (Pasarlo a público es reversible mediante
  `gh repo edit josuantonsanz/Kempis --visibility public`.)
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
