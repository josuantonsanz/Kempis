# HIR — Hirsche, *De imitatione Christi libri quatuor* (1891)

- **Función:** texto base de la edición (EDR-001).
- **Prioridad:** P0.
- **Original:** `PDFs/Hirsche - Kempensis.pdf` (intake inmutable; ver `config/sources.yaml`).
- **Testimonio relacionado:** `W-KEMP`.
- **Estado bibliográfico:** observado en portada, pendiente de verificación (Q-23).

## Datos observados en portada

«THOMAE KEMPENSIS DE IMITATIONE CHRISTI LIBRI QUATUOR … CAROLUS HIRSCHE.
EDITIO ALTERA, CORRECTA ET AUCTA. BEROLINI SUMPTUS FECIT LIBRARIA CAROLUS
HABEL. MDCCCXCI.»

- Editio altera (1891). El ejemplar **no** es la edición de 1874 citada como
  ejemplo en `PROJECT_SPEC.md` §5.4 → Q-21.
- Incluye, según portada, facsímil del autógrafo y prefacio.
- Escaneo Google Books con capa de texto preexistente (Google Books PDF
  Converter).

## Derivados disponibles

Los derivados viven en `data/` (ignorados por Git). El estado real se
consulta en `data/images/HIR/…/manifest.json` y
`data/embedded-ocr/HIR/manifest.json`. No se incluyen en esta ficha porque
son regenerables y están fuera de Git.

## Pendiente

- Mapa de páginas y localización del Libro I, cap. I.
- Verificar si el facsímil del autógrafo añadido debe tratarse como sección
  documental propia.
- Política ortográfica (EDR-002), división rítmica (EDR-003).
- Derechos (`rights` en `pending`).
