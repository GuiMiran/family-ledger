# Tareas: reconocer productos con IA

> **Sustituida en parte**: la revisión manual se construyó en [703](../703-manual-product-review/spec.md) y la fase con IA se redefine en [704](../704-ai-proposal-privacy-budget/spec.md). No programar la IA a partir de este documento.

**Entrada**: [spec.md](spec.md) y [plan.md](plan.md). Ninguna tarea de código empieza antes de T001.

## Fase 0 · Aprobación

- [ ] T001 El responsable revisa la especificación y acepta o cambia SC-001, SC-002 y SC-005.

## Fase 1 · Revisión manual (US1)

- [ ] T002 Contrato de rutas en `specs/702-product-recognition/contracts/` (FR-001, FR-002).
- [ ] T003 Pruebas que fallan: resolver, repetir, conflicto, sin fecha y dos familias, en `tests/test_product_reviews.py` (FR-001, FR-002, FR-005).
- [ ] T004 Servicio `app/application/product_reviews.py` y rutas `app/api/product_reviews.py`.
- [ ] T005 Prueba en PostgreSQL de dos respuestas simultáneas a la misma línea.
- [ ] T006 Pantalla de revisión en `web/src/` y recorrido en `scripts/verify_mobile_ui.py`.

## Fase 2 · Permiso y gasto (US3)

- [ ] T007 Pruebas que fallan: apagado por defecto, doble permiso, límite mensual y coste desconocido (FR-007, FR-009).
- [ ] T008 Tablas `ai_settings` y `ai_calls`; `NEW_TABLES`; prueba sobre una base existente.
- [ ] T009 Rutas y pantalla del permiso, con el aviso de datos enviados.

## Fase 3 · Propuestas (US2)

- [ ] T010 Pruebas que fallan sobre la petición saliente completa: solo campos permitidos (FR-003, FR-004).
- [ ] T011 Pruebas que fallan: instrucciones dentro del texto, códigos ajenos o repetidos, rechazo, formato inválido y tiempo agotado.
- [ ] T012 Puerto por lote y adaptador `app/infrastructure/ai/claude.py` (FR-012).
- [ ] T013 Servicio de propuestas en dos transacciones, sin llamadas dentro de ellas (FR-008, FR-010).
- [ ] T014 Quitar la aceptación automática y adaptar `tests/test_ingestion.py` (FR-006).
- [ ] T015 Mostrar propuestas en la pantalla de revisión (FR-011).

## Fase 4 · Prueba comparativa

- [ ] T016 Publicar 120 líneas sintéticas etiquetadas antes de llamar a ningún modelo.
- [ ] T017 `scripts/evaluate_product_ai.py`: aciertos, cobertura, coste y duración de Sonnet 5.6 y Haiku 5.5. Requiere clave y permiso de gasto del responsable.
- [ ] T018 Elegir el modelo con los resultados. Si ninguno cumple SC-001 y SC-002, la IA queda apagada.

## Fase 5 · Cierre

- [ ] T019 Actualizar capas Spectra, trazabilidad, `docs/data-privacy.md`, guía de operación y baseline.
- [ ] T020 Ejecutar pytest, PostgreSQL, compilación web, navegador, Spectra y `verify_adoption.py`; completar `evidence.md`.
- [ ] T021 Cambio complementario en family-ledger-qa: IA caída, propuesta inválida y familias aisladas.
- [ ] T022 Revisión independiente. Fusión y despliegue son decisiones aparte del responsable.

## Dependencias

T001 precede a todo. La fase 1 no depende de la IA. Las fases 2 y 3 dependen de la 1, y la 4 depende de la 3. Cada prueba «que falla» se registra en rojo antes de su implementación.

## Análisis de consistencia

| Requisito | Tareas |
|---|---|
| FR-001, FR-002, FR-005 | T002 a T006 |
| FR-003, FR-004 | T010, T012 |
| FR-006 | T014 |
| FR-007, FR-009 | T007 a T009 |
| FR-008, FR-010, FR-012 | T012, T013 |
| FR-011 | T015 |
| SC-001, SC-002, SC-005 | T016 a T018 |
| SC-003, SC-004 | T003, T010, T011, T020 |
