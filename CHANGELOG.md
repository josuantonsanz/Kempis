# CHANGELOG.md — Historial de cambios

Formato: [Keep a Changelog](https://keepachangelog.com/es-ES/1.1.0/) adaptado.
Fechas en ISO 8601. Este historial registra sesiones de trabajo, no solo
versiones publicadas.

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
  (13 testimonios `W-*` de §3.4), `config/models.yaml` (cupo duro de 10M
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
