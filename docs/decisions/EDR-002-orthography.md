# EDR-002 — Ortografía y puntuación de la edición

- **Estado:** aceptada (decisión del responsable, Q-17; 2026-12-28)
- **Fecha:** 2026-12-28
- **Responsable:** Responsable del proyecto
- **Sustituye a:** propuesta inicial de 2026-12-28

## Contexto
`PROJECT_SPEC.md` §1.1 exige respetar la ortografía y puntuación del texto base
"según los criterios editoriales que se establezcan". §14.5 y §16.4 plantean
conservar la puntuación y distinguir variantes ortográficas. Hirsche usa coma,
punto, punto y coma, dos puntos, flexas y mayúsculas para marcar divisiones y
pausas según su introducción (EDR-003).

## Problema
¿Qué grafías de Hirsche se imprimen en la edición, qué se normaliza solo para
comparación y cómo se tratan la puntuación y los signos de pausa?

## Alternativas
1. Transcripción fiel de Hirsche tal cual (sin modernización).
2. Modernización ortográfica controlada y documentada.
3. Texto base fiel + capa normalizada N2/N3 solo para búsqueda y colación.

## Decisión (2026-12-28, Q-17)
- **Ortografía:** se conserva la grafía de HIR sin modernizar (mayúsculas,
  ligaduras, abreviaturas, `u/v`, `i/j`, etc.). La normalización N0–N4 sigue
  siendo solo para comparación y es reversible.
- **Puntuación:** la lectura editorial usa **puntuación moderna** (coma,
  punto, punto y coma, dos puntos, interrogación, exclamación) donde los
  signos impresos cumplen esa función.
- **Capas separadas:** la capa diplomática L3 (`text`) conserva exactamente
  los signos visibles; la lectura moderna es derivada y reversible, almacenada
  en el campo `punctuation` del esquema de transcripción
  (`policy: modern_values_with_function_label`).
- **Etiquetado de función:** el OCR de GPT-5.6 Terra convierte cada signo
  visible a su valor moderno y lo etiqueta como `orthographic` (puntuación
  sintáctica), `rhythm_pause` (signo empleado para marcar pausa rítmica) o
  `ambiguous` (sin evidencia suficiente; se conserva el visible y se marca
  `review_required: true`).
- **Prohibido inventar signos:** no se añade ningún signo que no esté visible.
  Los signos estructurales del aparato de Puyol (`=`, delimitadores) no se
  convierten ni se etiquetan como puntuación ortográfica.
- **Aparato:** las variantes de puntuación y ortografía se registran como
  categorías `PUN`/`ORT` cuando proceda.

## Criterios que siguen abiertos (no bloquean la decisión)
- Detalle de qué signos de Hirsche son `rhythm_pause` frente a `orthographic`
  se decidirá caso a caso con evidencia visible; los dudosos quedan
  `ambiguous` y pendientes de revisión humana.
- Tratamiento de ligaduras y abreviaturas en la impresión de la edición
  castellana se fijará al componer esa capa.

## Consecuencias
- `config/ocr.yaml` define la política (`rules.punctuation`).
- `prompts/ocr/printed-diplomatic-v2.md` y sus extensiones de Hirsche y Puyol
  (`-v2`) son los prompts activos; los `-v1` quedan `deprecated`.
- `schemas/transcription.schema.json` incluye el objeto `punctuation` con
  `signs[].function` (`orthographic` / `rhythm_pause` / `ambiguous`).
- `PROJECT_SPEC.md` §14.5 y §17 documentan la regla; `config/project.yaml`
  registra `punctuation_policy`.
