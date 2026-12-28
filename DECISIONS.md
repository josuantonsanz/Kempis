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
| [ADR-007](docs/decisions/ADR-007-originals-in-place-intake.md) | Originales en `PDFs/` sin moverlos ni duplicarlos | Operativa Fase 0; pendiente de ratificar (Q-20) | 2026-12-28 |
| [ADR-008](docs/decisions/ADR-008-python-uv-stack.md) | Python + uv como único stack de desarrollo | Aceptada (instrucción del responsable) | 2026-12-28 |

## Edición

| ID | Título | Estado | Fecha |
|---|---|---|---|
| [EDR-001](docs/decisions/EDR-001-hirsche-base-text.md) | Texto base: edición de Karl Hirsche, ejemplar de 1891 (editio altera) | Aceptada; ejemplar de 1891 confirmado (Q-21) | 2026-12-28 |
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
  facsímil de control/consulta visual). Acordado el alcance; aún no ejecutado.
- **2026-12-28** — **PUV completo (Q-02)** y **HIR 1891 como texto base
  (Q-21)**, con `PROJECT_SPEC.md` actualizado a v1.0.1.
- **2026-12-28** — **Repositorio GitHub `Kempis`**: repositorio remoto bajo
  `josuantonsanz/Kempis` para ir subiendo el proyecto; los originales `PDFs/`,
  `.env` y derivados siguen ignorados por Git. Visibilidad y licencia
  definitivas pendientes (Q-24).
- **2026-12-28** — La clave `OPENAI_API_KEY` (común, tomada de un proyecto
  hermano) está solo en `.env` local (ignorado); **no se ha realizado ninguna
  llamada a la API**.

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
