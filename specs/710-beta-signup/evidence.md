# Evidencia

**Estado: candidata, pendiente de revisión del responsable e independiente.** Base `b0049d543f2306e14aed9c5f34aea344f10b8ca6`. Comprobaciones locales del 2026-12-29 con Python 3.12, PostgreSQL 16 desechable y datos sintéticos.

| Comprobación | Resultado |
|---|---|
| Rojo inicial | `pytest tests/test_family_homes.py`: no se podía importar, porque la tabla no existía. No hubo rojo prueba a prueba |
| Suite completa con PostgreSQL | `TEST_DATABASE_URL=… pytest -q`: 510 superadas, 1 omitida (OCR real, sin Tesseract local) |
| Navegador contra servidor real | `scripts/verify_access_ui.py`: crear casa con el enlace de beta, volver con él, enlace personal en otro móvil, invitar, cerrar, devolver acceso y apagar la beta. Correcto |
| Navegador con API simulada | `scripts/verify_mobile_ui.py`, con y sin `UI_TEST_PRIVATE_INVITE=1`: correcto |
| Spectra y baseline | `spectra validate` y `scripts/verify_adoption.py`: correctos |
| Puerta de family-ledger-qa | No ejecutada en local; la ejecuta el check `QA gate` del PR |

| Requisito | Tarea | Código | Prueba |
|---|---|---|---|
| FR-001 a FR-006 | T002 | `app/application/family_access.py`, `app/api/access.py` | `tests/test_family_homes.py`, `tests/test_postgres.py` |
| FR-007 | T002 | `app/infrastructure/db/orm.py`, `app/infrastructure/db/migrations.py` | `tests/test_family_homes.py` |
| Historias en pantalla | T003, T004 | `web/src/access.tsx`, `web/src/homes.tsx`, `web/src/main.tsx` | `scripts/verify_access_ui.py` |

**Historia del cambio**: se empezó dentro del PR 17, que se fusionó mientras tanto con el diseño anterior. El commit de planificación se escribió después sobre main, y la rama original, con las pruebas en rojo antes del código, está unida encima. Las pruebas que creaban casas desde la sesión del operador se adaptaron; las de aislamiento y cierre comprueban lo mismo.

**Bloqueo corregido**: cerrar una casa mientras alguien entraba podía dar un interbloqueo en PostgreSQL y un error 503. Al cerrar se bloqueaba la familia entera y quien entraba necesitaba su clave. Ahora ese bloqueo excluye otros cambios de acceso sin impedir entrar. Con las tres pruebas de concurrencia de accesos repetidas 60 veces, el código anterior falló 7 y el nuevo ninguna. Lo detectó otro hilo del proyecto; el fallo estaba en main desde la 0.9.0. La prueba `test_postgres_family_lock_does_not_deadlock_with_someone_entering` falla con el bloqueo anterior.

**Puerta de calidad**: `QA_COMMIT` cambia a `bdf4c61`, ya fusionado por el responsable en family-ledger-qa. Solo cambian los textos de prueba, no las comprobaciones.

**Límites**: Spec Kit no se ejecutó. Un agente escribió especificación, pruebas y código. No se ha probado en un iPhone ni con WhatsApp reales.
**Revisión independiente**: pendiente.
