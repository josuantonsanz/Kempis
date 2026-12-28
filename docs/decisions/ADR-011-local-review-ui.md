# ADR-011 — Interfaz local de revisión (prototipo de escritorio)

- **Estado:** aceptada (prototipo ampliado con páginas y fragmentos del Libro I)
- **Fecha:** 2026-12-28 (ampliación 2026-12-29)
- **Responsable:** desarrollo asistido; prioridades editoriales del responsable

## Contexto
El responsable pidió empezar a montar una interfaz de escritorio para revisar
las transcripciones comparándolas con la imagen del PDF original y, cuando
proceda, con el manuscrito MSK. El proyecto exige Python + uv sin Node.js
(ADR-008) y funciona local-first (ADR-001).

## Decisión
- Se implementa un **servidor local HTTP con la biblioteca estándar de Python**
  (`http.server`) y una **página servida en el navegador** (HTML/CSS/JS sin
  dependencias externas). Se abre con `uv run imitatio review serve` en
  `127.0.0.1:8765` y se puede cerrar con Ctrl+C.
- La interfaz es **de solo lectura** en este prototipo: no modifica
  transcripciones, no llama a la API y no publica nada. Sirve:
  - `GET /api/pages`: lista de páginas del piloto y runs disponibles;
  - `GET /api/page/<fuente>/<pdf_page>`: texto, `reading_text`, notas,
    advertencias y fragmentos provisionales;
  - `GET /media/page/<fuente>/<pdf_page>`: PNG renderizado de la página
    original (300 ppp; 150 ppp como alternativa);
  - assets estáticos de la propia interfaz.
- La composición por defecto usa los mejores artefactos locales disponibles:
  `20261228-book1-ocr-v1-01` (Libro I completo), `20261228-pilot-v3-pass2-01`
  (PUA/PUV del piloto) y `20261228-hir-v31-textonly-01` (HIR del piloto), con
  opción `--run-id` repetible para sobrescribir páginas.
- **Ampliación 2026-12-29:** la interfaz sirve también
  `GET /api/book1/chapters` y `GET /api/book1/chapters/<n>` con los fragmentos
  HIR `IC-B01-CNNN-UUU`, los versículos PUA concordados, la similitud y el
  aparato crítico HIR separado (ADR-014), leyendo `data/structured/book-01/`.
  El panel «Fragmentos HIR↔PUA» muestra la imagen de la página HIR, la imagen
  de la página PUA y los textos concordados. Los fragmentos de página siguen
  siendo **provisionales** (bloques de lectura); los fragmentos estructurados
  del Libro I son la segmentación mecánica de ADR-014 y están pendientes de
  revisión humana y de sustitución por los fragmentos TEI numerados.
- La comparación con el manuscrito queda como **panel reservado no
  disponible**: MSK no se toca ni se colaciona ahora (Q-09, Q-18); la interfaz
  muestra el aviso, no sirve el facsímil.

## Consecuencias
- Nuevo comando `uv run imitatio review serve [--port 8765] [--no-browser]
  [--run-id ...]`.
- Nuevos módulos `src/imitatio/review/library.py`, `server.py` y assets
  `assets/{index.html,app.css,app.js}`.
- Pruebas sin red ni coste en `tests/unit/test_review_ui.py` (composición de
  runs, fragmentos provisionales, API y servidor HTTP).
- El prototipo sirve para revisar el piloto ya procesado; la edición, el
  guardado de correcciones y la integración de TEI/manuscrito quedan para
  iteraciones posteriores.
