# 05 · Contratos de operación
- OP-001 MUST · Interpretar: PRE texto disponible; POST ticket estructurado con líneas, confianza y campos pendientes; ERROR formato desconocido produce revisión del supermercado. US-001; AC-001 y AC-002.
- OP-002 MUST · Guardar internamente: PRE sesión y familia suministradas por el llamador; POST ticket, líneas y revisiones añadidos a la sesión; el llamador controla commit/rollback. No promete aislamiento ni idempotencia. US-002; AC-003.
- OP-003 SHOULD · Conservar transcripción: PRE fuente aportada y totales legibles; POST registro privado con fecha pendiente si no se ve; nunca transacción particular versionada en público; no invoca una BD ni confirma existencias. US-004; AC-005.
- OP-004 MUST · Confirmar desde aplicación: PRE usuario autenticado y ticket revisado; POST persistencia y confirmación trazable. Implementado en API 0.2.0: Bearer firmado, familia del token, clave idempotente y transacción con proyección inline. El llamador resuelve campos pendientes antes de confirmar. US-003; AC-004.

- OP-005 MUST · Comparar compras: PRE familia autenticada y provisionada, perfil válido; POST ofertas por grupo y cobertura explícita. Actualización usa fuentes configuradas por operador; consulta usa snapshot propio; asesor registra plan sin compra. AC-011 AC-012 AC-013.

- OP-006 MUST · Configurar perfil: PRE familia autenticada; POST GET devuelve su perfil persistido o alta vacía, PUT valida zona y conserva sus propias preferencias; ERROR recogida/asesor sin configuración completa se rechazan antes de contactar fuentes. US-008; AC-014.

- OP-007 MUST · Extraer foto: PRE familia autenticada/provisionada e imagen JPEG/PNG/WebP válida; POST borrador, aunque no cuadre, con las líneas no leídas aparte, o error sanitizado; sin escritura en BD. AC-016 y AC-026.

- OP-008 MUST · Abrir invitación: PRE secreto válido vigente y familia provisionada; POST JWT de ocho horas y sesión de administración en cookie HttpOnly, sin escribir compras ni guardar secretos legibles por la página; ERROR rechazo uniforme, límite local de intentos y fallo cerrado sin configuración. AC-017.

- OP-009 MUST · Resolver producto: PRE familia autenticada, duda propia pendiente de un ticket confirmado y producto visible o nombre nuevo; POST línea, nombre aprendido, despensa, historial y dudas repetidas cambian en una transacción; repetir la misma respuesta no duplica; ERROR 404 si es ajena o inexistente y 409 si ya se respondió otra cosa. US-011; AC-018.

- OP-010 MUST · Mantener sesión: PRE cookie válida de una persona no anulada; POST identidad y cookie renovada; salir cierra solo ese dispositivo; ERROR 401. Con cookie, los cambios exigen la cabecera de la app o reciben 403. AC-019.
- OP-011 MUST · Gestionar accesos: PRE sesión de administración; POST listar, invitar, renovar enlace o quitar, con efecto inmediato en enlaces y sesiones; ERROR 403 sin administración, 404 si la persona es de otra familia y 409 al superar 20 personas o cambiar el acceso de administración. AC-019.

- OP-012 MUST · Permiso de IA: PRE familia autenticada; POST consulta o cambio del permiso y uso del mes, sin contactar con ningún proveedor; ERROR 403 al activar sin sesión de administración y 409 si la IA no está disponible o el aviso no es el vigente. US-013; AC-020.

- OP-013 MUST · Vista previa de la IA: PRE familia autenticada con permiso vigente; POST textos, nombres, exclusiones con motivo y huella, sin escribir, reservar, registrar ni enviar nada; ERROR 409 si la IA está apagada o no disponible. US-014; AC-022.

- OP-014 MUST · Gestionar beta y casas: PRE sesión del operador; POST crear, cambiar o apagar el enlace de beta, listar casas, renovar el enlace de quien la lleva o cerrar todos sus accesos a la vez; ERROR 403 sin sesión del operador y 404 si no es una casa creada así. US-015; AC-023.

- OP-015 MUST · Crear mi casa: PRE enlace de beta vigente y dispositivo sin sesión; POST casa, persona, sesión y enlace personal en una transacción; quien la lleva puede pedir después otro enlace personal sin cerrar sus dispositivos; ERROR 401 con enlace no vigente, 409 si ya hay sesión o 20 casas, 422 si faltan nombres y 429 por exceso de intentos. US-015; AC-024.

- OP-017 MUST · Avisar de repetidos: PRE familia autenticada, fecha y total; POST tickets propios con ambos iguales, sin escribir; ERROR 401 o 403. US-017; AC-027.

- OP-018 MUST · Borrar ticket: PRE familia autenticada y ticket propio; POST ticket y todo lo derivado eliminados en una transacción, o nada; ERROR 404 si no existe o es de otra familia. US-017; AC-027.

- OP-016 MUST · Enviar a la IA: PRE familia autenticada, clave propia instalada, servicio encendido, permiso vigente, contenido idéntico al mostrado y coste máximo reservado; POST una sola llamada sin reintentos, gasto liquidado y propuestas guardadas sin confirmar nada; ERROR 409 si está apagada, vacía o ha cambiado, 422 si no es válida o es demasiado grande, 423 si hay otra en curso, 429 si no cabe en el límite, 502 sin respuesta útil y 503 en pausa. US-016; AC-025.
