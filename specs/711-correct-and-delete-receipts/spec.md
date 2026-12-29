# Especificación: corregir, apuntar y borrar tickets

**Creada**: 2026-12-29 · **Estado**: candidata, pendiente de revisión del responsable
**Origen**: prueba alfa de la 0.12.0 con cinco familias inventadas, pedida por el responsable antes de invitar a su familia.
**Autorización**: la coordinación del proyecto pidió preparar el cambio en un PR. El responsable aún no lo ha aprobado; lo aprueba o cambia al revisarlo.
**Base**: family-ledger `5b859dc6689d442c1ad6a69fefd5c7a2f223e6b2`

## Problema

En la prueba, 12 de 15 tickets inventados se rechazaron enteros porque la lectura falló en uno o pocos importes. Con el texto perfecto, los 15 se leían bien. Los tickets eran imágenes generadas: no mide la tasa con fotos reales. Además:

- Solo se leen tres cadenas. Con cualquier otra tienda la app pide otra foto, que tampoco servirá.
- El mismo ticket guardado dos veces suma dos veces y no se puede borrar.

## Contexto de dominio

- Se conservan: INV-002, INV-004, INV-005, BR-007, BR-008 y BR-009. El servidor sigue sin confirmar un ticket que no cuadra.
- Cambian US-010, BR-013, OP-007 y AC-016: una lectura que no cuadra es un borrador para corregir, no un rechazo.
- Nuevos: US-017, BR-022, OP-017, OP-018, AC-026 y AC-027.

## Historias (P1)

1. **CUANDO** un importe se lee mal, **ENTONCES** la persona ve el ticket con lo leído y lo que no se pudo leer, corrige solo eso y guarda.
2. **CUANDO** la suma no coincide con el total, **ENTONCES** la app dice cuánto falta o sobra y no deja guardar hasta que cuadre.
3. **CUANDO** el ticket es de otra tienda, **ENTONCES** la app propone lo que ha podido leer o deja apuntarlo a mano.
4. **CUANDO** ya hay un ticket con la misma fecha y el mismo total, **ENTONCES** la app avisa antes de guardar y la persona decide.
5. **CUANDO** alguien de la casa borra un ticket, **ENTONCES** deja de contar en gastos, despensa, dudas y precios propios.

## Requisitos

- **FR-001** La extracción devuelve un borrador cuando hay productos, aunque el total no cuadre, y marca el total como pendiente. No escribe nada.
- **FR-002** La extracción devuelve aparte las líneas que parecen productos y no se pudieron leer, sin inventar su importe.
- **FR-003** Una tienda sin formato propio usa una lectura genérica de «texto e importe». Todas sus líneas quedan marcadas para revisar y nunca se confirman sin que la persona guarde el borrador.
- **FR-004** En la pantalla se editan tienda, fecha, total, descuentos y cada producto; se añaden y quitan productos.
- **FR-005** El guardado conserva la validación del servidor: importes, cuadre, idempotencia y familia de la sesión.
- **FR-006** El aviso de repetido mira solo la familia de la sesión. Es un aviso: no impide guardar dos compras iguales de verdad.
- **FR-007** Borrar pide confirmación, es definitivo y ocurre en una transacción. Solo afecta a la familia de la sesión; un ticket ajeno responde como inexistente.
- **FR-008** Los nombres de productos ya aprendidos se conservan al borrar.
- **FR-009** Sin cambios de esquema de base de datos.
- **FR-010** Inicio permite ver los 100 tickets más recientes, no solo cinco, para poder encontrar el que se quiere borrar.

## Criterios de éxito

- **SC-001** Cada requisito tiene prueba automática; el borrado simultáneo se prueba en PostgreSQL y el recorrido completo con servidor y navegador reales.
- **SC-002** Los 15 tickets inventados de la prueba alfa llegan a un borrador que se puede corregir y guardar.

## Fuera de alcance

Mejorar el lector de fotos, editar un ticket ya guardado, recuperar uno borrado y guardar el nombre de una tienda que no esté en la lista.
