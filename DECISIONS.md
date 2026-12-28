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
| [ADR-007](docs/decisions/ADR-007-originals-in-place-intake.md) | Intake inmutable en `PDFs/` y copias verificadas en `corpus/.../original/` | Aceptada (revisada, Q-20) | 2026-12-28 |
| [ADR-008](docs/decisions/ADR-008-python-uv-stack.md) | Python + uv como único stack de desarrollo | Aceptada (instrucción del responsable) | 2026-12-28 |
| [ADR-009](docs/decisions/ADR-009-public-repo-static-site.md) | Repositorio público con licencia de atribución y sitio estático en GitHub Pages | Aceptada (Q-24) | 2026-12-28 |

## Edición

| ID | Título | Estado | Fecha |
|---|---|---|---|
| [EDR-001](docs/decisions/EDR-001-hirsche-base-text.md) | Texto base: edición de Karl Hirsche, ejemplar de 1891 (editio altera) | Aceptada; ejemplar de 1891 confirmado (Q-21) | 2026-12-28 |
| [EDR-002](docs/decisions/EDR-002-orthography.md) | Ortografía y puntuación de la edición | Aceptada (Q-17): grafía fiel, puntuación moderna etiquetada | 2026-12-28 |
| [EDR-003](docs/decisions/EDR-003-rhythmic-division.md) | División rítmica: manuscrito, Hirsche y castellano | Aceptada con puntos residuales (Q-18) | 2026-12-28 |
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
- **2026-12-28** — **Puntuación y ritmo (Q-17/Q-18; EDR-002/003):** la grafía
  de HIR se conserva; la lectura editorial usa puntuación moderna y cada signo
  visible se etiqueta `orthographic` / `rhythm_pause` / `ambiguous` (capa L3
  intacta, sin signos inventados). MSK no se toca ni se colaciona ahora: lo
  hará el responsable en la aplicación; el facsímil espera a la interfaz.
- **2026-12-28** — **Copias verificadas (Q-20; ADR-007 revisado):** HIR, PUA,
  PUV, MSK, POH y ROS se copiaron byte a byte y verificados por SHA-256 en
  `corpus/<categoría>/<ID>/original/` (versionadas). `PDFs/` sigue siendo el
  intake inmutable. ADG/ADP siguen solo en `PDFs/`.
- **2026-12-28** — **Repositorio público y sitio (Q-24; ADR-009):** repo
  público, contenido y documentación CC BY 4.0, código MIT; sitio estático
  de aire Bootstrap clásico circa 2010 (2.3: contenedor de 940 px, barra gris
  con degradado, enlaces azules `#0088cc`, tablas rayadas, «well», etiquetas y
  botones con degradado), con responsive actual (flex/grid y media queries) y
  mejora progresiva en `site.js` (menú móvil, filtro de fuentes y sección
  actual), generado por `imitatio web build` en `publication/web/`, publicado
  por GitHub Pages (origen GitHub Actions: `.github/workflows/pages.yml`) en
  <https://kempis.glosasdeguardia.es>, con `experimentos/` propio del
  responsable que el generador no borra. `estilo-neobrutalista.md` se conserva
  como referencia histórica de una propuesta anterior no aplicada.
- **2026-12-28** — `docs/LLM_UI_SMELLS.md` se incorpora al repositorio como
  guía de diseño de interfaces (texto de dominio público); el sitio web sigue
  sus reglas.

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
