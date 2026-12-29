# Evidencia

**Estado: candidata, pendiente de revisión del responsable e independiente.** Base `7507f837964bf3a6bdf3a637795dca72a68fa136`, con `a36b390825d76b155c72b61051af9b89bfbd2023` unida después. Las comprobaciones se repitieron tras la unión. Comprobaciones locales del 2026-12-29 con Python 3.12, PostgreSQL desechable y datos sintéticos.

| Comprobación | Resultado |
|---|---|
| Rojo inicial | `pytest tests/test_ai_preview.py`: no se podía importar, porque los módulos no existían. No hubo rojo prueba a prueba |
| Suite completa con PostgreSQL | `TEST_DATABASE_URL=… pytest -q`: 502 superadas, 1 omitida (OCR real, sin Tesseract local) |
| Navegador contra servidor real | `scripts/verify_access_ui.py`: ver, quitar textos y nombres, y caducar la vista al responder a mano. Usa un proveedor vacío que no se puede llamar |
| Navegador con API simulada | `scripts/verify_mobile_ui.py`, con y sin `UI_TEST_PRIVATE_INVITE=1`: correcto; la vista no aparece sin proveedor |
| Spectra y baseline | `spectra validate` y `scripts/verify_adoption.py`: correctos; se mantienen los 2 huecos críticos y 2 mayores históricos |
| Puerta de family-ledger-qa | No ejecutada en local, porque necesita Docker. La prueba el check `QA gate` |

| Requisito | Tarea | Código | Prueba |
|---|---|---|---|
| FR-001 a FR-003, SC-002 | T003 | `app/domain/ai_privacy.py` | `tests/test_ai_preview.py`, `tests/fixtures/ai_privacy_samples.json` |
| FR-004 a FR-008 | T003 | `app/application/ai_preview.py`, `app/api/ai_preview.py` | `tests/test_ai_preview.py`, `tests/test_postgres.py` |
| Historia | T004 | `web/src/ai.tsx`, `web/src/review.tsx` | `scripts/verify_access_ui.py` |

Las pruebas existentes de `pytest` no cambian; se añade una de PostgreSQL. El recorrido de navegador se amplía.

**Límites**: el conjunto sintético y el filtro los escribió el mismo agente, así que no mide el acierto con tickets reales. El punto ciego «PAN 1.20» se añadió después de programar el filtro. No se ha medido la calidad de los candidatos. La función que aprueba no la usa todavía ninguna ruta. Spec Kit no se ejecutó.
**Revisión independiente**: pendiente.
