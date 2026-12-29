# Evidencia

**Estado: candidata, pendiente de revisión del responsable e independiente.** Base `a36b390825d76b155c72b61051af9b89bfbd2023`. Comprobaciones locales del 2026-12-29 con Python 3.12, PostgreSQL 16 desechable y datos sintéticos.

| Comprobación | Resultado |
|---|---|
| Unión con `4a4242c` (PR 15, 0.10.0); esta versión pasa a 0.11.0 | Suite completa con PostgreSQL: 504 superadas, 1 omitida. Los dos recorridos de navegador se repitieron: correctos |
| Rojo inicial | `pytest tests/test_family_homes.py`: 11 fallan y 5 pasan antes del código |
| Pruebas antes de la unión | `pytest -q`: 373 superadas y 1 omitida (OCR real, sin Tesseract local). Las 12 de PostgreSQL dieron error porque el servidor de pruebas estaba parado; repetidas solas con él en marcha, 12 superadas |
| Navegador contra servidor real | `scripts/verify_access_ui.py`: enlace, alta, recarga a medias, invitar dentro, cerrar y devolver el acceso. Correcto |
| Navegador con API simulada | `scripts/verify_mobile_ui.py`, con y sin `UI_TEST_PRIVATE_INVITE=1`: correcto |
| Spectra y baseline | `spectra validate` y `scripts/verify_adoption.py`: correctos |
| Puerta de family-ledger-qa | No ejecutada en local; la ejecuta el check `QA gate` del PR |

| Requisito | Tarea | Código | Prueba |
|---|---|---|---|
| FR-001 a FR-005 | T002 | `app/api/access.py`, `app/application/family_access.py` | `tests/test_family_homes.py` |
| Escenarios en pantalla | T003, T004 | `web/src/access.tsx`, `web/src/homes.tsx`, `web/src/main.tsx` | `scripts/verify_access_ui.py` |

Las pruebas de la 708 que creaban casas con nombre se adaptaron al contrato nuevo; sus comprobaciones de aislamiento y cierre no cambian.

El plan preveía la 0.10.0; esa versión la ocupó el PR 15 y el plan se corrigió a 0.11.0. La base de los cambios es ahora `4a4242c`.

El check `adoption` falló en main `4a4242c`: `verify_access_ui.py` miraba la dirección justo cuando la página se estaba recargando al tocar un enlace con la app ya abierta. Ahora espera a que el enlace desaparezca de la dirección; la comprobación es la misma.

`INV-SDD-001` falló en `c38cbb0` y `4bf7703`: GitHub seguía comparando el PR con la base anterior, `a36b390`, y tomó la fusión del PR 15 como primer commit. En local, contra `4a4242c`, pasa. La base del PR ya está actualizada. El commit de planificación se repitió sobre `4a4242c` y la rama original, con las pruebas en rojo antes del código, está unida encima.

**Límites**: Spec Kit no se ejecutó. Un agente escribió especificación, pruebas y código. No se ha probado en un iPhone ni con WhatsApp reales.
**Revisión independiente**: pendiente.
