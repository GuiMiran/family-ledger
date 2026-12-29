# Especificación: entrar en la app con un solo toque

**Creada**: 2026-12-29 · **Estado**: candidata, pendiente de revisión del responsable
**Origen**: el responsable quiere que su familia pruebe la app y pide «el acceso lo más fácil posible», porque usan pocas aplicaciones.
**Autorización**: petición directa del responsable para el acceso. El diseño concreto lo aprueba o cambia al revisar el PR.
**Base**: family-ledger `f764a56f45833a8db5825615df7995f302091f45`

## Problema

Hay un único enlace para toda la familia. No se puede quitar el acceso a una sola persona. La sesión vive en memoria: al recargar o cerrar la página hay que buscar otra vez el enlace.

## Contexto de dominio

- Se conservan: BR-007, BR-012, INV-004 a INV-008, AC-007, AC-008, AC-017.
- Cambian: BR-014 y OP-008. El enlace del operador sigue funcionando, pero ahora abre una sesión duradera de administración.
- Se añaden: US-012, BR-016, OP-010, OP-011 y AC-019.

## Historia 1 (P1): entrar

Como persona de la familia quiero tocar un enlace y estar dentro, sin contraseña, registro ni instalación.

1. **DADO** mi enlace personal, **CUANDO** lo toco, **ENTONCES** veo la app de mi familia.
2. **DADO** que ya entré, **CUANDO** recargo, cierro el navegador o abro la dirección general, **ENTONCES** sigo dentro.
3. **DADO** el mismo mensaje de WhatsApp, **CUANDO** vuelvo a tocar el enlace otro día o en otro móvil, **ENTONCES** entro igual.
4. **DADO** un enlace anulado, **CUANDO** lo toco, **ENTONCES** la app me dice en una frase que pida uno nuevo.

## Historia 2 (P1): invitar

Como responsable quiero dar y quitar el acceso de cada persona desde el móvil.

1. **CUANDO** escribo un nombre, **ENTONCES** obtengo un enlace para enviarlo por WhatsApp o copiarlo.
2. **CUANDO** miro la lista, **ENTONCES** veo quién ha entrado y cuándo fue la última vez.
3. **CUANDO** quito a alguien, **ENTONCES** su enlace y todas sus sesiones dejan de valer al momento, y las de los demás siguen.
4. **CUANDO** pido un enlace nuevo para alguien, **ENTONCES** el anterior y sus sesiones dejan de valer.

## Requisitos

- **FR-001** El servidor guarda solo el resumen SHA-256 de enlaces y sesiones. El enlace se muestra una vez, al crearlo.
- **FR-002** La sesión va en una cookie `HttpOnly`, `Secure` y `SameSite=Strict`. No se usa `localStorage` ni `sessionStorage`.
- **FR-003** La sesión dura 180 días desde el último uso y se renueva sola.
- **FR-004** Un enlace que nadie abre caduca a los 30 días. Una vez abierto, vale hasta que se anula.
- **FR-005** La familia sale siempre de la sesión o del token, nunca de un dato que envíe el cliente.
- **FR-006** Solo quien administra puede ver la lista, invitar, renovar o quitar. Otra familia recibe «no encontrado».
- **FR-007** Con cookie, toda petición que cambia datos exige una cabecera propia que otra web no puede enviar.
- **FR-008** El enlace del operador (`FAMILY_INVITE_*`) abre una sesión de administración. Cambiar ese enlace cierra las sesiones que abrió.
- **FR-009** Los tokens Bearer existentes siguen funcionando igual y no permiten administrar accesos.
- **FR-010** El rechazo es igual para un enlace falso, caducado o anulado.
- **FR-011** Cualquiera puede salir de su móvil desde su perfil.

## Decisión de seguridad

El enlace personal se puede reutilizar. Es lo que permite volver a entrar tocando el mismo mensaje, pero quien reciba ese mensaje reenviado también entra. Se compensa con enlaces por persona, fecha de último acceso, número de dispositivos y anulación inmediata. La alternativa, un enlace de un solo uso, obligaría a pedir otro al cambiar de móvil o borrar el navegador.

## Criterios de éxito

- **SC-001** Cada escenario tiene una prueba automática, también en PostgreSQL cuando hay concurrencia.
- **SC-002** Las pruebas existentes de acceso y aislamiento pasan sin cambiar sus comprobaciones.
- **SC-003** La puerta de calidad fijada pasa sin cambiarla.

## Fuera de alcance

Contraseñas, registro público, mostrar quién guardó cada ticket, permisos de solo lectura e invitar a otra casa desde la pantalla. Todas las personas invitadas ven los datos de la misma familia.
