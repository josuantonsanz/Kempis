# corpus/inbox — Material recibido pendiente de registro

Carpeta de entrada para nuevos PDFs o materiales que aún no se han registrado
en `config/sources.yaml`.

- Los originales **no** se mueven ni renombran hasta registrarlos con su
  SHA-256, tamaño y páginas.
- El intake canónico actual de los originales es `PDFs/` (ADR-007).
- Al registrar una fuente nueva hay que: añadir la entrada a
  `config/sources.yaml`, crear su ficha en `corpus/<categoría>/<ID>/`, y
  decidir sus derechos (`rights`, por defecto `pending`).
- No depositar aquí copias de material sin autorización de redistribución.
