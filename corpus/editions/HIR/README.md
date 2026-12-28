# HIR — Hirsche, *De imitatione Christi libri quatuor* (1891)

- **Función:** texto base de la edición (EDR-001).
- **Prioridad:** P0.
- **Original:** copia verificada en `corpus/editions/HIR/original/Hirsche - Kempensis.pdf` (versionada en Git; Q-20). Intake inmutable: `PDFs/Hirsche - Kempensis.pdf`. Ver `config/sources.yaml`.
- **Testimonio relacionado:** `W-KEMP`.
- **Estado bibliográfico:** observado en portada, pendiente de verificación (Q-23).
- **Uso:** activo (texto base).

## Datos observados en portada

«THOMAE KEMPENSIS DE IMITATIONE CHRISTI LIBRI QUATUOR … CAROLUS HIRSCHE.
EDITIO ALTERA, CORRECTA ET AUCTA. BEROLINI SUMPTUS FECIT LIBRARIA CAROLUS
HABEL. MDCCCXCI.»

- **Editio altera (1891), texto base confirmado por el responsable
  (2026-12-28, Q-21):** es la edición buena, corregida. La mención a 1874 en
  `PROJECT_SPEC.md` §5.4 era solo un ejemplo de metadatos; no se usa.
- Incluye, según portada, facsímil del autógrafo y prefacio.
- Escaneo Google Books con capa de texto preexistente (Google Books PDF
  Converter); no usar como lectura visual independiente (ADR-004).

## Derivados disponibles

Los derivados viven en `data/` (ignorados por Git). El estado real se
consulta en `data/images/HIR/300dpi/manifest.json` y
`data/embedded-ocr/HIR/manifest.json`. No se incluyen en esta ficha porque
son regenerables y están fuera de Git.

## Pendiente

- Mapa de páginas y localización del Libro I, cap. I (Q-14).
- Verificar si el facsímil del autógrafo añadido debe tratarse como sección
  documental propia.
- Aplicar EDR-002 (puntuación moderna etiquetada; capa visible L3 intacta) y EDR-003 (ritmo; MSK sin colacionar ahora).

## Derechos

Autorizados por el responsable el 2026-12-28 en todos los ámbitos (Q-05).
