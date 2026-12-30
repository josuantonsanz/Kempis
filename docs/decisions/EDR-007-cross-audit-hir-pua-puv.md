# EDR-007 — Auditoría cruzada HIR ↔ PUA + variantes PUV (Libro I)

- **Estado:** auditoría mecánica aplicada y trazada (Libro I, 2026-12-29);
  pendiente de revisión humana y sin confirmar la hipótesis completa
- **Fecha:** 2026-12-29
- **Responsable:** desarrollo asistido; criterios editoriales del responsable
- **Complementa a:** ADR-014 (fragmentos HIR/PUA), ADR-015 (alineación fina),
  EDR-005 (convenciones OCR) y EDR-006 (fronteras de página y superposición)

## Contexto
El Libro I dispone de OCR mecánico de HIR y PUA, segmentación provisional en
secciones/fragmentos (ADR-014), alineación fina (ADR-015) y aparato PUV
convertido con superposición Q-30 (EDR-006). La referencia contextual de
aparato (EDR-008, 2026-12-30) añade capítulo/título/versículo y orden de
imprenta a las variantes; con esa capa vigente hay 1 066 variantes, 2 860
lecturas, 7 951 atestaciones, 388 comentarios y 11 pendientes. Antes de pasar a
los Libros II-IV hace falta comprobar mecánicamente la hipótesis «HIR = PUA +
variantes PUV» a nivel de palabras, sin corregir lecturas ni declarar revisión
humana.

## Decisión

### Alcance y comparación
1. **Cotejo léxico por capítulo.** Se concatenan los tokens de las secciones
   HIR y de las filas finas PUA de cada capítulo y se alinean con
   `SequenceMatcher` (`autojunk=False`). Los desajustes de frontera de sección
   no se convierten en falsas diferencias de texto.
2. **Normalización N1/N2 solo para comparación.** Minúsculas, diacríticos y
   `æ/œ` normalizados, sin puntuación, cifras, superíndices, `⟨marca⟩` ni
   letras modificadoras; unión de palabras partidas con guion; exclusión de
   marcadores romanos estructurales y de letras sueltas de nota OCR aisladas
   en PUA (la «a» preposicional se conserva). El ruido excluido se cuenta y se
   documenta en el informe. Los textos originales no se modifican.
3. **Puntuación fuera de alcance.** La puntuación se comparará de forma
   independiente (PROJECT_SPEC §19.5); esta auditoría no decide sobre ella.

### Clasificación de cada diferencia
Cada bloque no igual (`XVAL-B01-NNNN`) recibe una única clasificación primaria
y conserva tokens normalizados, extractos literales, spans de tokens, páginas y
filas PUA:
- `puv_both_sides`: ambos lados hallados en el aparato PUV activo del
  `passage_id`.
- `puv_hir_side_only`: solo el lado HIR consta en el aparato activo del pasaje.
- `puv_pua_side_only`: solo el lado PUA consta en el aparato activo del pasaje;
  la lectura de HIR no consta.
- `pending_puv_candidate`: sin coincidencia en variantes activas, pero coincide
  con una entrada PUV pendiente de mapeo de páginas del mismo capítulo. Es
  candidato, no cobertura confirmada.
- `puv_commentary_mention`: sin variante estructurada; mención en un comentario
  PUV (contexto, ventana de tres tokens o ambas palabras). No equivale a
  lectura de aparato.
- `unreported_variant`: no hallada en variantes activas ni pendientes del
  capítulo; puede ser variante no reportada, ortografía o error OCR. Se marca
  `surface_near` cuando las formas son próximas, sin afirmar la causa.
- `ocr_join_split`: las letras de ambos lados coinciden al unirlas (misma
  secuencia troceada o unida de otro modo).
- `pua_duplicate_fragment`: secuencia PUA repetida en otra fila del capítulo.
- `paratext`: fórmula `explicit`/`incipit`/`fin` ajena al cuerpo.

### Regla de contraste con PUV
- Un lado no vacío de la diferencia se busca en lema/base y lecturas de las
  variantes PUV activas (con la superposición EDR-006 ya aplicada) del mismo
  `passage_id`. Se exige coincidencia exacta con la lectura/base o al menos un
  token de contexto adyacente; una palabra común suelta sin contexto no basta.
- No se infiere nada del silencio del aparato, no se expanden expresiones
  colectivas y no se asigna `passage_id` a entradas pendientes.
- Cada coincidencia conserva `kind`, `ref_id`, `reading_id`, texto y nivel de
  coincidencia (`exact_reading`, `context`, `context_one`).

### Estado, salidas y reproducibilidad
- Todo el informe queda en `machine_audit_needs_review` y
  `human_reviewed: false`; cada caso lleva `review_status: needs_review`.
- Salida versionada:
  `manifests/audits/book-01-hir-pua-puv-cross-audit.json`.
- Implementación: `src/imitatio/validation/cross_audit.py` y
  `scripts/validate_book1_cross_audit.py` (sin API ni coste). Pruebas:
  `tests/unit/test_cross_audit.py`.

## Resultado del Libro I (2026-12-30; capa PUV con EDR-008)
- **556 casos** en 25 capítulos y 64 secciones: **323** cubiertos por variantes
  PUV activas (**94** ambos lados, **127** solo HIR, **102** solo PUA), **0**
  candidatos en pendientes, **3** menciones en comentarios, **210** no
  reportadas (**153** con `surface_near`), **20** mecánicas (**17**
  `ocr_join_split`, **2** `pua_duplicate_fragment`, **1** `paratext`).
- **Lectura HIR respaldada por PUV activo:** 221 casos (94 + 127). **Lectura PUA
  respaldada:** 196 casos (94 + 102). Niveles de coincidencia de los lados
  emparejados: 54 `exact_reading`, 233 `context`, 130 `context_one`.
- Ruido excluido solo para comparación: 1 marcador romano en HIR (`II..` no
  segmentado en C013-U001), 36 marcadores romanos en PUA, 34 letras de nota OCR
  sueltas en PUA, 1 encabezado corrido PUA (`LIBER PRIMVS. II Caput III`).
- **Resultado de la hipótesis:** `partial_not_confirmed`. La auditoría no
  confirma «HIR = PUA + variantes PUV» de forma completa: hay diferencias
  cubiertas por PUV, otras solo por un lado y 210 diferencias no halladas en
  PUV. Ninguna de las categorías se corrige automáticamente; la capa activa ya
  no tiene candidatos pendientes. El informe anterior del 2026-12-29
  (887/204) queda superado por la reconversión mecánica EDR-008 sin llamadas de
  API.
- Hallazgos que requieren revisión humana: errores/duplicados OCR de PUA y HIR,
  variantes ortográficas de HIR no reportadas en PUV, omisiones/adiciones no
  cubiertas, entradas PUV pendientes con coincidencia textual y posibles
  desajustes de segmentación/fronteras.

## Consecuencias
- La validación cruzada es reproducible y reutilizable para los Libros II–IV
  cuando existan sus mapas, OCR, segmentación y variantes PUV.
- Los 556 casos quedan para revisión humana; los 210 casos no reportados no se
  elevan a cobertura ni a lectura confirmada.
- Las decisiones de corrección o de reasignación de `passage_id` siguen siendo
  editoriales y requieren registro propio; no se derivan de esta auditoría.
- Los resultados se registran en `STATUS.md`, `ROADMAP.md`, `CHANGELOG.md`,
  `OPEN_QUESTIONS.md` y `docs/PUV_VARIANTS_PIPELINE.md`.
