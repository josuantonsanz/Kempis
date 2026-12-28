# GLOSSARY.md — Terminología filológica y técnica

> Términos usados en `PROJECT_SPEC.md` y en la documentación del proyecto.
> Las definiciones operativas son las de la especificación; no sustituyen
> tratados de crítica textual.

## Entidades documentales y editoriales

| Término | Definición operativa |
|---|---|
| **Obra** | La entidad intelectual *De Imitatione Christi*. |
| **Testimonio** | Un manuscrito, incunable u otro documento que transmite un texto. |
| **Edición** | El trabajo editorial que representa o establece un texto. |
| **Ejemplar** | Un ejemplar físico particular de una edición. |
| **Reproducción** | Digitalización o facsímil de un ejemplar o manuscrito. |
| **Archivo** | Un PDF, imagen u otro fichero digital concreto. |
| **Transcripción** | Representación textual de una reproducción documental. |
| **Lectura** | Secuencia textual atestiguada o atribuida en un lugar determinado. |
| **Atestación** | Afirmación documentada de que un testimonio presenta una lectura. |
| **Decisión editorial** | Elección razonada del equipo editorial sobre cómo representar un lugar textual. |
| **Aparato crítico** | Conjunto estructurado de variantes y atribuciones asociado a un texto. |

Estas entidades no deben confundirse.

## Siglas y sistemas de siglas

- **Sigla**: abreviatura de un testimonio en un sistema editorial concreto
  (Puyol: `a1`, `s2`, `k`…; Hirsche, Lupo, etc.). Una sigla no es un
  identificador universal si no se indica su sistema.
- **Identificador interno**: ID estable e independiente de la paginación y del
  contenido (p. ej. `W-ARON`, `W-KEMP`).
- **Sistema de siglas**: conjunto coherente de siglas de un editor (Puyol, Lupo,
  Hirsche…). Los sistemas pueden no coincidir.

## Localización y estructura

- **Pasaje / unidad textual**: segmento identificado por la jerarquía
  Obra → Libro → Capítulo → Unidad → Miembro rítmico → Secuencia de palabras.
  Ejemplo: `IC-B01-C001-U009-R001`.
- **Miembro rítmico**: unidad de disposición rítmica de Hirsche; no equivale
  necesariamente a una línea física ni a una unidad sintáctica.
- **Anclaje (anclaje documental)**: referencia de un dato a documento, archivo,
  página, región, línea, intervalo y versión.
- **Stand-off**: anclaje externo de variantes/notas sin insertar etiquetas en
  el texto documental.
- **Folio**: hoja de un manuscrito; **recto** (cara anterior) y **verso**
  (cara posterior).
- **Línea física**: línea impresa o manuscrita tal como aparece; se distingue de
  línea lógica, unidad sintáctica o miembro rítmico.

## Capas documentales y normalización

- **L0–L10**: niveles de datos, de archivo original (L0) a publicación (L10).
  Una capa posterior no sustituye a una anterior.
- **OCR preexistente / embedded OCR**: capa de texto ya incluida en un PDF.
  Se extrae separada y no se usa en la primera lectura visual.
- **Transcripción diplomática (MSK-DIP)**: reproduce lo visible, incluidas
  abreviaturas, sin desarrollarlas.
- **Transcripción expandida (MSK-EXP)**: desarrolla abreviaturas marcando que
  es expansión editorial.
- **N0 documental**: sin normalizaciones.
- **N1 tipográfico**: espacios, palabras partidas, saltos de línea, ligaduras.
- **N2 ortográfico**: equivalencias configurables (p. ej. `æ→ae`, `ejus→eius`).
- **N3 léxico**: mayúsculas, puntuación, tokenización, equivalencias aprobadas.
- **N4 prospectivo**: normalizaciones adicionales solo para localizar posibles
  correspondencias; nunca para publicar o descartar variantes.

## Crítica textual y variantes

- **Variante**: diferencia entre testimonios/ediciones en un lugar textual.
- **Categorías de variante**: `LEX` sustitución léxica, `MOR` morfológica,
  `SYN` sintáctica, `ADD` adición relativa al texto base, `OM` omisión relativa
  al texto base, `TRP` transposición, `ORT` ortografía, `PUN` puntuación,
  `RHY` división rítmica, `ABB` abreviatura, `RUB` rúbrica/título, `STR`
  estructura, `INT` posible interpolación, `COR` corrección, `LAC` laguna,
  `UNC` clasificación incierta. Una variante puede tener varias categorías.
- **ADD / OM**: categorías relativas al texto base; no implican por sí solas
  interpolación histórica ni pérdida del original.
- **Aparato positivo**: indica los testimonios de todas las lecturas pertinentes.
- **Aparato negativo**: indica principalmente los discrepantes; solo se usa si
  acuerdos y cobertura están suficientemente establecidos.
- **Atribución explícita** (`explicit`): el aparato nombra expresamente el
  testimonio.
- **Atribución colectiva** (`collective`): usa expresiones como `ceteri`,
  `ceteri codices`, `omnes`, `tous les Italiens`, `excepté`, `moins`. Se
  conserva literalmente y no se expande sin reglas verificadas y universo
  documental determinado.
- **Tipos de atribución**: `explicit`, `collective`, `implicit`, `exception`,
  `editorial_conjecture`, `indirect_translation`, `unknown`.
- **Tipos de presencia textual**: `present`, `omitted`, `lacuna`, `not_extant`,
  `not_collated`, `not_reported`, `uncertain`, `unknown`.
- **Lectura común**: convención de Puyol que no debe confundirse sin más con
  acuerdo tácito de todos los testimonios.
- **Testimonio / universo de colación**: conjunto de testimonios efectivamente
  colacionados, con su cobertura por libro, capítulo y pasaje.
- **Sigla desconocida**: sigla detectada que no está en el catálogo validado;
  requiere revisión visual, nunca sustitución global.

## Control rítmico y paleográfico (MSK)

Para cada división rítmica relevante de Hirsche:

| Estado | Significado |
|---|---|
| `documented_in_manuscript` | Documentada en el manuscrito. |
| `compatible_with_manuscript` | Compatible con el manuscrito. |
| `editorial_interpretation` | Interpretación editorial de Hirsche. |
| `contradicted_by_manuscript` | Contradicha por el manuscrito. |
| `uncertain` | Incierta. |
| `not_examined` | No examinada. |

Términos paleográficos: **abreviatura**, **expansión**, **rúbrica**, **inicial**,
**corrección**, **tachadura**, **adición**, **interlineado**, **marginalia**,
**mano** (intervención de un copista; no identificar con persona concreta sin
revisión especializada).

## Crítica y evaluación

- **Colación**: comparación sistemática de testimonios/ediciones.
- **Alineación**: correspondencia entre segmentos (1:1, 1:n, n:1, n:n,
  desplazados, exclusivos, omitidos).
- **Discrepancia**: conflicto detectado entre fuentes; tipos en
  `config/collation.yaml` (`ocr_error`, `unreported_variant`,
  `source_conflict`, `misattribution`, etc.).
- **CER**: tasa de error de caracteres. **WER**: tasa de error de palabras.
- **Gold standard**: muestra manual de referencia revisada por humano; nunca
  una respuesta de IA sin revisar.
- **Auditoría cruzada**: contraste independiente HIR–PUA, luego PUV y MSK.

## Estados de revisión

`unprocessed` → `machine_processed` → `machine_checked` → `needs_review` →
`human_reviewed` → `human_verified` → `approved`; también `disputed` y
`superseded`. Deben incluir fecha, responsable y versión.

## Términos técnicos del repositorio

- **Hash SHA-256**: huella de integridad de un archivo o texto.
- **Intake**: carpeta `PDFs/` con los originales recibidos, inmutable.
- **Manifiesto**: archivo JSON que registra origen, hash y entradas de un
  derivado.
- **Idempotente**: repetir la operación con la misma entrada produce el mismo
  resultado sin duplicar ni corromper.
- **Dry-run**: simulación sin llamada real ni gasto.
- **Cupo diario**: límite duro de 10M tokens/día en la API de GPT-5.6 Terra,
  compartido por todo el proyecto.
- **ADR / EDR**: Architecture / Editorial Decision Record.
- **TEI-XML**: codificación estándar para textos e intercambio filológico.
- **reledmac / reledpar / LuaLaTeX**: herramientas previstas de composición
  crítica y bilingüe.
