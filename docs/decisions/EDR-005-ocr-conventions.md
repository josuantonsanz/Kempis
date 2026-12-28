# EDR-005 — Convenciones de transcripción OCR (Q-29)

- **Estado:** aceptada (decisión del responsable, Q-29; 2026-12-28; estrategia
  de guiones fijada por la prueba A/B como segunda pasada)
- **Fecha:** 2026-12-28
- **Responsable:** Responsable del proyecto
- **Complementa a:** EDR-002 (ortografía y puntuación) y EDR-003 (ritmo)
- **Sustituye a:** la regla de conservación literal de la s alta de EDR-002 en la
  transcripción OCR del piloto

## Contexto
Al revisar la muestra inicial del piloto OCR, el responsable observó que el
modelo confunde a veces marcas tipográficas de Hirsche con `4`, `b` o `ſ`, que
la s alta (`ſ`) aparece de forma desigual, que los acentos y diacríticos pueden
perderse o alterarse, y que en Puyol las notas marginales (izquierda/derecha) y
las notas a pie de página se mezclan con el cuerpo. También planteó que las
palabras partidas con guion al final de línea se corrijan, y que conviene
probar si es mejor hacerlo en la misma pasada o en una segunda pasada
correctora.

## Decisión (2026-12-28, Q-29)
- **S alta o larga (`ſ`):** se normaliza siempre a `s` minúscula en `text` y en
  `reading_text`. Si en el futuro se necesita conservar la forma alta, se
  recuperará desde la imagen o desde una capa específica. Es la única
  normalización ortográfica permitida en la respuesta OCR.
- **Acentos y diacríticos:** se conservan tal como aparecen impresos; no se
  eliminan, añaden ni sustituyen.
- **Marcas tipográficas de Hirsche:** cualquier marca especial de Hirsche que
  pueda parecer `4`, `b`, un gancho u otra forma se representa siempre con el
  marcador único `⟨marca⟩` (U+27E8 + `marca` + U+27E9), tanto en `text` como en
  `reading_text`, para poder localizarlas y revisarlas después. No se sustituyen
  por `4`, `b`, `?`, `f` ni otro carácter; no se aplica a números o letras
  reales.
- **Notas de Puyol:** `text` y `lines` contienen solo el cuerpo principal. Las
  notas marginales se guardan en `marginalia` (con `side`, `text` y `anchor`
  cuando sea claro) y las notas a pie en `footnotes` (con `label` y `text`), sin
  mezclarlas con el cuerpo latino.
- **Continuaciones entre corchetes en HIR:** en Hirsche, la continuación de una
  palabra o frase que no cabe al final de línea puede imprimirse entre corchetes
  `[` en el margen derecho de la línea siguiente (sola o tras el texto
  principal). No es una nota marginal: en `text`/`lines` se conserva con su
  corchete en su posición física, y en `reading_text` se coloca inmediatamente
  después de la línea anterior, antes del texto principal de la línea donde
  aparece (uniendo sin guion ni espacio si la línea anterior termina en guion de
  partición, o con espacio si no). Añadido al prompt de Hirsche (3.1.0) tras
  observar el caso `esse ni-` / `Quis ... [titur.` en HIR 65; validado en la
  prueba text-only `20261228-hir-v31-textonly-01` (10 páginas HIR, 0 corchetes
  en `reading_text`, corchetes recuperados en HIR 62/64/66).
- **Segunda pasada sin imagen:** puede ejecutarse con `--previous-run <run>
  --text-only` (solo prompt, esquema y texto previo); validado en la misma
  prueba HIR (92 802 tokens, $0.725983, concurrencia 2).
- **Palabras partidas con guion:** se conservan con su guion en `text` (capa
  física) y se reúnen en `reading_text`, campo derivado que no sustituye a
  `text`. La prueba A/B del 2026-12-28 (`q29-ab-guiones-20261228`) comparó
  resolverlas en la misma pasada (A) o en una segunda pasada correctora con la
  transcripción previa como apoyo (B), sobre HIR 64, PUA 73 y PUV 156: ambas
  resolvieron los guiones y separaron las notas de Puyol, pero B conservó mejor
  los acentos y ligaduras (`æ`), el número de página y las líneas físicas de
  PUV (A devolvió `lines: []`). **Estrategia adoptada: segunda pasada
  correctora**; ya está integrada en el runner mediante
  `imitatio ocr run --previous-run <run>`. El reprocesado de las 43 páginas del
  piloto se ejecutó con autorización expresa (run `20261228-pilot-v3-pass2-01`):
  43/43 páginas, 0 fallos, 583 202 tokens y $2.945733 USD; 0 s altas, 718
  líneas, 120 notas marginales y 36 notas a pie; todas `needs_review` y
  pendientes de revisión humana.
- **Resto de la fidelidad documental:** siguen vigentes las reglas de EDR-002 y
  `PROJECT_SPEC.md` §17: no corregir errores, no armonizar, no desarrollar
  abreviaturas, no inventar signos y conservar la puntuación visible y su
  etiquetado de función.

## Consecuencias
- `config/ocr.yaml`: `processing_version: printed-diplomatic-v3`, reglas
  `long_s: normalize_to_s`, `accents_and_diacritics: preserve_as_printed`,
  `hirsche_marks: use_placeholder`, `hirsche_mark_placeholder: "⟨marca⟩"`,
  campos `marginalia`, `footnotes` y `reading_text`.
- `prompts/ocr/printed-diplomatic-v3.md`,
  `printed-diplomatic-hirsche-v3.md` y `printed-diplomatic-puyol-v3.md` son los
  prompts activos; los `-v2` quedan `deprecated`.
- `schemas/ocr-response.schema.json` (versión 2.0.0) y
  `schemas/transcription.schema.json` incorporan `reading_text`, `marginalia` y
  `footnotes`.
- Los artefactos y resultados del piloto anterior (v2) se conservan sin
  modificar; los nuevos runs con v3 tendrán claves de caché distintas.
- La prueba A/B (6 llamadas, 84 276 tokens, $0.453399) queda documentada en
  `COSTS.md` §4.4; la segunda pasada deberá integrarse en el runner antes de
  reprocesar el piloto.
- Las transcripciones siguen siendo mecánicas y requieren revisión humana; el
  cambio de convención no autoriza a publicarlas como texto aprobado.
