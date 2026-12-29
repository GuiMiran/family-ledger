# Especificación: propuestas de Claude, conexión apagada

**Creada**: 2026-12-29 · **Estado**: candidata, pendiente de revisión del responsable
**Origen**: fase 3 de [704-ai-proposal-privacy-budget](../704-ai-proposal-privacy-budget/spec.md), fusionada por el responsable en el PR 11.
**Autorización**: el coordinador del proyecto pidió programarla apagada, sin clave, sin envíos y sin gasto. No es una aprobación del responsable. Encenderla, añadir una clave o gastar es decisión suya.
**Base**: family-ledger `5b859dc` (0.12.0)

## Alcance

Se programa el camino completo: la familia envía los textos que ha visto, Claude propone un producto y la familia confirma. Sin clave no hay proveedor y la app no muestra nada de esto. Durante el desarrollo no se ha hecho ninguna llamada real.

## Contexto de dominio

- Se conservan: BR-007, BR-015, BR-017 a BR-019, INV-003 a INV-010, POL-002, OP-009, OP-012, OP-013.
- Cambian: BR-003, porque la IA sale del guardado del ticket, y BR-004, porque ninguna propuesta se acepta sola. El umbral de 0,80 no cambia.
- Se añaden: US-016, BR-021, INV-011, POL-005, AG-003, OP-016 y AC-025. OP-015 y AC-024 son de otros contratos.

## Historia (P1): recibir una propuesta y confirmarla

1. **DADA** la vista previa, **CUANDO** pulso enviar, **ENTONCES** salen solo los textos y nombres que he dejado marcados.
2. **DADA** una propuesta, **CUANDO** abro el producto por reconocer, **ENTONCES** la veo y puedo aceptarla con un toque o responder otra cosa. Hasta entonces no cambia nada.
3. **DADA** una duda con propuesta o con «no lo sabe», **CUANDO** vuelvo, **ENTONCES** la veo sin pagar otra vez.
4. **DADA** una IA caída, lenta, sin saldo o con respuesta inválida, **ENTONCES** se me dice y sigo resolviendo a mano.

## Requisitos

- **FR-001** Tres cierres, todos apagados al publicar: clave propia de esta función, interruptor del operador y permiso vigente de la familia. La clave genérica de Anthropic del entorno no sirve.
- **FR-002** La petición contiene solo textos aprobados, nombres de candidatos y códigos temporales, más instrucciones fijas. No lleva identificadores, tienda, familia, importes ni fechas, y el esquema de salida no contiene textos.
- **FR-003** Una sola función llama al proveedor. Antes exige, en una transacción ya confirmada: permiso vigente, contenido idéntico al mostrado y reserva del coste máximo.
- **FR-004** La llamada ocurre sin transacción abierta, sin reintentos automáticos y con una espera máxima de 30 segundos.
- **FR-005** Una petición mayor que el tamaño con precio conocido se rechaza sin enviar. Cada duda admite 3 envíos sin resultado. Después se resuelve a mano. Una duda con resultado no se vuelve a enviar.
- **FR-006** Cada línea recibe un candidato de los suyos, un nombre nuevo o «no lo sabe». Una respuesta con códigos desconocidos, ajenos o repetidos, o con un nombre no válido, se rechaza entera. Un nombre nuevo pasa el mismo filtro de datos personales; si no lo pasa, esa línea queda como «no lo sabe».
- **FR-007** Una propuesta no cambia línea, nombres aprendidos, despensa ni precios. Confirmar usa la ruta de resolución existente.
- **FR-008** Si el permiso se retira durante la llamada, se cuenta el gasto y se descarta la respuesta.
- **FR-009** El gasto real sustituye a la reserva solo cuando el proveedor informa del uso, también si la respuesta no sirve. En otro caso cuenta entera.
- **FR-010** Un error de configuración o de saldo (400, 401, 402, 403 o 404) pausa los envíos una hora.
- **FR-011** No se registran textos, nombres, respuesta ni clave, tampoco con el registro detallado de la biblioteca.
- **FR-012** Guardar un ticket no usa IA. Se elimina la aceptación automática antigua y su cobertura se traslada.

## Criterios de éxito

- **SC-001** Cada requisito tiene una prueba automática. Las de la petición usan la biblioteca real con un transporte simulado, sin red.
- **SC-002** En PostgreSQL, dos envíos iguales simultáneos producen una sola llamada.
- **SC-003** Sin clave, la app se comporta como la 0.12.0.

## Fuera de alcance

Clave, activación, gasto, llamadas reales, medición de aciertos y elección final de modelo (fase 4 de la 704), y producción.

## Riesgo que queda

El acierto, el coste y la duración reales no se conocen hasta medirlos con permiso del responsable.
