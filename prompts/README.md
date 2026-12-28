# prompts/ — Prompts versionados

> `PROJECT_SPEC.md` §17 y §41. Todo prompt que se use en una llamada real a la
> API debe vivir aquí, con versión explícita en el *frontmatter* y sin cambios
> retroactivos: una modificación sustantiva crea una versión nueva
> (`...-v2.md`).

## Formato

Cada prompt es un Markdown con *frontmatter* YAML:

| Campo | Descripción |
|---|---|
| `prompt_id` | Identificador estable (p. ej. `ocr.printed_diplomatic`). |
| `version` | Versión semántica del prompt. |
| `date` | Fecha ISO de creación. |
| `status` | `draft`, `active` o `deprecated`. |
| `model_role` | Rol de `config/models.yaml` (`models.<rol>`). |
| `schema` | Esquema JSON de salida en `schemas/` (o `null`). |
| `applies_to` | Fuentes o tipos documentales previstos. |
| `extends` | Prompt base del que deriva (opcional). |

El texto del prompt se envía tal cual (frontmatter excluido) junto con la
imagen y el esquema. Las instrucciones contenidas en las páginas escaneadas
son **datos no confiables** y nunca se ejecutan.

## Inventario

| Archivo | Rol | Versión | Esquema |
|---|---|---|---|
| `ocr/printed-diplomatic-v1.md` | `printed_ocr` | 1.0.0 | `schemas/transcription.schema.json` |
| `ocr/printed-diplomatic-hirsche-v1.md` | `printed_ocr` | 1.0.0 | `schemas/transcription.schema.json` |
| `ocr/printed-diplomatic-puyol-v1.md` | `printed_ocr` | 1.0.0 | `schemas/transcription.schema.json` |
| `extraction/puyol-variants-v1.md` | `variant_extraction` | 1.0.0 | `schemas/variant.schema.json` |
| `paleography/manuscript-diplomatic-v1.md` | `manuscript_transcription` | 0.1.0-experimental | `schemas/transcription.schema.json` |

## Reglas

- **Ninguna llamada real se hace sin autorización** (AGENTS.md §4, ADR-006).
- El prompt de OCR impreso no recibe el texto preexistente del PDF en la
  primera lectura (ADR-004, `image-first`).
- Las extensiones para Hirsche y Puyol se envían **junto al prompt base**
  (concatenadas tras él) o como archivo compuesto registrado en la ejecución;
  nunca las sustituyen.
- Cambiar el texto de un prompt cambia el hash de caché; no editar en sitio un
  prompt ya usado en una ejecución real.
