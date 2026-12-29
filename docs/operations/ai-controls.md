# Permiso y gasto de la IA (0.7.0)

Contrato: [specs/706-ai-permission-budget](../../specs/706-ai-permission-budget/spec.md).

**Esta versión no tiene ninguna IA conectada.** La app no muestra la opción y no se puede activar aunque se cambie la configuración. Las variables siguientes solo tendrán efecto cuando se instale un proveedor.

| Variable | Valor inicial | Función |
|---|---|---|
| `PRODUCT_AI_ENABLED` | apagado | Solo `1` enciende el servicio |
| `PRODUCT_AI_MODEL` | `claude-sonnet-5-6` | También admite `claude-haiku-5-5` |
| `PRODUCT_AI_FAMILY_LIMIT_USD` | `1` | Límite mensual por familia |
| `PRODUCT_AI_SERVICE_LIMIT_USD` | `5` | Límite mensual de todas las familias juntas |

Un valor vacío o no válido apaga la IA. Los cambios se aplican al reiniciar.

## Cómo cuenta el gasto

- El mes es el natural en UTC.
- Antes de cada consulta se cuenta su coste máximo. Después se sustituye por el real.
- Si no se conoce el resultado, sigue contando el máximo. El uso que ve la familia puede ser mayor que la factura.
- Bajar un límite no borra lo gastado: solo impide nuevas consultas.
- Los precios están en `app/application/ai_budget.py`, consultados el 2026-12-29. Hay que comprobarlos antes de conectar Claude.

## Permiso

Quien administra lo activa desde el perfil después de leer el aviso. Cualquier persona de la familia puede apagarlo para todos.

## Base de datos

`init-db` añade `ai_settings`, `ai_budgets` y `ai_calls` sin tocar las demás tablas. Volver a 0.6.0 las deja sin uso.
