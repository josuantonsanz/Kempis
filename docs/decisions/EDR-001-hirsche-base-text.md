# EDR-001 — Texto base: edición de Karl Hirsche

- **Estado:** aceptada (confirmada por el responsable del proyecto, 2026-12-28)
- **Fecha:** 2026-12-28
- **Responsable:** Responsable del proyecto
- **Sustituye a:** —

## Contexto
La edición impresa principal y el perfil bilingüe parten del texto latino de
Karl Hirsche, conservando su disposición rítmica (PROJECT_SPEC.md §1.1, §14).

## Problema
¿Cuál es el texto base de la edición principal y qué ejemplar de Hirsche se
usa?

## Decisión
**HIR — Hirsche** es el texto base, con su disposición rítmica, aparato crítico
selectivo, traducción castellana enfrentada, referencias y notas.

El ejemplar que se usa es el disponible en `PDFs/Hirsche - Kempensis.pdf`:
*Thomae Kempensis De imitatione Christi libri quatuor*, rec. Karl Hirsche,
**editio altera, correcta et aucta** (Berolini, Carolus Habel, **1891**), con
facsímil del autógrafo añadido.

## Confirmación (Q-21, 2026-12-28)
El responsable confirma expresamente que la edición de Hirsche de **1891** es
la buena (la corregida) y que se usa como texto base. La mención a 1874 en
PROJECT_SPEC.md §5.4 era solo un ejemplo de metadatos y no se requiere esa
edición. `PROJECT_SPEC.md` v1.0.1 lo deja explícito.

## Consecuencias
- La numeración, puntuación y divisiones de Hirsche se conservan como
  característica de su edición.
- No se presupone que Hirsche reproduzca siempre el manuscrito: el contraste
  con MSK es una línea de investigación propia.
- `config/project.yaml` (`editorial.base_text_copy`, `base_text_copy_year`),
  `config/sources.yaml` (HIR), la ficha `corpus/editions/HIR/` y los
  manifiestos reflejan el ejemplar de 1891.
