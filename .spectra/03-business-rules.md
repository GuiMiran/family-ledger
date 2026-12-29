# 03 · Reglas de negocio
- BR-001 MUST: En el formato Makro observado, los importes de línea son netos: suma de líneas menos descuentos netos debe reconciliarse con total pagado menos IVA. Fuente: parser Makro existente y tickets; no es una afirmación sobre todos los formatos Makro. AC-001.
- BR-002 MUST: Si falta fecha o total, el parser devuelve el campo pendiente para revisión; no inventa el dato. Fuente: parsers existentes. AC-002.
- BR-003 MUST: La normalización intenta coincidencia exacta, aproximada y finalmente revisión. Guardar un ticket no usa IA. Fuente: servicio de ingesta. AC-003.
- BR-004 MUST: El aprendizaje de alias aproximado requiere confianza mínima 0,80. Ninguna propuesta de IA se acepta sola, sea cual sea su confianza. Fuente: constantes del servicio existente y contrato 710. AC-003.
- BR-005 MUST: Un ejemplo público sintético no acredita una compra guardada en una base de datos operativa ni existencias actualizadas. Las transacciones reales permanecen privadas; AC-005.
- BR-006 SHOULD: Los tipos y bases fiscales se transcriben del ticket y se conserva el redondeo declarado por grupo. Fuente: contrato genérico de interpretación; AC-005.

- BR-007 MUST: La identidad familiar proviene de token firmado, con emisor, audiencia y caducidad; no del cuerpo. Catálogo global autorizado o propio y alias de propiedad compatible. Contrato de corrección 0.2.0; AC-008.
- BR-008 MUST: Misma clave/cuerpo/familia devuelve una compra; clave reutilizada con otro contenido produce conflicto. Claves de familias distintas son independientes. AC-009.
- BR-009 MUST: Campos requeridos y reconciliación se verifican en servidor; ausencia de fecha mantiene pendiente y sin proyección. Confirmación válida conserva el ID. AC-010.

- BR-010 MUST: Normalizar IVA incluido por kg/l/unidad, mínimos de compra y peso variable; cashback no reduce desembolso. Productos de distinto grupo, tamaño o variante no compiten. AC-011.
- BR-011 MUST: Precios sin prueba del CP solicitado son referencias; fecha futura, antigüedad excesiva, promoción caducada o requisito no cumplido impiden clasificar la oferta como elegible. AC-012.

- BR-012 MUST: Perfil nuevo sin CP, cesta ni tiendas; la familia los configura explícitamente. Recogida y asesor requieren configuración completa. Ejemplos sintéticos separados, nunca semillas productivas. AC-014.

- BR-013 MUST: El OCR local valida imagen, tamaño, resolución, concurrencia y tiempo; no conserva el original ni consulta un proveedor externo. Una lectura sin productos pide repetir la foto o apuntar a mano; una lectura parcial es un borrador con lo que falta marcado. No inventa importes ni confirma por su cuenta. AC-016 y AC-026.

- BR-014 MUST: Invitación operativa de alta entropía, hash y caducidad configurados; intercambio privado POST por JWT acotado a la familia preexistente. Sin registro público, salvo crear una casa nueva con el enlace de beta vigente, ni familia elegida por el cliente. Desde 0.6.0 abre además una sesión de administración, que se cierra al cambiar la invitación. AC-017.

- BR-015 MUST: La respuesta manual de una familia vale para ese texto y esa tienda, sustituye a cualquier suposición anterior y solo afecta a sus compras confirmadas. Un nombre aprendido sin tienda identificada no se aplica a tiendas identificadas. Makro, Lidl y Mercadona se registran al guardar su primer ticket. AC-018.

- BR-016 MUST: Cada persona tiene un enlace propio, reutilizable y anulable de inmediato junto con sus sesiones. Sin abrir caduca a los 30 días. La sesión caduca tras 180 días sin uso. Solo se guardan resúmenes SHA-256. Solo la sesión de quien administra esa casa gestiona accesos, y solo los de su familia. AC-019.

- BR-017 MUST: La IA exige a la vez proveedor instalado, servicio encendido por el operador y permiso vigente de la familia; todo empieza apagado. Solo la sesión de quien administra esa casa activa, con la versión vigente del aviso. Cualquier persona de la familia puede apagarla, y al hacerlo se borran las propuestas sin confirmar. AC-020.

- BR-018 MUST: Límites por mes natural UTC, por familia y para todo el servicio; iniciales de 1 $ y 5 $. Se reserva el coste máximo antes de cada consulta y solo baja al conocer el uso real. Un resultado desconocido cuenta entero. Un límite no válido apaga la IA. AC-021.

- BR-019 MUST: Solo puede salir hacia la IA el texto de una duda propia, confirmada y sin propuesta, y hasta 8 nombres de productos visibles parecidos. Un texto o nombre con posibles datos personales, o de más de 120 caracteres, se excluye entero. Máximo 40 textos por consulta. AC-022.

- BR-020 MUST: Solo el enlace de beta vigente permite crear casas, hasta 20 en total. Lo crea, cambia o apaga la sesión del operador, caduca a los 30 días y no abre ninguna casa existente. Cada casa es una familia nueva y vacía, administrada por quien la crea, que solo gestiona los accesos de esa casa. El operador ve el nombre de la casa, quién la lleva y su último acceso, nunca compras ni personas invitadas. Cerrar una casa conserva sus datos. AC-023 y AC-024.

- BR-022 MUST: Un ticket no se guarda como confirmado si productos, descuentos y total no cuadran; quien revisa corrige los datos. Una tienda sin formato propio se lee de forma genérica y todas sus líneas quedan por revisar. Un ticket con la misma fecha y total que otro de la casa se avisa, sin impedirlo. Cualquier persona de la casa puede borrar un ticket: es definitivo y retira sus líneas, despensa, dudas, precios, evento y envíos; los nombres aprendidos se conservan. AC-026 y AC-027.

- BR-021 MUST: La petición a la IA lleva solo textos aprobados, nombres de candidatos, códigos temporales e instrucciones fijas. Cada línea recibe uno de sus candidatos, un nombre nuevo que pasa el filtro o «no lo sabe»; una respuesta con códigos o nombres no válidos se rechaza entera. Una duda con resultado no se reenvía y cada duda admite 3 envíos sin resultado. AC-025.
