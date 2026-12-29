# Evidencia

**Estado: candidata, pendiente de revisión del responsable e independiente.** Base `f764a56f45833a8db5825615df7995f302091f45`. Comprobaciones locales del 2026-12-29 con Python 3.12, PostgreSQL 16 desechable y datos sintéticos.

| Comprobación | Resultado |
|---|---|
| Rojo inicial | `pytest tests/test_family_access.py`: no se podía importar, porque las tablas no existían. No hubo rojo prueba a prueba |
| Suite completa con PostgreSQL | `TEST_DATABASE_URL=… pytest -q`: 330 superadas, 1 omitida (OCR real, sin Tesseract local) |
| Navegador contra servidor real | `scripts/verify_access_ui.py`: entrar, recargar, reutilizar el enlace, salir, invitar y quitar. Correcto |
| Navegador con API simulada | `scripts/verify_mobile_ui.py`, con y sin `UI_TEST_PRIVATE_INVITE=1`: correcto |
| Puerta de family-ledger-qa `d3a3dce` | `journey.py` y `browser.py` sin cambios contra la app y PostgreSQL 16: PASS. Sin la imagen Docker, que aquí no está disponible; la prueba el check `QA gate` |
| Spectra y baseline | `spectra validate` y `scripts/verify_adoption.py`: correctos |

| Requisito | Tarea | Código | Prueba |
|---|---|---|---|
| FR-001, FR-003, FR-004 | T002, T003 | `app/application/family_access.py`, `app/infrastructure/db/orm.py` | `tests/test_family_access.py` |
| FR-002, FR-005, FR-007, FR-009 | T003 | `app/core/auth.py`, `app/api/access.py` | `tests/test_family_access.py`, `scripts/verify_access_ui.py` |
| FR-006, FR-008, FR-010 | T003 | `app/api/access.py`, `app/application/family_access.py` | `tests/test_family_access.py`, `tests/test_postgres.py` |
| FR-011 e historias 1 y 2 | T004 | `web/src/access.tsx`, `web/src/main.tsx` | `scripts/verify_access_ui.py` |

`tests/test_access.py` y las pruebas de aislamiento pasan sin cambios. `scripts/verify_mobile_ui.py` sí cambia en el recorrido con invitación: antes exigía un token en la petición y ahora exige que no lo haya y que vaya la cabecera de la app. El flujo `spectra-brownfield.yml` añade una línea para ejecutar el recorrido nuevo.

**Límites**: Spec Kit no se ejecutó; los documentos siguen de forma breve su estructura. Un agente escribió especificación, pruebas y código. No se ha probado en un iPhone ni con WhatsApp reales.
**Revisión independiente**: pendiente.
