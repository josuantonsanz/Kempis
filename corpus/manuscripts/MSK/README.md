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

## Offset inicial identificado (2026-12-29, pendiente de revisión humana)

- PDF 1–24: portada, exlibris, digitalización, título y prefacio impreso.
- PDF 25–29: hojas en blanco.
- **PDF 30:** índice manuscrito (*Index capitulorum*).
- **PDF 31:** inicio del texto, Libro I, cap. I:
  `Incipit liber primus de imitatione xpi et contemptu omnium vanitatum mundi.`
  `Qui sequitur me non ambulat in tenebris...`
- PDF 31–72: **Libro I**; el Libro II comienza en **PDF 73**
  (`Incipit liber secundus…`).
- PDF 31–260: texto manuscrito.
- PDF 261–267: hojas en blanco; PDF 268–270: cubierta/cierre y código de biblioteca.
- **Capítulos del Libro I:** los 25 inicios están acotados visualmente (inicial
  decorada + rúbrica/incipit) en `foliation.yaml` → `book_i_chapters`, con
  página PDF, fracción vertical y línea aproximada; todos `pending_review`.
  Hay páginas con dos capítulos (p. ej. PDF 36 y 39). El visor local permite
  saltar a cada capítulo.
- **Pendiente:** foliación histórica, capítulos de Libros II–IV y verificación
  humana de las posiciones (Q-09, Q-14).

## Visor local

`uv run imitatio review serve` incluye el botón **Manuscrito (MSK)**, que
renderiza bajo demanda las páginas del PDF MSK (por defecto PDF 31) y permite
navegar por número de página. No se hace OCR ni colación automática del
manuscrito (Q-18, Q-22).

## Pendiente

- Levantar foliación histórica y correspondencia fina con capítulos/pasajes (Q-09, Q-14).
- El manuscrito **no se toca ni se colaciona ahora**: el responsable lo colacionará en la aplicación cuando exista la interfaz de trabajo; hasta entonces las divisiones rítmicas quedan `not_examined` (EDR-003, Q-18).

## Derechos

Autorizados por el responsable el 2026-12-28 en todos los ámbitos (Q-05).
