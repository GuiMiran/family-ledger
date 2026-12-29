# Evidencia

**Estado: candidata, pendiente de revisión del responsable e independiente.** Base `36c0ce5595ecfd01b290545a349e1de017f1dc4d`. Comprobaciones locales del 2026-12-29 con Python 3.12, PostgreSQL desechable y datos sintéticos.

| Comprobación | Resultado |
|---|---|
| Rojo inicial | `pytest tests/test_product_reviews.py`: 21 fallos antes del código |
| Rojo de FR-008 | Cinco pruebas nuevas fallaron antes de separar tiendas. Una se redujo después: comprobaba también la coincidencia aproximada, que no garantiza esa prioridad |
| Pruebas de PostgreSQL | No se ejecutaron en rojo. La de cadenas simultáneas falló primero por un error de la propia prueba, no por el producto |
| Suite completa con PostgreSQL | `TEST_DATABASE_URL=… pytest -q`: 308 superadas, 1 omitida (OCR real, sin Tesseract local) |
| Compilación web | `npm run build`: correcta |
| Navegador | `scripts/verify_mobile_ui.py`, con y sin `UI_TEST_PRIVATE_INVITE=1`: correcto, con la API simulada. No se probó navegador y servidor real juntos |
| Spectra | `validate` correcto; trazas en iteración 10 con los mismos 2 huecos críticos y 2 mayores históricos |
| Baseline | `python scripts/verify_adoption.py` con Python 3.12: correcto |

| Requisito | Tarea | Código | Prueba |
|---|---|---|---|
| FR-001 a FR-005, FR-007 | T003 | `app/api/product_reviews.py`, `app/application/product_reviews.py` | `tests/test_product_reviews.py`, `tests/test_postgres.py` |
| FR-006 | T004 | `web/src/review.tsx`, `web/src/main.tsx`, `web/src/mobile.tsx` | `scripts/verify_mobile_ui.py` |
| FR-008 | T003b | `app/application/receipt_ingestion.py`, `app/infrastructure/normalization/matchers.py` | `tests/test_product_reviews.py`, `tests/test_postgres.py` |

`scripts/verify_mobile_ui.py` ahora vacía el registro de llamadas tras el recorrido nuevo, y por eso el recuento de recargas de despensa y gasto baja de 2 a 1. Es la única comprobación existente que cambia; SC-002 se cumple en `pytest`.

**Límites**: Spec Kit no se ejecutó para esta carpeta; los documentos siguen de forma breve la estructura usada en la 702. Un agente escribió especificación, pruebas y código. No hay prueba con tickets reales ni despliegue. Los tickets anteriores sin tienda no se corrigen.
**Revisión independiente**: pendiente.
