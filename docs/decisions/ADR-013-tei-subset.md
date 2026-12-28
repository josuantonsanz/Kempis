# ADR-013 — Subconjunto TEI mínimo para las transcripciones del Libro I

- **Estado:** aceptada (diseño, esquema, validador y exportador iniciales implementados)
- **Fecha:** 2026-12-28
- **Responsable:** desarrollo asistido; criterios editoriales del responsable

## Contexto
Las transcripciones de HIR, PUA y PUV deben conservarse en un formato de
intercambio filológico estable y legible, sin perder la trazabilidad a la página
y a la línea. El responsable pidió un subconjunto TEI mínimo que cubra lo ya
hablado (título, subtítulo, argumento, marcas rítmicas —varias si las hay—,
saltos de línea, páginas, notas) y lo previsto en `PROJECT_SPEC.md` §16.5,
§17, §18 y §30 (abreviaturas, incertidumbre, aparato, variantes).

## Decisión: subconjunto TEI P5 (`schemas/tei-imitatio.rng`)

### Estructura
```xml
<TEI xmlns="http://www.tei-c.org/ns/1.0" xml:lang="la">
  <teiHeader>...</teiHeader>
  <text>
    <body>
      <div type="book" n="1" xml:id="IC-B01">
        <head type="book_title">...</head>
        <head type="book_subtitle">...</head>
        <div type="chapter" n="1" xml:id="IC-B01-C001">
          <head type="chapter_number">Cap. I.</head>
          <head type="chapter_title">De imitatione Christi...</head>
          <head type="chapter_subtitle">...</head>
          <p type="argumentum">...</p>
          <p n="1" xml:id="IC-B01-C001-U001">...<lb/>...<pb .../>...</p>
        </div>
      </div>
    </body>
  </text>
</TEI>
```

### Elementos y atributos admitidos
- **Cabecera:** `teiHeader`, `fileDesc`, `titleStmt` (`title`, `editor` de la
  fuente), `publicationStmt`, `sourceDesc` (`bibl` con `idno type="source_id"`,
  `title`), `encodingDesc` (`projectDesc`), `profileDesc` (`langUsage`),
  `revisionDesc` (`change`). No se atribuye autoría dudosa de la obra.
- **Estructura del texto:** `text`, `body`, `div` (`@type="book"|"chapter"`,
  `@n`, `@xml:id`), `head` (`@type` = `book_title`, `book_subtitle`,
  `chapter_number`, `chapter_title`, `chapter_subtitle`), `p` (`@n`, `@type`,
  `@xml:id`), `seg` (`@type`, `@subtype`, `@n`, `@confidence`, `@xml:id`).
- **Página y línea:** `<pb n="3" facs="data/images/HIR/300dpi/page-0058.png"/>`
  (página impresa en `@n` si se conoce; ruta a la imagen derivada en `@facs`);
  `<lb/>` para cada salto de línea físico. El inicio de capítulo/página se
  conserva aunque el texto esté en una sola línea lógica.
- **Título / subtítulo / argumento:** `head` con los tipos anteriores;
  `p type="argumentum"` para los argumentos de Hirsche (no se confunden con el
  cuerpo). Los títulos se toman del texto visible; `null`/vacío si no consta.
- **Marcas rítmicas:** cada marca visible que el OCR etiqueta como
  `orthographic`, `rhythm_pause` o `ambiguous` puede envolverse en
  `<seg type="rhythm_mark" subtype="orthographic|rhythm_pause|ambiguous"
  confidence="certain|probable|uncertain" n="...">signo visible</seg>`.
  Puede haber varias por línea; el signo visible no se sustituye ni se inventa.
  `subtype` conserva la función EDR-002 y `confidence` la certeza; los dudosos
  llevan `confidence="uncertain"`.
- **Notas:** `<note type="marginal" place="left|right|top|bottom|interlinear"
  xml:id="...">` y `<note type="footnote" place="foot" n="a">`; pueden contener
  `<lb/>` y texto. Se separan del cuerpo; no se convierten en notas del texto.
- **Abreviaturas:** `<choice><abbr>visible</abbr><expan>propuesta</expan></choice>`
  solo cuando la expansión sea una propuesta editorial explícita; la abreviatura
  visible no se borra. Si no hay expansión, se conserva `<abbr>` o el texto tal
  cual.
- **Incertidumbre:** `<unclear reason="...">texto</unclear>`, `<gap reason="..."
  extent="..."/>`, `<supplied source="..." cert="...">...</supplied>`,
  `<add>`, `<del>`, `<subst>`, `<handShift/>` (este último reservado para
  manuscrito; MSK no se toca ahora).
- **Aparato futuro:** `<app>` con `<lem wit="#HIR">` y `<rdg wit="#W-...">` se
  admite en el subconjunto para la edición crítica; no se genera todavía a
  partir de la extracción de variantes.
- **Atributos globales:** `xml:id`, `xml:lang`, `n`, `type`, `subtype`,
  `facs`, `place`, `confidence`, `reason`, `extent`, `source`, `cert`, `wit`,
  `corresp`, `evidence`. Los valores desconocidos se omiten o usan `null` en
  los datos de origen; nunca se rellenan por suposición.

### Identificadores
- Libro: `IC-B01`; capítulo: `IC-B01-C001`; unidad/fragmento:
  `IC-B01-C001-U001` (compatible con `passage_id` de `variant.schema.json`).
- En esta primera fase el exportador asigna `xml:id` a párrafos/unidades
  cuando exista segmentación; los fragmentos provisionales del visor no se
  confunden con IDs TEI definitivos.

### Cabecera y procedencia
Cada archivo por fuente/capítulo indica en `sourceDesc` el `source_id`
(`HIR`, `PUA`, `PUV`), la edición y el `file_id`; en `encodingDesc` la versión
del subconjunto y las convenciones EDR-005; en `revisionDesc` la fecha, el run
OCR y el estado (`machine_processed`/`needs_review`). El TEI no sustituye a los
artefactos JSON de origen: es una exportación derivada y versionada.

## Consecuencias
- `schemas/tei-imitatio.rng` define el subconjunto; las pruebas validan
  well-formedness y las reglas del subconjunto en Python.
- El exportador por capítulo (`imitatio` / script de exportación) se apoyará en
  los artefactos OCR y en la segmentación de párrafos/fragmentos.
- HIR, PUA y PUV comparten la misma estructura; PUV podrá marcar el aparato y
  comentario en francés con `xml:lang="fr"` en los elementos afectados.
- No se exporta como TEI revisado ningún artefacto `needs_review` sin indicarlo
  en la cabecera y en el nombre/estado del archivo.
