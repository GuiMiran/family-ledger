# Plan: cada familia da de alta su propia casa

**Especificación**: [spec.md](spec.md)

- `POST /api/v1/access/homes` recibe solo `owner`. La familia se crea con nombre vacío, que significa pendiente de alta; `app.admin` ya rechaza nombres vacíos, así que no hay ambigüedad.
- `PUT /api/v1/access/home` con `name`: solo quien lleva la casa de la sesión, con la familia bloqueada.
- La sesión y el intercambio devuelven `setup: true` mientras falte el nombre, y la app muestra la pantalla de alta.

## Archivos

`app/application/family_access.py`, `app/api/access.py`, `web/src/homes.tsx`, `web/src/access.tsx`, `web/src/main.tsx`, `web/public/sw.js`, `tests/test_family_homes.py`, `tests/test_postgres.py`, `scripts/verify_access_ui.py`, `docs/operations/family-access.md`, capas `.spectra/`, versión 0.11.0 (la 0.10.0 la ocupó el PR 15) y nueva baseline.

## Verificación

pytest con PostgreSQL desechable, compilación web, recorridos de navegador, `QA gate`, `spectra validate`, `verify_adoption.py` y `check_change.py`.

## Vuelta atrás

0.10.0 funciona con los mismos datos; una casa pendiente se vería sin nombre.
