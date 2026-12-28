# ADR-007 — Intake inmutable en `PDFs/` y copias verificadas en `corpus/.../original/`

- **Estado:** aceptada (revisión de 2026-12-28; sustituye a la versión operativa de Fase 0)
- **Fecha:** 2026-12-28
- **Responsable:** Responsable del proyecto (Q-20)
- **Sustituye a:** versión inicial de ADR-007 («solo en `PDFs/`, sin copias»)

## Contexto
Los 8 PDFs recibidos están en `PDFs/` en la raíz del proyecto. La
especificación propone una estructura `corpus/editions/<ID>/original/...` y
`PROJECT_SPEC.md` §5.5 exige que los originales sean inmutables y tengan hash.
En Fase 0 se mantuvieron solo en `PDFs/` a la espera de decisión del
responsable (Q-20).

## Problema
¿Se mueven, copian o dejan en su sitio los PDFs recibidos, y qué se versiona en
Git?

## Alternativas
1. Moverlos y renombrarlos a `corpus/.../original/`.
2. Duplicarlos todos en `corpus/.../original/` (incluidos los no usados).
3. Mantener solo `PDFs/` como intake inmutable (versión anterior).
4. Copiar byte a byte en `corpus/<categoría>/<ID>/original/` los PDFs que se
   van a usar, dejando `PDFs/` intacto como intake.

## Decisión (opción 4, Q-20, 2026-12-28)
- `PDFs/` **no se mueve, renombra ni modifica**; sigue siendo el intake
  inmutable e ignorado por Git.
- Los PDFs que se van a usar se copian byte a byte, verificados por SHA-256,
  tamaño y páginas, en `corpus/<categoría>/<ID>/original/`:
  HIR, PUA, PUV, MSK, POH y ROS. Esas copias **se versionan en Git** (con la
  licencia de atribución del repositorio, Q-24) y se excluyen en `.gitignore`
  del patrón general `*.pdf`.
- `config/sources.yaml` registra dos rutas por fuente: `file.path` (copia
  canónica versionada en `corpus/`, o el original en `PDFs/` si no hay copia)
  y `file.intake_path` (original recibido en `PDFs/`).
- `imitatio source verify` comprueba la ruta canónica `file.path`. Los hechos
  de archivo (SHA-256, bytes, páginas) son idénticos en copia e intake.
- ADG (108,8 MB, sin usar por ahora, Q-01) y ADP (sin usar por ahora)
  permanecen solo en `PDFs/`: ADG supera el límite de 100 MB por archivo de
  GitHub y ninguno se usa en el piloto.

## Justificación
Cumple la decisión expresa del responsable (Q-20), conserva la inmutabilidad
del intake, hace el proyecto reproducible desde el propio repositorio público
para las fuentes en uso y mantiene una única ruta canónica por fuente con dos
localizadores trazables. Evita duplicar en Git los impresos sin usar y el
archivo que excede el límite de GitHub.

## Consecuencias
- `imitatio source verify --all` verifica las copias canónicas y los originales
  de las fuentes sin copia (ADG, ADP).
- Los derivados siguen viviendo en `data/` (ignorado por Git) y nunca
  sustituyen a las copias ni al intake.
- Si en el futuro se usa ADG o ADP, deberá crearse su copia verificada (o
  aprobarse Git LFS para ADG) y actualizar `config/sources.yaml`, la ficha y
  este ADR.
- `corpus/<categoría>/<ID>/metadata.yaml` refleja `original.location`,
  `original.intake_path`, `original.stored_in_repo` y
  `original.copied_into_corpus_dir`.
