# Puerta de calidad y paso entre entornos

| Paso | Qué ocurre | Qué lo bloquea |
|---|---|---|
| Pull request | `adoption`, `INV-SDD-001` y `QA gate` prueban el cambio. `QA gate` usa la imagen Docker, PostgreSQL 16 y un navegador | Las comprobaciones obligatorias de `main` en GitHub |
| Fusión en `main` | Railway despliega el commit en integración y `QA integration` lo prueba allí | Un fallo deja el commit sin aprobar |
| Producción | Se despliega a mano ese mismo commit | Las dos comprobaciones en verde, una copia previa y el visto bueno de Guido |

## Integración
- Proyecto de Railway `family-ledger-integracion`, separado de producción, con base de datos y secreto propios.
- Dirección: https://family-ledger-web-integracion.up.railway.app. `/commit.txt` indica el commit desplegado.
- Solo familias inventadas. No importes compras, tickets ni perfiles reales.
- `QA integration` necesita el secreto de GitHub Actions `INTEGRATION_JWT_SECRET`, igual a `JWT_SECRET` de ese proyecto. Nunca uses el de producción.

## Pasar a producción
1. Comprueba que `QA gate` y `QA integration` están en verde en el commit exacto.
2. Lanza `db-backup-daily` en el proyecto `family-ledger` y espera a `BACKUP_OK` en su registro.
3. Con el visto bueno de Guido, despliega ese commit. Producción está fijada a un commit y no sigue `main`.
4. Comprueba `/health` y la versión en `/openapi.json`. Si falla, vuelve al despliegue anterior.

## Límites
La puerta la define [family-ledger-qa](https://github.com/GuiMiran/family-ledger-qa/tree/main/gate) y aquí se fija un commit concreto. No cubre la lectura de fotos reales ni los precios de tiendas. Railway no comprueba por sí mismo el resultado: el paso 3 depende de seguir este orden.
