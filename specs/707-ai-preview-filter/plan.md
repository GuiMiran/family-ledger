# Plan: filtro de datos personales y vista previa de la IA

**Especificación**: [spec.md](spec.md)

## Diseño

| Pieza | Función |
|---|---|
| `app/domain/ai_privacy.py` | Filtro puro: devuelve si un texto puede salir o el motivo de exclusión |
| `app/application/ai_preview.py` | Construir la vista, su huella y comprobar lo aprobado |
| `POST /api/v1/product-suggestions/preview` | Vista de la familia autenticada; 409 sin permiso vigente |
| `web/src/ai.tsx` | Vista con casillas para quitar textos y nombres |

- Los textos se muestran con los espacios unificados y esa misma forma es la aprobada, para que lo mostrado y lo aprobado sean idénticos.
- El parecido usa grupos de tres letras, sin depender de extensiones de PostgreSQL. El umbral es bajo, porque la IA hace falta justo cuando el parecido es débil; el límite de 8 acota lo que saldría.
- La huella es SHA-256 de los textos, nombres e identificadores mostrados. Aprobar recalcula la vista completa y después descuenta lo quitado.
- Ninguna ruta aprueba todavía. La función se prueba directamente y la usará la fase 3, junto con la reserva de gasto.
- No hay tablas ni columnas nuevas.

## Archivos

Nuevos: los tres módulos (`ai_privacy.py`, `ai_preview.py`, `app/api/ai_preview.py`), `tests/test_ai_preview.py`, `tests/fixtures/ai_privacy_samples.json` y el contrato. Modificados: `app/main.py`, `web/src/ai.tsx`, `web/src/review.tsx`, `web/src/main.tsx`, `web/src/style.css`, `web/public/sw.js`, `tests/test_postgres.py`, `scripts/verify_access_ui.py`, capas Spectra, `docs/operations/ai-controls.md`, versión 0.10.0 y baseline.

## Vuelta atrás

Volver a 0.9.0. No hay datos que deshacer.
