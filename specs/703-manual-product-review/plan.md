# Plan: resolver a mano los productos sin reconocer

**Especificación**: [spec.md](spec.md)

## Diseño

| Ruta | Función |
|---|---|
| `GET /api/v1/product-reviews` | Dudas propias agrupadas |
| `GET /api/v1/products?q=` | Buscar en el catálogo visible |
| `POST /api/v1/product-reviews/{id}/resolve` | Elegir o crear un producto |

- La consulta une revisión, línea y ticket, y filtra por familia y ticket confirmado.
- Resolver bloquea primero la fila de la familia. Así dos respuestas de la misma casa se ejecutan una detrás de otra y no se crean productos duplicados. El bloqueo permite seguir guardando tickets.
- Se reutiliza el código que ya aplica coincidencias, para que alias y precios sigan las mismas reglas. Un nombre aprendido que apuntaba a otro producto pasa al elegido.
- La repetición se reconoce por el resultado guardado, sin clave de idempotencia.
- No cambia el esquema: `status` pasa de `pending` a `resolved`. No hay migración.

## Archivos

- Nuevos: `app/application/product_reviews.py`, `app/api/product_reviews.py`, `web/src/review.tsx`, `tests/test_product_reviews.py`, `docs/operations/product-reviews.md`.
- Modificados: `app/main.py`, `tests/test_postgres.py`, `web/src/main.tsx`, `web/src/mobile.tsx`, `web/src/style.css`, `web/public/sw.js`, `scripts/verify_mobile_ui.py`, capas `.spectra/`, versión 0.5.0 y nueva baseline.

## Verificación

pytest, PostgreSQL desechable, compilación web, recorrido de navegador, `spectra validate`, `verify_adoption.py` y `check_change.py`.

## Vuelta atrás

Revertir el PR. Los productos ya resueltos siguen siendo datos válidos para la versión anterior.
