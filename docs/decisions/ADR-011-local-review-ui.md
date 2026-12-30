# ADR-011 — Interfaz local de revisión y mesa de trabajo editable

- **Estado:** aceptada (prototipo ampliado a mesa de trabajo local editable,
  2026-12-30)
- **Fecha:** 2026-12-28 (ampliaciones 2026-12-29 y 2026-12-30)
- **Responsable:** desarrollo asistido; prioridades editoriales del responsable

## Contexto
El responsable pidió empezar a montar una interfaz de escritorio para revisar
las transcripciones comparándolas con la imagen del PDF original y, cuando
proceda, con el manuscrito MSK. El proyecto exige Python + uv sin Node.js
(ADR-008) y funciona local-first (ADR-001). Tras probar el primer prototipo,
pidió darle la vuelta: texto por capítulos y secciones de Hirsche y de Puyol a
la izquierda, imagen de la página a la derecha, texto editable y marcable,
fragmentos excluibles o reordenables, notas editables, zoom del manuscrito y
variantes PUV editables junto a su PDF.

## Decisión
- Se mantiene un **servidor local HTTP con la biblioteca estándar de Python**
  (`http.server`) y una **página servida en el navegador** (HTML/CSS/JS sin
  dependencias externas). Se abre con `uv run imitatio review serve` en
  `127.0.0.1:8765` y se puede cerrar con Ctrl+C.
- **Mesa de trabajo de dos paneles (2026-12-30):**
  - izquierda: selector de capítulo, pestañas **Hirsche**, **Puyol ·
    Aronensis**, **Variantes PUV** y **Notas**; lista de tarjetas con texto
    editable, rol, estado de edición, orden y restauración. **Hirsche** se
    agrupa por sección (cabecera no editable) y, dentro de cada sección, por
    fragmentos finos de la alineación HIR↔PUA (ADR-015), con identificador
    `HIR:<fine_id>`; si no existe alineación fina se conserva la sección como
    fragmento único. La copia editable de Hirsche elimina los saltos de línea
    iniciales/finales, los números de línea de Hirsche y el marcador de inicio
    de sección del primer fragmento; la de Puyol elimina los números de
    versículo/línea y las marcas romanas de sección al inicio de línea. El
    texto limpio es `text`/`original_text`, el bruto original queda en
    `raw_text` sin modificar los archivos fuente y la limpieza se reaplica al
    reproducir eventos locales antiguos. **Puyol · Aronensis** muestra los
    fragmentos PUA con su
    sección y versículo, y **Variantes PUV** agrupa por título/versículo de
    Puyol;
  - derecha: visor de la página del PDF elegido con pestañas de página si el
    fragmento ocupa varias, zoom, arrastre para desplazar y botón **MSK** para
    contrastar con el facsímil del manuscrito (zoom y navegación por PDF y por
    capítulo del Libro I).
- **Capa de trabajo local, sin tocar originales.** Las ediciones, marcas de
  rol, cambios de estado de revisión y reordenaciones se registran como
  eventos append-only en `data/reviews/book-01/workbench_events.jsonl`
  (ignorado por Git). Los arranque originales (`data/structured/`,
  `data/variants/`, `data/ocr-runs/`, PDFs) no se modifican; se reconstruye un
  estado efectivo a partir de ellos y de los eventos.
- **Fragmentos y roles.** Cada sección HIR, fragmento PUA y nota tiene un rol:
  `main_text`, `note`, `page_number`, `heading`, `other` o `excluded`. El
  filtro «Mostrar solo texto principal» oculta lo demás. Cada grupo puede
  reordenarse (flechas ↑/↓) y cada elemento puede restaurarse a su versión
  original. **Dividir aquí** parte un fragmento o nota en la posición del
  cursor: la segunda parte aparece justo debajo con un ID derivado estable
  (`~S01`, etc.), el mismo visor y su propio rol editable; «Restaurar» en
  cualquiera de las dos partes deshace la división y recupera el fragmento
  original. Todo queda como evento local `split`, sin alterar los originales.
- **Variantes PUV agrupadas por versículo de Puyol (EDR-008, 2026-12-30).** Se
  listan las variantes activas del capítulo (con la superposición Q-30 ya
  aplicada) agrupadas bajo la cabecera no editable del título del capítulo y
  de cada versículo de Puyol, cuyo texto se muestra encima de sus variantes.
  Cada variante conserva lema y lecturas editables, etiquetas de atribución
  literales, comentarios y estado de revisión. Su página PUV se muestra a la
  derecha con el mismo visor y zoom; al enfocar cualquier campo de una variante
  se carga su página PUV correspondiente. Los **testigos explícitos de cada
  lectura** se editan como etiquetas (quitar con × o añadir del catálogo de
  Puyol); las expresiones colectivas se muestran aparte y no se expanden. Cada
  cambio de testigos se registra como evento local y no modifica las
  atestaciones originales. En la pestaña Puyol · Aronensis el número de
  versículo (`v.`) de cada fragmento PUA se muestra como «inferido» cuando el
  OCR no lo traía y puede confirmarse o corregirse con el evento local
  `set_verse` (sin tocar el fragmento original).
- **Localización y resaltado en el PDF (2026-12-30).** Al seleccionar un
  fragmento HIR, un fragmento PUA o una variante PUV, el servidor localiza su
  texto en la capa de texto con coordenadas de los PDFs de HIR/PUA/PUV
  (`src/imitatio/review/locate.py`, PyMuPDF) comparando tokens normalizados
  solo para localización. La respuesta añade cajas normalizadas
  (`highlights`) a cada `page_link`; la interfaz las superpone a la imagen de
  la página y desplaza el visor hasta la primera caja. En Puyol (PUA) y en las
  variantes (PUV) y en cada fragmento fino de HIR las cajas se unen en un único
  rectángulo envolvente del área aproximada; en el fallback de sección HIR sin
  alineación fina se agrupan por bloques aproximados de párrafo según el hueco
  vertical entre líneas. Todo con un estilo discreto. La
  localización es auxiliar: si no hay capa de texto o la coincidencia no es
  suficiente, se muestra la página completa como antes, sin inventar
  coordenadas. En las
  variantes se usa el intervalo OCR del localizador (`char_start`/`char_end`)
  y en los fragmentos su texto original, con un indicio vertical para
  desambiguar coincidencias breves. En la comparación de tokens se normalizan
  `ſ` y `f` (s alta de la capa de texto del PDF) a `s` de forma simétrica,
  solo para localizar. Para PUA, cuya capa de texto embebida es un OCR antiguo
  muy ruidoso, se reconstruyen líneas visuales de la columna central y se
  emparejan por similitud de caracteres con respaldo al emparejamiento exacto.
- **Edición por secciones (EDR-009, 2026-12-30; revisada).** Nueva pestaña
  **Edición por secciones** en la mesa de trabajo: de momento muestra
  **Puyol · Aronensis** (selector con Hirsche reservado para la fase siguiente).
  Divide cada capítulo en secciones alineadas y muestra cada sección entera y
  de corrido, con líneas numeradas de nuevo siguiendo el texto; no hay
  paginación por páginas. Las palabras o expresiones con variantes se subrayan
  y, al pasar el cursor o pulsar, un popover fijo muestra el aparato crítico PUV
  de ese tramo en formato tradicional
  (`N. lema] lectura testigos; om. testigos | comentario`), sin bloques de
  aparato debajo ni desbordes. Las lecturas base
  que coinciden con el lema se muestran solo con sus testigos, las colectivas
  se conservan literales y en Puyol Kempensis (`s2`) se coloca primero cuando
  consta. Las variantes sin lema localizable literalmente van a un desplegable
  «Aparato sin anclar / revisar» sin número inventado. En el panel derecho,
  encima del PDF, hay una leyenda desplegable y filtrable con el significado de
  cada sigla de testigo; al pasar el cursor o pulsar una entrada se muestra un
  popover con una descripción breve determinista del testigo (tipo, biblioteca,
  signatura, libros contenidos y notas registradas, sin completar campos
  ausentes). Es de solo lectura, se recalcula con la capa local y
  no modifica originales; pulsar una variante en el popover abre su página PUV
  en el visor. Endpoint local:
  `GET /api/workbench/book1/edition/<capítulo>?source=PUA`.
- **Notas.** Se incluyen el aparato crítico HIR separado y las notas marginales
  y a pie de PUA de las páginas del capítulo, con texto editable, rol y orden.
- **API local nueva:**
  - `GET /api/workbench/book1/chapters/<n>`: capítulo efectivo con fragmentos
    HIR/PUA, notas, variantes, enlaces de imagen y metadatos de edición;
  - `POST /api/workbench/book1/events`: valida y añade un evento a la capa
    local (texto, rol, versículo PUA, campo de variante, testigos, estado de
    revisión, división, orden o restauración);
  - `GET /api/workbench/book1/events?chapter=<n>`: historial de eventos;
  - `GET /api/workbench/book1/witnesses`: catálogo de testigos de Puyol para
    los selectores de la interfaz;
  - se conservan los endpoints de lectura anteriores (`/api/pages`,
    `/api/page/...`, `/api/book1/chapters...`, `/api/msk`, `/media/...`).
- **Sin revisión humana automática.** Ningún evento cambia por sí solo el
  estado global a revisado; el estado de revisión de una variante solo cambia
  si el usuario lo registra expresamente. Todo sigue siendo un borrador local
  y los originales permanecen inmutables.
- La comparación con el manuscrito MSK está disponible en el visor derecho
  (zoom, página y capítulo del Libro I), sin OCR ni colación automática
  (Q-09, Q-18, Q-22).

## Limitaciones conocidas (2026-12-30)
- El visor muestra la **página completa** del PDF (no un recorte automático del
  fragmento): los artefactos OCR actuales no guardan coordenadas de línea o de
  fragmento (solo texto y desplazamientos de carácter). El resaltado y el
  desplazamiento usan la capa de texto embebida en los PDFs cuando la
  coincidencia de tokens es suficiente; no sustituyen a un recorte ni a una
  verificación humana de la zona. Los versículos sin texto OCR PUA y las
  coincidencias dudosas caen al comportamiento anterior de página completa.
- La capa de trabajo es local y de un solo usuario; no es todavía el estado
  editorial SQLite definitivo (ADR-002) ni se publica en el sitio estático.
- Las variantes pendientes de mapeo no se editan todavía en esta mesa. La
  agrupación por versículo tampoco edita el texto Puyol de la cabecera (solo el
  número `v.` del fragmento PUA); los versículos sin texto OCR PUA se muestran
  como grupos vacíos con aviso explícito.

## Consecuencias
- Nuevo comando `uv run imitatio review serve [--port 8765] [--no-browser]
  [--run-id ...]`.
- Módulos `src/imitatio/review/library.py`, `server.py` y
  `workbench.py`; assets `assets/{index.html,app.css,app.js}`.
- Pruebas sin red ni coste en `tests/unit/test_review_ui.py`,
  `tests/unit/test_review_workbench.py` (capítulo base, eventos, restauración,
  validación, API, servidor HTTP y resaltado en capa de texto) y
  `tests/unit/test_locate.py` (localización por coordenadas con PDFs de
  prueba).
- La edición y el guardado de correcciones ya se pueden probar localmente sin
  riesgo para los originales; la integración TEI/SQLite, el recorte por
  coordenadas y la edición de variantes pendientes quedan para iteraciones
  posteriores.
