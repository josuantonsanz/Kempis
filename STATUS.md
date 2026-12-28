# STATUS.md — Estado actual del proyecto

> Última actualización: 2026-12-28
> Fase actual: **Fase 0 — Fundación (completada en lo esencial)** · **Fase 1 — Ingesta (iniciada)**
> Próximo hito recomendado: mapa de páginas (página impresa ↔ PDF) y tipos
> documentales del piloto (Libro I, caps. 1–3) antes de implementar el adaptador
> de API (TASK-0005).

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
  `STATUS.md`, `CHANGELOG.md`, `DECISIONS.md` (+ 9 ADR y 4 EDR en
  `docs/decisions/`), `OPEN_QUESTIONS.md` (28 cuestiones: 13 resueltas),
  `COSTS.md`, `BIBLIOGRAPHY.md`, `GLOSSARY.md`, `CONTRIBUTING.md`,
  `docs/LLM_UI_SMELLS.md` (guía de diseño del sitio).
- **Licencia y visibilidad (Q-24, ADR-009):** repositorio
  `josuantonsanz/Kempis` **público**; contenido y documentación **CC BY 4.0**
  (`LICENSE`), código **MIT** (`LICENSE-MIT.txt`).
- Paquete Python `imitatio` (Python ≥ 3.12, gestionado con **uv**; ADR-008:
  todo con Python y uv, sin Node.js) con CLI Typer: `init`, `status`,
  `source list|verify|inspect`, `images extract`, `embedded-ocr extract`,
  `quota status`, `manifests build`, `web build`.
- **Pruebas: 87 passed** con `uv run pytest` (sin API, sin red, sin coste).
- **Originales:** 8 PDFs en `PDFs/` (intake inmutable) y copias verificadas
  byte a byte de las 6 fuentes en uso (HIR, PUA, PUV, MSK, POH, ROS) en
  `corpus/<categoría>/<ID>/original/`, versionadas en Git (Q-20, ADR-007
  revisado). `imitatio source verify --all` → **8/8 OK**.
- **Cupo de API:** límite duro diario de **10 000 000 de tokens de entrada +
  salida**; día local **Europe/Madrid** con reinicio a las **24:00**; clave
  común con proyectos hermanos coordinada por el responsable (Q-06, Q-07).
  `imitatio quota status`: límite 10 000 000 / consumido 0 / restante
  10 000 000. **Llamadas reales a la API: 0**.
- **Sitio estático:** `imitatio web build` genera `publication/web/`
  (aire Bootstrap clásico circa 2010: contenedor de 940 px, barra gris con
  degradado, enlaces azules `#0088cc`, tablas rayadas, «well» y botones con
  degradado; responsive actual con flex/grid y mejora progresiva en `site.js`
  para menú móvil, filtro de fuentes y sección actual) con estado real, fuentes,
  estado vacío honesto de la edición, `CNAME` y `.nojekyll`. Incluye
  `experimentos/` (prueba de puntuación EDR-002 y espacio de pruebas del
  responsable). Publicado por GitHub Pages (origen «GitHub Actions»:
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
- `MSK`: el facsímil empieza unas páginas más adelante del inicio del PDF (tras
  la introducción de Ruelens); offset exacto pendiente en el mapa de páginas
  (Q-09, Q-14).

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
| `models/source.py` | Modelos Pydantic v2: `Source`, `SourceFile` (con `path` e `intake_path`), `Rights`, `SourcesRegistry`; `usage_status` | Hecho |
| `ingest/registry.py` | Carga del registro, verificación real (bytes, SHA-256, páginas) | Hecho |
| `ingest/manifests.py` | Inventario, matriz de derechos, catálogo de testigos, bibliografía observada | Hecho |
| `images/pdf.py` | Inspección PDF, rangos de páginas, render PNG/TIFF con manifiesto, extracción de texto preexistente | Hecho |
| `publication/web.py` + `publication/assets/{styles.css,site.js}` | Generador del sitio estático (estado, fuentes, edición, `data/status.json`, `CNAME`, `.nojekyll`), hoja de estilos de aire Bootstrap 2010 y mejora progresiva (menú móvil, filtro de fuentes, sección actual) | Hecho |
| `cli/main.py` | Typer: `init`, `status`, `source …`, `images extract`, `embedded-ocr extract`, `quota status`, `manifests build`, `web build` | Hecho |
| Resto de módulos (`ocr`, `extraction`, `normalization`, `alignment`, `collation`, `validation`, `review`, `bibliography`, `translation`, `database`, `api`) | Paquetes placeholder con docstring | Pendiente por fase |

### Datos derivados generados en `data/` (ignorados por Git)

- `data/images/PUV/150dpi/page-0001..0002.png` + `manifest.json` (prueba de render).
- `data/images/HIR/300dpi/page-0001..0002.png` + `manifest.json` (prueba de render).
- `data/embedded-ocr/PUV/page-0001..0010.txt` + `manifest.json` (5 de 10 con texto).
- `data/embedded-ocr/HIR/page-0001..0002.txt` + `manifest.json`.

Son solo pruebas técnicas de TASK-0003; no son transcripciones ni datos
filológicos. Los manifiestos registran SHA-256 del original y de cada derivado.

## 4. Configuración, prompts y esquemas

- `config/project.yaml` (stack Python+uv, rutas, políticas, perfil editorial,
  `punctuation_policy: modern_values_with_function_label`,
  `rhythm_policy: preserve_hirsche_and_tag_pauses`,
  `manuscript_collation_now: false`, `facsimile_publication:
  deferred_until_working_interface`, `repository_public: true`, licencias;
  `pilot`: Libro I caps. 1–3, `policies.manuscript_ocr: false`).
- `config/sources.yaml` (8 fuentes + `not_available`; única fuente de verdad de
  hashes, derechos, `usage_status`, `file.path` e `file.intake_path`).
- `config/witnesses.yaml` (catálogo inicial de **14** testimonios `W-*` de
  `PROJECT_SPEC.md` §3.4 con sigla de Puyol y sigla propuesta; todos
  `pending_verification`).
- `config/models.yaml` (roles, `gpt-5.6-terra`, **cupo duro 10M/día** con
  `includes`, `timezone`, `reset_local_time`; rol `manuscript_transcription`
  deshabilitado; política dry-run/caché/registro).
- `config/ocr.yaml` (`manuscript_ocr: false`, alcance del piloto, reglas de
  puntuación EDR-002, reglas `msk` Q-18). `config/normalization.yaml` (N0–N4),
  `config/collation.yaml`, `config/validation.yaml`.
- `config/publication/{devotional,bilingual,philological,complete,web}.yaml`
  (`web.yaml`: dominio, repo, carpeta de experimentos, licencias).
- **Prompts versionados** (frontmatter YAML + texto de `PROJECT_SPEC.md` §17):
  - `prompts/ocr/printed-diplomatic-v2.md` (base activa; puntuación moderna
    etiquetada) y `-v1.md` (`deprecated`).
  - `prompts/ocr/printed-diplomatic-hirsche-v2.md` (extensión Hirsche activa) y
    `-v1.md` (`deprecated`).
  - `prompts/ocr/printed-diplomatic-puyol-v2.md` (extensión Puyol activa) y
    `-v1.md` (`deprecated`).
  - `prompts/extraction/puyol-variants-v1.md`.
  - `prompts/paleography/manuscript-diplomatic-v1.md` (`0.1.0-experimental`;
    solo referencia, no se usa por Q-22).
- **9 esquemas JSON Schema 2020-12** en `schemas/`: `source` (con
  `intake_path`), `page`, `transcription` (con objeto `punctuation` y
  funciones `orthographic`/`rhythm_pause`/`ambiguous`), `passage`, `variant`,
  `attestation`, `commentary`, `decision`, `translation`.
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
| EDR-001 | Hirsche texto base; ejemplar de 1891 (editio altera) | Aceptada (Q-21 resuelta) |
| EDR-002 | Grafía fiel de HIR; lectura editorial con puntuación moderna etiquetada (`orthographic`/`rhythm_pause`/`ambiguous`); capa L3 intacta | Aceptada (Q-17) |
| EDR-003 | División rítmica; MSK sin tocar ni colacionar ahora; facsímil diferido a la interfaz | Aceptada con puntos residuales (Q-18) |
| EDR-004 | Aparato negativo condicionado | Propuesta condicional (Q-19) |

## 6. Tareas TASK-0001 … 0003

- **TASK-0001 — Fundación:** completada (repositorio, estructura, docs,
  configuración, `.env` local, Git y remoto GitHub `Kempis`).
- **TASK-0002 — Registro de fuentes:** completada en lo esencial; copias
  verificadas en `corpus/` (Q-20); falta mapa de páginas, detección de
  duplicados y verificación bibliográfica con catálogos.
- **TASK-0003 — Imágenes y OCR preexistente:** implementado render PDF→PNG/TIFF
  con manifiesto y extracción separada del texto preexistente; faltan
  miniaturas, extracción de imágenes incrustadas, informe de páginas y mapas.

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
- **Q-22:** piloto = Libro I, caps. 1–3; **sin OCR del manuscrito**.
- **Q-24:** repositorio público CC BY 4.0 + MIT; sitio estático en
  `kempis.glosasdeguardia.es` (ADR-009).

## 9. Cuestiones abiertas prioritarias

1. **Q-14** — Correspondencia página impresa ↔ página PDF (bloquea el piloto).
2. **Q-19** — Criterio para aparato negativo (EDR-004).
3. **Q-16** — Tabla de correspondencia de siglas entre editores.
4. **Q-03 / Q-09 / Q-13 / Q-23** — Fuentes ausentes, offset de MSK, alcance de
   PUA y verificación bibliográfica con catálogos.
5. **Q-10 / Q-11 / Q-12 / Q-15 / Q-25 / Q-26 / Q-27 / Q-28** — cuestiones
   bibliográficas, técnicas y de alcance de prioridad media/baja.

## 10. Próximos pasos concretos

1. Levantar `manifests/page-maps/` (página impresa ↔ PDF) para HIR, PUA, PUV y
   MSK; localizar Libro I, caps. 1–3 en HIR/PUA y las pp. 1–5 / 68–72 en PUV, y
   el inicio del facsímil en MSK (Q-09, Q-14).
2. Completar TASK-0003 (miniaturas, imágenes incrustadas, informe de páginas).
3. TASK-0004/0006: validar datos reales contra los esquemas y preparar el gold
   standard del piloto (Libro I, caps. 1–3).
4. TASK-0005: adaptador de API con dry-run por defecto, estimación,
   `check_quota`/`record_usage` (ya disponibles), caché y registro; **sin
   llamadas reales hasta autorización expresa y coordinación de clave**.
5. TASK-0007: ejecutar el piloto OCR impreso (Libro I, caps. 1–3) cuando el
   responsable lo autorice, con el prompt v2 y el etiquetado de puntuación.
6. Interfaz de trabajo para que el responsable colacione MSK (Q-18) y publique
   la edición digital en el sitio cuando haya transcripciones revisadas.

## 11. Limitaciones conocidas

- No se ha verificado ningún dato bibliográfico con catálogos externos.
- La capa de texto preexistente no se ha evaluado ni comparado todavía.
- Los modelos de datos `page`, `transcription`, `variant`, etc. existen como
  esquemas JSON, pero aún no como modelos Pydantic ni con datos reales.
- El sitio público muestra todavía el estado vacío de la edición: no hay
  transcripciones revisadas ni texto editorial que publicar.
- La clave de API no se ha probado (por diseño: ninguna llamada de pago).
- En Windows, la consola puede mostrar mal algún carácter UTF-8 de salida de la
  CLI (p. ej. «—», tildes); los archivos se escriben siempre en UTF-8.
