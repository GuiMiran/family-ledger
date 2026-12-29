# Especificación: cada familia da de alta su propia casa

**Creada**: 2026-12-29 · **Estado**: candidata, pendiente de revisión del responsable
**Origen**: el responsable prefiere ser superadministrador y que cada familiar, al entrar, dé de alta su casa y reparta sus enlaces.
**Autorización**: petición directa del responsable. El diseño concreto lo aprueba o cambia al revisar el PR.
**Base**: family-ledger `a36b390825d76b155c72b61051af9b89bfbd2023`

## Problema

En 0.9.0 el responsable tiene que poner nombre a casas que no son suyas, y la persona invitada se encuentra una casa ya hecha.

## Contexto de dominio

- Se conservan: BR-016, INV-004, AC-019 y el resto de BR-020 y AC-023.
- Cambian US-015, BR-020 y OP-014: el nombre lo pone quien lleva la casa.
- Se añaden: OP-015 y AC-024.

## Historia (P1)

1. **CUANDO** el operador escribe para quién es, **ENTONCES** obtiene un enlace personal de alta y la casa figura como pendiente.
2. **CUANDO** esa persona abre el enlace, **ENTONCES** se le pide solo el nombre de su casa y, al guardarlo, queda dentro como quien la administra.
3. **CUANDO** recarga o vuelve a abrir el enlace sin haber terminado, **ENTONCES** se le vuelve a pedir el nombre; si ya terminó, entra directamente.
4. **CUANDO** termina, **ENTONCES** el operador ve el nombre de la casa en su lista.

## Requisitos

- **FR-001** El operador solo indica el nombre de la persona.
- **FR-002** Solo quien lleva la casa la da de alta, y una sola vez. Repetir el mismo nombre no falla; otro nombre se rechaza.
- **FR-003** Sigue sin haber registro público: un enlace distinto por familia, anulable, con el límite de 20 casas.
- **FR-004** Las casas creadas con 0.9.0 conservan su nombre y no se les pide.
- **FR-005** No hay cambios de esquema.

## Criterios de éxito

- **SC-001** Cada escenario tiene prueba automática, y el alta completa se prueba con servidor y navegador reales.

## Fuera de alcance

Un enlace único para todas las familias, cambiar el nombre después y las exclusiones de la 708.
