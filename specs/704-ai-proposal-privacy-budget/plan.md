# Plan: propuestas de IA con privacidad y gasto controlados

**Especificación**: [spec.md](spec.md) · **Fecha**: 2026-12-29

Este pull request contiene solo documentos. El código irá en otros, cada uno con su carpeta, como exige INV-SDD-001.

## Flujo

| Paso | Qué ocurre | Sale algún dato |
|---|---|---|
| 1. Vista previa | El servidor agrupa dudas de tickets confirmados, aplica el filtro, elige candidatos y devuelve textos, exclusiones y una huella del contenido | No |
| 2. Elección | La familia quita textos y pulsa enviar | No |
| 3. Reserva | Una transacción comprueba permiso, huella, consulta en curso y los dos límites; registra el intento como enviado y termina | No |
| 4. Llamada | El adaptador hace una petición, sin transacción abierta | Sí, solo lo mostrado |
| 5. Resultado | Otra transacción comprueba permiso y dudas aún pendientes, guarda propuestas y ajusta el coste | No |

Si el proceso se corta después del paso 3, el gasto reservado queda contado. A los 10 minutos deja de bloquear a la familia, pero sigue contando.

## Rutas previstas

| Ruta | Función |
|---|---|
| `GET` y `PUT /api/v1/ai/settings` | Permiso de la familia y versión del aviso |
| `POST /api/v1/product-suggestions/preview` | Textos que saldrían, textos excluidos y huella |
| `POST /api/v1/product-suggestions` | Enviar las dudas elegidas con su huella |

`GET /api/v1/product-reviews`, ya existente, añade la propuesta guardada. Confirmar usa la ruta de resolución de 703 sin cambios.

## Datos

- `ai_settings`: familia, permiso, versión del aviso y fecha.
- `ai_budgets`: mes en UTC, ámbito (servicio o familia), límite y gasto comprometido en millonésimas de dólar, como enteros. La reserva es una actualización condicionada a que gasto más reserva no supere el límite. Siempre se toma primero la fila del servicio y después la de la familia, para evitar bloqueos cruzados.
- `ai_calls`: familia, modelo, estado, tokens, reserva y coste real, sin textos. Un índice único parcial permite una sola consulta en curso por familia.
- `normalization_reviews.ai_proposal`: propuesta validada, «no lo sé» y número de intentos.
- Las tablas nuevas se añaden a `NEW_TABLES` en `migrations.py` y se crean con `init-db`.

## Llamada a Claude

- Modelo inicial `claude-sonnet-5-6`; `claude-haiku-5-5` se mide como alternativa. La lista de modelos permitidos es cerrada. Quedan fuera los que obligan a conservar 30 días, entre ellos Opus 5.6.
- No se activa el cambio automático de modelo ante un rechazo: enviaría los textos a otro modelo no aprobado. Un rechazo termina en revisión manual.
- Esquema de salida fijo. No contiene textos ni candidatos, porque Anthropic guarda el esquema hasta 24 horas.
- Reintentos de la biblioteca a cero, espera máxima de 30 segundos y salida máxima de 4.096 tokens, que incluye el razonamiento. Solo se acepta la parada `end_turn`.
- Los errores 400, 401, 403 y 404 pausan las propuestas una hora para no gastar reservas por una mala configuración.

### Reserva máxima

Reserva = bytes de la petición más 2.000 tokens de margen, como entrada, y 4.096 tokens de salida. Contar un token por byte es una cota prudente que se comprueba al implementar.

| Modelo | Precio por millón, entrada y salida | Reserva con 20.000 bytes | Coste estimado con 6.000 y 2.500 tokens |
|---|---|---|---|
| Sonnet 5.6 | 2 $ y 10 $ | 0,085 $ | 0,037 $ |
| Haiku 5.5, hasta 100.000 tokens | 0,10 $ y 0,50 $ | 0,0042 $ | 0,0019 $ |

La última columna es un cálculo, no una medición. Con 1 $ por familia caben al menos 11 consultas al mes con Sonnet.

El límite de la aplicación es la primera barrera. La segunda es una clave y un espacio de trabajo exclusivos de Family Ledger, con límite mensual en la consola de Anthropic. Su ayuda no aclara si ese límite corta el gasto al instante, así que no sustituye al nuestro.

## Privacidad del proveedor, comprobada el 2026-12-29

- La [documentación de retención](https://platform.claude.com/docs/en/build-with-claude/api-and-data-retention) dice que el contenido no se conserva por defecto, salvo en los modelos que exigen 30 días. Sonnet 5.6 y Haiku 5.5 no figuran entre ellos.
- Un espacio de trabajo puede tener activada la conservación de 30 días para todos sus modelos. Hay que comprobar ese ajuste en la cuenta real.
- Lo marcado por seguridad puede conservarse hasta 2 años, incluso con un acuerdo de retención cero.
- Los precios proceden de la [página oficial](https://platform.claude.com/docs/en/about-claude/pricing). No aclara si se cobran las peticiones cortadas, por eso cuentan enteras.

Ninguno de estos puntos se ha comprobado en una cuenta real.

## Prueba comparativa

100 líneas para ajustar y 480 reservadas para medir: 400 con respuesta y 80 sin ella. Con un 60 % de cobertura quedan unas 240 propuestas; un 90 % de aciertos daría un intervalo aproximado del 86 al 93 %. Con las 120 líneas anteriores era del 81 al 95 %. Las 480 líneas son 12 consultas: como máximo 1,02 $ con Sonnet y 0,06 $ con Haiku. El gasto requiere permiso del responsable.

## Cobertura que no debe perderse

`tests/test_family_isolation.py` y `tests/test_ingestion.py` prueban hoy la aceptación automática. Al quitarla, sus comprobaciones pasan al servicio nuevo: producto privado ajeno o identificador inválido rechazado, respuesta no expuesta, y nombre aprendido solo para la familia que confirma. Se trasladan antes de borrar las antiguas.

## Vuelta atrás

`PRODUCT_AI_ENABLED` apaga las llamadas. Lo confirmado se conserva y la revisión manual sigue igual.
