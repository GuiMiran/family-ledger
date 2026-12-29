# Productos por reconocer (0.5.0)

Contrato: [specs/703-manual-product-review](../../specs/703-manual-product-review/spec.md). Rutas: [OpenAPI](../../specs/703-manual-product-review/contracts/product-reviews.yaml).

Cuando un ticket confirmado tiene una línea que la app no reconoce, Inicio muestra «N productos por reconocer». La familia elige un producto o crea uno. No se usa IA ni se llama a ningún servicio externo.

## Qué cambia al responder

- Se resuelven todas las apariciones de ese texto en esa tienda, sin distinguir mayúsculas.
- Se actualizan la línea, la despensa y, si la línea tiene precio por unidad, el historial de precios.
- El nombre queda aprendido solo para esa familia y esa tienda.

## Tiendas

Makro, Lidl y Mercadona se añaden a la tabla `supermarkets` al guardar su primer ticket. Las demás quedan sin identificar y comparten un mismo grupo de nombres aprendidos, que nunca se aplica a una tienda identificada.

Los tickets guardados antes de 0.5.0 sin tienda siguen así. Su respuesta se aprende sin tienda, por lo que la app puede volver a preguntar una vez cuando llegue un ticket nuevo de Makro, Lidl o Mercadona.

## Límites

- Una respuesta no se puede deshacer ni corregir desde la app.
- Las líneas que no son productos, como una bolsa o un envase, no se pueden descartar.
- Los tickets pendientes de revisar no aparecen hasta que se confirman.

No hay migración de base de datos. Volver a 0.4.1 conserva los datos, pero esa versión aplica los nombres aprendidos sin tienda a todas las cadenas.
