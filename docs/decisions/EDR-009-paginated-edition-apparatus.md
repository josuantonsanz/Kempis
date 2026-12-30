# EDR-009 — Edición paginada y aparato crítico tradicional (Puyol, primera entrega)

- **Estado:** aceptada como criterio mecánico y borrador de solo lectura
  (2026-12-30); revisión humana pendiente
- **Fecha:** 2026-12-30
- **Responsable:** decisión editorial del responsable del proyecto; desarrollo
  asistido

## Contexto

El responsable pidió una vista nueva dentro de la mesa de trabajo local que
muestre el texto de Puyol o de Hirsche **paginado** y el aparato crítico
extraído de las variantes PUV «como se escriben los aparatos críticos
tradicionales» (`N. lema] variante testigos; om. ... | comentario`). Tras ver
la primera versión, con el aparato debajo de cada página, pidió evitar
desbordes y pasarlo a un modelo inline: subrayar las palabras o expresiones con
variantes y mostrar su aparato al pasar el cursor o pulsar (popover), además de
poder consultar el significado de cada sigla de testigo en el panel derecho,
encima del PDF.

Decisiones expresas del responsable:

1. La paginación se rehace según lo que quepa bien en la página, no se copia la
   del impreso.
2. Las líneas se numeran de nuevo siguiendo el texto, no los números impresos
   originales.
3. El formato del aparato es `N. lema] lecturas y testigos | comentario`.
4. Se muestran las siglas explícitas y las expresiones colectivas literales.
5. Al ver la versión de Puyol, el primer testigo debe incluir a Kempensis
   cuando conste en la lectura; al ver Hirsche, el primero debe incluir a
   Aronensis (para facilitar el contraste).
6. Se empieza por Puyol.

## Decisión

- **Vista derivada de solo lectura.** La edición paginada se calcula a partir
  del capítulo efectivo de la mesa de trabajo (texto PUA y variantes PUV con
  los eventos locales aplicados). No modifica PDFs, OCR, fragmentos, variantes
  fuente ni el historial de eventos; se recalcula al volver a abrirla o al
  cambiar de capítulo. Sigue siendo un **borrador mecánico**
  (`human_reviewed: false`).
- **Paginación rehecha.** El texto limpio de cada versículo PUA se recompone en
  líneas de ancho fijo (por defecto 60 caracteres) y páginas de altura fija (por
  defecto 26 líneas). Los guiones de fin de línea se conservan al unir
  («San-ctórum»); no se moderniza ni corrige el texto. Cada línea recibe un
  **número nuevo y correlativo** por capítulo (`1, 2, 3…`), visible en el
  margen; los números de versículo de Puyol quedan como metadatos de
  anclaje/consulta, no como numeración de línea.
- **Aparato crítico inline y tradicional.** Cada variante anclada se asocia al
  tramo exacto de texto de su lema (palabra o expresión, aunque cruce un salto
  de línea) y se subraya en la página. Al pasar el cursor o enfocar/pulsar una
  marca se abre un popover con el aparato de esa palabra o expresión, formateado
  como:

  ```text
  N. lema] lectura1 testigos; lectura2 testigos; om. testigos | comentario
  ```

  - Ya no se muestra un bloque de aparato debajo de cada página; el texto
    paginado queda limpio y sin desbordes horizontales. El popover es fijo y se
    recoloca dentro de la ventana (`max-width` y scroll vertical internos).
  - Las entradas de título no tienen palabra subrayada en el cuerpo; se
    mantienen accesibles en el JSON y en la referencia de la variante.
  - Las lecturas omitidas (`text: null`) se escriben `om.`; las lecturas base
    cuyo texto coincide con el lema se muestran solo con sus testigos para
    evitar repetir el lema.
  - Las siglas explícitas se toman del catálogo de testigos; las expresiones
    colectivas se muestran literales y no se expanden. Si una lectura no trae
    testigos, se marca editorialmente `[sin testigo]` sin inventar siglas.
  - Los comentarios PUV se colocan tras `|`, unidos con ` | ` si hay varios.
  - En **Puyol**, cuando Kempensis (`W-KEMP`, sigla `s2`) consta entre los
    testigos explícitos de una lectura, se coloca siempre en primer lugar. Si
    no consta, no se añade. La regla análoga para Hirsche (`W-ARON`, `a1`)
    queda reservada para su fase.
  - En el popover, pulsar una entrada abre la variante y su página PUV en el
    visor derecho.
- **Anclaje trazable y marcas.** Una variante PUV se ancla al número de línea y
  al tramo de caracteres donde aparece su lema en el texto paginado de su
  versículo Puyol, comparando tokens normalizados solo para el anclaje. Las
  marcas solapadas se fusionan y las que cruzan líneas dejan una marca en cada
  línea con el mismo `variant_id`. Si el lema no aparece literalmente, es
  ambiguo o está vacío, o falta la referencia, **no se inventa número ni
  subrayado**: la entrada pasa a un desplegable «Aparato sin anclar / revisar»
  (cerrado por defecto) con su referencia de versículo y el motivo. El motivo,
  el estado de anclaje y las marcas (`start`, `end`, `variant_ids` por línea)
  quedan en la respuesta JSON.
- **Leyenda de siglas y descripciones breves.** En la misma pestaña, en el
  panel derecho y encima del PDF, se muestra un panel desplegable y filtrable
  con todas las siglas de testigos del catálogo de Puyol (`siglum` → nombre
  abreviado y nombre editorial). Kempensis (`s2`) aparece destacado y primero.
  Al pasar el cursor o pulsar una entrada se abre un popover con una
  **descripción breve determinista** del testigo, construida solo con los datos
  observados de `config/witnesses.yaml` y de las páginas introductorias de PUV:
  tipo de testigo, biblioteca, signatura, libros contenidos y orden, notas
  registradas y estado pendiente de verificación. No se añaden siglos,
  materiales, folios ni procedencias que no consten; los testigos sin
  descripción localizada lo indican explícitamente. El panel y el popover
  tienen tamaño máximo y scroll propio para no desbordar el visor.
- **Interfaz y API local.** Nueva pestaña **Edición paginada** en la mesa de
  trabajo, con selector de fuente (Puyol activo; Hirsche indicado como
  próximamente). Endpoint local
  `GET /api/workbench/book1/edition/<capítulo>?source=PUA`. Estilos de
  impresión preparados con `@media print`.

## Consecuencias y límites

- Es una transformación mecánica y reversible de datos ya existentes; no
  sustituye a la edición publicada ni declara revisión humana.
- Las variantes sin lema localizable literalmente quedan visibles en el
  desplegable de avisos pero sin subrayado ni número de línea; futuras mejoras
  de OCR/alineación o la edición local pueden reducirlas.
- Las variantes de título no se subrayan en el texto (el título no forma parte
  del cuerpo paginado de líneas).
- La paginación depende del ancho/alto configurados en el servidor; los números
  de línea son los de la paginación vigente en cada momento.
- La versión paginada de Hirsche y su anclaje a líneas HIR quedan para la fase
  siguiente.
