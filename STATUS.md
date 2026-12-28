# STATUS.md — Estado actual del proyecto

> Última actualización: 2026-12-28
> Fase actual: **Fase 0 — Fundación (completada en lo esencial)** · **Fase 1 — Ingesta (iniciada)**
> Próximo hito recomendado: mapa de páginas + elección de páginas piloto (Q-22) y
> autorización de una ejecución mínima controlada.

## 1. Resumen ejecutivo

- Especificación extraída íntegra a `PROJECT_SPEC.md` (v1.0.0, 4.776 líneas).
- Estructura de directorios creada (96 carpetas; contenido vacío con `.gitkeep`
  donde procede).
- Documentación operativa creada: `AGENTS.md`, `README.md`, `ROADMAP.md`,
  `STATUS.md`, `CHANGELOG.md`, `DECISIONS.md` (+ 8 ADR y 4 EDR en
  `docs/decisions/`), `OPEN_QUESTIONS.md` (28 cuestiones), `COSTS.md`,
  `BIBLIOGRAPHY.md`, `GLOSSARY.md`, `CONTRIBUTING.md`.
- Paquete Python `imitatio` (Python ≥ 3.12, gestionado con **uv**;
  ADR-008: todo con Python y uv, sin Node.js) con CLI Typer:
  `init`, `status`, `source list|verify|inspect`, `images extract`,
  `embedded-ocr extract`, `quota status`, `manifests build`.
- **Pruebas: 65 passed** con `uv run pytest` (0,9 s; sin API, sin red, sin coste).
- **Originales:** 8 PDFs en `PDFs/`, intactos; verificados por tamaño, SHA-256 y
  páginas con `uv run imitatio source verify --all` → **todos OK**.
- **Cupo de API:** límite duro diario de **10 000 000 de tokens** registrado en
  `config/models.yaml`, `AGENTS.md`, `COSTS.md` y ADR-006.
  `imitatio quota status`: límite 10 000 000 / consumido 0 / restante 10 000 000.
- **Llamadas reales a la API:** **0**. No se ha implementado ningún cliente de
  API (Fase 2). La clave `OPENAI_API_KEY` está solo en `.env` (ignorado por
  Git); no aparece en ningún archivo versionado, log ni documento.
- Git inicializado en rama `main` con commit inicial.

## 2. Fuentes del intake (hechos observados y verificados)

| ID | Archivo en `PDFs/` | Año portada | Bytes | Páginas | Prioridad | Estado bibliogr. |
|---|---|---:|---:|---:|---|---|
| HIR | `Hirsche - Kempensis.pdf` | 1891 (editio altera) | 7 646 924 | 431 | P0 (texto base) | portada; pendiente verificar |
| PUA | `Puyol - Aronensis.pdf` | 1886 | 39 352 636 | 584 | P0 | portada; pendiente verificar |
| PUV | `Variantes_du_livre_De_imitatione_Christi.pdf` | 1898 | 27 189 644 | 884 | P0 | portada; pendiente verificar |
| MSK | `C. brusselensis.pdf` | 1885 | 14 710 922 | 270 | P0 | portada; pendiente verificar |
| ADG | `De Gregory - De Advocatis.pdf` | 1833 | 108 818 463 | 312 | P1 (provisional) | portada; pendiente verificar |
| ADP | `Pickering - De-Advocatis.pdf` | 1851 | 6 748 709 | 359 | P1 (provisional) | portada; pendiente verificar |
| POH | `Pohl - Kempensis.pdf` | 1904 | 6 735 283 | 544 | P2 (provisional) | portada; pendiente verificar |
| ROS | `Rosweydum - Kempensis.pdf` | 1658 | 9 393 620 | 275 | P2 (provisional) | portada; pendiente verificar |

- SHA-256 completos en `config/sources.yaml` y
  `manifests/sources/inventory.json`.
- **No disponibles** (registrados en `not_available`): `LUP`, `DEL`, `MSA`,
  `MSV`, `ADV` (identificador pendiente de asignar a ADG/ADP).
- Derechos: todos los campos en `pending` / `assumed_allowed` solo para
  almacenamiento local; **ninguna** autorización de envío a API ni publicación.

### Discrepancias especificación ↔ intake (detalle en `OPEN_QUESTIONS.md`)

1. **PUV**: la especificación habla de una muestra (pp. impresas 1–5 y 68–72);
   el PDF tiene **884 páginas** y portada de 1898 (parece completo) → Q-02, Q-14.
2. **ADV**: la especificación asume una «Edición del De Advocatis»; hay **dos**
   impresos (`ADG` 1833, `ADP` 1851) y **ningún facsímil manuscrito** (`MSV`) → Q-01, Q-03.
3. **HIR**: el ejemplar es la **editio altera de 1891**, no la de 1874 puesta
   como ejemplo en §5.4 → Q-21, EDR-001.
4. **Fuentes extra**: `POH` (Pohl, *Opera omnia* II, 1904) y `ROS` (Rosweyde/
   Bollandus, Lyon, 1658) existen en `PDFs/` pero no figuran en la tabla de
   §3.2 → Q-04.
5. **Ausencias**: `LUP`, `DEL`, `MSA`, `MSV` no están en el intake → Q-03.

## 3. Qué está implementado (código)

| Módulo | Contenido | Estado |
|---|---|---|
| `core/config.py` | Detección de raíz (`IMITATIO_ROOT` o `config/project.yaml`), carga YAML | Hecho |
| `core/hashing.py` | SHA-256 de archivos y texto | Hecho |
| `core/paths.py` | Lista canónica de directorios + `ensure_project_dirs` | Hecho |
| `core/quota.py` | Lectura de cupo, libro de consumo JSONL, `check_quota` (bloquea exceso) | Hecho |
| `models/source.py` | Modelos Pydantic v2: `Source`, `SourceFile`, `Rights`, `SourcesRegistry` | Hecho |
| `ingest/registry.py` | Carga del registro, verificación real (bytes, SHA-256, páginas) | Hecho |
| `ingest/manifests.py` | Inventario, matriz de derechos, catálogo de testigos, bibliografía observada | Hecho |
| `images/pdf.py` | Inspección PDF, rangos de páginas, render PNG/TIFF con manifiesto, extracción de texto preexistente | Hecho |
| `cli/main.py` | Typer: `init`, `status`, `source …`, `images extract`, `embedded-ocr extract`, `quota status`, `manifests build` | Hecho |
| Resto de módulos (`ocr`, `extraction`, `normalization`, `alignment`, `collation`, `validation`, `review`, `bibliography`, `translation`, `publication`, `database`, `api`) | Paquetes placeholder con docstring | Pendiente por fase |

### Datos derivados generados en `data/` (ignorados por Git)

- `data/images/PUV/150dpi/page-0001..0002.png` + `manifest.json` (prueba de render).
- `data/images/HIR/300dpi/page-0001..0002.png` + `manifest.json` (prueba de render).
- `data/embedded-ocr/PUV/page-0001..0010.txt` + `manifest.json` (5 de 10 con texto).
- `data/embedded-ocr/HIR/page-0001..0002.txt` + `manifest.json`.

Son solo pruebas técnicas de TASK-0003; no son transcripciones ni datos
filológicos. Los manifiestos registran SHA-256 del original y de cada derivado.

## 4. Configuración, prompts y esquemas

- `config/project.yaml` (stack Python+uv, rutas, políticas, perfil editorial).
- `config/sources.yaml` (8 fuentes + `not_available`; única fuente de verdad de
  hashes y derechos).
- `config/witnesses.yaml` (catálogo inicial `W-KEMP`, `W-ARON`, `W-ADV`,
  `W-RAVEN`, `W-CAV`, todos `pending_verification`).
- `config/models.yaml` (roles de modelo, `gpt-5.6-terra`, **cupo duro 10M/día**,
  política dry-run/caché/registro).
- `config/ocr.yaml`, `config/normalization.yaml` (N0–N4),
  `config/collation.yaml`, `config/validation.yaml`.
- `config/publication/{devotional,bilingual,philological,complete}.yaml`.
- **Prompts versionados** (frontmatter YAML + texto de `PROJECT_SPEC.md` §17):
  - `prompts/ocr/printed-diplomatic-v1.md` (base)
  - `prompts/ocr/printed-diplomatic-hirsche-v1.md` (extensión Hirsche)
  - `prompts/ocr/printed-diplomatic-puyol-v1.md` (extensión Puyol)
  - `prompts/extraction/puyol-variants-v1.md`
  - `prompts/paleography/manuscript-diplomatic-v1.md` (`0.1.0-experimental`)
- **9 esquemas JSON Schema 2020-12** en `schemas/`: `source`, `page`,
  `transcription`, `passage`, `variant`, `attestation`, `commentary`,
  `decision`, `translation`.
- **Fichas de fuentes** en `corpus/`: 8 disponibles (`metadata.yaml` +
  `README.md`) y 4 provisionales `not_available` (`LUP`, `DEL`, `MSA`, `MSV`);
  `corpus/manuscripts/MSK/foliation.yaml` vacío (`not_collected`);
  `corpus/inbox/README.md`.
- **Manifiestos generados** por `imitatio manifests build`:
  `manifests/sources/inventory.json`, `manifests/rights/rights.json`,
  `manifests/witnesses/witnesses.json`,
  `manifests/bibliography/bibliography.json`.

## 5. Decisiones registradas

| ID | Decisión | Estado |
|---|---|---|
| ADR-001 | Arquitectura local-first | Aceptada (especificación) |
| ADR-002 | SQLite como estado editorial operativo | Aceptada; implementación diferida |
| ADR-003 | Capas L0–L10 y normalización reversible | Aceptada (especificación) |
| ADR-004 | OCR image-first, texto preexistente separado | Aceptada (especificación) |
| ADR-005 | Variantes stand-off, intervalos 0-based fin exclusivo | Aceptada (especificación) |
| ADR-006 | Cupo diario duro 10M tokens | Aceptada (responsable, 2026-12-28) |
| ADR-007 | Originales en `PDFs/` in situ, sin copiar | Operativa; **pendiente de ratificar** (Q-20) |
| ADR-008 | Python + uv como único stack | Aceptada (responsable, 2026-12-28) |
| EDR-001 | Hirsche texto base | Aceptada; matiz 1891/1874 (Q-21) |
| EDR-002 | Ortografía y puntuación | Propuesta; decisión pendiente (Q-17) |
| EDR-003 | División rítmica | Propuesta; pendiente (Q-18) |
| EDR-004 | Aparato negativo condicionado | Propuesta condicional (Q-19) |

## 6. Tareas TASK-0001 … 0003

- **TASK-0001 — Fundación:** completada (repositorio, estructura, docs,
  configuración, `.env` local, git).
- **TASK-0002 — Registro de fuentes:** completada en lo esencial; falta mapa de
  páginas, detección de duplicados y verificación bibliográfica con catálogos.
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

## 8. Cuestiones que esperan decisión del responsable (prioridad alta)

1. **Q-07** — La clave `OPENAI_API_KEY` es la misma que la de varios proyectos
   hermanos (`../Regulae et Constitutiones`, etc.). Si el cupo de 10M es por
   cuenta/clave, otros proyectos pueden consumirlo. ¿Clave propia o contador
   compartido?
2. **Q-05** — Estados de `rights` para cada fuente y uso (procesamiento local,
   envío a API, metadatos públicos, transcripción/facsímil públicos).
3. **Q-06** — Interpretación exacta del cupo (¿entrada+salida?, ¿caché?,
   ¿zona horaria del «día»?).
4. **Q-22** — Autorización y páginas exactas del piloto OCR.
5. **Q-02 / Q-14** — Alcance de PUV y página impresa ↔ página PDF.
6. **Q-01 / Q-04** — Identificador `ADV` y prioridad de `POH`/`ROS`.
7. **Q-21** — ¿Vale el ejemplar de Hirsche de 1891 como texto base?
8. **Q-20** — Ratificación de ADR-007.

## 9. Próximos pasos concretos

1. Leer y responder las cuestiones de prioridad alta (Q-07, Q-05, Q-06, Q-22).
2. Levantar `manifests/page-maps/` (página impresa ↔ PDF) para HIR, PUA, PUV y
   MSK; localizar Libro I, cap. I en cada fuente.
3. Completar TASK-0003 (miniaturas, imágenes incrustadas, informe de páginas).
4. TASK-0004: validar datos reales contra los esquemas JSON.
5. TASK-0005: adaptador de API con dry-run por defecto, estimación,
   `check_quota` (que ya bloquea el exceso), caché y registro de uso; **sin
   llamadas reales hasta autorización**.
6. Siguiente sesión: añadir `AGENTS.md`/`STATUS.md` según proceda y actualizar
   `CHANGELOG.md` en cada cambio.

## 10. Limitaciones conocidas

- No se ha verificado ningún dato bibliográfico con catálogos externos.
- La capa de texto preexistente no se ha evaluado ni comparado todavía.
- Los modelos de datos `page`, `transcription`, `variant`, etc. existen como
  esquemas JSON, pero aún no como modelos Pydantic ni con datos reales.
- La clave de API no se ha probado (por diseño: ninguna llamada de pago).
- En Windows, la consola puede mostrar mal algún carácter UTF-8 de salida de la
  CLI (p. ej. «—», tildes); los archivos se escriben siempre en UTF-8.
