# Especificación: propuestas de IA con privacidad y gasto controlados

**Creada**: 2026-12-29 · **Estado**: borrador, pendiente de revisión del responsable
**Origen**: revisión externa del PR 9. El coordinador del proyecto pidió esta corrección; no es una aprobación del responsable.
**Base**: family-ledger `78dfbab72b2ea1a6a59dc4846a5aa1a7732b9dc8` (0.5.0)
**Sustituye** a la fase con IA (US2, US3 y sus requisitos) de [702-product-recognition](../702-product-recognition/spec.md). La revisión manual ya está en [703](../703-manual-product-review/spec.md).

## Qué corrige

| Hallazgo de la revisión del PR 9 | Respuesta |
|---|---|
| Una línea puede contener datos privados | FR-003 a FR-006: filtro, vista previa y elección de la familia |
| La carrera, los reintentos y reabrir la pantalla burlan el límite de gasto | FR-010 a FR-014 |
| Las propuestas podían programarse sin permiso ni límite | FR-015 y orden obligatorio en [tasks.md](tasks.md) |
| Sin definir más de 60 líneas o textos largos | FR-007 |
| Falta probar dos pantallas a la vez | SC-003 |
| Un producto conocido en otra tienda no aparecía como candidato | FR-008 |
| 120 ejemplos son pocos | SC-001 y SC-002 |
| Retención de datos incompleta | FR-009 |

## Decisión del responsable que se conserva

A Claude solo puede salir texto de productos. No salen fotos, importes, tienda ni datos de la familia.

## Contexto de dominio

- Se conservan: US-011, BR-007, BR-013, BR-015, INV-003 a INV-008, POL-002, OP-009, AC-003, AC-007, AC-018.
- Cambian al programar: BR-003, porque la IA sale del guardado del ticket, y BR-004, porque ninguna propuesta se acepta sola. El umbral de 0,80 para coincidencias aproximadas no cambia.
- Identificadores previstos, que se añaden junto con el código: US-012, US-013, BR-016 a BR-018, INV-009, POL-005, AG-003, OP-010, OP-011 y AC-019 a AC-022. Reemplazan a los propuestos en la 702.

## Historias

### US-012 · Pedir ayuda a la IA (P1)

Como familia quiero que la app sugiera productos para las líneas desconocidas y confirmar con un toque.

1. **DADA** la IA activada, **CUANDO** abro los productos por reconocer, **ENTONCES** no sale ningún dato todavía.
2. **CUANDO** pulso «Pedir ayuda a la IA», **ENTONCES** veo los textos exactos que se enviarán, puedo quitar cualquiera y decido si enviarlos.
3. **DADA** una propuesta, **CUANDO** no la he confirmado, **ENTONCES** no cambian línea, nombres aprendidos, despensa ni precios.
4. **DADA** una línea ya consultada, **CUANDO** vuelvo a la pantalla, **ENTONCES** veo la misma propuesta o «no lo sé» sin pagar otra vez.
5. **DADA** una IA caída, lenta, sin saldo o con respuesta inválida, **ENTONCES** puedo seguir resolviendo a mano.

### US-013 · Decidir si se usa la IA (P1)

Como familia quiero activar y desactivar la IA sabiendo qué sale, a quién y cuánto se guarda.

1. **DADA** una familia que no ha elegido, **ENTONCES** no se hace ninguna llamada externa.
2. **CUANDO** la activo, **ENTONCES** antes leo qué datos salen, que los recibe Anthropic y sus límites de conservación.
3. **DADO** un cambio de proveedor o de tipo de datos enviados, **ENTONCES** el permiso anterior deja de valer y se vuelve a preguntar.
4. **CUANDO** la desactivo, **ENTONCES** no salen más datos, se borran las propuestas sin confirmar y se conserva lo confirmado. Lo ya enviado no se puede retirar, y la pantalla lo dice.

## Requisitos

### Privacidad

- **FR-001** Solo pueden salir: textos de línea aceptados por la familia, nombres de productos candidatos y códigos temporales sin significado fuera de la consulta.
- **FR-002** Nunca salen: fotos, texto completo del ticket, importes, cantidades, fechas, tienda, forma de pago, número de factura, nombre o identificador de la familia ni identificadores de la base de datos. Tampoco se envía un identificador de usuario al proveedor.
- **FR-003** Un filtro del servidor excluye todo texto que contenga correo, dirección web, teléfono, matrícula, documento de identidad, IBAN, cinco o más cifras seguidas aunque lleven separadores, o palabras como cliente, socio, titular, tarjeta, factura o dirección. Se aplica a líneas y a nombres de productos.
- **FR-004** Un texto dudoso se excluye entero. No se recorta ni se tacha, porque un resto puede seguir identificando. La línea queda para revisión manual.
- **FR-005** El filtro no reconoce todos los nombres de persona. Por eso la familia ve los textos y los nombres de productos que saldrán en cada consulta, y puede quitar los que quiera. El filtro no sustituye esa vista.
- **FR-006** Se envía exactamente lo mostrado. Si algo cambió entre la vista y el envío, no se envía y se vuelve a mostrar.
- **FR-007** Cada consulta admite 40 dudas distintas, de hasta 120 caracteres. Las restantes esperan a otra consulta que la familia decide. Un texto más largo no se recorta: se resuelve a mano.
- **FR-008** Los candidatos salen del catálogo compartido y del propio, y se buscan con los nombres aprendidos por la familia en cualquier tienda. Solo sale el nombre del producto, con un máximo de 8 por línea. Nunca se dice en qué tienda se aprendió.
- **FR-009** Solo se usan modelos cuyo contenido no se conserva por defecto y sin funciones que lo guarden, como lotes o archivos. Antes de activar se comprueba en la cuenta real. El aviso a la familia dice que Anthropic puede conservar hasta 2 años el contenido marcado por sus sistemas de seguridad.

### Gasto

- **FR-010** Hay dos límites mensuales, por familia y para todo el servicio. Sin los dos configurados, la IA queda apagada.
- **FR-011** Antes de cada envío se reserva el coste máximo posible en una sola operación que comprueba y descuenta a la vez. Dos familias o pantallas simultáneas no pueden superar ningún límite.
- **FR-012** Cada intento reserva por separado. No hay reintentos automáticos, tampoco los de la biblioteca del proveedor. La familia puede reintentar, hasta 3 veces por duda.
- **FR-013** La reserva solo se reduce cuando el proveedor informa del uso real. Si hubo corte, espera agotada o reinicio, cuenta la reserva completa y no caduca.
- **FR-014** Una familia tiene como máximo una consulta en curso. Una duda con resultado no se vuelve a consultar.
- **FR-015** El adaptador de Claude solo puede usarse con permiso vigente, textos aprobados y una reserva confirmada. Sin las tres cosas no existe un camino para llamarlo.

### Funcionamiento

- **FR-016** La IA no confirma, no crea productos y no aprende nombres. Se elimina la aceptación automática del guardado del ticket.
- **FR-017** La llamada ocurre fuera de cualquier transacción y nunca al guardar un ticket.
- **FR-018** El servidor rechaza la respuesta completa si trae códigos desconocidos, repetidos o nombres no válidos. Los textos son datos: una instrucción escrita en un ticket no concede ninguna acción.
- **FR-019** Se registran modelo, tokens, coste, duración y resultado. Nunca textos, nombres ni respuesta, tampoco en los registros de errores.
- **FR-020** El proveedor queda detrás de una interfaz propia para poder sustituirlo.

## Criterios de éxito

- **SC-001** Con al menos 400 líneas sintéticas con respuesta conocida y 80 sin ella, etiquetadas antes de la prueba y no usadas para ajustar nada, aciertan al menos el 90 % de las propuestas y el extremo inferior del intervalo del 95 % llega al 85 %. Se miden aparte las propuestas dadas a líneas sin respuesta.
- **SC-002** En las líneas con respuesta propone algo en al menos el 60 %. También se publica en cuántas estaba el producto correcto entre los candidatos.
- **SC-003** En PostgreSQL, varias familias y pantallas simultáneas nunca superan un límite, y dos envíos iguales producen una sola llamada.
- **SC-004** Una prueba captura la petición completa y comprueba que solo contiene campos permitidos. Un conjunto de textos sintéticos con datos personales comprueba el filtro y publica también lo que no detecta.
- **SC-005** El coste medio medido por consulta no supera 0,05 $.
- **SC-006** Con la IA apagada o caída, siguen pasando todas las pruebas de guardado y revisión manual.

## Decisiones pendientes del responsable

1. Valores de SC-001, SC-002 y SC-005.
2. Límites mensuales. Propuesta: 1 $ por familia y 5 $ para todo el servicio.
3. Mostrar los textos antes de **cada** envío (FR-005). Añade un toque y es la única protección contra datos que el filtro no reconoce.

## Fuera de alcance

Código, lectura de fotos con IA, resúmenes, menús, deshacer respuestas y despliegue.

## Riesgo que queda

La familia puede aprobar por descuido un texto con un dato personal que el filtro no reconoció. El conjunto sintético tampoco demuestra el acierto con tickets reales.
