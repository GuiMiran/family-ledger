# Plan: propuestas de Claude, conexión apagada

**Especificación**: [spec.md](spec.md)

## Diseño

| Pieza | Función |
|---|---|
| `app/domain/suggestions.py` | Interfaz del proveedor, códigos temporales y validación de la respuesta |
| `app/infrastructure/claude_suggestions.py` | Único módulo que usa la biblioteca de Anthropic |
| `app/application/ai_suggestions.py` | Permiso, aprobación, reserva, llamada, liquidación y propuestas |
| `POST /api/v1/product-suggestions` | Enviar lo elegido con la huella de la vista |
| `GET /api/v1/product-reviews` | Añade la propuesta guardada |

1. Primera transacción: bloquea el permiso, vuelve a comprobar lo mostrado, reserva el coste, cuenta el intento y confirma.
2. Llamada, sin transacción.
3. Segunda transacción: comprueba el permiso, liquida y guarda las propuestas de las dudas aún pendientes.

El permiso se bloquea antes de comprobar la vista, para que un segundo envío igual vea el resultado del primero.

## Llamada

- `anthropic` 2.25 o posterior, versión 2. Modelo configurado, `claude-sonnet-5-6` por defecto, esfuerzo `low` y 4.096 tokens de salida, que incluyen el razonamiento.
- Clave en `PRODUCT_AI_API_KEY`. La dirección del servicio es fija y no se toma del entorno.
- Reserva de entrada: bytes de la petición más 2.000 tokens. Solo se acepta la parada `end_turn`.
- Sin cambio automático de modelo ante un rechazo: enviaría los textos a otro modelo no aprobado.

La documentación de Anthropic consultada el 2026-12-29 mantiene los precios de la 706 y no incluye a Sonnet 5.6 ni a Haiku 5.5 entre los modelos que conservan contenido 30 días.

## Datos

`normalization_reviews.ai_proposal`, que ya existe, guarda intentos y resultado. No hay tablas ni columnas nuevas. La pausa vive en memoria: un reinicio la olvida y puede costar otra reserva.

## Cobertura que se traslada

Las pruebas de `test_ingestion.py` y `test_family_isolation.py` sobre aceptación automática pasan a comprobar lo mismo con respuestas manuales; el rechazo de productos ajenos o inventados pasa al servicio nuevo.

## Vuelta atrás

Quitar la clave o `PRODUCT_AI_ENABLED` apaga los envíos. Volver a 0.11.0 ignora las propuestas guardadas.
