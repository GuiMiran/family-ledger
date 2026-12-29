# Evidencia

**Estado: candidata, pendiente de revisión del responsable e independiente.** Base `5b859dc6689d442c1ad6a69fefd5c7a2f223e6b2`. Comprobaciones locales del 2026-12-29 con Python 3.12, PostgreSQL 16 desechable, Tesseract 5.3.4 y datos sintéticos.

| Comprobación | Resultado |
|---|---|
| Suite completa con PostgreSQL y OCR real | `TEST_DATABASE_URL=… pytest -q`: 525 superadas |
| Navegador contra servidor real | `scripts/verify_access_ui.py`: corregir un importe, aviso de repetido, apuntar a mano y borrar. Correcto |
| Navegador con API simulada | `scripts/verify_mobile_ui.py`, con y sin `UI_TEST_PRIVATE_INVITE=1`: correcto |
| Repetición de la prueba alfa | 19 tickets inventados con OCR real y corrección en pantalla: 19 guardados, 4 sin tocar nada y 15 con entre 1 y 4 retoques. En la 0.12.0, 12 de los 15 de Mercadona se rechazaban enteros |
| Spectra y baseline | `spectra validate` y `scripts/verify_adoption.py`: correctos |
| Puerta de family-ledger-qa | No ejecutada en local; la ejecuta el check `QA gate` del PR |

| Requisito | Tarea | Código | Prueba |
|---|---|---|---|
| FR-001 a FR-003 | T002 | `app/api/capture.py`, `app/infrastructure/parsers/generic.py` | `tests/test_receipt_correction.py`, `tests/test_capture.py` |
| FR-004 | T003 | `web/src/ticket.tsx` | `scripts/verify_mobile_ui.py`, `scripts/verify_access_ui.py` |
| FR-005 | T002 | `app/application/receipt_commands.py` | `tests/test_receipt_correction.py`, `tests/test_receipt_api.py` |
| FR-006 a FR-009 | T002, T003 | `app/application/receipt_removal.py`, `app/api/receipt_removal.py` | `tests/test_receipt_correction.py`, `tests/test_postgres.py` |
| FR-010 | T003 | `app/main.py`, `web/src/mobile.tsx` | `tests/test_receipt_correction.py` (orden); el botón «Ver los tickets» no tiene prueba automática |

**Prueba cambiada**: `test_no_usable_or_reconciled_lines_asks_for_recapture` exigía rechazar un ticket que no cuadra al fotografiarlo. Ese caso es ahora un borrador, por FR-001. Que el servidor no lo guarda se comprueba en `test_unreconciled_draft_cannot_be_saved_until_corrected`.

**Sin rojo previo**: las pruebas nuevas se escribieron junto con el código y no se registró un fallo inicial.

**Límites**: los tickets son imágenes generadas, así que no miden la lectura de fotos reales. Las correcciones las hizo un guion que conocía el ticket, no una persona. No se ha probado en un iPhone. Spec Kit no se ejecutó. Un agente escribió especificación, pruebas y código.
**Revisión independiente**: pendiente.
