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
| [ADR-006](docs/decisions/ADR-006-api-daily-quota.md) | Cupo diario duro de 10M de tokens para GPT-5.6 Terra | Aceptada (decisión del responsable) | 2026-12-28 |
| [ADR-007](docs/decisions/ADR-007-originals-in-place-intake.md) | Originales en `PDFs/` sin moverlos ni duplicarlos | Operativa Fase 0; pendiente de ratificar | 2026-12-28 |
| [ADR-008](docs/decisions/ADR-008-python-uv-stack.md) | Python + uv como único stack de desarrollo | Aceptada (instrucción del responsable) | 2026-12-28 |

## Edición

| ID | Título | Estado | Fecha |
|---|---|---|---|
| [EDR-001](docs/decisions/EDR-001-hirsche-base-text.md) | Texto base: edición de Karl Hirsche | Aceptada; matiz sobre ejemplar 1891 pendiente | 2026-12-28 |
| [EDR-002](docs/decisions/EDR-002-orthography.md) | Ortografía y puntuación de la edición | Propuesta; pendiente de decisión | 2026-12-28 |
| [EDR-003](docs/decisions/EDR-003-rhythmic-division.md) | División rítmica: manuscrito, Hirsche y castellano | Propuesta; pendiente de evidencia/decisión | 2026-12-28 |
| [EDR-004](docs/decisions/EDR-004-negative-apparatus.md) | Aparato negativo solo si está respaldado | Propuesta condicional | 2026-12-28 |

## Decisiones operativas registradas fuera de ADR/EDR

- **2026-12-28** — El registro canónico de fuentes es `config/sources.yaml`; los
  hechos de archivo se verifican con `imitatio source verify`.
- **2026-12-28** — Los documentos bibliográficos solo consignan datos observados
  en portada/ejemplar con estado "pendiente de verificación"; los desconocidos
  quedan como `null`/`unknown`.
- **2026-12-28** — La clave `OPENAI_API_KEY` se guarda únicamente en `.env`
  local (ignorado por Git), tomada de un proyecto hermano del responsable.
- **2026-12-28** — Los identificadores `ADG`, `ADP`, `POH` y `ROS` son
  provisionales para fuentes presentes en el intake que no figuran en la tabla
  de `PROJECT_SPEC.md` §3.2; ver `OPEN_QUESTIONS.md`.
- **2026-12-28** — Todo el desarrollo se hace en **Python + uv** (ADR-008),
  por instrucción expresa del responsable del proyecto.
- **2026-12-28** — La clave `OPENAI_API_KEY` (tomada de un proyecto hermano)
  se usó solo para crearla en `.env` local; **no se ha realizado ninguna
  llamada a la API**. Ver Q-07 sobre el cupo compartido.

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
