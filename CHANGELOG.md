# CHANGELOG.md — Historial de cambios

Formato: [Keep a Changelog](https://keepachangelog.com/es-ES/1.1.0/) adaptado.
Fechas en ISO 8601. Este historial registra sesiones de trabajo, no solo
versiones publicadas.

## [0.1.0] — 2026-12-28 — Fundación del repositorio (TASK-0001, TASK-0002, TASK-0003)

### Añadido — Documentación

- `PROJECT_SPEC.md`: especificación maestra v1.0.0 extraída íntegra de
  `ideas_iniciales.md` (4.776 líneas, 101.651 bytes).
- `AGENTS.md`: instrucciones operativas, prohibiciones, deberes y **límite duro
  de API** (10M tokens/día).
- `README.md`, `ROADMAP.md`, `STATUS.md`, `CHANGELOG.md`, `DECISIONS.md`,
  `COSTS.md`, `OPEN_QUESTIONS.md` (28 cuestiones Q-01…Q-28 y 5 discrepancias
  D-01…D-05), `BIBLIOGRAPHY.md`, `GLOSSARY.md`, `CONTRIBUTING.md`.
- `docs/decisions/`: ADR-001…ADR-008 y EDR-001…EDR-004.
- Prompts versionados en `prompts/`: OCR impreso base, extensiones Hirsche y
  Puyol, extracción de variantes de Puyol, paleografía manuscrita
  (`0.1.0-experimental`) y `prompts/README.md`.
- 9 esquemas JSON Schema 2020-12 en `schemas/` (source, page, transcription,
  passage, variant, attestation, commentary, decision, translation).

### Añadido — Configuración

- `config/project.yaml`, `config/sources.yaml` (8 fuentes + `not_available`),
  `config/witnesses.yaml`, `config/models.yaml` (con bloque `quota` de 10M
  tokens/día, `enforcement: hard`), `config/ocr.yaml`,
  `config/normalization.yaml`, `config/collation.yaml`,
  `config/validation.yaml`.
- Perfiles de publicación: `config/publication/{devotional,bilingual,philological,complete}.yaml`.
- Fichas de fuentes en `corpus/` (8 disponibles + 4 provisionales
  `not_available`), `corpus/inbox/README.md`,
  `corpus/manuscripts/MSK/foliation.yaml`.
- `.env.example`; `.env` local creado con `OPENAI_API_KEY` (ignorado por Git;
  sin llamadas a API).
- `.gitignore` (originales, derivados, `.env`, `.venv`, cachés; `.gitkeep`
  preservado en carpetas estructurales).

### Añadido — Código y CLI

- `pyproject.toml`, `uv.lock`, paquete `src/imitatio` (Python ≥ 3.12, uv).
- `imitatio.core`: `config`, `hashing`, `paths`, `quota`.
- `imitatio.models.source`: modelos Pydantic v2 del registro de fuentes.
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

### Añadido — Pruebas

- `tests/unit/`: hashing, modelos y registro, cupo (10M, bloqueo de exceso),
  rangos de páginas, manifiestos, prompts y esquemas, fichas de corpus.
- `tests/integration/`: pipeline PDF (inspección, render, texto preexistente),
  CLI (`--version`, `quota status --json`) y verificación real de las 8 fuentes.
- Resultado: **65 passed** con `uv run pytest` (sin API, sin coste).

### Verificado

- `uv run imitatio source verify --all`: los 8 PDFs coinciden en bytes,
  SHA-256 y páginas.
- `uv run imitatio quota status`: límite 10 000 000, consumido 0, restante
  10 000 000.
- Pruebas de render y extracción de texto preexistente sobre HIR y PUV en
  `data/` (ignorado por Git).
- `git init -b main` con commit inicial.

### Decisiones

- **ADR-006**: cupo diario duro de 10M tokens para GPT-5.6 Terra (decisión del
  responsable, 2026-12-28).
- **ADR-007**: originales permanecen in situ en `PDFs/` (operativa; pendiente
  de ratificar, Q-20).
- **ADR-008**: todo el desarrollo en Python + uv (instrucción del responsable,
  2026-12-28).
- Identificadores provisionales `ADG`, `ADP`, `POH`, `ROS`; relación con `ADV`
  pendiente (Q-01).

### Corregido

- `parse_page_range` rechaza ahora rangos vacíos por comas (`"1,,2"`).
- Prueba de hash independiente de los finales de línea de Windows (escribe
  bytes UTF-8 explícitos).
- `.gitignore` reescrito para no impedir el versionado de `.gitkeep`.

### Pendiente / no incluido

- Ninguna llamada real a API (por diseño).
- Mapas de página, miniaturas, imágenes incrustadas, informe de páginas.
- Validación bibliográfica con catálogos (Q-23).
- Modelos Pydantic y datos reales para page/transcription/variant/attestation/
  commentary/decision/translation (solo esquemas).
