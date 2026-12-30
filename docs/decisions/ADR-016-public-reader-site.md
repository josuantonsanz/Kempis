# ADR-016 — Lector público minimalista del Libro I en GitHub Pages

- **Estado:** aceptada (decisión del responsable, 2026-12-30)
- **Fecha:** 2026-12-30
- **Responsable:** decisión editorial y de diseño del responsable del proyecto;
  desarrollo asistido

## Contexto

La portada publicada en GitHub Pages (`publication/web/index.html`) era una
página de estado del proyecto (fuentes, estadísticas, avisos de edición vacía y
enlaces a experimentos). El responsable pidió **rehacerla entera** con un estilo
más minimalista, de humanidades modernas, que **solo incluya un lector del
texto limpio**:

- elegir versión entre **Puyol** y **Hirsche**;
- el texto en una columna central de aproximadamente un tercio de pantalla;
- a la izquierda, índice de contenidos (capítulos);
- a la derecha, un botón de **Info** con los manuscritos y demás información;
- aparato crítico como **popover** al pasar el cursor sobre las palabras o
  expresiones con variantes;
- **sin** enlaces ni clics para abrir el PDF de variantes (la página pública es
  estática y no publica esos facsímiles).

## Decisión

- **Portada única de lectura.** `publication/web/index.html` contiene solo el
  lector: cabecera mínima con marca, selector Puyol/Hirsche y botón Info; índice
  lateral de capítulos; columna central de lectura; panel lateral de
  información desplegable y popover de aparato. No se muestran las antiguas
  secciones de estado, tablas de fuentes ni enlaces a experimentos. La carpeta
  `publication/web/experimentos/` no se borra ni se modifica (espacio del
  responsable).
- **Capítulos y secciones de corrido.** Cada capítulo se muestra por secciones
  alineadas; Puyol usa los párrafos por versículo y Hirsche los fragmentos
  finos HIR por sección. No hay paginación ni números de línea visibles en la
  página pública. Se elimina el marcador OCR `⟨marca⟩` del texto público de
  Hirsche; los datos de trabajo originales no se alteran. La versión de Hirsche
  **respeta los cortes de línea originales** del texto (cada línea es un bloque
  independiente); si una línea no cabe en pantalla, la continuación se
  indenta con sangría francesa para distinguirla del salto original. Los
  títulos de capítulo (en la cabecera y en el índice) se muestran en caja de
  frase, con mayúscula inicial y sin versales. La columna de lectura es más
  ancha (hasta 44 rem) y se extiende hacia la derecha, con la columna derecha
  reducida a un carril mínimo para el botón Info.
- **Dos versiones y aparato.** El selector alterna `PUA` (Puyol · Aronensis) y
  `HIR` (Hirsche). Las variantes PUV ancladas por lema literal se marcan inline
  y su aparato se muestra en un popover fijo, recolocado dentro de la ventana,
  con scroll interno. En Puyol se coloca primero Kempensis (`s2`) cuando consta;
  en Hirsche, Aronensis (`a1`). El popover muestra solo texto del aparato y
  comentarios: **no tiene enlaces ni acciones para abrir PDFs**. Las variantes
  sin anclaje literal no se subrayan y se informa de su recuento en el panel
  Info.
- **Panel Info.** Incluye nota de borrador mecánico, versiones, fuentes
  registradas, testigos con filtro y descripciones breves deterministas
  (reutilizando el catálogo de testigos), y enlace al repositorio/licencia.
- **Datos estáticos y CI.** Nuevo módulo
  `src/imitatio/publication/reader.py` que genera
  `publication/web/data/reader.json` (25 capítulos, dos versiones, marcas y
  aparato compacto, testigos) desde la capa de trabajo local sin API. Como
  `data/structured/`, `data/variants/` y `data/reviews/` están ignorados por
  Git, el JSON generado **se versiona** en `publication/web/data/reader.json`;
  `imitatio web build` lo regenera cuando existen datos locales y, en CI (sin
  esos derivados), conserva el JSON versionado. El generador sigue siendo
  idempotente y escribe `index.html`, `styles.css`, `site.js`,
  `data/status.json`, `data/reader.json`, `CNAME` y `.nojekyll`.
- **Estilo y accesibilidad.** CSS y JS propios sin fuentes ni recursos externos:
  fondo papel cálido, serif de lectura, jerarquía sobria, rejilla de tres
  columnas en escritorio y columna única con índice horizontal en pantallas
  estrechas; foco visible, `aria-*`, cierre con Escape y soporte de impresión.
- Se mantiene `collect_status()` y `data/status.json` para alimentar el panel
  Info (fuentes y licencia) sin volver a mostrar la antigua página de estado.

## Consecuencias

- La página pública deja de ser un panel de estado del proyecto y pasa a ser un
  lector de trabajo del Libro I, marcado como borrador mecánico sin revisión
  humana.
- `publication/web/data/reader.json` se versiona y debe regenerarse con
  `uv run imitatio web build` cuando cambie el texto, el aparato o los testigos.
- El lector público no permite abrir PDFs ni interacción con facsímiles; el
  visor local de revisión (`imitatio review serve`) conserva esa funcionalidad.
- Pruebas actualizadas en `tests/unit/test_web.py` para la nueva portada, el
  JSON del lector, la idempotencia y la preservación de `experimentos/`.
