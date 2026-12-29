# Especificación: reconocer productos con IA

> **Sustituida en parte**: la revisión manual se construyó en [703](../703-manual-product-review/spec.md) y la fase con IA se redefine en [704](../704-ai-proposal-privacy-budget/spec.md). No programar la IA a partir de este documento.

**Rama**: `claude/project-thread-hu21hm` · **Creada**: 2026-12-29 · **Estado**: borrador, pendiente de revisión del responsable
**Origen**: Guido pidió que Family Ledger use IA y eligió enviar a Claude «Solo texto de productos», sin fotos.
**Base**: family-ledger `560d3a2643d4c38d2ec14dac791776fbb02722b0`

## Problema

Las líneas que no coinciden con un nombre conocido se guardan en `normalization_reviews`, pero ninguna ruta ni pantalla permite resolverlas. Esos productos quedan fuera del historial de precios. El hueco para una IA existe (`AIProductProposer`), aunque la API nunca conecta una.

## Contexto de dominio

- Se conservan: US-002, BR-007, INV-003, INV-004, INV-005, INV-006, POL-002, AC-003, AC-007.
- Cambia BR-004: una propuesta de IA deja de aceptarse sola con confianza de 0,85. Siempre la confirma una persona. El umbral de 0,80 para coincidencias aproximadas no cambia.
- No cambian BR-013 ni INV-008: las fotos se siguen leyendo en el servidor y no salen de él.
- Identificadores propuestos: US-011, BR-015, BR-016, INV-009, POL-005, AG-003, OP-009, AC-018 a AC-021. Se añaden a las capas junto con el código, no antes.

## Historias y pruebas de aceptación

### US1 · Resolver a mano un producto sin reconocer (P1)

Como familia quiero decir qué producto es una línea desconocida para no volver a responderlo. Funciona sin IA y por eso va primero.

1. **DADA** una línea pendiente de un ticket confirmado, **CUANDO** elijo un producto existente, **ENTONCES** la línea, la despensa y el historial de precios apuntan a él y el nombre queda aprendido para mi familia y esa tienda.
2. **DADA** la misma línea, **CUANDO** creo un producto nuevo, **ENTONCES** pertenece solo a mi familia.
3. **DADA** una línea ya resuelta, **CUANDO** repito la misma respuesta, **ENTONCES** no se duplica nada; una respuesta distinta produce un conflicto.
4. **DADAS** dos familias, **CUANDO** una consulta o resuelve líneas o productos privados de la otra, **ENTONCES** recibe «no encontrado».

### US2 · Recibir propuestas de la IA (P2)

Como familia quiero que la app sugiera el producto para confirmar con un toque.

1. **DADA** la IA activada, **CUANDO** abro las líneas pendientes de un ticket confirmado, **ENTONCES** una sola consulta propone para cada línea un producto candidato, uno nuevo o «no lo sé».
2. **DADA** una propuesta, **CUANDO** todavía no la confirmo, **ENTONCES** no cambian línea, nombres aprendidos, despensa ni historial de precios.
3. **DADA** una IA caída, lenta, sin saldo o con respuesta inválida, **CUANDO** pido propuestas, **ENTONCES** el ticket sigue guardado y puedo resolver a mano.

### US3 · Decidir si se usa la IA (P2)

Como familia quiero activar y desactivar la IA sabiendo qué datos salen.

1. **DADA** una familia que no ha elegido, **CUANDO** usa la app, **ENTONCES** no se hace ninguna llamada externa.
2. **CUANDO** la activo, **ENTONCES** la pantalla explica antes que se envían textos de productos a Anthropic.
3. **CUANDO** la desactivo, **ENTONCES** no salen más datos y conservo lo que ya confirmé.

### Casos límite

- El texto de una línea contiene instrucciones para la IA: se trata como dato y no concede ninguna acción.
- La IA devuelve un candidato que no se le ofreció, una línea ajena o repetida: se descarta la respuesta completa.
- Dos pantallas piden propuestas a la vez: solo se paga una consulta.
- No hay productos en el catálogo: la IA puede proponer nombres nuevos.
- El ticket está pendiente: no se piden propuestas, porque al confirmarlo se sustituyen sus líneas.
- La línea carece de precio por unidad, o el ticket de fecha: se aprende el nombre sin añadir precio al historial.

## Requisitos

- **FR-001** La familia puede listar y resolver sus líneas pendientes sin tener la IA activada.
- **FR-002** Resolver una línea actualiza línea, nombre aprendido, despensa, historial de precios y revisión en una sola transacción.
- **FR-003** Solo pueden salir del servidor: la descripción de cada línea pendiente, el nombre de los productos candidatos y códigos temporales sin significado fuera de la consulta.
- **FR-004** Nunca salen: fotos, texto completo del ticket, importes, fechas, tienda, forma de pago, número de factura, nombre o identificador de la familia, ni identificadores de la base de datos.
- **FR-005** Los candidatos pertenecen al catálogo compartido o a la familia autenticada. El servidor vuelve a comprobarlo al confirmar.
- **FR-006** La IA no confirma, no crea productos y no aprende nombres. Se elimina la aceptación automática.
- **FR-007** Hacen falta dos permisos: el operador configura el servicio y la familia lo activa. Ambos están apagados por defecto.
- **FR-008** La llamada a la IA ocurre fuera de cualquier transacción de base de datos y nunca durante el guardado del ticket.
- **FR-009** Antes de llamar se reserva el coste máximo. Si se supera el límite mensual, no se llama. Si el coste real se desconoce, cuenta el reservado.
- **FR-010** Se registra modelo, tokens, coste, duración y resultado, sin textos de productos ni respuesta.
- **FR-011** La interfaz distingue siempre una propuesta de la IA de un dato confirmado.
- **FR-012** El proveedor queda detrás de una interfaz propia, para poder sustituir Claude por otro, incluido GUIDO IA.

## Criterios de éxito

- **SC-001** Con 120 líneas sintéticas etiquetadas antes de la prueba, al menos el 90 % de los productos que propone son correctos.
- **SC-002** En ese mismo conjunto, propone algo en al menos el 60 % de las líneas que tienen respuesta. Así no aprueba respondiendo siempre «no lo sé».
- **SC-003** Ninguna prueba muestra datos cruzados entre familias ni campos prohibidos en la petición saliente.
- **SC-004** Con la IA apagada o caída, todas las pruebas de guardado de tickets siguen pasando.
- **SC-005** El coste medio medido por ticket no supera 0,05 $.

SC-001, SC-002 y SC-005 son valores propuestos. El responsable los acepta o cambia al revisar esta especificación.

## Fuera de alcance

Lectura de fotos con IA, resúmenes de compra, menús, corrección de coincidencias aproximadas ya guardadas, aceptación automática y despliegue.

## Supuestos

- El texto de una línea de producto no identifica a la familia. Un ticket puede contener excepciones, por eso la familia recibe el aviso antes de activar la IA.
- Las pruebas públicas usan solo datos sintéticos.
