# ROADMAP.md — Fases, hitos y tareas

> Última actualización: 2026-12-28
> Detalle operativo diario en `STATUS.md`. La especificación manda: `PROJECT_SPEC.md` §35 y §45.

## Hitos tangibles (recomendación de `ideas_iniciales.md`)

| Hito | Resultado tangible | Estado |
|---:|---|---|
| 1 | Todos los libros registrados, con sus páginas extraídas y localizables. | En curso (registro de fuentes hecho; extracción de imágenes iniciada) |
| 2 | Una página de cada tipo documental transcrita por Terra y comparada con el original. | No iniciado (requiere autorización de API) |
| 3 | Introducción de Puyol digitalizada y catálogo completo de testimonios. | No iniciado |
| 4 | Primeras cinco páginas del aparato convertidas en datos consultables. | No iniciado |
| 5 | Primer capítulo de Hirsche y Puyol alineado automáticamente. | No iniciado |
| 6 | Primer capítulo contrastado con el facsímil del Bruxellensis. | No iniciado |
| 7 | Primer aparato crítico generado automáticamente y revisado. | No iniciado |
| 8 | Primer capítulo bilingüe compuesto en PDF. | No iniciado |
| 9 | Primera edición digital interactiva. | No iniciado |
| 10 | Libro I completo. | No iniciado |

## Fases de `PROJECT_SPEC.md` §35

### Fase 0 — Fundación — **casi completa**
- [x] Crear repositorio y estructura de directorios (96 directorios; Git inicializado).
- [x] Extraer `PROJECT_SPEC.md` desde `ideas_iniciales.md` (íntegro).
- [x] Crear documentación inicial (`AGENTS.md`, `ROADMAP.md`, `STATUS.md`, `CHANGELOG.md`, `DECISIONS.md`, `CONTRIBUTING.md`, `GLOSSARY.md`, `BIBLIOGRAPHY.md`, `OPEN_QUESTIONS.md`, `COSTS.md`, `README.md`).
- [x] Configurar entorno reproducible (`uv`, `pyproject.toml`, `uv.lock`, Python ≥3.12).
- [x] Configurar Git (`.gitignore`, rama `main`).
- [x] Configurar `.env` local con la clave de API (no versionado).
- [x] Registrar fuentes disponibles con SHA-256, bytes y páginas (`config/sources.yaml`, `imitatio source verify --all`).
- [x] Configuración inicial (`config/*.yaml`, perfiles de publicación).
- [x] Prompts versionados iniciales (`prompts/`).
- [x] Esquemas iniciales (`schemas/`).
- [x] CLI local mínima + pruebas sin API (`imitatio`, `pytest`: 65 pruebas).
- [x] Manifiestos inventariables (`imitatio manifests build`: inventario, derechos, testimonios, bibliografía).
- [x] Stack único Python + uv (ADR-008, instrucción del responsable).
- [x] Política de originales (ADR-007) y de cupo de API (ADR-006).
- [ ] Ratificar ADR-007 y resolver identificadores `ADV` / fuentes nuevas (`OPEN_QUESTIONS.md`).
- [ ] Completar fichas bibliográficas verificadas con catálogos.

### Fase 1 — Ingesta — **iniciada**
- [x] Registro de archivos (8 PDFs) y hashes SHA-256.
- [x] Extracción de metadatos PDF básicos (`pdfinfo`, `imitatio source inspect`).
- [x] Comando `imitatio images extract` (render PNG/TIFF con manifiesto).
- [x] Comando `imitatio embedded-ocr extract` (texto preexistente separado).
- [ ] Extracción de imágenes incrustadas originales sin recompresión (si procede).
- [ ] Miniaturas para interfaz.
- [ ] Mapas de página de cada fuente (`manifests/page-maps/`), incluido PUV pp. 1–5 y 68–72.
- [ ] Inventario completo de páginas y estados de tratamiento.
- [ ] Detectores de duplicados entre fuentes.
- [ ] Verificación de derechos por fuente.

### Fase 2 — OCR — **planificada**
- [ ] Adaptador de API con cupo duro de 10M tokens/día, caché, dry-run y registro.
- [ ] Comparación de OCR (preexistente vs. Terra).
- [ ] Primer gold standard (TASK-0004, TASK-0006).
- [ ] OCR piloto con autorización expresa (TASK-0007).

### Fase 3 — Metodología de Puyol — **planificada**
- [ ] Digitalizar introducción (prioridad apartados III, VII, IX).
- [ ] Catálogo de testimonios y sistemas de siglas.
- [ ] Reglas documentadas del aparato y expresiones colectivas.
- [ ] Fichas metodológicas y pruebas (TASK-0008).

### Fase 4 — Extracción de variantes — **planificada**
- [ ] Esquemas de entradas, lecturas, atestaciones, comentarios (TASK-0009).
- [ ] Páginas 68–72 de PUV; validación contra los 13 casos del capítulo I.
- [ ] Validación de siglas y continuidad entre páginas.

### Fase 5 — Ediciones continuas — **planificada**
- [ ] Transcribir Hirsche (capítulo I) y Puyol Aronensis (capítulo I).
- [ ] Identificar unidades y miembros rítmicos.
- [ ] Normalizar (N0–N4) y alinear (TASK-0010).

### Fase 6 — Facsímil — **planificada**
- [ ] Registrar MSK; mapa folios↔Hirsche; localizar Libro I, cap. I.
- [ ] Muestra paleográfica experimental; contraste con Hirsche (TASK-0011).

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
| TASK-0002 | Registro de fuentes (Source, SourceFile, hash, verificación, mapa de páginas) | **Parcial**: modelos, registro, hash, verificación. Falta mapa de páginas y detección de duplicados |
| TASK-0003 | Extracción de imágenes (PDF→imágenes, OCR preexistente, manifiestos) | **Parcial**: renderizado + texto preexistente + manifiestos. Faltan miniaturas, imágenes incrustadas y informe de páginas |
| TASK-0004 | Esquema de OCR | Pendiente (esquemas base creados) |
| TASK-0005 | Adaptador GPT-5.6 Terra (interfaz, caché, costes, cupo) | Pendiente |
| TASK-0006 | Muestra de referencia (gold standard) | Pendiente |
| TASK-0007 | OCR piloto (con autorización) | Pendiente |
| TASK-0008 | Introducción de Puyol | Pendiente |
| TASK-0009 | Extracción de variantes | Pendiente |
| TASK-0010 | Texto continuo | Pendiente |
| TASK-0011 | Facsímil | Pendiente |
| TASK-0012 | Primera auditoría | Pendiente |
| TASK-0013 | Interfaz mínima | Pendiente |
| TASK-0014 | Publicación piloto | Pendiente |
