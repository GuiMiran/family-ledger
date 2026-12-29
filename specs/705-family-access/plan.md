# Plan: entrar en la app con un solo toque

**Especificación**: [spec.md](spec.md)

## Diseño

| Ruta | Función |
|---|---|
| `POST /api/v1/access/exchange` | Enlace por sesión. El enlace del operador conserva además su token de ocho horas |
| `GET /api/v1/access/session` | Quién soy; renueva la cookie |
| `POST /api/v1/access/logout` | Salir de este dispositivo |
| `GET`, `POST /api/v1/access/members` | Listar e invitar |
| `POST /api/v1/access/members/{id}/link` | Enlace nuevo |
| `DELETE /api/v1/access/members/{id}` | Quitar acceso |

- Dos tablas nuevas: `family_members` y `access_sessions`. `init-db` las crea y no modifica las existentes. Integración y producción ya lo ejecutan antes de cada despliegue.
- `current_family` acepta el token Bearer como hasta ahora. Sin token, busca la sesión de la cookie. Si hay token, la cookie se ignora.
- La fila de quien usa el enlace del operador se marca con ese resumen. Si la configuración cambia, sus sesiones dejan de valer.
- La cookie se llama `__Host-family_session`: el navegador la limita a esta dirección y a HTTPS.
- La pantalla usa el menú de compartir del móvil. No pasa el enlace por una dirección web de terceros.

## Archivos

- Nuevos: `app/application/family_access.py`, `web/src/access.tsx`, `tests/test_family_access.py`, `docs/operations/family-access.md`.
- Modificados: `app/api/access.py`, `app/core/auth.py`, `app/infrastructure/db/orm.py`, `app/infrastructure/db/migrations.py`, `app/main.py`, `tests/test_postgres.py`, `web/src/main.tsx`, `web/src/style.css`, `web/public/sw.js`, `scripts/verify_mobile_ui.py`, capas `.spectra/`, versión 0.6.0 y nueva baseline.

## Verificación

pytest con PostgreSQL desechable, compilación web, recorrido de navegador simulado, navegador contra servidor real, puerta de family-ledger-qa, `spectra validate`, `verify_adoption.py` y `check_change.py`.

## Antes de producción

El enlace compartido actual pasará a dar administración. Hay que cambiarlo por uno que solo tenga el responsable.

## Vuelta atrás

Volver a 0.5.0. Las tablas nuevas quedan sin uso, no se pierden compras y habría que volver al enlace compartido.
