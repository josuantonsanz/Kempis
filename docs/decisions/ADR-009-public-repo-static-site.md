# ADR-009 — Repositorio público con licencia de atribución y sitio estático en GitHub Pages

- **Estado:** aceptada (decisión del responsable, Q-24)
- **Fecha:** 2026-12-28
- **Responsable:** Responsable del proyecto
- **Sustituye a:** —

## Contexto
El repositorio `josuantonsanz/Kempis` se creó privado a la espera de decidir
visibilidad y licencia (Q-24). El dominio `kempis.glosasdeguardia.es` ya tiene
un CNAME hacia `josuantonsanz.github.io` y el responsable quiere publicar ahí
el estado del proyecto, la futura edición y sus experimentos HTML.

## Problema
¿Con qué licencia se publica el repositorio y cómo se sirve el sitio estático
sin añadir Node.js ni dependencias externas (ADR-008)?

## Alternativas
1. Mantener el repositorio privado, sin sitio público.
2. Publicar solo el código con licencia permisiva y separar los datos.
3. Repositorio público con licencia de atribución y sitio estático generado
   con Python y publicado en GitHub Pages mediante una acción que construye
   `publication/web/`.

## Decisión (opción 3, 2026-12-28)
- El repositorio `josuantonsanz/Kempis` es **público**.
- **Licencias:** contenido, edición, metadatos y documentación bajo
  **CC BY 4.0** (`LICENSE`); código bajo **MIT** (`LICENSE-MIT.txt`), indicado
  también en `pyproject.toml`. La atribución se indica en el pie del sitio.
- **Sitio:** `imitatio web build` (Python, sin Node.js) genera de forma
  reproducible `publication/web/`: `index.html`, `styles.css`,
  `data/status.json`, `CNAME` (`kempis.glosasdeguardia.es`) y `.nojekyll`.
- **Publicación:** GitHub Pages con origen «GitHub Actions»: el flujo
  `.github/workflows/pages.yml` se dispara en cada push a `main`, ejecuta
  `uv sync --frozen` e `imitatio web build` y publica `publication/web/` como
  artefacto. Se eligió así porque el origen por rama de Pages solo admite `/`
  o `/docs` (la API rechaza `/publication/web`). Dominio personalizado
  `kempis.glosasdeguardia.es`.
- **Contenido:** estado real del proyecto (fuentes, verificación, derechos,
  testimonios, recuento de transcripciones), estado vacío honesto de la
  edición mientras no haya transcripciones revisadas, y una carpeta
  `publication/web/experimentos/` para pruebas HTML del responsable que el
  generador **no borra ni sobrescribe**.
- **Diseño:** propio, de aire **Bootstrap clásico circa 2010 (2.3)**
  —contenedor de 940 px, barra superior gris con degradado sutil, enlaces
  azules `#0088cc`, tablas rayadas, bloques «well», etiquetas y botones con
  degradado y esquinas redondeadas, tipografía del sistema—, sin fuentes ni
  recursos externos. Responsive actual con flex/grid y media queries; mejora
  progresiva en `site.js` (menú móvil, filtro de fuentes y resaltado de la
  sección actual) y la página funciona sin JavaScript. Cada elemento comunica
  estado o jerarquía. Reglas en `docs/LLM_UI_SMELLS.md`; la propuesta
  neobrutalista anterior (`estilo-neobrutalista.md`) se conserva como
  referencia histórica y no se aplica.
- **Datos:** nada se inventa. Las cifras y fichas salen de `config/`,
  `manifests/` y los archivos reales de `data/`; el HTML escapa todos los
  metadatos.

## Justificación
El responsable quiere que el proyecto sea público y reutilizable con
atribución. Un generador Python mantiene el stack único (Python + uv) y es
auditable y reproducible. GitHub Pages evita infraestructura propia y permite
que el responsable deje experimentos HTML en su carpeta. El estado vacío
honesto respeta la regla de oro del proyecto: no se publica texto de relleno.

## Consecuencias
- El contenido del repositorio y de las copias de `corpus/.../original/`
  (Q-20) es público bajo CC BY 4.0; el código bajo MIT. Fuentes futuras
  empiezan con derechos `pending` y no se publican sin autorización.
- Cualquier cambio del sitio se hace editando el generador o la configuración
  y volviendo a ejecutar `imitatio web build`; los archivos de
  `experimentos/` son del responsable y no los toca el generador.
- `data/status.json` publica los metadatos del proyecto; no debe contener
  secretos ni contenido no autorizado.
- El certificado TLS del dominio personalizado depende de GitHub Pages; puede
  tardar en aprovisionarse.
