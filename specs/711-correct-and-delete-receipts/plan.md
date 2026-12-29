# Plan: corregir, apuntar y borrar tickets

**Especificación**: [spec.md](spec.md)

| Ruta | Función |
|---|---|
| `POST /api/v1/receipts/extract` | Igual, con borrador también si no cuadra y campo nuevo `unread_lines` |
| `GET /api/v1/receipt-duplicates?purchase_date=&total_amount=` | Tickets propios con esa fecha y ese total |
| `DELETE /api/v1/receipts/{id}` | Borrar un ticket propio y todo lo que dependía de él |

- `validated_receipt` gana un modo borrador que solo usa la extracción. Guardar y confirmar siguen usando el modo estricto.
- El lector genérico vive en `app/infrastructure/parsers/generic.py` y solo lo usa la extracción; `/receipts/parse` no cambia.
- El borrado bloquea primero la familia, igual que las respuestas de productos, y después el ticket. Elimina dudas, despensa, evento, envíos, una observación de precio por línea y el ticket con sus líneas.
- DIA, Carrefour y Condis se registran como tiendas al guardar su primer ticket, como ya ocurre con las otras tres.
- El editor va en `web/src/ticket.tsx`.

## Archivos

`app/application/receipt_commands.py`, `app/application/receipt_removal.py`, `app/application/receipt_ingestion.py`, `app/api/capture.py`, `app/api/receipt_removal.py`, `app/infrastructure/parsers/generic.py`, `app/main.py`, `web/src/ticket.tsx`, `web/src/mobile.tsx`, `web/src/main.tsx`, `web/src/style.css`, `web/public/sw.js`, pruebas, recorridos de navegador, capas `.spectra/`, `docs/operations/mobile-app-v0.4.md`, versión 0.14.0 y nueva baseline. La 0.13.0 está reservada por otro PR abierto.

## Verificación

pytest con PostgreSQL desechable y OCR real, compilación web, recorridos de navegador, `QA gate`, `spectra validate`, `verify_adoption.py` y `check_change.py`.

## Vuelta atrás

Volver a la 0.12.0 no pierde datos: no hay cambios de esquema. Lo borrado solo vuelve desde una copia de seguridad.
