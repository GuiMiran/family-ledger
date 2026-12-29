# Evidencia

**Estado: candidata, pendiente de revisión del responsable e independiente.** Base `6c3e729` (0.14.0). Se programó sobre `4a4242c` y las comprobaciones se repitieron al pasar a la base actual. Comprobaciones locales del 2026-12-29 con Python 3.12, `anthropic` 2.25.0, PostgreSQL desechable y datos sintéticos. **No se ha hecho ninguna llamada a Claude ni se ha usado ninguna clave real.**

| Comprobación | Resultado |
|---|---|
| Rojo inicial | `pytest tests/test_ai_suggestions.py`: no se podía importar, porque los módulos no existían. No hubo rojo prueba a prueba. La prueba nueva de PostgreSQL no se ejecutó en rojo |
| Suite completa con PostgreSQL | `TEST_DATABASE_URL=… pytest -q`: 581 superadas y 1 omitida (OCR real, sin Tesseract local). Antes hubo un fallo intermitente ajeno, explicado abajo |
| Navegador contra servidor real | `scripts/verify_access_ui.py`: enviar lo marcado, ver una propuesta y un «no lo sabe», y confirmar con un toque. Claude se sustituye por un doble local |
| Navegador con API simulada | `scripts/verify_mobile_ui.py`, con y sin `UI_TEST_PRIVATE_INVITE=1`: correcto; sin clave no aparece nada nuevo |
| Spectra y baseline | `spectra validate` y `scripts/verify_adoption.py`: correctos; se mantienen los 2 huecos críticos y 2 mayores históricos |
| Puerta de family-ledger-qa | No ejecutada en local, porque necesita Docker. La prueba el check `QA gate` |

| Requisito | Código | Prueba |
|---|---|---|
| FR-001 | `app/main.py`, `app/infrastructure/claude_suggestions.py` | `tests/test_ai_suggestions.py` |
| FR-002, FR-006 | `app/domain/suggestions.py` | `tests/test_ai_suggestions.py` |
| FR-003 a FR-005, FR-007 a FR-010, SC-002 | `app/application/ai_suggestions.py`, `app/api/ai_preview.py` | `tests/test_ai_suggestions.py`, `tests/test_postgres.py` |
| FR-011 | `app/infrastructure/claude_suggestions.py` | `tests/test_ai_suggestions.py` |
| FR-012 | `app/application/receipt_ingestion.py` | `tests/test_ingestion.py`, `tests/test_family_isolation.py` |
| Historia | `web/src/ai.tsx`, `web/src/review.tsx` | `scripts/verify_access_ui.py` |

## Pruebas existentes que cambian

- `tests/test_ai_preview.py`: se retira la que exigía que no existiera ninguna ruta de envío. La sustituye la que limita la llamada a un solo lugar.
- `tests/test_ingestion.py` y `tests/test_family_isolation.py`: donde una IA simulada aceptaba productos sola, ahora responde la familia. Se retira la comprobación del umbral de 0,85, que ya no existe. El rechazo de productos ajenos o inventados por la IA se prueba en `tests/test_ai_suggestions.py`.

## Fallo intermitente

`test_postgres_closing_a_home_beats_simultaneous_entries_and_invites` falló en una suite completa anterior al cambio de base. Repetida sola con este cambio, falló 3 de 12 veces y después 0 de 12. En la base `4a4242c` no falló en 50 repeticiones. PostgreSQL registra un interbloqueo entre entrar con un enlace y cerrar la casa, en `app/application/family_access.py`, que este cambio no toca; la respuesta es un 503 que se puede reintentar. Lo corrige el PR 19, ya incluido en la base: con ella, la prueba pasó 12 de 12 veces.

## Historial

Main avanzó varias veces durante el trabajo. Tras los PR 19 y 20 se repitió el commit de planificación sobre main y se unió encima la rama ya publicada, sin reescribirla; por eso ese commit aparece más de una vez. `INV-SDD-001` falló en `6cba7c7` porque GitHub le pasó la base anterior, `b0049d5`. Con `5b859dc` pasa sobre el mismo commit. Se actualizó la base en el pull request; la comprobación no se ha tocado.

El borrado de tickets del PR 20 elimina también las propuestas, porque se guardan en la propia duda.

## Límites

- No se conocen el acierto, el coste ni la duración reales. Las pruebas de la petición usan la biblioteca real con un transporte simulado: no demuestran que Anthropic la acepte.
- La pausa tras un error de configuración vive en la memoria de cada proceso.
- Las instrucciones a Claude no se han medido con textos reales ni sintéticos.
- Spec Kit no se ejecutó.

**Revisión independiente**: pendiente.
