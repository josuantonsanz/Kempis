# MSK — Facsímil del autógrafo (Bruxellensis / Kempensis), ed. Ruelens (1885)

- **Función:** control manuscrito visual (paleografía y división rítmica; EDR-003).
- **Prioridad:** P0.
- **Original:** copia verificada en `corpus/manuscripts/MSK/original/C. brusselensis.pdf` (versionada en Git; Q-20). Intake inmutable: `PDFs/C. brusselensis.pdf`.
- **Testimonio relacionado:** `W-KEMP`.
- **Estado bibliográfico:** observado en portada, pendiente de verificación.
- **Foliación:** sin levantar (`foliation.yaml` vacío) → Q-09.
- **Uso:** facsímil de control y consulta visual. **No se hace OCR automático
  del manuscrito** (decisión del responsable, 2026-12-28, Q-22).

## Datos observados en portada

«THE IMITATION OF CHRIST: BEING THE AUTOGRAPH MANUSCRIPT OF THOMAS A KEMPIS,
DE IMITATIONE CHRISTI, REPRODUCED IN FACSIMILE FROM THE ORIGINAL PRESERVED IN
THE ROYAL LIBRARY AT BRUSSELS. WITH AN INTRODUCTION BY CHARLES RUELENS.
LONDON ELLIOT STOCK, 62, PATERNOSTER ROW, E.C. 1885.»

- 270 páginas; Internet Archive (University of Illinois Urbana-Champaign, 2017).
- El responsable indica (2026-12-28) que el facsímil **empieza unas páginas más
  adelante** del inicio del PDF (después de la introducción de Ruelens); el
  desplazamiento exacto se fijará en el mapa de páginas (Q-09, Q-14).
- Las páginas del facsímil son imágenes con una capa de texto OCR ruidosa. Se
  usa la imagen, no el texto preexistente, como autoridad.
- El prompt de paleografía manuscrita
  (`prompts/paleography/manuscript-diplomatic-v1.md`) queda solo como
  referencia experimental; el rol de modelo está deshabilitado.

## Pendiente

- Levantar mapa folios ↔ páginas PDF (Q-09, Q-14).
- Localizar el inicio del facsímil y el Libro I, capítulo I.
- El manuscrito **no se toca ni se colaciona ahora**: el responsable lo colacionará en la aplicación cuando exista la interfaz de trabajo; hasta entonces las divisiones rítmicas quedan `not_examined` (EDR-003, Q-18).

## Derechos

Autorizados por el responsable el 2026-12-28 en todos los ámbitos (Q-05).
