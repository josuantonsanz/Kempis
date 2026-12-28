# EDR-004 — Aparato negativo solo si está respaldado

- **Estado:** propuesta condicional (recogida en `PROJECT_SPEC.md` §26.2 y §27.2)
- **Fecha:** 2026-12-28
- **Responsable:** Responsable del proyecto
- **Sustituye a:** —

## Contexto
El perfil bilingüe propone `mode: negative_if_supported`. Un aparato negativo
solo cita testimonios discrepantes; si la cobertura no está establecida, los
testimonios no mencionados parecerían acuerdos tácitos.

## Problema
¿Cuándo puede publicarse un aparato negativo sin convertir la ausencia de
evidencia en evidencia de ausencia?

## Alternativas
1. Aparato negativo por defecto.
2. Aparato positivo siempre.
3. Aparato negativo únicamente cuando los acuerdos y la cobertura de los
   testimonios estén suficientemente establecidos y documentados; positivo en
   caso contrario.

## Propuesta (opción 3)
- No usar aparato negativo si algún testimonio incluido tiene cobertura
  incompleta, lagunas o lecturas colectivas sin resolver.
- No expandir `ceteri` ni expresiones colectivas para simular acuerdo.
- El modo negativo requiere validación automática previa y aprobación editorial.

## Consecuencias
- El perfil `bilingual` mantiene `negative_if_supported` como objetivo, no como
  garantía.
- Las lecturas inciertas o indirectas se excluyen, marcan o dejan pendientes
  según el perfil.
