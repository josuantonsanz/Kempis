# Pipeline automatizado de revisión del OCR (propuesta de diseño)

> Estado: **propuesta de diseño**, pendiente de aprobación del responsable.
> No modifica artefactos originales ni declara revisión humana.
> Complementa `docs/PUV_VARIANTS_PIPELINE.md`, ADR-011 y EDR-007/EDR-009.

## 1. Objetivo

Detectar y clasificar automáticamente las discrepancias entre el texto de
Hirsche (HIR) y el de Puyol (PUA) en los fragmentos ya alineados, intentar
explicarlas con el aparato PUV y, solo cuando no baste, preparar una cola de
comprobación visual con evidencia trazable (páginas y extractos de HIR, PUA y
PUV). Las correcciones y las discrepancias persistentes se registran en una
capa de trabajo append-only; nunca se sobrescriben los originales ni se
presenta una intervención mecánica como revisión humana.

## 2. Punto de partida existente

`src/imitatio/validation/cross_audit.py` ya implementa la comparación
HIR↔PUA por capítulo sobre tokens normalizados solo para comparación y el
contraste con variantes PUV activas, pendientes y comentarios. Sus clases
actuales son:

| Clase | Interpretación mecánica | Tratamiento propuesto |
|---|---|---|
| `puv_both_sides` | Ambos lados aparecen en el aparato PUV activo del pasaje | `explicado_por_variante` (revisión humana posterior) |
| `puv_hir_side_only` / `puv_pua_side_only` | Solo un lado aparece en el aparato activo | `parcialmente_explicado` → cola de revisión |
| `pending_puv_candidate` | Coincide con una entrada PUV pendiente de mapeo | `candidato_no_confirmado` → cola de revisión |
| `puv_commentary_mention` | Mención en comentario PUV, no lectura de aparato | `mencion_comentario` → cola de revisión |
| `unreported_variant` | Diferencia no hallada en variantes activas ni pendientes | `sin_explicar` → cola prioritaria |
| `ocr_join_split` | Unión/partición de letras (artefacto tipográfico/OCR) | `mecanico_candidato` → propuesta de corrección |
| `pua_duplicate_fragment` / `paratext` | Duplicado de segmentación o fórmula paratextual | `mecanico_candidato` → cola de revisión |

Además, `build_cross_audit(root, book=N)` admite ya los cuatro libros y
`scripts/validate_book1_cross_audit.py --book N` genera el informe sin API.

## 3. Arquitectura propuesta

### 3.1 Fase A — Cotejo y explicación automática (sin API)

Nuevo módulo `src/imitatio/review/ocr_review.py` (o extensión del módulo de
validación), invocado por un script/CLI:

```text
uv run imitatio review ocr-audit --book 4
# o script equivalente: scripts/build_ocr_review_queue.py --book 4
```

Entradas:
- alineación fina del libro (`data/structured/book-0N/fine/chapter-*.json`);
- variantes PUV convertidas (`data/variants/book-0N/`);
- mapa PUV y páginas OCR/imágenes (`data/ocr-runs/...`, `data/images/...`);
- eventos/correcciones previas de la capa de trabajo.

Salida:
- casos con ID determinista por libro, capítulo, pasaje e intervalo de tokens;
- clasificación final (tabla anterior más las clases nuevas);
- resumen versionado sin textos completos en
  `manifests/audits/book-0N-ocr-review.json`;
- cola detallada (ignorada por Git) en
  `data/reviews/book-0N/ocr_review_cases.jsonl`.

Reglas:
1. **Igualdad**: tras normalización N1/N2 de comparación, sin diferencias
   léxicas → `igual` (no genera tarea).
2. **Explicado por variante**: ambos lados –o la lectura exacta– están
   respaldados por una variante PUV activa del mismo `passage_id` y con
   contexto suficiente (`exact_reading` o `context`/`context_one` según
   umbral documentado). Se registra `explicado_por_variante`.
3. **Parcialmente explicado**: una sola lado coincide o solo hay coincidencia
   contextual débil → cola de revisión, nunca se da por resuelto.
4. **Pendiente/comentario**: candidato en `pending` o mención en comentario
   → cola de revisión con nivel medio; no cuentan como cobertura confirmada.
5. **Mecánico**: `ocr_join_split`, duplicados o paratexto → propuesta de
   corrección y paso por cola.
6. **Sin explicar**: el resto → prioridad alta y comprobación visual de HIR,
   PUA y variante PUV.

### 3.2 Fase B — Paquete de evidencia y comprobación visual

Para cada caso que no sea `igual` ni `explicado_por_variante` se crea una
tarea con:

- `case_id`, libro, capítulo, `passage_id`, tokens y extractos HIR/PUA;
- páginas PDF de HIR/PUA y enlaces a las imágenes renderizadas
  (`/media/page/HIR/...`, `/media/page/PUA/...`);
- variante(s)/pendientes candidatos y página PUV de su localizador;
- cajas/highlights si `locate.py` puede localizarlas (orientativos);
- `priority`: `P1` (sin explicar o error de contenido), `P2`
  (parcialmente explicado, pendiente, comentario, mecánico) o `P3`
  (forma superficial próxima / ortográfica dudosa);
- estado `open` y campos de resolución vacíos.

La comprobación visual la realiza el agente o el responsable sobre los
artefactos locales: se contrastan HIR, PUA y PUV página a página y se anota
la observación con referencias exactas (source_id, pdf_page, línea/región).
Si se usa un modelo de visión adicional, debe ser una ejecución explícita,
presupuestada y registrada aparte (no por defecto).

### 3.3 Fase C — Correcciones y capa append-only

Ninguna corrección modifica los originales (`data/ocr-runs/`,
`data/structured/`, `data/variants/`, PDFs). Se propone:

- `data/reviews/book-0N/ocr_review_decisions.jsonl` (append-only): una línea
  por decisión, con
  `decision_id`, `case_id`, `action` (`no_change`, `correct_fragment`,
  `correct_variant`, `add_variant`, `flag_priority`), `target_type`,
  `target_id`, `field`, `before`, `after`, `evidence_refs`, `created_by`,
  `created_at`, `review_status: needs_review` y `human_reviewed: false`.
- Las correcciones de texto de fragmentos/variantes se aplican **solo a la
  capa editable local** mediante eventos con procedencia
  (`reviewer: ocr-review-pipeline`, `note` con `case_id` y páginas), nunca
  como sustituto silencioso del OCR original. Si una corrección es de una
  página OCR bruta, queda como propuesta (`action: propose_ocr_patch`) hasta
  validación humana.
- Toda corrección deja rastro enlazado al caso y puede revertirse
  (`restore`/evento compensatorio); el estado humano sigue siendo
  `needs_review` o `pending_verification`.

### 3.4 Fase D — Discrepancias persistentes y flags

Si tras la comprobación visual y/o corrección la discrepancia sigue abierta o
no se puede resolver con seguridad:

- se escribe en `data/reviews/book-0N/ocr_review_unresolved.jsonl` y en el
  resumen versionado `manifests/audits/book-0N-ocr-review.json` con
  `flag: priority_review`, razón, páginas y extractos;
- se muestra en la mesa de trabajo local en una pestaña/panel
  **«Revisión OCR»** con filtros por `P1/P2/P3`, estado y capítulo; nunca en
  el lector público;
- no se completa ni corrige por suposición: el caso queda explícitamente
  abierto hasta decisión humana.

### 3.5 Reejecución e idempotencia

- Los IDs de caso son estables (libro/capítulo/pasaje/intervalo) para no
  duplicar tareas al reejecutar.
- El pipeline lee las decisiones previas y marca casos resueltos/abiertos sin
  borrar el historial.
- `--dry-run` por defecto: solo calcula el informe y la cola; escribir
  decisiones o aplicar parches requiere flag explícito.
- Pruebas sintéticas sin API en `tests/unit/test_ocr_review.py`.

## 4. Orden de ejecución por libro

1. OCR completo + fragmentos HIR↔PUA + alineación fina.
2. Extracción/convertida PUV (incluidas correcciones de fronteras).
3. `ocr-audit --book N` → informe + cola.
4. Comprobación visual de tareas `P1`, luego `P2/P3` según tiempo.
5. Correcciones en capa local + decisiones; reejecutar auditoría.
6. Registrar `ocr_review_unresolved` y flags prioritarios.
7. Validación cruzada formal (`validate_book1_cross_audit.py --book N`).

## 4.1 Prueba piloto real en el Libro I (2027-01-01)

Se ejecutó `scripts/locate_unanchored_variants.py --book 1` con
`gpt-5.6-terra` sobre las **236 variantes no ancladas** del Libro I
(`variant-anchor-book1-20270101-01`), con contexto de capítulos vecinos,
`max_output_tokens=3000`, concurrencia 4 y límites `2 550 000 tokens / $12.20`:

- **236/236 respuestas completadas**, 0 errores de esquema.
- Propuestas: **234 `located`** (223 alta, 11 media) y **2 `not_found`**
  (baja confianza); 0 `ambiguous`.
- Validación de cita: **222 con cita literal** en el versículo propuesto y
  **14 solo con coincidencia normalizada o no literal** → estas 14 deben
  quedar marcadas para revisión antes de aceptar cualquier anclaje.
- **63 propuestas** cambian capítulo/versículo respecto de la referencia
  mecánica; son candidatas a revisión, no cambios aplicados.
- Consumo real: **1 671 721 tokens** (entrada 1 615 678, salida 56 043) y
  **$3.903872 USD**. Los resultados completos están en el run ignorado
  `data/ocr-experiments/variant-anchor-book1-20270101-01/`; los originales no
  se han modificado y ninguna propuesta se presenta como revisión humana.
- **Cola de revisión exportada:** `scripts/build_variant_anchor_proposals.py`
  crea `data/reviews/book-01/variant_anchor_proposals.jsonl` y el resumen
  versionado `manifests/audits/book-01-variant-anchor-proposals.json`.
  Prioridades mecánicas: **P1 43** (no localizada, cita no literal o sin
  solapamiento léxico), **P2 53** (referencia mecánica distinta o confianza no
  alta) y **P3 140** (localizada, literal, con solapamiento y misma
  referencia; sigue pendiente de revisión). Banderas: 61 `changed_reference`,
  33 `no_lexical_overlap`, 12 `quote_not_literal`, 11 `confidence_not_high`,
  2 `not_found`.
- **Revisión en la mesa local:** nueva pestaña **«Anclaje PUV»** en
  `imitatio review serve` (`GET /api/workbench/book1/anchors` y
  `POST /api/workbench/book1/anchors/<proposal_id>/decision`), con filtros
  P1/P2/P3 y estado, enlaces a las páginas PUV/PUA propuestas y decisiones
  append-only en `data/reviews/book-01/variant_anchor_decisions.jsonl`
  (`accept`, `defer`, `reject`, `note`). No modifica propuestas ni originales.
- **Segunda pasada P1 con contexto HIR (2027-01-01):**
  `prompts/extraction/puyol-variant-anchor-v2.md` + run
  `variant-anchor-book1-hir-20270101-01` sobre los 43 casos P1, con secciones
  HIR además de versículos PUA: 43 completadas, 0 errores de esquema, **39
  `located`** (35 alta, 4 media) y **4 `not_found`**; 34 citas literales;
  9 casos mejoraron a cita literal respecto de la primera pasada, 4
  empeoraron/no localizados; 427 477 tokens / $0.925928. Resumen en
  `manifests/audits/book-01-variant-anchor-proposals-hir.json` y cola
  `data/reviews/book-01/variant_anchor_proposals_hir.jsonl`. No sustituye a
  la primera pasada: ambas quedan para revisión humana.

## 5. Decisiones pendientes de confirmación

1. **Correcciones automáticas**: ¿basta con dejar propuestas y aplicar solo a
   la capa editable local con `needs_review`, o se quiere que el pipeline
   aplique también parches al texto efectivo de la mesa/lector?
2. **Umbral de explicación por variante**: ¿consideramos `puv_hir_side_only`
   y `puv_pua_side_only` siempre «requiere revisión» (recomendado) o se
   aceptan como explicados si el otro lado es ortográficamente próximo?
3. **Interfaz**: ¿la cola y los flags viven solo en la mesa local (recomendado)
   o también se quiere un listado exportable/visible fuera de ella?
4. **Comprobación visual**: ¿la realiza el agente sobre imágenes locales sin
   llamadas de visión, o se autoriza una fase opcional con modelo de visión
   (con cupo, caché y coste aparte)?
