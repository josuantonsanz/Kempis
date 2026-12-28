# ADR-012 — Codificación de testigos y variantes de Puyol (PUV)

- **Estado:** aceptada como propuesta operativa; catálogo pendiente de verificación humana
- **Fecha:** 2026-12-28
- **Responsable:** desarrollo asistido; verificación editorial del responsable

## Contexto
Puyol (PUV) usa un sistema propio de siglas para manuscritos y ediciones
impresas. Las páginas introductorias de PUV (PDF 44–45 = pp. VI–VII; PDF 66–69
= pp. 8–11; PDF 103–104 = pp. 35–36) contienen las tablas de siglas, la lista
de «Documents collationnés» y el «Tableau des mss». El catálogo anterior de
`config/witnesses.yaml` solo tenía 14 testimonios provisionales de §3.4.

## Decisión
- **Catálogo completo:** `config/witnesses.yaml` recoge ahora **67 testigos** y
  **68 siglas** de Puyol. Todas las entradas quedan `pending_verification`
  (extracción mecánica + lectura de imágenes; sin verificación humana ni
  catálogos externos).
- **Identificador estable:** cada testigo tiene un `witness_id` `W-*` en
  mayúsculas y sin dígitos, compatible con `schemas/attestation.schema.json`.
  Se conservan los 14 identificadores anteriores.
- **Siglas literales:** `puyol_siglum` y `puyol_sigla` (lista) conservan las
  siglas exactamente como las imprime Puyol, con minúscula y número (`a1`,
  `s2`, `x5`, `u1`…). No se normalizan a mayúsculas ni se confunden con
  abreviaturas de bibliotecas o números de página.
- **Alias:** `p1` y `u1` son dos siglas de Puyol para el mismo testimonio
  (`Aven. 2`); se codifican como un solo `W-AVEN2` con
  `puyol_sigla: [p1, u1]`. En las atestaciones se conserva el `siglum` literal
  impreso (`p1` o `u1`) y el `siglum_system: puyol_1898`; la resolución a
  `witness_id` se hace por el catálogo.
- **Discrepancias editoriales:** se conservan en
  `sigla_table_discrepancies` y en `notes` las erratas o ausencias observadas
  (`Flor. c2` en p. VI frente a `e2` en p. VII; `Pari. 1 q1` frente a
  `q2 Paris. 1`; `Bellovac. g3` ausente en p. VII; `p1`/`u1`; dudas de
  lectura). No se corrige silenciosamente la tabla impresa.
- **Descripción de cada testigo:** se guardan `abbreviated_name`,
  `editorial_name`, `library`, `shelfmark`, `books_sequence` (en el orden
  impreso por Puyol), `books_note`, `contains_book_i`, `witness_kind`
  (`manuscript` / `printed_edition` / `unknown`) y procedencia. Los datos no
  localizados quedan `null`/`unknown`, no se rellenan por suposición.
- **Ediciones impresas:** `n4` (Zainer) y `e4` (Venet.) se marcan como
  `printed_edition`; las nueve «Éditions Princeps» de p. 10 se documentan
  aparte cuando no tienen siglum propio. `Calvet` (solo L. IV, sin siglum) se
  anota como documento sin sigla y queda fuera de la lista de 67.
- **Variantes:** se codifican con los esquemas existentes `variant`,
  `attestation` y `commentary`:
  - `variant.passage_id` enlaza con el fragmento numerado del texto base
    (`IC-B01-Cxxx-Uxxx...`).
  - `readings[]` lleva el texto de cada lectura y `attestation_ids`.
  - Cada atestación explícita lleva `witness_id` resuelto por catálogo,
    `siglum` literal, `siglum_system: puyol_1898`, `attribution_type:
    explicit` y `presence` (`present`, `omitted`, `lacuna`, `not_extant`,
    `not_collated`, `not_reported`, `uncertain`, `unknown`).
  - Las expresiones colectivas (`ceteri`, `omnes`, etc.) se guardan literales
    en `collective_expression` con `attribution_type: collective`; no se
    expanden sin regla verificada.
  - Las excepciones se codifican como atestaciones `exception` o
    `collective` con nota; las traducciones indirectas como
    `indirect_translation`/`evidence_type: indirect_translation`.
  - El silencio del aparato nunca equivale a acuerdo: se usa
    `presence: not_reported`/`not_collated` o `unknown`.
- **Prompt de extracción:** debe incluir el catálogo completo (o el subconjunto
  de siglas) y la estructura esperada; la primera pasada extrae entradas y la
  segunda valida siglas, continuidad entre páginas y expresiones colectivas.

## Consecuencias
- `config/witnesses.yaml` regenerado con `scripts/build_puv_witness_catalog.py`
  (67 testigos, 68 siglas); `manifests/witnesses/witnesses.json` regenerado con
  `imitatio manifests build`.
- Las 8 páginas introductorias OCRizadas están en
  `data/ocr-experiments/puv-intro-sigles-20261228-02/` (ignorado por Git).
- Pruebas nuevas: `tests/unit/test_puv_witnesses.py`; `test_web` actualizado a
  67 testigos.
- Siguiente paso: usar este catálogo en el prompt de extracción de variantes
  de PUV del Libro I y validar las siglas contra las páginas del aparato.
