# EDR-003 — División rítmica: manuscrito, Hirsche y castellano

- **Estado:** propuesta — pendiente de decisión editorial y de evidencia MSK
- **Fecha:** 2026-12-28
- **Responsable:** Responsable del proyecto
- **Sustituye a:** —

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

## Propuesta provisional (opción 2)
Para cada división rítmica relevante registrar uno de los estados de
`PROJECT_SPEC.md` §16.7:

```text
documented_in_manuscript
compatible_with_manuscript
editorial_interpretation
contradicted_by_manuscript
uncertain
not_examined
```

La línea de investigación prioritaria es separar el ritmo que Hirsche descubre
en el manuscrito del que reconstruye editorialmente. No asumir que una línea
física del manuscrito equivale a un miembro rítmico.

## Consecuencias
- El esquema de datos de unidades/miembros rítmicos reservará ese campo y su
  evidencia MSK.
- La traducción castellana conservará su propia correspondencia rítmica sin
  forzar el texto.
