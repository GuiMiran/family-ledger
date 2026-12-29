# Evidencia

**Estado: candidata, pendiente de revisión del responsable e independiente.** Base `1855e29661c9dfe8358d154954c76a7e9cf2e296`. Comprobaciones locales del 2026-12-29 con Python 3.12, PostgreSQL desechable y datos sintéticos.

| Comprobación | Resultado |
|---|---|
| Rojo inicial | `pytest tests/test_ai_settings.py tests/test_ai_budget.py`: no se podían importar, porque los servicios y tablas no existían. No hubo rojo prueba a prueba y las de PostgreSQL no se ejecutaron en rojo |
| Suite completa con PostgreSQL | `TEST_DATABASE_URL=… pytest -q`: 368 superadas, 1 omitida (OCR real, sin Tesseract local) |
| Navegador contra servidor real | `scripts/verify_access_ui.py`: leer el aviso, activar y apagar desde otra persona. Usa un proveedor vacío que no se puede llamar |
| Navegador con API simulada | `scripts/verify_mobile_ui.py`, con y sin `UI_TEST_PRIVATE_INVITE=1`: correcto; la opción no aparece sin proveedor |
| Spectra y baseline | `spectra validate` y `scripts/verify_adoption.py`: correctos; se mantienen los 2 huecos críticos y 2 mayores históricos |
| Puerta de family-ledger-qa | No ejecutada en local, porque necesita Docker. La prueba el check `QA gate` |

| Requisito | Tarea | Código | Prueba |
|---|---|---|---|
| FR-001 a FR-003 | T003 | `app/application/ai_settings.py`, `app/api/ai_settings.py`, `app/main.py` | `tests/test_ai_settings.py` |
| FR-004 a FR-009 | T003 | `app/application/ai_budget.py`, `app/infrastructure/db/orm.py` | `tests/test_ai_budget.py`, `tests/test_postgres.py` |
| FR-010 | T004 | `web/src/ai.tsx` | `scripts/verify_access_ui.py` |
| SC-003 | T002 | `app/infrastructure/db/migrations.py` | `tests/test_ai_settings.py`, en SQLite |

Las pruebas existentes de `pytest` no cambian. Los dos recorridos de navegador se amplían.

**Límites**: ninguna ruta usa todavía la reserva de gasto. Precios y conservación proceden de la documentación pública, sin comprobar en una cuenta real. Spec Kit no se ejecutó. Un agente escribió especificación, pruebas y código.
**Revisión independiente**: pendiente.
