# Acceso de la familia (0.6.0)

Contrato: [specs/705-family-access](../../specs/705-family-access/spec.md).

## Uso
1. Quien administra abre el enlace del operador y entra en su perfil, arriba a la derecha.
2. Escribe un nombre, pulsa «Crear su enlace» y lo envía por WhatsApp. El enlace se muestra una sola vez.
3. La persona lo toca y queda dentro. Puede volver a tocar el mismo mensaje siempre, también en otro móvil.
4. «Quitar» anula su enlace y cierra todos sus dispositivos al momento. «Nuevo enlace» hace lo mismo y crea otro.

Un enlace sin abrir caduca a los 30 días. Una sesión se cierra tras 180 días sin uso.

## Antes de publicar en producción
- El enlace del operador (`FAMILY_INVITE_SHA256`, `FAMILY_INVITE_EXPIRES_AT`, `FAMILY_BOOTSTRAP_ID`) da administración. Si se ha compartido con alguien, cámbialo antes de publicar. Cambiarlo cierra las sesiones que abrió, pero no las de las personas invitadas.
- `init-db` añade las tablas `family_members` y `access_sessions` sin tocar las demás. Integración y producción lo ejecutan antes de cada despliegue.

## Límites
- Quien reciba el enlace de otra persona puede entrar con él. El perfil muestra cuántos dispositivos usa cada una y cuándo fue la última vez.
- Todas las personas ven y modifican los datos de la misma casa. Para otra casa hace falta crear otra familia.
- No se registra quién guardó cada ticket.
- El límite de intentos fallidos es por proceso, como en 0.4.1.
- La cookie exige HTTPS. En local funciona con Chrome en `localhost`; Safari puede rechazarla.
- Los tokens emitidos con `app.admin token` y el token de ocho horas del enlace del operador no se pueden anular antes de caducar.

Vuelta atrás: 0.5.0 ignora las tablas nuevas y solo acepta el enlace del operador. Las compras no cambian.
