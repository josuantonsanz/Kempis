# EDR-003 — División rítmica: manuscrito, Hirsche y castellano

- **Estado:** aceptada con puntos residuales (decisión del responsable, Q-18; 2026-12-28)
- **Fecha:** 2026-12-28
- **Responsable:** Responsable del proyecto
- **Sustituye a:** propuesta inicial de 2026-12-28

## Contexto
La edición de Hirsche conserva una disposición rítmica basada en los signos del
autógrafo (punto, coma, dos puntos, flexa y mayúsculas; PROJECT_SPEC.md §14,
§16.7). No se presupone que toda división de Hirsche esté documentada en el
manuscrito.

## Problema
¿Cómo distinguir el ritmo materialmente documentado en el códice, la
interpretación editorial de Hirsche y la solución rítmica castellana?

## Alternativas
1. Identificar sin más las divisiones de Hirsche con las del manuscrito.
2. Registrar por separado tres niveles y clasificar cada división rítmica.

## Decisión (opción 2, 2026-12-28, Q-18)
- Se mantienen los estados de `PROJECT_SPEC.md` §16.7 para cada división
  rítmica relevante:

```text
documented_in_manuscript
compatible_with_manuscript
editorial_interpretation
contradicted_by_manuscript
uncertain
not_examined
```

- **MSK no se toca ni se colaciona ahora.** El responsable colacionará el
  manuscrito en la aplicación cuando exista la interfaz de trabajo; hasta
  entonces el estado por defecto es `not_examined` y no se asigna ningún
  estado documental a las divisiones de Hirsche.
- **El facsímil de MSK** se publicará como facsímil de control visual cuando
  exista la interfaz de trabajo, no antes (Q-18/Q-22).
- **Hirsche:** mientras tanto se conserva y etiqueta su división rítmica
  (signos y pausas según EDR-002), sin presentarla como documentada en el
  manuscrito. La línea de investigación futura sigue siendo separar el ritmo
  que Hirsche descubre del que reconstruye editorialmente; no se asume que una
  línea física del manuscrito equivalga a un miembro rítmico.
- **Traducción castellana:** conservará su propia correspondencia rítmica sin
  forzar el texto.

## Puntos residuales
- Si el control manuscrito/las divisiones rítmicas se harán sobre todo el
  Libro I o sobre una muestra se decidirá en la aplicación, cuando el
  responsable colacione MSK.

## Consecuencias
- `config/project.yaml` registra `rhythm_policy:
  preserve_hirsche_and_tag_pauses`, `manuscript_collation_now: false` y
  `facsimile_publication: deferred_until_working_interface`.
- `config/ocr.yaml` (`msk`) refleja las mismas reglas; el prompt de
  paleografía manuscrita no se ejecuta.
- El esquema de unidades/miembros rítmicos reservará el estado y la evidencia
  MSK.
- `PROJECT_SPEC.md` §16.7–§16.8 recogen la decisión.
