# Plan: permiso por familia y control de gasto de la IA

**Especificación**: [spec.md](spec.md)

## Diseño

| Pieza | Función |
|---|---|
| `GET /api/v1/ai/settings` | Disponible, activada, si puedo activarla, versión del aviso y uso del mes |
| `PUT /api/v1/ai/settings` | Activar (administración) o apagar (cualquier persona) |
| `app/application/ai_budget.py` | Configuración, precios, reservar, liquidar y marcar resultado desconocido |
| `app/application/ai_settings.py` | Permiso vigente y borrado de propuestas sin confirmar |

- Tablas nuevas: `ai_settings`, `ai_budgets` y `ai_calls`. `init-db` las crea; las existentes no cambian.
- `ai_budgets` guarda una fila por mes y ámbito (el servicio o una familia). La reserva es una actualización condicionada a no superar el límite. El orden de bloqueo es siempre permiso, consulta, servicio y familia.
- Un índice único parcial impide dos consultas en curso de una familia, además del bloqueo de su fila de permiso.
- `create_app` recibe el proveedor como parámetro. La aplicación publicada no pasa ninguno, y por eso la IA no puede encenderse solo con configuración.
- Ninguna ruta llama todavía a reservar o liquidar. Se prueban directamente y las usará la fase 3.

## Configuración del operador

`PRODUCT_AI_ENABLED` (`1` para encender), `PRODUCT_AI_MODEL`, `PRODUCT_AI_FAMILY_LIMIT_USD` y `PRODUCT_AI_SERVICE_LIMIT_USD`.

## Archivos

Nuevos: los dos servicios, `app/api/ai_settings.py`, `web/src/ai.tsx`, `tests/test_ai_settings.py`, `tests/test_ai_budget.py` y `docs/operations/ai-controls.md`. Modificados: `app/core/auth.py`, `app/api/access.py`, `app/infrastructure/db/`, `app/main.py`, `tests/test_postgres.py`, `web/src/main.tsx`, `web/src/style.css`, `web/public/sw.js`, los dos recorridos de navegador, capas Spectra, versión 0.7.0 y baseline.

## Vuelta atrás

Volver a 0.6.0. Las tablas nuevas quedan sin uso.
