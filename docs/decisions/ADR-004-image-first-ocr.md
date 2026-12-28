# ADR-004 — OCR image-first e independiente del texto preexistente

- **Estado:** aceptada (definida en `PROJECT_SPEC.md` §12.5, §14–§15, §17)
- **Fecha:** 2026-12-28
- **Responsable:** Especificación fundacional / responsable del proyecto
- **Sustituye a:** —

## Contexto
Algunos PDFs contienen una capa de texto preexistente (Google Books, Internet
Archive u OCR antiguo) que puede estar sesgada o contener errores.

## Problema
¿Debe el modelo visual recibir el texto preexistente del PDF durante la primera
transcripción?

## Alternativas
1. Enviar el PDF completo con texto e imágenes al modelo.
2. Primera lectura visual independiente a partir de imágenes; extraer el texto
   preexistente por separado y compararlo después.

## Decisión
El OCR visual de la primera transcripción recibe **solo imágenes** (y el prompt
versionado). El texto preexistente del PDF se extrae por separado como capa
`embedded-ocr` y se compara posteriormente. La lectura asistida por el texto
base será una segunda lectura registrada aparte.

## Justificación
Evitar que el OCR previo influya en la lectura inicial y permitir medir el
rendimiento real del modelo visual.

## Consecuencias
- `data/embedded-ocr/` y `data/images/` se producen por separado.
- La CLI `imitatio embedded-ocr extract` no alimenta al modelo en la primera lectura.
- Los prompts de OCR impreso no incluyen texto extraído del PDF.
