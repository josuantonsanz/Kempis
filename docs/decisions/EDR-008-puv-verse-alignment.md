# EDR-008 — Referencia del aparato PUV a capítulos y versículos de Puyol

- **Estado:** aceptada como criterio mecánico de trabajo (Libro I, 2026-12-30);
  revisión humana pendiente
- **Fecha:** 2026-12-30
- **Responsable:** desarrollo asistido; criterios editoriales del responsable
- **Complementa a:** EDR-006 (fronteras y superposición), ADR-005 (variantes
  stand-off), ADR-011 (mesa de trabajo local), ADR-014 (fragmentación PUA)

## Contexto
La conversión inicial de las variantes de PUV asignaba cada entrada al
`passage_id` de la sección HIR mediante coincidencia de lema/marcador y las
ordenaba por `passage_id`, página PDF e identificador. Eso perdía el
versículo concreto de Puyol al que pertenece cada entrada y podía alterar el
orden de imprenta:

- las entradas con marcador `—` (continuación del versículo anterior) se
  resolvían solo por lema y podían quedar pendientes o ambiguas;
- las páginas mixtas (p. ej. PDF 331, impresa 163, con final del cap. 23 y
  comienzo del cap. 24) podían asignar al capítulo equivocado el título y el
  versículo 1 del capítulo nuevo;
- las entradas de título (`Titre)`) no tenían un anclaje de capítulo estable;
- los fragmentos PUA con marcadores romanos pegados al número
  (`VI²⁹`, `V21`, `III¹⁰`) no se cortaban, y los números ausentes o mal leídos
  por el OCR (`I Nómnibus`, `III §`, `1` por `11`) no se reflejaban como
  versículo efectivo.

En el capítulo 24 del Libro I, la variante de título y la variante `1)`
(`omnibus rebus respice`) quedaban fuera de la capa activa; la primera entrada
visible era ya de un versículo posterior y las variantes no se presentaban
bajo su versículo de Puyol.

## Decisión

1. **Referencia estructurada de aparato.** Cada variante activa puede llevar
   `apparatus_reference` (campo opcional añadido a `schemas/variant.schema.json`):
   `chapter`, `kind` (`title` o `verse`), `verse`, `inferred`, `resolution` y
   `order`. Es una referencia mecánica derivada del aparato impreso; no
   sustituye al texto, al localizador literal ni a la revisión humana.
2. **Capítulo por encabezado y posición.** Se localizan los encabezados
   `CAP. ...` del OCR PUV y se asigna cada entrada al último encabezado anterior
   a su `source_span`; en páginas mixtas, lo anterior al encabezado pertenece al
   capítulo anterior. Si no hay posición fiable en una página de varios
   capítulos, no se inventa el capítulo y la entrada queda pendiente.
3. **Orden de imprenta.** Las entradas se ordenan por **página impresa** y orden
   de segmento (no por orden del PDF); las unidades Q-30 corregidas ocupan el
   lugar de su componente izquierdo. Un hueco de página impresa rompe la
   herencia de versículo. El campo `order` conserva la posición dentro del
   capítulo.
4. **Marcadores del aparato.** Un marcador numérico `N)` abre el versículo N;
   `—` y los marcadores no capturados continúan la referencia vigente dentro del
   capítulo; `Titre)` abre el título del capítulo. Las continuaciones de título
   se contrastan con el texto del título y del versículo 1: si el lema coincide
   claramente con el versículo 1 (caso del cap. 15, donde el `1)` no se
   capturó) se agrupan en el versículo 1, no en el título.
5. **Títulos anclados al capítulo.** Una entrada de título se ancla al primer
   `passage_id` HIR del capítulo solo como anclaje de capítulo, con nota
   explícita de que no es un versículo.
6. **Versículos PUA y números inferidos.** Los fragmentos PUA se cortan también
   por marcadores romanos pegados a números arábigos o superíndices. Los
   números ausentes o no monótonos se infieren por secuencia solo para la
   referencia de trabajo y se marcan `inferred: true` con el motivo
   (`sin_numero_visible`, `numero_visible_N_no_monotono`); el texto original
   del fragmento no se modifica. La UI muestra «número inferido» y permite
   confirmar/corregir el número como evento local `set_verse`.
7. **Sin texto inventado.** Si el OCR PUA no contiene un versículo pero sus
   vecinos (o el anterior inmediato al final del capítulo) apuntan al mismo
   `passage_id`, la variante se ancla a esa sección con nota «anclaje de sección
   por versículos contiguos». Si no hay texto PUA para el versículo, la mesa de
   trabajo muestra un marcador explícito de texto no localizado; no se rellena
   el versículo.
8. **Comentarios no son variantes.** Los tipos `commentary_only` y
   `translation_example` no generan variantes aunque el modelo haya rellenado
   lecturas de omisión en su interior; se conservan como comentarios.
9. **Mesa de trabajo agrupada.** En la pestaña «Variantes PUV», la cabecera del
   título del capítulo y cada versículo de Puyol (texto no editable) aparecen
   como grupos, con las variantes de ese versículo debajo. La agrupación usa la
   referencia de aparato y refleja las ediciones locales del texto PUA.

## Resultado del Libro I (2026-12-30)
- Reconversión mecánica de los ocho runs convertidos con
  `scripts/convert_puv_variants.py --all` (sin API): capa vigente con la
  superposición Q-30: **1 066 variantes, 2 860 lecturas, 7 951 atestaciones,
  388 comentarios y 11 pendientes** (antes 887 / 2 397 / 6 551 / 388 / 204).
  Los 11 pendientes son 6 entradas de paratexto del título del libro (sin
  capítulo), 4 entradas sin lecturas ni comentario y 1 hueco de escaneo
  (`PUV-B0278-P0280`).
- Capítulo 24: se recuperan la variante de título
  (`VAR-PUV-P0331-page-S012`) y la variante `1)` `omnibus rebus respice`
  (`VAR-PUV-P0331-page-S013`); el versículo 1 agrupa `omnibus rebus respice`,
  `judicem stabis` y `muneribus non placatur` (más la unidad de frontera
  Q-30 asociada a la misma frase), y `omnia mala tua scienti` pasa al
  versículo 2.
- En la capa activa no quedan variantes sin `apparatus_reference` ni variantes
  sin `passage_id`.
- Limitación conocida: el OCR PUA no aporta texto para los versículos 11 del
  cap. 1, 31 del cap. 3, 4 del cap. 15 y 26 del cap. 21 (este último sí tiene
  anclaje de sección por el versículo 25); la mesa de trabajo los muestra como
  grupos sin texto hasta revisión humana.

## Consecuencias
- `src/imitatio/alignment/apparatus.py`: corte de versículos PUA, resolución de
  capítulo/título/versículo y orden del aparato PUV.
- `src/imitatio/extraction/variants.py`: `resolved_reference` en
  `convert_entry`, contexto compartido en `convert_experiment_run` y
  `convert_boundary_run`, y serialización de `apparatus_reference`.
- `scripts/convert_puv_variants.py --all`: reconvierte todos los runs
  convertidos del Libro I con el contexto global común.
- `schemas/variant.schema.json`: campo opcional `apparatus_reference`.
- `src/imitatio/review/workbench.py` y assets de la mesa de trabajo: grupos por
  título/versículo, texto Puyol no editable y evento local `set_verse`.
- Pruebas: `tests/unit/test_apparatus.py`,
  `tests/unit/test_variant_conversion.py`, `tests/unit/test_review_workbench.py`.
- Todo sigue `needs_review` y `human_reviewed: false`; la revisión humana de
  números inferidos, títulos y versículos sin texto PUA queda pendiente.
