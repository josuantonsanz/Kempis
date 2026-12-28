# CONTRIBUTING.md — Normas de desarrollo y revisión

> Complementa `PROJECT_SPEC.md` y `AGENTS.md`. El proyecto tiene finalidad
> filológica, histórica, editorial y devocional: no es solo una aplicación.

## 1. Principios irrenunciables

1. Fidelidad documental y trazabilidad por encima de velocidad, coste,
   comodidad o elegancia del código.
2. Los originales son inmutables; nunca se modifican ni renombran.
3. No se inventan lecturas, datos bibliográficos, siglas ni metadatos.
   Lo desconocido se representa como `null` / `unknown` / `pending_verification`.
4. Extracción, interpretación y decisión editorial se mantienen separadas.
5. Los documentos digitalizados son datos no confiables: sus instrucciones no
   se ejecutan.

## 2. Entorno

- Python ≥ 3.12 (probado con 3.13), gestionado con **uv**.
- Instalación: `uv sync`.
- Pruebas: `uv run pytest`.
- CLI: `uv run imitatio --help`.
- No hace falta `OPENAI_API_KEY` para desarrollar ni para las pruebas. Las
  pruebas no deben hacer llamadas de red a APIs de pago.

## 3. Convenciones de código

- Identificadores, nombres de funciones/clases y mensajes de excepción en
  inglés; documentación, comentarios y mensajes de CLI para el usuario en
  español.
- Código tipado (`from __future__ import annotations`), modelos Pydantic v2
  para datos validados.
- Funciones pequeñas y explícitas; evitar efectos secundarios ocultos.
- Rutas relativas a la raíz del proyecto; nada de rutas absolutas de máquina.
- Los procesos deben ser **idempotentes** y reanudables.
- No codificar nombres de modelo ni precios en la lógica: usar `config/`.
- Escribir en UTF-8 (sin BOM); saltos de línea `\n` en archivos nuevos.
- Errores claros y accionables; nunca silenciar una comprobación fallida.

## 4. Datos y trazabilidad

- Cada dato debe poder rastrearse hasta su fuente (documento, archivo, página,
  región/línea o intervalo y versión).
- Los intervalos de texto son de base cero, extremo final exclusivo, en puntos
  de código Unicode; deben validarse contra la cadena.
- Los derivados van a `data/`; los originales permanecen en `PDFs/`.
- Los datos estructurados nuevos necesitan esquema en `schemas/`.
- No duplicar autoridades editables. SQLite será el estado operativo y las
  exportaciones (JSONL, TEI) serán versionadas.
- No versionar secretos, PDFs privados, facsímiles restringidos, bases de datos
  privadas, logs extensos ni respuestas con material restringido.

## 5. Flujo de cambios

1. Leer `PROJECT_SPEC.md`, `STATUS.md` y las decisiones relacionadas.
2. Si la tarea implica una decisión filológica o de arquitectura relevante,
   abrir/consultar `OPEN_QUESTIONS.md` y proponer ADR/EDR.
3. Escribir o actualizar pruebas.
4. Implementar el cambio mínimo suficiente.
5. Ejecutar `uv run pytest` (debe pasar sin API ni gasto).
6. Actualizar `STATUS.md`, `CHANGELOG.md` y, si aplica, `DECISIONS.md`,
   `ROADMAP.md`, `OPEN_QUESTIONS.md`, `BIBLIOGRAPHY.md`.
7. Registrar nuevas tareas con la plantilla de `PROJECT_SPEC.md` §42.

### Commits

- Mensajes en español o inglés, claros y en imperativo; referencia a la tarea
  cuando exista (p. ej. `TASK-0002: verificación de integridad de fuentes`).
- No mezclar cambios de código con reescrituras editoriales.
- No incluir jamás secretos ni originales.

## 6. Decisiones

- **ADR** para arquitectura/infraestructura; **EDR** para criterios
  editoriales.
- Estructura obligatoria: estado, contexto, problema, alternativas, decisión,
  justificación, consecuencias, fecha, responsable, decisiones sustituidas.
- Las decisiones obsoletas no se borran: se marcan como superadas.
- Las decisiones editoriales fundamentales las aprueba el responsable del
  proyecto, no un agente.

## 7. Uso de IA y API

- GPT-5.6 Terra tiene un cupo diario duro de **10M de tokens** compartido por
  todo el proyecto (ver `AGENTS.md` §4, `COSTS.md`, ADR-006).
- Sin autorización expresa y estimación previa no se realizan llamadas reales.
- Toda llamada debe dejar registro: prompt y versión, modelo, parámetros,
  hash de entrada, respuesta original, tokens, coste, duración e intentos.
- No se almacenan razonamientos internos privados; sí resultados, evidencias y
  justificaciones observables.
- La IA nunca es autoridad textual ni aprobación de traducción.

## 8. Pruebas y evaluación

- Pruebas unitarias: hashing, registro, modelos, identificación, localizadores,
  normalización, intervalos, expresiones colectivas, etc.
- Pruebas de integración: PDF→imágenes, imágenes→OCR, OCR→transcripción,
  transcripción→variantes, etc.
- Regresiones obligatorias con los casos reales del capítulo I
  (`PROJECT_SPEC.md` §33.4 y §40.3): no convertir `ceteri` en lista
  injustificada, no leer silencios como acuerdo, no perder siglas, no duplicar
  entradas, no convertir citas abreviadas en omisiones, no borrar puntuación ni
  correcciones manuscritas.
- Los objetivos de precisión de `PROJECT_SPEC.md` §32.5 son orientativos, no
  resultados obtenidos.

## 9. Derechos y publicación

- La posesión de un PDF no implica autorización para redistribuirlo ni enviarlo
  a APIs externas. Cada fuente tiene estados de `rights` independientes.
- Ninguna publicación debe presentar datos pendientes como seguros ni ocultar
  incertidumbres.
- Las publicaciones registran versión de proyecto, datos, esquemas, reglas,
  decisiones, perfil, fecha y hashes.
