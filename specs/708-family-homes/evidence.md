# Evidencia

**Estado: candidata, pendiente de revisión del responsable e independiente.** Base `7507f837964bf3a6bdf3a637795dca72a68fa136`. Comprobaciones locales del 2026-12-29 con Python 3.12, PostgreSQL 16 desechable y datos sintéticos.

| Comprobación | Resultado |
|---|---|
| Rojo inicial | `pytest tests/test_family_homes.py`: no se podía importar, porque la tabla no existía. No hubo rojo prueba a prueba |
| Suite completa con PostgreSQL | `TEST_DATABASE_URL=… pytest -q`: 383 superadas, 1 omitida (OCR real, sin Tesseract local) |
| Navegador contra servidor real | `scripts/verify_access_ui.py`: crear casa, entrar, invitar dentro, cerrar y devolver el acceso. Correcto |
| Navegador con API simulada | `scripts/verify_mobile_ui.py`, con y sin `UI_TEST_PRIVATE_INVITE=1`: correcto |
| Spectra y baseline | `spectra validate` y `scripts/verify_adoption.py`: correctos |
| Puerta de family-ledger-qa | No ejecutada en local; la ejecuta el check `QA gate` del PR |

| Requisito | Tarea | Código | Prueba |
|---|---|---|---|
| FR-001 a FR-005 | T002 | `app/application/family_access.py`, `app/api/access.py`, `app/core/auth.py` | `tests/test_family_homes.py` |
| FR-006 | T002 | `app/application/family_access.py` | `tests/test_family_homes.py`, `tests/test_postgres.py` |
| FR-007 | T002 | `app/infrastructure/db/orm.py`, `app/infrastructure/db/migrations.py` | `tests/test_family_homes.py` |
| Escenarios en pantalla | T003, T004 | `web/src/homes.tsx`, `web/src/access.tsx`, `web/src/main.tsx` | `scripts/verify_access_ui.py` |

Tras escribir las pruebas se quitó de ellas el campo `operator: false`: la respuesta solo lo incluye para el operador, y así `tests/test_family_access.py` pasa sin cambios.

**Límites**: Spec Kit no se ejecutó; los documentos siguen de forma breve su estructura. Un agente escribió especificación, pruebas y código. No se ha probado en un iPhone ni con WhatsApp reales.
**Revisión independiente**: pendiente.
