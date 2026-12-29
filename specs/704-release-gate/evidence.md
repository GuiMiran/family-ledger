# Evidencia
Fecha: 2026-12-29. Base: 78dfbab72b2ea1a6a59dc4846a5aa1a7732b9dc8 (0.5.0). QA fijada: family-ledger-qa d3a3dce78667967bbd3b815b6985b35c38291909.

| Criterio | Tarea | Archivo | Resultado |
|---|---|---|---|
| AC1 | T001 | `.github/workflows/release-gate.yml`, trabajo `QA gate` | Ver la ejecución de este pull request |
| AC2 | T002 | Mismo flujo, trabajo `QA integration` | Pendiente: solo se ejecuta al fusionar en `main` |
| AC3 | T002 | `gate/journey.py` en QA: sin secreto termina en error; diez fallos inyectados y dos en el producto real, rechazados | Comprobado en local; detalle en [004 de QA](https://github.com/GuiMiran/family-ledger-qa/pull/2) |
| AC4 | T002 | Proyecto de Railway `family-ledger-integracion` | Sirve la 0.5.0 con dos familias inventadas |
| AC5 | T003 | `docs/operations/release-gate.md` | Documentado; sin ejecutar |

`python scripts/verify_adoption.py` pasa con Python 3.12. No se ejecutaron los comandos de Spec Kit; el paquete se escribió a mano con su formato.

Pendiente del propietario: comprobaciones obligatorias en `main`, secreto `INTEGRATION_JWT_SECRET` y revisión. Producción no se ha tocado.
