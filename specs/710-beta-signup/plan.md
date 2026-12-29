# Plan: crear mi casa con un solo enlace de beta

**Especificación**: [spec.md](spec.md)

| Ruta | Quién | Función |
|---|---|---|
| `GET`, `POST`, `DELETE /api/v1/access/signup-link` | Operador | Ver si está activo, crear o cambiar, apagar |
| `POST /api/v1/access/signup/check` | Con enlace de beta | Saber si vale antes de rellenar nada |
| `POST /api/v1/access/signup` | Con enlace de beta | Crear casa, persona y sesión |
| `POST /api/v1/access/home/link` | Quien lleva la casa | Otro enlace personal |

- Tabla nueva `signup_links`, una fila de la familia del operador. Se bloquea al dar de alta, y así se respeta el máximo de casas.
- Se retiran `POST /api/v1/access/homes` y `PUT /api/v1/access/home`, que nunca llegaron a producción.
- `QA_COMMIT` pasa a `bdf4c61` en `release-gate.yml`, sin cambiar qué se comprueba.
- El enlace de beta usa `#casa=`; el personal sigue con `#invite=`.

## Archivos

`app/application/family_access.py`, `app/api/access.py`, `app/infrastructure/db/orm.py`, `app/infrastructure/db/migrations.py`, `web/src/homes.tsx`, `web/src/access.tsx`, `web/src/main.tsx`, `web/public/sw.js`, `tests/test_family_homes.py`, `tests/test_postgres.py`, `scripts/verify_access_ui.py`, `docs/operations/family-access.md`, capas `.spectra/`, versión 0.12.0 y nueva baseline.

## Verificación

pytest con PostgreSQL desechable, compilación web, recorridos de navegador, `QA gate`, `spectra validate`, `verify_adoption.py` y `check_change.py`.

## Vuelta atrás

0.11.0 ignora la tabla nueva. Las casas creadas y sus enlaces personales siguen funcionando.
