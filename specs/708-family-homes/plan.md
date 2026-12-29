# Plan: una casa aparte para cada familia

**Especificación**: [spec.md](spec.md)

| Ruta | Función |
|---|---|
| `GET`, `POST /api/v1/access/homes` | Listar y crear casas |
| `POST /api/v1/access/homes/{id}/link` | Enlace nuevo para quien la lleva |
| `DELETE /api/v1/access/homes/{id}` | Cerrar el acceso; conserva los datos |

- Tabla nueva `family_homes` (familia y persona que la lleva). No se cambia la restricción de roles existente, así que `init-db` basta y no hay migración.
- Una casa es una fila de `families`, con el mismo aislamiento que ya usan todas las rutas.
- `is_admin_session` reconoce al operador y a quien lleva la casa de su propia sesión. Un token Bearer sigue sin administrar.
- Cerrar una casa bloquea su familia y sus personas antes de anular.

## Archivos

- Nuevos: `web/src/homes.tsx`, `tests/test_family_homes.py`.
- Modificados: `app/application/family_access.py`, `app/api/access.py`, `app/core/auth.py`, `app/infrastructure/db/orm.py`, `app/infrastructure/db/migrations.py`, `tests/test_postgres.py`, `web/src/access.tsx`, `web/src/main.tsx`, `web/public/sw.js`, `scripts/verify_access_ui.py`, `docs/operations/family-access.md`, capas `.spectra/`, versión 0.9.0 y nueva baseline.

## Verificación

pytest con PostgreSQL desechable, compilación web, recorridos de navegador, puerta de family-ledger-qa, `spectra validate`, `verify_adoption.py` y `check_change.py`.

## Vuelta atrás

Volver a 0.7.0 conserva las casas y sus datos, pero quien las lleva pasa a entrar como una persona más, sin poder invitar.
