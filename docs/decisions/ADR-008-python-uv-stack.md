# ADR-008 — Python + uv como único stack de desarrollo

- **Estado:** aceptada (instrucción expresa del responsable, 2026-12-28)
- **Fecha:** 2026-12-28
- **Responsable:** Responsable del proyecto
- **Sustituye a:** la propuesta tentativa de `PROJECT_SPEC.md` §9 sobre un
  frontend React/Node («más adelante»)

## Contexto
La especificación proponía Python para el núcleo y mencionaba FastAPI y un
frontend React como posibilidad futura. El responsable del proyecto ha
indicado: «hacemos todo con python y uv».

## Problema
¿Qué lenguaje y gestor de entorno se usan en todo el repositorio (código,
CLI, scripts, pruebas, herramientas y futura interfaz)?

## Alternativas
1. Python (núcleo) + Node.js/React (futura interfaz).
2. Todo Python ≥3.12 gestionado con **uv**; sin runtime de Node.js.

## Decisión
**Todo el desarrollo se hace en Python (≥3.12) y con uv.** No se añaden
proyectos Node.js/npm ni otros gestores de paquetes. La futura interfaz web,
si se implementa, será Python (p. ej. FastAPI + plantillas HTML renderizadas
en servidor y JavaScript estático mínimo si fuera imprescindible en el
navegador), sin cadena de compilación Node.

## Justificación
Un solo lenguaje y un solo gestor de dependencias reducen la complejidad
operativa, mejoran la reproducibilidad (`uv sync`, `uv.lock`) y facilitan que
las pruebas funcionen sin credenciales ni coste.

## Consecuencias
- Dependencias en `pyproject.toml` + `uv.lock`; nada de `package.json`.
- Los scripts auxiliares de `scripts/` son Python.
- `editor/` y `publication/web/` solo contendrán recursos estáticos cuando se
  llegue a esa fase; cualquier decisión concreta de interfaz se registrará en
  su ADR correspondiente.
- `PROJECT_SPEC.md` §9 se considera superado en este punto por instrucción
  del responsable.
