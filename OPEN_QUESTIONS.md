# OPEN_QUESTIONS.md — Cuestiones abiertas

> Última actualización: 2026-12-28
> Ninguna cuestión de este documento debe resolverse por suposición de un
> agente. Las decisiones filológicas y de alcance corresponden al responsable
> del proyecto. Cuando se resuelva una cuestión, se registra la respuesta con
> fecha y, si procede, se abre ADR/EDR.

## Leyenda

- **Tipo:** `filológica` · `bibliográfica` · `técnica` · `derechos` · `alcance`
- **Prioridad:** `alta` · `media` · `baja`
- **Estado:** `abierta` · `en espera del responsable` · `resuelta (fecha)`

## Índice

| ID | Título | Tipo | Prioridad | Estado |
|---|---|---|---|---|
| Q-01 | Asignación del identificador `ADV` (ADG / ADP) | técnica / alcance | alta | abierta |
| Q-02 | Alcance real de PUV (884 pp. frente a «muestra» de la especificación) | bibliográfica | alta | abierta |
| Q-03 | Fuentes ausentes: LUP, DEL, MSA, MSV | alcance | alta | abierta |
| Q-04 | Fuentes presentes no listadas en la especificación: POH, ROS | alcance | media | abierta |
| Q-05 | Estados de derechos (`rights`) de las 8 fuentes | derechos | alta | abierta |
| Q-06 | Interpretación del cupo diario de 10M tokens | técnica / alcance | alta | abierta |
| Q-07 | Clave API compartida con proyectos hermanos y cupo de cuenta | técnica / alcance | alta | abierta |
| Q-08 | ¿Se puede enviar a API el texto OCR preexistente o solo imágenes? | derechos / técnica | media | abierta |
| Q-09 | Correspondencia de MSK con W-KEMP y signatura actual | bibliográfica | media | abierta |
| Q-10 | Identidad editorial de ADP (Pickering) | bibliográfica | media | abierta |
| Q-11 | Datos de impresión de ROS (1658, Lugduni, Elzeviriana) | bibliográfica | media | abierta |
| Q-12 | Ejemplar concreto de POH (vol. II, 1904) | bibliográfica | baja | abierta |
| Q-13 | PUA: edición completa y relación con PUV | bibliográfica | media | abierta |
| Q-14 | Correspondencia página impresa ↔ página PDF (PUV pp. 1–5 y 68–72) | técnica | media | abierta |
| Q-15 | Catálogo de identificadores internos de testimonios (W-*) | técnica | media | abierta |
| Q-16 | Tabla de correspondencia de sistemas de siglas | filológica | alta | abierta |
| Q-17 | Política ortográfica y de puntuación de la edición (EDR-002) | filológica | alta | abierta |
| Q-18 | División rítmica y control MSK (EDR-003) | filológica | alta | abierta |
| Q-19 | Criterio para aparato negativo (EDR-004) | filológica | media | abierta |
| Q-20 | Ratificación de ADR-007 (originales en `PDFs/`) | técnica | alta | abierta |
| Q-21 | Ejemplar de Hirsche: editio altera 1891 frente a 1874 | bibliográfica / editorial | alta | abierta |
| Q-22 | Alcance y presupuesto del piloto OCR | alcance | alta | abierta |
| Q-23 | Catálogos bibliográficos para verificar las fichas | bibliográfica | media | abierta |
| Q-24 | Licencia, visibilidad y publicación del repositorio | alcance / derechos | media | abierta |
| Q-25 | Versión mínima de Python (3.12 frente a 3.13) | técnica | baja | abierta |
| Q-26 | Papel de la capa OCR preexistente en la evaluación | técnica | media | abierta |
| Q-27 | Convención de identificadores para futuras fuentes no listadas | técnica | baja | abierta |
| Q-28 | Obtención de la introducción de Puyol (apartados III, VII, IX) | alcance | alta | abierta |

---

## Cuestiones detalladas

### Q-01 — Asignación del identificador `ADV` (ADG / ADP)

- **Contexto.** `PROJECT_SPEC.md` §3.2 y §32.2 usan `ADV` para «Edición del
  De Advocatis» y citan el facsímil del manuscrito como pendiente. En `PDFs/`
  hay **dos ediciones impresas** del *Codex De-Advocatis*: De Gregory (París,
  1833; registrada como `ADG`) y Pickering (Londres, 1851; registrada como
  `ADP`). No hay facsímil manuscrito (`MSV` ausente, Q-03).
- **Pregunta.** ¿`ADV` debe reservarse como identificador editorial abstracto
  del testimonio De Advocatis (independiente del soporte) y `ADG`/`ADP` ser
  fuentes concretas; o bien `ADV` debe ser uno solo de los dos impresos;
  o ambos?
- **Opciones.**
  1. Mantener `ADG` y `ADP` como fuentes y usar `W-ADV` como testimonio; no
     usar `ADV` como `source_id`.
  2. Hacer `ADV` alias de `ADG` (edición de referencia) y `ADP` fuente
     secundaria.
  3. Hacer `ADV` alias de `ADP`.
- **Impacto.** Nomenclatura de `config/sources.yaml`, perfiles de publicación y
  fichas de `corpus/`. Mientras tanto los identificadores provisionales
  `ADG`/`ADP` son estables.
- **Estado.** Abierta.

### Q-02 — Alcance real de PUV (884 pp. frente a «muestra» de la especificación)

- **Contexto.** `PROJECT_SPEC.md` §3.3 describe el ejemplar de las *Variantes*
  como una muestra con páginas impresas 1–5 y 68–72. El PDF disponible tiene
  884 páginas y portada de la edición de 1898; la extensión sugiere el volumen
  completo, no una muestra.
- **Pregunta.** ¿El ejemplar `PUV` contiene las *Variantes* completas? ¿Se
  mantiene la restricción de la especificación a las páginas 68–72 para la
  primera validación (TASK-0009) o se amplía el alcance?
- **Nota.** La portada y la paginación interna deben verificarse visualmente
  antes de dar por buena la extensión. Pendiente de mapa de páginas (Q-14).
- **Estado.** Abierta.

### Q-03 — Fuentes ausentes: LUP, DEL, MSA, MSV

- **Contexto.** No hay archivo en `PDFs/` para: `LUP` (Tiburzio Lupo, edición
  crítica), `DEL` (Delaissé, edición diplomática), `MSA` (facsímil del
  Aronensis) y `MSV` (facsímil del De Advocatis).
- **Pregunta.** ¿Se van a conseguir/añadir esos PDFs? ¿Debe registrarse su
  ausencia en `manifests/rights/` y `config/sources.yaml` → `not_available`?
  (Ya figuran en `not_available` como constancia, no como fuentes activas.)
- **Estado.** Abierta.

### Q-04 — Fuentes presentes no listadas en la especificación: POH, ROS

- **Contexto.** `POH` (Pohl, *Opera omnia* II, 1904) y `ROS` (Rosweyde/
  Bollandus, Lyon, 1658) están en `PDFs/` pero no en la tabla de fuentes
  prioritarias de §3.2.
- **Pregunta.** ¿Se incorporan como fuentes `P2` de contraste crítico/
  histórico (criterio actual), se elevan de prioridad o se excluyen del
  alcance?
- **Estado.** Abierta.

### Q-05 — Estados de derechos (`rights`) de las 8 fuentes

- **Contexto.** Los PDFs están en posesión local; los derechos de
  redistribución, publicación de facsímiles, transcripciones y envío a API
  externa figuran como `pending` (PROJECT_SPEC.md §38).
- **Pregunta.** ¿Qué estados autoriza el responsable para cada fuente y cada
  uso (`local_processing`, `external_api_processing`, `public_metadata`,
  `public_transcription`, `public_facsimile`)?
- **Nota.** Hasta entonces no se publica ni se envía a API ninguna imagen ni
  texto de las fuentes.
- **Estado.** Abierta.

### Q-06 — Interpretación del cupo diario de 10M tokens

- **Contexto.** El límite duro se registró como `limit: 10000000`,
  `window: daily`, `unit: tokens`, `enforcement: hard` (ADR-006).
- **Preguntas.** (a) ¿La unidad son tokens de entrada + salida facturables, o
  incluye también tokens de caché/razonamiento? (b) ¿Qué zona horaria define
  el «día»? (c) ¿El cupo es de la clave/API o del proyecto? (d) ¿Existe algún
  límite de peticiones por minuto que deba respetarse adicionalmente?
- **Estado.** Abierta.

### Q-07 — Clave API compartida con proyectos hermanos y cupo de cuenta

- **Contexto.** La clave `OPENAI_API_KEY` se tomó de un proyecto hermano del
  responsable (`.env` de `../Regulae et Constitutiones`, con el mismo hash que
  otros proyectos hermanos y `OPENAI_MODEL=gpt-5.6-terra`). Varios de esos
  proyectos declaran presupuestos diarios distintos (10M, 30M) y la misma
  clave.
- **Pregunta.** Si el cupo de 10M es por cuenta/clave, ¿otros proyectos pueden
  consumirlo y dejar sin margen a IMITATIO? ¿Debe usarse una clave propia del
  proyecto o llevarse un contador combinado? Mientras no se aclare, no se hace
  ninguna llamada real.
- **Seguridad.** La clave no se imprime ni se versiona; vive solo en `.env`
  (ignorado por Git).
- **Estado.** Abierta.

### Q-08 — ¿Se puede enviar a API el texto OCR preexistente o solo imágenes?

- **Contexto.** El OCR preexistente procede de escaneos de Google Books /
  Internet Archive. La primera lectura visual debe ser *image-first*
  (ADR-004); queda por decidir si en fases posteriores se puede enviar a API
  texto derivado de esos escaneos.
- **Pregunta.** ¿Los términos de las fuentes y la decisión de derechos
  permiten enviar texto OCR preexistente a API, o solo imágenes de página?
- **Estado.** Abierta.

### Q-09 — Correspondencia de MSK con W-KEMP y signatura actual

- **Contexto.** El facsímil de 1885 (Ruelens) reproduce el autógrafo
  «preserved in the Royal Library at Brussels».
- **Pregunta.** ¿La signatura actual (p. ej. KBR 5855-61) y la identificación
  del testimonio `W-KEMP` deben fijarse tras verificación bibliográfica? No se
  afirma ninguna signatura hasta comprobarla.
- **Estado.** Abierta.

### Q-10 — Identidad editorial de ADP (Pickering)

- **Contexto.** La portada de `ADP` solo dice «Londini Apud Guil. Pickering
  1851»; no nombra editor.
- **Pregunta.** ¿Quién editó/preparó esta impresión y qué relación tiene con la
  de De Gregory? (No atribuirlo sin comprobación.)
- **Estado.** Abierta.

### Q-11 — Datos de impresión de ROS (1658, Lugduni, Elzeviriana)

- **Contexto.** El ejemplar muestra «Lugduni, Ex Officina Elzeviriana. 1658»,
  con prefacio de Rosweyde fechado en 1630; la especificación/Hirsche hablan de
  ediciones Rosweydianas de 1617/1626.
- **Pregunta.** ¿Es la edición príncipe o una reedición? ¿Cómo se cita?
- **Estado.** Abierta.

### Q-12 — Ejemplar concreto de POH (vol. II, 1904)

- **Contexto.** Portada: «Opera omnia … volumen alterum», Pohl, Friburgo,
  Herder, 1904; el escaneo muestra signatura de biblioteca con «1902».
- **Pregunta.** ¿Se describe como *Opera omnia* vol. II (1904) y se confirma
  la paginación/relación con la edición crítica de Pohl?
- **Estado.** Abierta.

### Q-13 — PUA: edición completa y relación con PUV

- **Contexto.** Puyol, *De imitatione Christi libri quatuor … ad fidem codicis
  aronensis recognovit* (París, Retaux-Bray, 1886), 584 pp.
- **Pregunta.** ¿Es la edición completa con el texto del Aronensis? ¿Se
  relaciona con las *Variantes* de 1898 (PUV) como su aparato? ¿Qué páginas
  contienen la introducción metodológica (prioridad: apartados III, VII, IX)?
- **Estado.** Abierta.

### Q-14 — Correspondencia página impresa ↔ página PDF

- **Contexto.** `parse_page_range` y la CLI usan páginas **PDF** 1-based.
- **Pregunta.** Para PUV (y las demás fuentes), ¿qué páginas PDF corresponden
  a las páginas impresas 1–5 y 68–72? Se obtendrá un mapa en
  `manifests/page-maps/` con revisión visual; hasta entonces cualquier
  correspondencia es provisional.
- **Estado.** Abierta.

### Q-15 — Catálogo de identificadores internos de testimonios (W-*)

- **Contexto.** Los perfiles usan `W-KEMP`, `W-ARON`, `W-ADV`, `W-RAVEN`,
  `W-CAV`; `W-RAVEN` (Ravennas) y `W-CAV` (Cavensis) solo aparecen en
  `PROJECT_SPEC.md`, sin ficha todavía.
- **Pregunta.** ¿Confirmar esta convención `W-*` y el catálogo inicial de
  testimonios (con nombres editoriales y correlación con siglas)?
- **Estado.** Abierta.

### Q-16 — Tabla de correspondencia de sistemas de siglas

- **Contexto.** Puyol, Hirsche, Lupo y De Gregory usan sistemas de siglas
  distintos (p. ej. `a1`, `a2`, `h2`, `i2`, `s1`, `s2`… pueden no significar
  lo mismo). No existe aún catálogo validado.
- **Pregunta.** ¿Qué fuentes deben cotejarse para construir el catálogo de
  siglas y qué conjunto de siglas es el prioritario? (TASK-0008.)
- **Estado.** Abierta.

### Q-17 — Política ortográfica y de puntuación de la edición (EDR-002)

- **Contexto.** Ver `docs/decisions/EDR-002-orthography.md`.
- **Pregunta.** Decidir si la edición diplomática/impresa conserva la
  ortografía de Hirsche tal cual (opción 3 propuesta) y cómo se tratan
  mayúsculas, ligaduras, abreviaturas y puntuación.
- **Estado.** Abierta.

### Q-18 — División rítmica y control MSK (EDR-003)

- **Contexto.** Ver `docs/decisions/EDR-003-rhythmic-division.md`.
- **Pregunta.** Confirmar los niveles propuestos (`documented_in_manuscript`…
  `not_examined`) y el alcance del control MSK (¿todo Libro I? ¿muestra?).
- **Estado.** Abierta.

### Q-19 — Criterio para aparato negativo (EDR-004)

- **Contexto.** Ver `docs/decisions/EDR-004-negative-apparatus.md`.
- **Pregunta.** Confirmar los criterios de cobertura documental para permitir
  `negative_if_supported`.
- **Estado.** Abierta.

### Q-20 — Ratificación de ADR-007 (originales en `PDFs/`)

- **Contexto.** Ver `docs/decisions/ADR-007-originals-in-place-intake.md`. Los
  originales no se movieron ni copiaron.
- **Pregunta.** ¿Se ratifica mantener los originales en `PDFs/` (inmutable,
  ignorado por Git) o se desea una copia verificada en
  `corpus/<...>/<ID>/original/`?
- **Estado.** Abierta.

### Q-21 — Ejemplar de Hirsche: editio altera 1891 frente a 1874

- **Contexto.** El PDF de HIR corresponde a «Editio altera, correcta et aucta»
  (Berolini, Carl Habel, 1891), con facsímil del autógrafo añadido según
  portada. `PROJECT_SPEC.md` §5.4 usa 1874 como ejemplo de metadatos (no
  necesariamente como versión exigida). Ver EDR-001.
- **Pregunta.** ¿Se trabaja con este ejemplar de 1891 como texto base? ¿Se
  requiere la edición de 1873/1874?
- **Nota.** En `config/project.yaml` se registró
  `base_text_copy_year_observed: 1891`.
- **Estado.** Abierta.

### Q-22 — Alcance y presupuesto del piloto OCR

- **Contexto.** El plan prevé página piloto de cada tipo documental (Hirsche,
  Puyol Aronensis, Puyol Variantes, MSK) antes de cualquier proceso masivo.
- **Pregunta.** ¿Autoriza el responsable el piloto y con qué páginas exactas
  (páginas PDF) y presupuesto máximo? La autorización se registrará en
  `COSTS.md`.
- **Estado.** Abierta.

### Q-23 — Catálogos bibliográficos para verificar las fichas

- **Contexto.** Las fichas de `config/sources.yaml` y `BIBLIOGRAPHY.md`
  proceden de la portada visible del ejemplar (`pending_verification`).
- **Pregunta.** ¿Qué catálogos (BNF, ICCU, WorldCat, etc.) y fuentes de
  autoridad se usarán para verificar títulos, editores, años y firmas?
- **Estado.** Abierta.

### Q-24 — Licencia, visibilidad y publicación del repositorio

- **Contexto.** `pyproject.toml` declara `license = Proprietary` de forma
  provisional.
- **Pregunta.** ¿Qué licencia/visibilidad tendrá el repositorio y los datos
  derivados? ¿Quién autoriza publicar transcripciones/facsímiles?
- **Estado.** Abierta.

### Q-25 — Versión mínima de Python (3.12 frente a 3.13)

- **Contexto.** `PROJECT_SPEC.md` exige Python ≥ 3.12; el entorno local tiene
  3.13.9.
- **Pregunta.** ¿Se fija 3.12 como mínimo (como está) o 3.13?
- **Estado.** Abierta.

### Q-26 — Papel de la capa OCR preexistente en la evaluación

- **Contexto.** `tests/` no usa OCR real todavía. El texto preexistente de los
  PDFs es de calidad desigual (Google Books, Internet Archive, Nitro).
- **Pregunta.** ¿Se compara el OCR visual contra el texto preexistente como
  baseline en la evaluación, y con qué métricas exactas (CER/WER/siglas)?
- **Estado.** Abierta.

### Q-27 — Convención de identificadores para futuras fuentes no listadas

- **Contexto.** `validated` por regex `^[A-Z][A-Z0-9]{1,7}$`. Se añadieron
  `ADG`, `ADP`, `POH`, `ROS`.
- **Pregunta.** ¿Se mantiene la convención de derivar de editor o imprenta
  cuando el editor no coincide con el nombre de la fuente de la especificación?
- **Estado.** Abierta.

### Q-28 — Obtención de la introducción de Puyol (apartados III, VII, IX)

- **Contexto.** Hito 3 de la hoja de ruta: digitalizar la introducción de Puyol
  y el catálogo de testimonios.
- **Pregunta.** Localizar en PUA/PUV los apartados III, VII y IX y confirmar
  el orden de transcripción.
- **Estado.** Abierta.

---

## Discrepancias detectadas entre la especificación y el intake (2026-12-28)

| # | Especificación | Observado en `PDFs/` | Tratamiento |
|---|---|---|---|
| D-01 | PUV: muestra con pp. 1–5 y 68–72 (§3.3) | Volumen de 884 pp. (ed. 1898) | Q-02, Q-14 |
| D-02 | ADV «Edición del De Advocatis» | Dos impresos: ADG (1833) y ADP (1851); sin facsímil MSV | Q-01, Q-03 |
| D-03 | Hirsche 1874 (ejemplo §5.4) | Editio altera, 1891 | Q-21, EDR-001 |
| D-04 | Tabla de fuentes §3.2 | Existen además POH (1904) y ROS (1658) | Q-04 |
| D-05 | LUP, DEL, MSA, MSV mencionadas | Ausentes del intake | Q-03 |

## Historial

- **2026-12-28** — Creación del documento tras la inspección de los 8 PDFs del
  intake e implementación de TASK-0001/0002/0003.
