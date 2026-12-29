# Tareas: propuestas de IA con privacidad y gasto controlados

**Entrada**: [spec.md](spec.md) y [plan.md](plan.md). Cada fase espera a que la anterior esté fusionada. En cada una, las pruebas se registran en rojo antes del código.

## Fase 0 · Aprobación

- [ ] T001 El responsable acepta o cambia las tres decisiones pendientes de la especificación.

## Fase 1 · Permiso y gasto, sin proveedor

- [ ] T002 Pruebas que fallan: apagado por defecto, doble permiso, aviso caducado y retirada (US-013, FR-010).
- [ ] T003 Pruebas que fallan en PostgreSQL: familias simultáneas al borde del límite, dos pantallas, corte después de reservar y cambio de mes (FR-011 a FR-014, SC-003).
- [ ] T004 Tablas, `NEW_TABLES`, reserva y prueba sobre una base 0.5.0 existente.
- [ ] T005 Rutas y pantalla del permiso, con el aviso de datos y conservación.

## Fase 2 · Filtro y vista previa, sin proveedor

- [ ] T006 Pruebas que fallan del filtro con textos personales sintéticos y productos legítimos parecidos (FR-003, FR-004, SC-004).
- [ ] T007 Pruebas que fallan: candidatos aprendidos en otra tienda, producto ajeno, 41 dudas, 121 caracteres y huella cambiada (FR-006 a FR-008).
- [ ] T008 Servicio y pantalla de vista previa con elección de textos (US-012, FR-005).

## Fase 3 · Propuestas

Depende de las fases 1 y 2. No empieza si falta alguna de sus pruebas.

- [ ] T009 Prueba que falla: el adaptador no puede llamarse sin permiso, huella y reserva (FR-015).
- [ ] T010 Pruebas que fallan sobre la petición completa: campos permitidos, esquema sin textos, sin identificador de usuario, sin reintentos y registros sin contenido (FR-001, FR-002, FR-012, FR-019).
- [ ] T011 Pruebas que fallan: instrucciones dentro del texto, códigos ajenos o repetidos, rechazo, salida cortada, espera agotada y permiso retirado durante la llamada (FR-013, FR-018).
- [ ] T012 Interfaz del proveedor y adaptador de Claude (FR-009, FR-017, FR-020).
- [ ] T013 Trasladar la cobertura de `tests/test_family_isolation.py` y `tests/test_ingestion.py`; después, quitar la aceptación automática (FR-016).
- [ ] T014 Mostrar propuestas y confirmar mediante la ruta de 703.

## Fase 4 · Medición

- [ ] T015 Publicar las 580 líneas sintéticas etiquetadas antes de llamar a ningún modelo.
- [ ] T016 Con clave y permiso de gasto del responsable, medir Sonnet 5.6 y Haiku 5.5 (SC-001, SC-002, SC-005).
- [ ] T017 Elegir modelo. Si ninguno cumple, la IA queda apagada.

## Fase 5 · Antes de activar

- [ ] T018 Comprobar en la cuenta real retención, espacio de trabajo, límite de consola y precios (FR-009).
- [ ] T019 Actualizar `docs/data-privacy.md`, capas Spectra, guía y baseline; caso complementario en family-ledger-qa.
- [ ] T020 Comprobaciones completas (SC-006) y revisión independiente. Activar y desplegar son decisiones aparte del responsable.
