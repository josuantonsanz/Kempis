# ADR-003 — Capas documentales L0–L10 y normalización reversible

- **Estado:** aceptada (definida en `PROJECT_SPEC.md` §7.1 y §19)
- **Fecha:** 2026-12-28
- **Responsable:** Especificación fundacional / responsable del proyecto
- **Sustituye a:** —

## Contexto
El proyecto produce originales, imágenes, OCR, transcripciones, texto
estructurado, normalizado, colación, variantes, decisiones, traducción y
publicación.

## Problema
¿Puede una capa posterior sustituir a una anterior o almacenarse un único
texto "verdadero"?

## Alternativas
1. Un único texto limpio y normalizado como fuente de verdad.
2. Capas L0–L10 separadas, cada una conservada, con transformaciones reversibles
   y trazables.

## Decisión
Conservar las capas **L0–L10** de `PROJECT_SPEC.md` §7.1. Ninguna capa
posterior sustituye a una anterior. La normalización (N0–N4) solo sirve para
búsqueda, comparación, alineación y estadística, y conserva mapa de
transformaciones.

## Justificación
Fidelidad documental, auditabilidad, posibilidad de rehacer derivados.

## Consecuencias
- Los borradores, OCR de distintos motores y transcripciones revisadas coexisten.
- La transcripción documental conserva grafías, puntuación, líneas físicas,
  abreviaturas, siglas y errores.
- Los derivados viven en `data/`; los originales nunca se sobreescriben.
