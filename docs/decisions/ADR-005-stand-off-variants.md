# ADR-005 — Variantes y anclajes en posición externa (stand-off)

- **Estado:** aceptada (definida en `PROJECT_SPEC.md` §13.3, §20.5, §30.3)
- **Fecha:** 2026-12-28
- **Responsable:** Especificación fundacional / responsable del proyecto
- **Sustituye a:** —

## Contexto
Las variantes pueden ser anidadas, superpuestas, discontinuas, de distinta
extensión y afectar a varios lugares o páginas.

## Problema
¿Cómo representar relaciones complejas sin contaminar el texto documental?

## Alternativas
1. Etiquetas XML insertadas directamente en el texto continuo.
2. Anclajes externos (stand-off) que referencian intervalos de texto e imágenes.
3. Solo tablas de variantes sin anclaje textual.

## Decisión
Usar **anclajes externos / estructuras equivalentes** para las variantes y sus
relaciones. Las incertidumbres y atributos tipográficos se guardan como
atributos estructurados; no se contaminan las cadenas de texto latino. Los
intervalos son de base cero, extremo final exclusivo, en puntos de código
Unicode.

## Justificación
Permite variantes complejas, conserva el texto documental intacto y mantiene
trazabilidad hasta la imagen y la línea.

## Consecuencias
- Cada variante y atestación referencia documento, archivo, página, región,
  línea, intervalo y versión de transcripción.
- TEI-XML puede usar mecanismos de aparato externo cuando sea necesario.
- Toda incertidumbre debe validarse contra la cadena correspondiente.
