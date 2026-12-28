# IMITATIO — De Imitatione Christi

Plataforma de edición filológica digital, colación textual y publicación bilingüe
de *De Imitatione Christi*.

- **Especificación maestra:** [`PROJECT_SPEC.md`](PROJECT_SPEC.md) (v1.0.0, 2026-12-28)
- **Instrucciones para agentes:** [`AGENTS.md`](AGENTS.md)
- **Estado actual:** [`STATUS.md`](STATUS.md)
- **Hoja de ruta:** [`ROADMAP.md`](ROADMAP.md)

> La **fidelidad documental** y la **trazabilidad** tienen prioridad sobre la
> velocidad, el coste y la comodidad. La IA no es la autoridad textual.

## Origen del proyecto

`ideas_iniciales.md` contiene el documento fundacional recibido. La
especificación que contiene fue extraída íntegramente a `PROJECT_SPEC.md` sin
modificaciones (2026-12-28). El resto de documentos (`AGENTS.md`, `STATUS.md`,
etc.) son documentos operativos derivados de ella.

## Estructura del repositorio

```text
.
├── PROJECT_SPEC.md          # especificación maestra
├── AGENTS.md, STATUS.md, ROADMAP.md, DECISIONS.md, OPEN_QUESTIONS.md, ...
├── config/                  # configuración no secreta (fuentes, modelos, OCR, publicación)
├── docs/                    # arquitectura, decisiones (ADR/EDR), metodología, bibliografía
├── corpus/                  # fichas de fuentes, estudios, artículos, traducciones, referencia
├── manifests/               # inventarios (fuentes, testimonios, derechos, mapas de página)
├── data/                    # derivados de procesamiento (ignorado por Git)
├── prompts/                 # prompts versionados
├── schemas/                 # esquemas JSON
├── src/imitatio/            # código fuente
├── tests/                   # pruebas automatizadas (sin API ni coste)
├── publication/, editor/    # composición y futura interfaz
├── exports/, reports/       # salidas y informes
├── PDFs/                    # ORIGINALES recibidos (inmutables, ignorados por Git)
├── .env                     # secretos locales (ignorado por Git)
└── pyproject.toml / uv.lock
```

Los PDFs originales permanecen en `PDFs/` sin mover, renombrar ni modificar. Se
registran en `config/sources.yaml` con SHA-256, tamaño y páginas.

## Puesta en marcha

Todo el desarrollo es **Python (≥ 3.12) + uv** (ADR-008): no se usa Node.js ni
npm. Requisitos: [uv](https://docs.astral.sh/uv/) y Python ≥ 3.12 (probado con
3.13).

```bash
uv sync
uv run pytest
uv run imitatio --help
```

Crear el `.env` local a partir de `.env.example` (nunca versionar secretos).

## CLI (Fase 0–1)

```bash
uv run imitatio init                         # crea directorios estructurales (idempotente)
uv run imitatio status                       # resumen del proyecto y fuentes
uv run imitatio source list                  # fuentes registradas
uv run imitatio source inspect HIR           # metadatos, páginas y texto preexistente
uv run imitatio source verify HIR            # integridad: tamaño + SHA-256 + páginas
uv run imitatio source verify --all
uv run imitatio quota status                 # cupo diario de API (límite duro 10M)
uv run imitatio images extract HIR --pages 1-2 --dpi 300
uv run imitatio embedded-ocr extract PUV --pages 1-10
uv run imitatio manifests build              # inventario, derechos, testimonios, bibliografía
```

`imitatio manifests build` verifica los 8 originales y regenera
`manifests/sources/inventory.json`, `manifests/rights/rights.json`,
`manifests/witnesses/witnesses.json` y `manifests/bibliography/bibliography.json`
a partir de `config/sources.yaml` y `config/witnesses.yaml`.

Los derivados se escriben en `data/images/<ID>/<dpi>dpi/` y
`data/embedded-ocr/<ID>/` con un `manifest.json` que registra el hash del
original y el de cada derivado. La extracción del texto preexistente del PDF es
una capa separada que **no** debe usarse como lectura visual independiente.

> **Aviso API:** GPT-5.6 Terra tiene un cupo diario de **10M de tokens**
> compartido por todo el proyecto y no se puede sobrepasar. No hay llamadas a
> API implementadas ni realizadas en esta fase. Ver `COSTS.md` y
> `config/models.yaml`.

## Fuentes registradas (2026-12-28)

| ID | Fuente | Año observado | Páginas | Prioridad |
|---|---|---|---:|---|
| HIR | Hirsche, *De imitatione Christi libri quatuor*, editio altera (Berlín, Carl Habel) | 1891 | 431 | P0 |
| PUA | Puyol, edición del Aronensis (París, Retaux-Bray) | 1886 | 584 | P0 |
| PUV | Puyol, *Variantes du livre De imitatione Christi* (París, Victor Retaux) | 1898 | 884 | P0 |
| MSK | Facsímil del autógrafo (Bruxellensis/Kempensis), intr. Ruelens (Londres, Elliot Stock) | 1885 | 270 | P0 |
| ADG | De Gregory, *Codex De-Advocatis*, editio secunda (París, Firmin Didot) | 1833 | 312 | P1 |
| ADP | *Codex De-Advocatis* (Londres, Guil. Pickering) | 1851 | 359 | P1 |
| POH | Pohl, *Opera omnia* II (Friburgo, Herder) | 1904 | 544 | P2 |
| ROS | Rosweyde/Bollandus, *De imitatione Christi* (Lyon, Elzeviriana) | 1658 | 275 | P2 |

Los datos bibliográficos están **observados en portada y pendientes de
verificación** con catálogos. Diferencias respecto a la especificación y
cuestiones abiertas: ver `STATUS.md` y `OPEN_QUESTIONS.md`.

No están disponibles todavía: `LUP`, `DEL`, `MSA`, `MSV` y el identificador
`ADV` (pendiente de asignar a ADG, ADP o a ambos).
