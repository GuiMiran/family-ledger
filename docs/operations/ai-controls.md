# Controles de la IA (0.12.0)

Contratos: [permiso y gasto](../../specs/706-ai-permission-budget/spec.md), [filtro y vista previa](../../specs/707-ai-preview-filter/spec.md) y [propuestas de Claude](../../specs/710-claude-proposals/spec.md).

**La conexión con Claude está programada y apagada.** Sin `PRODUCT_AI_API_KEY` la app no muestra la opción y no envía nada. Nunca se ha probado con una llamada real. Instalar la clave, encenderla y gastar son decisiones del responsable.

| Variable | Valor inicial | Función |
|---|---|---|
| `PRODUCT_AI_API_KEY` | sin clave | Clave de Anthropic solo para esta función. `ANTHROPIC_API_KEY` no sirve |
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
- Los precios están en `app/application/ai_budget.py`, consultados el 2026-12-29. Hay que comprobarlos antes de encenderla.

## Permiso

Quien administra lo activa desde el perfil después de leer el aviso. Cualquier persona de la familia puede apagarlo para todos.

## Vista previa y filtro

Con la IA activada, la pantalla de productos por reconocer enseña los textos y nombres exactos que saldrían. La familia puede quitar cualquiera. Solo sale lo que queda marcado al pulsar «Enviar a la IA».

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

## Encenderla

1. Crear en Anthropic una clave propia para esta función, con su propio límite de gasto en la consola. Es la segunda barrera si la app calcula mal.
2. Guardarla como secreto en `PRODUCT_AI_API_KEY`, poner `PRODUCT_AI_ENABLED=1` y reiniciar.
3. Quien administra cada casa lee el aviso y la activa.

Para apagarla basta con quitar cualquiera de las dos variables y reiniciar. Una llamada que ya ha salido no se puede retirar.

## Envío y propuestas

- Cada envío es una sola llamada, sin reintentos y con una espera máxima de 30 segundos.
- Claude propone y la familia decide. Una propuesta no cambia la despensa, los precios ni los nombres aprendidos.
- Una duda con respuesta no se vuelve a enviar. Tras 3 envíos sin resultado, se resuelve a mano.
- Si Anthropic rechaza la petición, la clave o el saldo (400, 401, 402, 403 o 404), los envíos se paran una hora. Esa pausa se pierde al reiniciar.
- La app no guarda ni registra la petición ni la respuesta completas. Guarda la propuesta junto a la duda.

## Base de datos

`init-db` añade `ai_settings`, `ai_budgets` y `ai_calls` sin tocar las demás tablas. Volver a 0.6.0 las deja sin uso. Las versiones 0.10.0 y 0.12.0 no cambian la base de datos: las propuestas usan una columna que ya existía.
