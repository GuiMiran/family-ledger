# Evidencia

**Estado: candidata, pendiente de revisión del responsable e independiente.** Base `4a4242ce4d170dff6c559d35a5432fd7dba3680d`. Comprobaciones locales del 2026-12-29 con Python 3.12, PostgreSQL 16 desechable y datos sintéticos.

| Comprobación | Resultado |
|---|---|
| Rojo inicial | `pytest tests/test_family_homes.py`: no se podía importar, porque la tabla no existía. No hubo rojo prueba a prueba |
| Suite completa con PostgreSQL | `TEST_DATABASE_URL=… pytest -q`: 509 superadas, 1 omitida (OCR real, sin Tesseract local) |
| Navegador contra servidor real | `scripts/verify_access_ui.py`: crear casa con el enlace de beta, volver con él, enlace personal en otro móvil, invitar, cerrar, devolver acceso y apagar la beta. Correcto |
| Navegador con API simulada | `scripts/verify_mobile_ui.py`, con y sin `UI_TEST_PRIVATE_INVITE=1`: correcto |
| Spectra y baseline | `spectra validate` y `scripts/verify_adoption.py`: correctos |
| Puerta de family-ledger-qa | No ejecutada en local; la ejecuta el check `QA gate` del PR |

| Requisito | Tarea | Código | Prueba |
|---|---|---|---|
| FR-001 a FR-006 | T002 | `app/application/family_access.py`, `app/api/access.py` | `tests/test_family_homes.py`, `tests/test_postgres.py` |
| FR-007 | T002 | `app/infrastructure/db/orm.py`, `app/infrastructure/db/migrations.py` | `tests/test_family_homes.py` |
| Historias en pantalla | T003, T004 | `web/src/access.tsx`, `web/src/homes.tsx`, `web/src/main.tsx` | `scripts/verify_access_ui.py` |

**Historia del cambio**: la rama contiene antes un diseño con un enlace por familia, sustituido a petición del responsable; sus commits se conservan. Las pruebas de la 708 que creaban casas desde la sesión del operador se adaptaron; las de aislamiento y cierre comprueban lo mismo.

`verify_access_ui.py` falló en main `4a4242c` porque miraba la dirección mientras la página se recargaba. Ahora espera a que el enlace desaparezca de la dirección; la comprobación es la misma.

**Límites**: Spec Kit no se ejecutó. Un agente escribió especificación, pruebas y código. No se ha probado en un iPhone ni con WhatsApp reales.
**Revisión independiente**: pendiente.
