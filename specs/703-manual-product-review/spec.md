# Especificación: resolver a mano los productos sin reconocer

**Creada**: 2026-12-29 · **Estado**: candidata, pendiente de revisión del responsable
**Origen**: historia US1 de [702-product-recognition](../702-product-recognition/spec.md), fusionada por el responsable en el PR 9.
**Autorización**: el coordinador del proyecto pidió construirla en un PR revisable. No consta una aprobación expresa del responsable para el código; la da o la niega al revisar y fusionar.
**Base**: family-ledger `36c0ce5595ecfd01b290545a349e1de017f1dc4d`

## Problema

Las líneas que la normalización no reconoce se guardan en `normalization_reviews`, pero nadie puede resolverlas. Quedan fuera del historial de precios y la misma duda se repite en cada compra.

## Contexto de dominio

- Se conservan: US-002, BR-003, BR-004, BR-007, BR-013, INV-003 a INV-006, POL-002, AC-003, AC-007.
- Se añaden: US-011, BR-015, OP-009 y AC-018.
- Este cambio no usa IA. BR-004 no se toca aquí; su cambio pertenece a la fase de propuestas.

## Historia (P1)

Como familia quiero decir qué producto es una línea desconocida para no volver a responderlo.

1. **DADA** una línea pendiente de un ticket confirmado, **CUANDO** elijo un producto existente, **ENTONCES** línea, despensa e historial de precios apuntan a él y el nombre queda aprendido para mi familia y esa tienda.
2. **DADA** la misma línea, **CUANDO** creo un producto, **ENTONCES** pertenece solo a mi familia. Si ya veo uno con ese nombre, se usa ese.
3. **DADO** el mismo texto pendiente varias veces en la misma tienda, **CUANDO** lo resuelvo, **ENTONCES** se resuelven todas sus apariciones confirmadas.
4. **DADA** una línea resuelta, **CUANDO** repito la misma respuesta, **ENTONCES** no se duplica nada; una respuesta distinta produce un conflicto.
5. **DADA** la siguiente compra con ese texto en esa tienda, **CUANDO** se guarda, **ENTONCES** se reconoce sin preguntar.

### Casos límite

- Dos familias: líneas y productos ajenos responden «no encontrado» y no se modifican.
- Ticket pendiente: sus líneas no se muestran ni se resuelven, porque confirmarlo las sustituye.
- Sin precio por unidad: se aprende el nombre y no se crea precio.
- Tienda sin identificar: se agrupa y se aprende sin tienda, y ese nombre nunca se aplica a una tienda identificada.
- Primer ticket de Makro, Lidl o Mercadona: se registra la cadena, porque hoy nada la crea y todas las tiendas se mezclarían.
- Mismo texto con otras mayúsculas: es la misma duda.
- Un ticket simultáneo aprende otra suposición para ese texto: prevalece la respuesta de la familia.
- Dos respuestas simultáneas distintas: gana una y la otra recibe conflicto.

## Requisitos

- **FR-001** Listar las dudas propias agrupadas por texto y tienda, con el número de apariciones.
- **FR-002** Buscar productos del catálogo compartido o propio, sin distinguir acentos ni mayúsculas.
- **FR-003** Resolver actualiza línea, nombre aprendido, despensa, historial y revisión en una sola transacción.
- **FR-004** La familia sale siempre del token. El servidor vuelve a comprobar la propiedad al resolver.
- **FR-005** Una petición indica un producto existente o uno nuevo, nunca ambos.
- **FR-006** La app muestra cuántas dudas hay, permite resolverlas en el móvil y conserva lo escrito si falla la red.
- **FR-007** No se llama a ningún servicio externo.

- **FR-008** Una respuesta vale solo para su tienda. Las cadenas con lector propio se registran al guardar su primer ticket.

## Criterios de éxito

- **SC-001** Cada escenario y caso límite tiene una prueba automática, y la concurrencia se prueba en PostgreSQL.
- **SC-002** Las pruebas existentes siguen pasando sin modificar sus comprobaciones.

## Fuera de alcance

Propuestas de IA, deshacer o corregir una respuesta, descartar líneas que no son productos, editar el catálogo y despliegue.
