# EDR-006 — Tratamiento de unidades de PUV partidas entre páginas (Q-30)

- **Estado:** mitigación técnica aplicada (auditoría y reproceso del Libro I,
  2026-12-29); sujeta a revisión humana
- **Fecha:** 2026-12-29
- **Responsable:** Responsable del proyecto (criterio Q-30 y autorización marco
  del 2026-12-28)
- **Complementa a:** EDR-005 (convenciones OCR y unión de guiones)

## Contexto
La extracción de variantes de PUV se hizo inicialmente página a página. La
pasada 1 conserva el 100 % del texto OCR de cada página, pero las unidades
semánticas (entradas de variante, lecturas, comentarios o traducciones) pueden
empezar al final de una página y continuar en la siguiente. El caso observado
en PDF 163→164 (`suam sequentes sensuali-` / `tatem, m1`) produjo dos registros
`uncertain` y degradó la atribución, aunque el texto literal seguía guardado.
Q-30 exige auditar todas las fronteras y corregir las unidades afectadas sin
inventar texto ni modificar los artefactos originales.

## Decisión
1. **Auditoría mecánica de todas las fronteras.** Se ordenan las páginas del
   aparato por **página impresa** (no por orden de PDF) y se clasifica cada
   frontera a partir de los segmentos existentes y de la última/primera línea
   OCR. Se documentan las anomalías de orden del escaneo (en el Libro I, PDF 279
   = impreso 133 precede al PDF 280 = impreso 132; el único hueco real es
   130→132, falta el impreso 131). La auditoría mecánica no equivale a revisión
   humana.
2. **Reglas de unión.** Si la página izquierda termina en guion de partición, se
   aplica la unión EDR-005 en la capa derivada; en los demás casos se conserva
   un salto de línea literal entre ambas partes. No se completa ni corrige
   texto.
3. **Sin costura a través de huecos.** Las fronteras con páginas impresas
   ausentes en el escaneo (`unresolved_missing_scan_pages`) no se unen ni
   reconstruyen: quedan como pendientes explícitos `pending_verification`. Las
   listas de entradas `Explicit`/`Incipit` separadas (`separate_entries`) no se
   fusionan como si fueran una sola unidad.
4. **Criterios de auditoría documentados.** Dos fronteras del Libro I que la
   heurística no resuelve por sí sola se reclasifican con criterio explícito y
   trazable, no como revisión humana: 235→236 (unidad compuesta
   S011+S012+S001) y 289→290 (S016+S001). Ambos criterios constan en
   `scripts/audit_puv_page_boundaries.py` y en el informe de auditoría.
5. **Reproceso con contexto de ambas páginas.** Solo se reprocesan las unidades
   afectadas, con el mismo prompt/esquema de pasada 2 y contexto de las dos
   páginas. El texto literal unido, las reglas aplicadas y los componentes
   originales se guardan en un run nuevo (`boundary_units.json` y manifiesto);
   la procedencia de ambas páginas queda en los campos `notes` permitidos y en
   el manifiesto de superposición. Los artefactos originales no se modifican.
6. **Superposición explícita.** La conversión del run de corrección declara en
   su manifiesto los `call_id` originales sustituidos
   (`supersedes_call_ids`). El cargador común omite las variantes,
   atestaciones, comentarios y pendientes derivados de esos `call_id` antes de
   cargar la capa corregida. Una frontera fallida no sustituye las entradas
   originales. Los esquemas estrictos no se alteran: la trazabilidad de doble
   página vive en los campos permitidos y en el manifiesto.
7. **Estado de revisión.** Todas las salidas corregidas siguen siendo borradores
   mecánicos `needs_review` (`human_reviewed: false`); no se declara revisión
   humana ni se cierra la validación filológica.

## Consecuencias
- `src/imitatio/extraction/boundaries.py`: clasificación y unión de componentes.
- `scripts/audit_puv_page_boundaries.py` → `manifests/audits/puv-book1-page-boundaries.json`.
- `scripts/reprocess_puv_page_boundaries.py` → run de corrección trazable.
- `src/imitatio/extraction/variants.py`: `convert_boundary_run` y
  `load_converted_variants`; `scripts/build_book1_web.py` usa el cargador con
  superposición.
- Libro I (2026-12-29): 109 fronteras auditadas; 39 reprocesadas (run
  `puv-boundary-corrections-20261229-01`, 185 755 tokens / $0.510330 USD);
  79 `call_id` sustituidos; 15 variantes, 70 lecturas, 225 atestaciones,
  25 comentarios y 9 pendientes en la capa de corrección (8 sin mapeo + 1 hueco
  278→280). En la conversión de entonces (2026-12-29): 887 variantes, 2 397
  lecturas, 6 551 atestaciones, 388 comentarios y 204 pendientes. Actualización
  2026-12-30 (EDR-008, sin API): tras reconvertir con la referencia contextual
  de aparato, la capa vigente suma **1 066 variantes, 2 860 lecturas, 7 951
  atestaciones, 388 comentarios y 11 pendientes**.
- **Límite conocido:** el hueco de la página impresa 131 es una laguna del
  escaneo y permanece pendiente de verificación; cualquier recuperación futura
  exigiría otra digitalización o autorización expresa.
- **Extracciones futuras (Libros II–IV):** aplicar la misma auditoría de
  fronteras o trabajar con tramos solapados que no corten unidades.
