# ADR-007 — Originales en el intake `PDFs/` sin moverlos ni duplicarlos

- **Estado:** aceptada operativamente en Fase 0 (pendiente de ratificación)
- **Fecha:** 2026-12-28
- **Responsable:** Agente de fundación (implementación de Fase 0)
- **Sustituye a:** —

## Contexto
Los 8 PDFs recibidos están en `PDFs/` en la raíz del proyecto. La
especificación propone una estructura `corpus/editions/<ID>/original/...` y
`PROJECT_SPEC.md` §5.5 exige que los originales sean inmutables y tengan hash.
El prompt inicial sugería incluso copiarlos a `corpus/inbox/`.

## Problema
¿Se mueven, copian o dejan en su sitio los PDFs recibidos?

## Alternativas
1. Moverlos y renombrarlos a `corpus/.../original/`.
2. Duplicarlos en `corpus/.../original/` (dos copias de 212 MB).
3. Dejarlos intactos en `PDFs/` como intake inmutable y referenciarlos desde
   `config/sources.yaml` con SHA-256, tamaño y páginas.

## Decisión (opción 3, operativa)
Los archivos de `PDFs/` **no se mueven, renombran ni modifican**. Se registran
en `config/sources.yaml` como fuentes con ruta relativa, SHA-256, bytes y número
de páginas. Los derivados se escriben en `data/`. Las carpetas
`corpus/<categoría>/<ID>/` contienen las fichas editoriales (`metadata.yaml`,
`README.md`) y `original/` queda como marcador para la ubicación canónica futura
si el responsable decide promover copias verificadas.

## Justificación
Cumple la inmutabilidad y la instrucción de no modificar/renombrar archivos
originales, evita duplicar 212 MB y evita dos "originales" que puedan divergir.
La inmutabilidad queda garantizada por la verificación SHA-256
(`imitatio source verify`).

## Consecuencias
- `imitatio source verify --all` comprueba la integridad real de los 8 PDFs.
- Cualquier promoción posterior a `corpus/.../original/` deberá ser una copia
  byte a byte verificada y documentada, sin borrar `PDFs/`.
- `PDFs/` está en `.gitignore`.
- Ratificar o sustituir esta decisión en la próxima sesión con el responsable.
