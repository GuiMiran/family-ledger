# Acceso de la familia (0.6.0 a 0.11.0)

Contratos: [specs/705-family-access](../../specs/705-family-access/spec.md), [specs/708-family-homes](../../specs/708-family-homes/spec.md) y [specs/709-self-registered-homes](../../specs/709-self-registered-homes/spec.md).

## Uso
1. Quien administra abre el enlace del operador y entra en su perfil, arriba a la derecha.
2. Escribe un nombre, pulsa «Crear su enlace» y lo envía por WhatsApp. El enlace se muestra una sola vez.
3. La persona lo toca y queda dentro. Puede volver a tocar el mismo mensaje siempre, también en otro móvil.
4. «Quitar» anula su enlace y cierra todos sus dispositivos al momento. «Nuevo enlace» hace lo mismo y crea otro.

Un enlace sin abrir caduca a los 30 días. Una sesión se cierra tras 180 días sin uso.

## Beta: que cada familia cree su casa
1. Con el enlace del operador, en el perfil, baja a «Beta» y pulsa «Crear enlace de la beta».
2. Envía el mismo enlace a todos. Caduca a los 30 días.
3. Cada persona lo abre, escribe su nombre y el de su casa, y entra. Está vacía. Debe guardar su enlace personal para volver a entrar o usar otro móvil.
4. Después invita a los suyos desde su perfil.

«Cambiar enlace» y «Apagar enlace» impiden crear más casas con el anterior; las creadas siguen igual. En la lista, «Quitar» deja sin acceso a toda una casa y borra a las personas invitadas; las compras se conservan. «Nuevo enlace» da otro enlace personal a quien la lleva, por si perdió el suyo.

Quien reciba el enlace de beta reenviado puede crear una casa vacía, nunca ver otra. Hay un máximo de 20 casas, y las cerradas también cuentan.

En la app, el operador no ve las compras ni las personas de otras casas. Quien tenga acceso al servidor o a la base de datos sí puede leerlas.

## Antes de publicar en producción
- El enlace del operador (`FAMILY_INVITE_SHA256`, `FAMILY_INVITE_EXPIRES_AT`, `FAMILY_BOOTSTRAP_ID`) da administración. Si se ha compartido con alguien, cámbialo antes de publicar. Cambiarlo cierra las sesiones que abrió, pero no las de las personas invitadas.
- `init-db` añade las tablas `family_members` y `access_sessions` sin tocar las demás, desde 0.9.0 `family_homes` y desde 0.11.0 `signup_links`. Integración y producción lo ejecutan antes de cada despliegue.

## Límites
- Quien reciba el enlace de otra persona puede entrar con él. El perfil muestra cuántos dispositivos usa cada una y cuándo fue la última vez.
- Todas las personas de una casa ven y modifican los mismos datos. Una persona no puede cambiar de casa ni unir dos.
- La app no borra casas. Para eliminar sus datos hay que hacerlo en la base de datos.
- No se registra quién guardó cada ticket.
- El límite de intentos fallidos es por proceso, como en 0.4.1.
- La cookie exige HTTPS. En local funciona con Chrome en `localhost`; Safari puede rechazarla.
- Los tokens emitidos con `app.admin token` y el token de ocho horas del enlace del operador no se pueden anular antes de caducar.

Vuelta atrás: 0.5.0 ignora las tablas nuevas y solo acepta el enlace del operador. Las compras no cambian.

De 0.9.0 a una versión anterior: las casas y sus datos se conservan, pero quien las lleva no puede invitar hasta volver a 0.9.0.
