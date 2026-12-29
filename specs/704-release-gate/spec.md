# 704 · Puerta de calidad antes de cambiar de entorno
Petición de Guido (2026-12-29): family-ledger-qa debe evaluar cada versión antes de desplegarla en otro entorno. Hoy ninguna prueba externa bloquea una fusión ni un despliegue.

Contexto Spectra: BR-008, INV-004, INV-005, BR-014, OP-004, OP-008. Regla de cambio: INV-SDD-001. Sin cambios de comportamiento del producto ni de sus capas.

## Criterios
- AC1 Cada pull request a `main` ejecuta la puerta de family-ledger-qa, fijada a un commit, sobre la imagen Docker del cambio con PostgreSQL 16.
- AC2 Cada fusión en `main` se evalúa además en el entorno de integración. La comprobación espera a que integración sirva ese mismo commit y falla si no llega.
- AC3 Si falta el secreto de integración, una prueba o el informe, el resultado es un fallo.
- AC4 Integración usa proyecto, base de datos y secreto propios, solo con familias inventadas. Los flujos no reciben credenciales de producción.
- AC5 El paso a producción está documentado: solo un commit con las dos comprobaciones en verde, copia previa y visto bueno de Guido.

## Fuera de alcance
Cambiar producción, sus datos o su versión. Lectura de fotos reales y precios de tiendas.
