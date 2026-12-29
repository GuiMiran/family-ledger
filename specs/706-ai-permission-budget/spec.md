# Especificación: permiso por familia y control de gasto de la IA

**Creada**: 2026-12-29 · **Estado**: candidata, pendiente de revisión del responsable
**Origen**: fase 1 de [704-ai-proposal-privacy-budget](../704-ai-proposal-privacy-budget/spec.md), fusionada por el responsable en el PR 11.
**Autorización**: el coordinador del proyecto pidió programarla con 1 $ por familia y 5 $ en total al mes. No es una aprobación del responsable, que puede cambiar los límites o descartar el PR.
**Base**: family-ledger `1855e29661c9dfe8358d154954c76a7e9cf2e296` (0.6.0)

## Alcance

Se construyen los dos controles que deben existir antes de conectar Claude. Esta versión no incluye ningún proveedor: no llama a nadie, no envía datos y no gasta.

## Contexto de dominio

- Se conservan: BR-004, BR-007, BR-015, BR-016, INV-003 a INV-008, OP-009, OP-011.
- Se añaden: US-013, BR-017, BR-018, INV-009, OP-012, AC-020 y AC-021. La 705 ocupó US-012, BR-016, OP-010, OP-011 y AC-019, así que los números previstos en la 704 para las fases siguientes se corren.

## Historia (P1): decidir si se usa la IA

1. **DADA** una versión sin proveedor o un servicio sin configurar, **ENTONCES** la app no ofrece la IA y nadie puede activarla.
2. **DADA** una familia que no ha elegido, **ENTONCES** la IA está apagada.
3. **CUANDO** quien administra la activa, **ENTONCES** antes lee qué sale, quién lo recibe, cuánto puede conservarlo y el límite mensual.
4. **CUANDO** cualquier persona de la familia la apaga, **ENTONCES** queda apagada para todos y se borran las propuestas sin confirmar. Lo confirmado se conserva.
5. **DADO** un aviso con otra versión, **ENTONCES** el permiso anterior deja de valer.

## Requisitos

- **FR-001** Tres condiciones a la vez: proveedor instalado, servicio encendido por el operador y permiso vigente de la familia. Todas empiezan apagadas.
- **FR-002** Solo una sesión de administración puede activar. Un token Bearer no puede. Apagar está al alcance de cualquier persona de la familia, porque protege sus datos.
- **FR-003** Activar exige indicar la versión del aviso leído. Si no es la vigente, se rechaza.
- **FR-004** Límites por mes natural en UTC: 1 $ por familia y 5 $ para todo el servicio. El operador puede cambiarlos. Un valor no válido apaga la IA; no se sustituye por otro.
- **FR-005** Antes de una consulta se reserva su coste máximo. Comprobar y descontar los dos límites es una sola operación: ninguna concurrencia puede superarlos.
- **FR-006** Una familia tiene como máximo una consulta en curso. A los 10 minutos deja de bloquear, pero su reserva sigue contando.
- **FR-007** La reserva solo baja cuando se conoce el uso real, una sola vez y en el mes en que se reservó. Un corte o resultado desconocido cuenta entero.
- **FR-008** El coste se calcula con enteros, en millonésimas de dólar, y se redondea hacia arriba. La lista de modelos es cerrada.
- **FR-009** Se guardan familia, modelo, estado, tokens y coste. Nunca textos ni respuestas.
- **FR-010** La familia ve cuánto se ha usado de su límite del mes.

## Cambio respecto a la 704

Su FR-010 dejaba la IA apagada si faltaban los límites. Aquí 1 $ y 5 $ son los valores iniciales, y el servicio sigue apagado hasta que el operador lo encienda.

## Criterios de éxito

- **SC-001** Cada requisito tiene una prueba automática. La concurrencia se prueba en PostgreSQL con varias familias al borde del límite.
- **SC-002** Las pruebas existentes pasan sin cambiar sus comprobaciones y la puerta de calidad fijada pasa sin cambiarla.
- **SC-003** Una base 0.6.0 con datos recibe las tablas nuevas sin perder ni cambiar filas.

## Fuera de alcance

Filtro de datos personales, vista previa, límite de intentos por duda, conexión con Claude, retirada de la aceptación automática de BR-004 y despliegue en producción.
