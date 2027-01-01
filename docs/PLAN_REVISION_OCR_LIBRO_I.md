# Plan de revisión OCR del Libro I (ajuste fino palabra a palabra)

> Estado: plan operativo en ejecución (2027-01-01). No modifica originales ni
> declara revisión humana; las decisiones quedan en una capa local append-only.

## 1. Objetivo

Reducir las diferencias no explicadas entre HIR (Hirsche) y PUA (Puyol) sin
repetir todo el OCR a ciegas, distinguiendo para cada diferencia:

- dónde hay una variante textual real (PUV activa, pendiente o no recogida);
- dónde hay un error de OCR de HIR o de PUA (con página/imagen de evidencia);
- dónde hay una diferencia ortográfica/de edición entre Hirsche y Puyol, no
  una variante de testigo;
- dónde Hirsche ha adoptado una lectura de otro testigo o edición que no está
  en el aparato PUV;
- dónde es un artefacto de alineación/segmentación;
- dónde no se puede resolver con seguridad y queda `unresolved` con prioridad.

## 2. Taxonomía de decisión (palabra/fragmento)

Cada caso recibe una de las categorías siguientes, con evidencia y estado
`needs_review` / `human_reviewed: false`:

| Categoría | Significado |
|---|---|
| `ocr_error_hir` | El OCR de HIR difiere de la imagen; se propone corrección literal |
| `ocr_error_pua` | El OCR de PUA difiere de la imagen; se propone corrección literal |
| `orthographic_edition` | Diferencia ortográfica/editorial legítima HIR↔PUA, no variante |
| `variant_puv` | La diferencia corresponde a una variante PUV (indicar variante/testigos) |
| `hir_external_reading` | HIR sigue una lectura de otro testigo/edición no recogida en PUV |
| `puyol_specific_reading` | Puyol conserva una lectura propia frente a HIR (documentar) |
| `alignment_artifact` | Desplazamiento/partición de la alineación, no diferencia textual |
| `no_change` | Tras revisar la imagen, el texto OCR es correcto |
| `unresolved` | Evidencia insuficiente; queda abierto con prioridad |

Las correcciones se proponen en `data/reviews/book-01/ocr_review_decisions.jsonl`
(append-only) y nunca sobrescriben el OCR ni los fragmentos originales. La
aplicación a la capa de trabajo, si procede, se hará con eventos trazables y
reversibles.

## 3. Fases

### Fase 0 — Cola y evidencia (sin API) [hecho]

- `scripts/build_ocr_review_queue.py --book 1` lee la auditoría cruzada
  (`manifests/audits/book-01-hir-pua-puv-cross-audit.json`), selecciona los
  casos `unreported_variant` y genera:
  - `data/reviews/book-01/ocr_review_cases.jsonl`;
  - recortes HIR/PUA en `data/crops/book-01/ocr_review/<case_id>/`;
  - resumen versionado `manifests/audits/book-01-ocr-review.json`.
- Resultado inicial: **210 casos**, **379 recortes**; categorías mecánicas:
  - `P1` 12 (9 sustantivos + 3 léxicos cortos);
  - `P2` 41 (un lado vacío / alineación);
  - `P3` 157 (OCR/ortografía/unión de palabras).

### Fase 1 — Revisión visual palabra a palabra

Orden: P1 → P2 → P3 agrupados por página.
Para cada caso:
1. abrir los recortes HIR y PUA (y PUV si la variante está en el aparato);
2. leer literalmente la palabra/expresión en la imagen;
3. asignar una categoría de la tabla y, si hay error OCR, escribir
   `corrected_text` literal;
4. anotar páginas, región y observación;
5. registrar la decisión en la capa append-only.

Se revisan primero los 12 casos P1; después los P2 (artefactos de alineación) y
una muestra dirigida de P3; si un patrón de error es sistemático, se revisan
todas las páginas afectadas.

### Fase 2 — Recotejo y aplicación controlada

- Recalcular el cotejo cruzado teniendo en cuenta las decisiones (o generar un
  informe de casos resueltos/persistentes).
- Aplicar solo correcciones propuestas y verificadas a la capa de trabajo
  local; conservar originales.
- Marcar los casos `unresolved`/`hir_external_reading` en la lista prioritaria.

### Fase 3 — Re-OCR selectivo (solo si hace falta)

Solo páginas con defecto sistemático confirmado (muchos errores en una misma
página o texto ilegible): relanzar esa página con recorte/DPI/prompt ajustado,
guardar artefacto nuevo y comparar. No repetir libros completos.

## 4. Criterio de mejora

- Número de `unreported_variant` antes/después.
- Reparto entre error OCR confirmado, ortografía, variante real no recogida,
  lectura externa de HIR y artefacto de alineación.
- Número de casos `unresolved` con página y evidencia.

## 5. Ejecución inicial (2027-01-01)

- Cola generada para el Libro I: tras excluir 8 letras voladas de nota
  (`pua_footnote_marker`), 204 casos y 367 recortes; P1 12, P2 41, P3 151.
  Resumen versionado en `manifests/audits/book-01-ocr-review.json`.
- Capa de decisiones locales `review/ocr_review.py` creada (append-only en
  `data/reviews/book-01/ocr_review_decisions.jsonl`), con taxonomía de la §2.
- **12/12 casos P1 revisados visualmente** y registrados en la capa local:
  - 7 `ocr_error_pua`: `0025` (scirem), `0142` (aliis), `0182` (viam),
    `0363` (experimur), `0374` (dumtaxat), `0482` (ut cum defeceris), `0492`
    (resecare) — propuestas sin aplicar al original.
  - 5 `unresolved` para comprobar en PUV: `0044` (quamdiu/quam diu y orden),
    `0332` (orden de cláusulas), `0399` (reducere/recollegere), `0444`
    (statim/hodie), `0547` (solummodo/solum).
- Además se revisó el caso P3 `XVAL-B01-0001`: imagen PUA PDF 73 «QUI
  séquitur…» frente a OCR «Ut sequitur»; propuesta `ocr_error_pua` → `Qui`.
