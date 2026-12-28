# ADR-001 — Arquitectura local-first

- **Estado:** aceptada (definida en `PROJECT_SPEC.md` §9.2–§9.4)
- **Fecha:** 2026-12-28
- **Responsable:** Especificación fundacional / responsable del proyecto
- **Sustituye a:** —

## Contexto
La plataforma debe funcionar localmente y consultarse sin depender de servicios
externos. Los servicios de IA se usan para reconocimiento visual, extracción
estructurada, asistencia de investigación y traducción.

## Problema
¿Debe la consulta, la edición y la publicación depender de una API o servicio
en la nube?

## Alternativas
1. Plataforma en la nube con dependencia permanente de API.
2. Plataforma local-first con servicios externos opcionales y registrados.
3. Híbrida sin originales locales.

## Decisión
Plataforma **local-first**: la consulta y publicación de resultados procesados no
depende de conexión a API. Los originales, artefactos y decisiones viven en el
repositorio local; las APIs externas solo asisten en fases concretas y con
autorización.

## Justificación
Preservación, reproducibilidad, privacidad, control de costes y
independencia de proveedor.

## Consecuencias
- Formatos abiertos (JSON/JSONL, YAML, SQLite, Markdown, TEI-XML, PNG/TIFF).
- Toda llamada externa queda registrada y puede omitirse en la consulta.
- Los datos derivados de API se conservan como artefactos inmutables locales.
