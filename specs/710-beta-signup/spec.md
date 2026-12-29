# Especificación: crear mi casa con un solo enlace de beta

**Creada**: 2026-12-29 · **Estado**: candidata, pendiente de revisión del responsable
**Origen**: el responsable quiere que la app empiece creando tu casa, con un solo enlace que se pasa a los probadores de la beta.
**Cambio de diseño**: sustituye el alta de la 709, con un enlace por familia y el nombre de la persona puesto por el operador. Tras verla, el responsable pidió un enlace común y ningún nombre puesto por él.
**Autorización**: petición directa del responsable. El diseño concreto lo aprueba o cambia al revisar el PR.
**Base**: family-ledger `b0049d543f2306e14aed9c5f34aea344f10b8ca6`

## Problema

En 0.11.0 el operador crea un enlace para cada persona y escribe su nombre. Eso no sirve para probar la app como lo haría cualquiera que la estrena.

## Contexto de dominio

- Se conservan: BR-016, INV-004 y AC-019.
- Cambian US-015, BR-020, OP-014, OP-015, AC-023 y AC-024: el operador ya no crea casas, reparte un enlace de beta.
- Cambia BR-014 en un punto: hay registro, pero solo con el enlace de beta vigente.

## Historias (P1)

1. **CUANDO** el operador crea el enlace de beta, **ENTONCES** obtiene un solo enlace para enviarlo a quien quiera.
2. **CUANDO** alguien lo abre por primera vez, **ENTONCES** la app empieza en «Crea tu casa», pide su nombre y el de la casa, y entra en una casa vacía que administra.
3. **CUANDO** termina, **ENTONCES** recibe su enlace personal para volver a entrar o usar otro móvil.
4. **CUANDO** alguien que ya está dentro abre el enlace de beta, **ENTONCES** entra en su casa y no crea otra.
5. **CUANDO** el operador apaga o cambia el enlace de beta, **ENTONCES** el anterior no crea más casas y las creadas siguen igual.

## Requisitos

- **FR-001** Solo el operador crea, cambia o apaga el enlace de beta. Hay uno como máximo, caduca a los 30 días y solo se guarda su resumen SHA-256.
- **FR-002** El enlace de beta solo sirve para crear una casa nueva: no da acceso a ninguna existente.
- **FR-003** Casa, persona, sesión y enlace personal se crean en una transacción. Máximo 20 casas en total, también con altas simultáneas.
- **FR-004** Los intentos con enlaces no válidos comparten el límite de intentos existente.
- **FR-005** Quien lleva una casa puede pedir otro enlace personal sin cerrar sus dispositivos; el anterior deja de valer.
- **FR-006** El operador sigue viendo solo el nombre de cada casa, quién la lleva y su último acceso, y puede cerrar su acceso o renovar su enlace.
- **FR-007** El cambio de base de datos solo añade una tabla.
- **FR-008** La puerta de calidad usa la versión ya fusionada de family-ledger-qa que corrige los fallos al azar en integración (PR 3, `bdf4c61`).

## Criterios de éxito

- **SC-001** Cada historia tiene prueba automática, y el alta completa se prueba con servidor y navegador reales. La concurrencia se prueba en PostgreSQL.

## Riesgo aceptado por diseño

Quien reciba el enlace de beta reenviado puede crear una casa vacía. No ve datos de nadie. Lo limitan la caducidad, el máximo de 20 casas y poder apagarlo.

## Fuera de alcance

Alta sin enlace, contraseñas, correo de recuperación, cambiar el nombre de la casa y borrar casas.
