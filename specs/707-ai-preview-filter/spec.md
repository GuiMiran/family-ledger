# Especificación: filtro de datos personales y vista previa de la IA

**Creada**: 2026-12-29 · **Estado**: candidata, pendiente de revisión del responsable
**Origen**: fase 2 de [704-ai-proposal-privacy-budget](../704-ai-proposal-privacy-budget/spec.md), fusionada por el responsable en el PR 11.
**Autorización**: el coordinador del proyecto pidió programarla sin conectar Claude, sin gastar y sin publicar en producción. No es una aprobación del responsable, que puede cambiarla o descartarla.
**Base**: family-ledger `7507f837964bf3a6bdf3a637795dca72a68fa136` (0.7.0); después se unió `a36b390825d76b155c72b61051af9b89bfbd2023` (0.9.0, casas por familia), por lo que esta versión pasó de 0.8.0 a 0.10.0

## Alcance

La familia puede ver qué textos saldrían hacia la IA y quitar los que quiera. Esta versión no los envía: no hay proveedor, ruta de envío ni botón de enviar.

## Contexto de dominio

- Se conservan: BR-004, BR-007, BR-015, BR-017, BR-018, INV-003 a INV-009, OP-009, OP-012.
- Se añaden: US-014, BR-019, INV-010, OP-013 y AC-022. US-014 es la historia que la 704 llamaba US-012, número ya ocupado por la 705.

## Historia (P1): ver qué saldría

1. **DADA** una familia sin permiso vigente o una versión sin proveedor, **ENTONCES** la pantalla no ofrece ayuda de la IA y la ruta la rechaza.
2. **DADA** la IA activada, **CUANDO** pido ayuda, **ENTONCES** veo los textos y los nombres de productos exactos que saldrían, y cuáles se quedan en casa y por qué.
3. **CUANDO** quito un texto o un nombre, **ENTONCES** deja de contar entre lo que saldría. Un nombre que solo servía a textos quitados tampoco saldría.
4. **DADO** un cambio en los datos después de verlos, **ENTONCES** lo aprobado deja de valer y hay que verlo otra vez.

## Requisitos

- **FR-001** El servidor excluye todo texto con correo, dirección web, matrícula, IBAN, importe en euros, cinco o más cifras seguidas aunque lleven separadores, o palabras como cliente, socio, titular, tarjeta, factura o dirección. Las cinco cifras cubren teléfonos y documentos de identidad.
- **FR-002** Un texto dudoso se excluye entero, sin recortar ni tachar. También si contiene caracteres invisibles. Se prefiere perder un producto legítimo a dejar salir un dato personal.
- **FR-003** El mismo filtro se aplica a los nombres de productos. Uno excluido no se ofrece como candidato.
- **FR-004** Máximo 40 textos distintos por consulta, de hasta 120 caracteres. Los demás esperan; un texto más largo se resuelve a mano. El mismo texto en dos tiendas cuenta una vez, porque la tienda no sale.
- **FR-005** Máximo 8 candidatos por texto, del catálogo compartido y del propio, y solo si se parecen. Se buscan también con los nombres aprendidos por la familia en cualquier tienda, pero solo saldría el nombre del producto. Un texto sin candidatos también puede consultarse.
- **FR-006** Solo entran dudas pendientes de tickets confirmados de la familia y sin propuesta guardada.
- **FR-007** La vista lleva una huella de su contenido. Aprobar exige esa huella y vuelve a calcular la vista: si no coincide, no se aprueba nada.
- **FR-008** Pedir la vista no escribe en la base de datos, no reserva gasto y no registra textos.

## Criterios de éxito

- **SC-001** Cada requisito tiene una prueba automática.
- **SC-002** Un conjunto sintético prueba textos personales, productos legítimos parecidos y casos que el filtro **no** detecta. La guía publica los tres recuentos.
- **SC-003** Las pruebas existentes pasan sin cambiar sus comprobaciones.

## Fuera de alcance

Envío, conexión con Claude, reserva de gasto desde una ruta, propuestas guardadas, intentos por duda, medición del acierto de los candidatos y despliegue en producción.

## Riesgo que queda

El filtro no reconoce nombres de persona ni todas las direcciones. La protección restante es que la familia lea la vista antes de cada envío.
