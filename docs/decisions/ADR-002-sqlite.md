# ADR-002 — SQLite como estado editorial operativo

- **Estado:** aceptada en la especificación; implementación diferida (Fase 0 no crea la BD)
- **Fecha:** 2026-12-28
- **Responsable:** Especificación fundacional / responsable del proyecto
- **Sustituye a:** —

## Contexto
Se necesita un almacén local para el estado editorial, con migraciones y
auditoría de cambios (PROJECT_SPEC.md §9.1, §9.4, §22).

## Problema
¿Qué tecnología mantiene el estado editorial operativo sin crear una segunda
autoridad documental?

## Alternativas
1. Archivos JSON/YAML editables directamente como fuente de estado.
2. SQLite con migraciones y registro de eventos auditable.
3. Base de datos cliente-servidor.

## Decisión
**SQLite** para el estado editorial operativo, con migraciones (Alembic o
equivalente). Los originales son inmutables, las respuestas OCR se guardan como
artefactos inmutables y toda modificación editorial genera eventos auditables.
JSONL y TEI son exportaciones versionadas, no autoridades editables paralelas.

## Justificación
Local-first, portable, transaccional, copias coherentes, sin servidor.

## Consecuencias
- Debe evitarse mantener dos sistemas editables independientes sobre la misma decisión.
- Las copias de seguridad de SQLite usarán mecanismos coherentes con el estado de la BD.
- El esquema y las migraciones se incorporarán en una tarea posterior (no en TASK-0001–0003).
