# Controles de la IA (0.10.0)

Contratos: [permiso y gasto](../../specs/706-ai-permission-budget/spec.md) y [filtro y vista previa](../../specs/707-ai-preview-filter/spec.md).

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

## Vista previa y filtro

Con la IA activada, la pantalla de productos por reconocer enseña los textos y nombres exactos que saldrían. La familia puede quitar cualquiera. Todavía no hay forma de enviarlos.

Se quedan en casa los textos con correo, web, matrícula, IBAN, importe en euros, cinco o más cifras seguidas o palabras como cliente, socio, tarjeta, factura o calle. También los de más de 120 caracteres.

Resultado con el conjunto sintético `tests/fixtures/ai_privacy_samples.json`:

| Grupo | Casos | Resultado |
|---|---|---|
| Datos personales | 59 | Todos excluidos |
| Productos legítimos | 30 | Todos permitidos |
| Puntos ciegos conocidos | 13 | Ninguno detectado |

Los casos se escribieron junto con el filtro: no miden su acierto con tickets reales.

- **No detecta** nombres de persona, direcciones abreviadas como «C/», letras cambiadas por cifras, números escritos con palabras ni importes sin el símbolo del euro.
- **Excluye de más** algunos productos: calibres como «12 53/63», «1000 MG» o la marca Cif. Se resuelven a mano.

## Base de datos

`init-db` añade `ai_settings`, `ai_budgets` y `ai_calls` sin tocar las demás tablas. Volver a 0.6.0 las deja sin uso. La versión 0.10.0 no cambia la base de datos.
