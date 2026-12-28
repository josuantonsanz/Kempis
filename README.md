# IMITATIO — De Imitatione Christi

Plataforma de edición filológica digital, colación textual y publicación bilingüe
de *De Imitatione Christi*.

- **Especificación maestra:** [`PROJECT_SPEC.md`](PROJECT_SPEC.md) (v1.0.2, 2026-12-28)
- **Instrucciones para agentes:** [`AGENTS.md`](AGENTS.md)
- **Estado actual:** [`STATUS.md`](STATUS.md)
- **Hoja de ruta:** [`ROADMAP.md`](ROADMAP.md)
- **Sitio público:** <https://kempis.glosasdeguardia.es> (GitHub Pages; `publication/web/`)

> La **fidelidad documental** y la **trazabilidad** tienen prioridad sobre la
> velocidad, el coste y la comodidad. La IA no es la autoridad textual.

## Origen del proyecto

`ideas_iniciales.md` contiene el documento fundacional recibido. La
especificación que contiene fue extraída a `PROJECT_SPEC.md` (v1.0.0) y
enmendada el 2026-12-28 con las decisiones del responsable (v1.0.1: fuentes,
piloto, derechos y cupo; v1.0.2: puntuación moderna etiquetada, copias
verificadas en `corpus/`, repositorio público y sitio estático). Las enmiendas
están señaladas en el encabezado y en las secciones afectadas. El resto de
documentos (`AGENTS.md`, `STATUS.md`, etc.) son documentos operativos derivados
de ella.

## Estructura del repositorio

```text
.
├── PROJECT_SPEC.md          # especificación maestra (v1.0.2)
├── AGENTS.md, STATUS.md, ROADMAP.md, DECISIONS.md, OPEN_QUESTIONS.md, ...
├── LICENSE                  # contenido y documentación: CC BY 4.0
├── LICENSE-MIT.txt          # código: MIT
├── config/                  # configuración no secreta (fuentes, modelos, OCR, publicación)
├── docs/                    # arquitectura, decisiones (ADR/EDR), guía de diseño (LLM_UI_SMELLS.md)
├── corpus/                  # fichas de fuentes + copias verificadas en <ID>/original/
├── manifests/               # inventarios (fuentes, testimonios, derechos, mapas de página)
├── data/                    # derivados de procesamiento (ignorado por Git)
├── prompts/                 # prompts versionados
├── schemas/                 # esquemas JSON
├── src/imitatio/            # código fuente
├── tests/                   # pruebas automatizadas (sin API ni coste)
├── .github/workflows/       # pages.yml: build y despliegue en GitHub Pages
├── publication/web/         # sitio estático público (GitHub Pages) + experimentos/
├── editor/                  # futura interfaz de trabajo
├── exports/, reports/       # salidas e informes
├── PDFs/                    # intake original inmutable (ignorado por Git)
├── .env                     # secretos locales (ignorado por Git)
└── pyproject.toml / uv.lock
```

Los PDFs originales permanecen en `PDFs/` sin mover, renombrar ni modificar
(intake inmutable, ignorado por Git). Las fuentes en uso (HIR, PUA, PUV, MSK,
POH, ROS) tienen una copia byte a byte verificada por SHA-256 en
`corpus/<categoría>/<ID>/original/`, versionada en Git (Q-20, ADR-007
revisado). `config/sources.yaml` registra `file.path` (copia canónica) y
`file.intake_path` (intake). ADG y ADP, sin usar por ahora, quedan solo en
`PDFs/`. Se registran con SHA-256, tamaño y páginas y se verifican con
`imitatio source verify --all`.

Repositorio remoto: <https://github.com/josuantonsanz/Kempis> (**público** desde
2026-12-28, Q-24). El `.env` y los derivados de `data/` no se suben.

## Licencia

- **Contenido, edición, metadatos y documentación:** [CC BY 4.0](LICENSE)
  (atribución 4.0 Internacional).
- **Código fuente** (`src/`, `tests/`, configuración de herramientas):
  [MIT](LICENSE-MIT.txt).

Al reutilizar el proyecto, cita «Proyecto IMITATIO (Kempis), edición
filológica digital de *De Imitatione Christi*» e indica los cambios.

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
uv run imitatio page-map build               # manifiestos de página desde config/page-maps.yaml
uv run imitatio page-map show PUV --json     # consultar un mapa de página
uv run imitatio ocr estimate                 # estimación de tokens del piloto (sin API)
uv run imitatio ocr run                      # plan dry-run del OCR (sin llamadas ni escritura)
uv run imitatio ocr run --simulated          # pipeline completo con proveedor simulado (0 tokens)
uv run imitatio ocr run --previous-run <run> # dry-run de segunda pasada correctora (EDR-005)
uv run imitatio ocr run --previous-run <run> --text-only  # segunda pasada sin imagen (solo texto)
uv run imitatio ocr run --concurrency 2      # dry-run con 2 páginas en paralelo (máx. 8)
uv run imitatio manifests build              # inventario, derechos, testimonios, bibliografía
uv run imitatio web build                    # sitio estático en publication/web/ (sin Node.js)
uv run imitatio review serve                 # interfaz local de revisión (imagen + transcripción)
```

`imitatio page-map build` valida `config/page-maps.yaml` y genera
`manifests/page-maps/{HIR,PUA,PUV}.json` a partir de los PDFs verificados.
Los mapas están preparados mecánicamente y marcados
`machine_prepared_pending_review` (`human_reviewed: false`) hasta que el
responsable los revise visualmente.

`imitatio ocr run` es **dry-run por defecto**: muestra el plan de páginas,
la caché y el techo estimado de tokens sin llamar a la API ni escribir
archivos. `--previous-run <run>` prepara una segunda pasada correctora EDR-005:
añade la transcripción previa como apoyo, incluye su hash en la clave de caché
y suma sus tokens al techo. `--text-only` (con `--previous-run`) hace esa
segunda pasada sin enviar imagen: solo prompt, esquema y texto previo.
`--concurrency N` (1–8; por defecto 1) permite
varias páginas en vuelo con reserva de cupo y presupuesto por llamada; al
primer fallo deja de programar páginas nuevas. `--simulated` recorre el pipeline
con un proveedor simulado (0 tokens, artefactos marcados como no procesados).
`--real` exige a la vez
`--authorized-by`, `--max-tokens`, `--max-usd`, tarifas activas en
`config/pricing.yaml` y clave API; comprueba cupo y presupuesto antes de cada
llamada, registra el consumo real en `logs/api_usage.jsonl`, usa caché en
`data/ocr-cache/` y guarda peticiones, respuestas observables, transcripciones
validadas y manifiesto del run en `data/ocr-runs/<run_id>/`. Ver ADR-010.

`imitatio web build` genera `publication/web/{index.html,styles.css,data/status.json,CNAME,.nojekyll}`
a partir de `config/`, `manifests/` y los datos reales de `data/`. No borra ni
sobrescribe `publication/web/experimentos/`, el espacio de pruebas HTML del
responsable. El diseño es propio y evoca el Bootstrap clásico de 2010
(contenedor de 940 px, barra gris con degradado sutil, enlaces azules
`#0088cc`, tablas rayadas, bloques «well» y botones con degradado), con
responsive actual (flex/grid y media queries) y mejora progresiva en `site.js`
(menú móvil, filtro de fuentes y sección actual) sin dependencias externas;
sigue `docs/LLM_UI_SMELLS.md`. La propuesta neobrutalista anterior
(`estilo-neobrutalista.md`) no se aplica. El sitio se publica en
<https://kempis.glosasdeguardia.es> mediante GitHub Pages con origen «GitHub
Actions»: `.github/workflows/pages.yml` ejecuta `imitatio web build` en cada
push a `main` y despliega `publication/web/` (el origen por rama solo admite
`/` o `/docs`). La configuración está en `config/publication/web.yaml` y en
ADR-009.

`imitatio review serve` abre en `http://127.0.0.1:8765/` una interfaz local de
revisión (prototipo de escritorio, solo lectura, sin Node.js): permite elegir
una página del piloto, ver a la izquierda la imagen renderizada del PDF original
y a la derecha los fragmentos provisionales, la lectura, el texto diplomático y
las notas; incluye un panel reservado para el manuscrito MSK (todavía no
disponible por Q-09/Q-18). Ver ADR-011.

`imitatio manifests build` verifica los 8 originales y regenera
`manifests/sources/inventory.json`, `manifests/rights/rights.json`,
`manifests/witnesses/witnesses.json` y `manifests/bibliography/bibliography.json`
a partir de `config/sources.yaml` y `config/witnesses.yaml`.

Los derivados se escriben en `data/images/<ID>/<dpi>dpi/` y
`data/embedded-ocr/<ID>/` con un `manifest.json` que registra el hash del
original y el de cada derivado. La extracción del texto preexistente del PDF es
una capa separada que **no** debe usarse como lectura visual independiente.

> **Aviso API:** GPT-5.6 Terra tiene un cupo diario de **10M de tokens de
> entrada + salida**, con día local **Europe/Madrid** (reinicio a las 24:00),
> compartido por todo el proyecto y no se puede sobrepasar. La clave es común
> con otros proyectos del responsable, que coordina su uso no simultáneo. El
> adaptador está implementado (ADR-010) con dry-run por defecto y proveedor
> simulado; `config/pricing.yaml` está **activo** con tarifa oficial verificada
> el 2026-12-28. Se ejecutó el **piloto completo de 43 páginas** en dos runs
> (`20261228-pilot-sample15-01` y `20261228-pilot-rest28-01`: 43 llamadas
> reales, 447 386 tokens, $2.115552 USD; artefactos mecánicos `needs_review`,
> pendientes de revisión humana) y una **prueba A/B Q-29**
> (`q29-ab-guiones-20261228`: 6 llamadas, 84 276 tokens, $0.453399), tras
> adoptar las convenciones EDR-005 y los prompts v3; el piloto se reprocesó con
> v3 y segunda pasada (`20261228-pilot-v3-pass2-01`: 43 páginas, 583 202 tokens,
> $2.945733 USD; todas `needs_review`). Cualquier ejecución real nueva requiere
> autorización expresa, límites de tokens y USD, tarifas activas y coordinación
> previa de la clave común. Ver `COSTS.md`, ADR-006, ADR-010, EDR-005 y
> `config/models.yaml`.

## Fuentes registradas (2026-12-28)

| ID | Fuente | Año observado | Páginas | Prioridad | Uso |
|---|---|---|---:|---|---|
| HIR | Hirsche, *De imitatione Christi libri quatuor*, editio altera (Berlín, Carl Habel) | 1891 | 431 | P0 | **Texto base** (1891 confirmada) |
| PUA | Puyol, edición del Aronensis (París, Retaux-Bray) | 1886 | 584 | P0 | Activo |
| PUV | Puyol, *Variantes du livre De imitatione Christi* (París, Victor Retaux) | 1898 | 884 | P0 | Activo (ejemplar completo) |
| MSK | Facsímil del autógrafo (Bruxellensis/Kempensis), intr. Ruelens (Londres, Elliot Stock) | 1885 | 270 | P0 | Facsímil de control/consulta visual; **sin OCR ni colación ahora** |
| ADG | De Gregory, *Codex De-Advocatis*, editio secunda (París, Firmin Didot) | 1833 | 312 | P1 | **Sin usar por ahora** |
| ADP | *Codex De-Advocatis* (Londres, Guil. Pickering) | 1851 | 359 | P1 | **Sin usar por ahora** |
| POH | Pohl, *Opera omnia* II (Friburgo, Herder) | 1904 | 544 | P2 | Extra de contraste |
| ROS | Rosweyde/Bollandus, *De imitatione Christi* (Lyon, Elzeviriana) | 1658 | 275 | P2 | Extra de contraste |

- Los datos bibliográficos están **observados en portada y pendientes de
  verificación** con catálogos (Q-23).
- `PUV` está completo (Q-02). `POH` y `ROS` son fuentes extra añadidas por el
  responsable (Q-04). El facsímil de `MSK` comienza unas páginas más adelante
  del inicio del PDF, tras la introducción de Ruelens (Q-09/Q-14).
- Derechos: todas las fuentes registradas están autorizadas en todos los ámbitos
  (Q-05, 2026-12-28); las fuentes nuevas empezarán en `pending`.
- No están disponibles todavía: `LUP`, `DEL`, `MSA`, `MSV`. `ADV` queda
  reservado y sin asignar (Q-01, Q-03).
- **Piloto OCR (43 páginas procesadas mecánicamente):** Libro I, capítulos 1–3,
  sobre fuentes impresas (HIR, PUA, PUV); sin OCR del manuscrito (Q-22). Mapas
  de página en `manifests/page-maps/` (pendientes de revisión humana), 43
  páginas renderizadas a 300 ppp y estimación técnica de 862 157 tokens techo
  (8,62 % del cupo diario). Las 43 páginas se procesaron el 2026-12-28 en dos
  runs autorizados (`20261228-pilot-sample15-01`, 15 páginas, y
  `20261228-pilot-rest28-01`, 28 páginas nuevas con 15 aciertos de caché):
  43 llamadas reales, 0 fallos, **447 386 tokens** (4,474 % del cupo diario) y
  **$2.115552 USD**. Artefactos mecánicos `needs_review` en
  `data/ocr-runs/` (no versionados), **pendientes de revisión humana**; la
  transcripción sin corregir se puede ver en la página experimental
  `https://kempis.glosasdeguardia.es/experimentos/muestra-ocr-piloto.html`
  (no es la edición publicada). Criterios de representación pendientes (Q-29).
- **Criterios editoriales (2026-12-28):** grafía de HIR sin modernizar;
  puntuación moderna en la lectura editorial con cada signo visible etiquetado
  (`orthographic` / `rhythm_pause` / `ambiguous`; EDR-002, Q-17); capa
  diplomática L3 intacta. MSK no se toca ni se colaciona ahora: lo colacionará
  el responsable en la aplicación (EDR-003, Q-18).
- Diferencias respecto a la especificación, cuestiones abiertas e historial:
  `OPEN_QUESTIONS.md`, `STATUS.md` y `CHANGELOG.md`.
