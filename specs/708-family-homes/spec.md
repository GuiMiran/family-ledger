# Especificación: una casa aparte para cada familia

**Creada**: 2026-12-29 · **Estado**: candidata, pendiente de revisión del responsable
**Origen**: el responsable quiere que su hermano, sus padres y su hermana tengan cada uno su propia familia en la app.
**Autorización**: petición directa del responsable. El diseño concreto lo aprueba o cambia al revisar el PR.
**Base**: family-ledger `7507f837964bf3a6bdf3a637795dca72a68fa136`

## Problema

Desde la app solo se puede invitar a la casa de quien administra. Una persona de otra casa vería tickets ajenos y mezclaría los suyos.

## Contexto de dominio

- Se conservan: BR-007, BR-012, BR-014, BR-016, INV-004 a INV-008, AC-007, AC-008, AC-019.
- Cambia BR-017 en un punto: también puede activar la IA de su casa la persona que la administra. Hoy no hay ninguna IA conectada.
- Se añaden: US-015, BR-020, OP-014 y AC-023. La 707, en el PR 15, reserva los números anteriores.

## Historia (P1)

Como responsable quiero crear la casa de otra familia y enviar un enlace a quien la vaya a llevar.

1. **CUANDO** escribo el nombre de la casa y de la persona, **ENTONCES** se crea vacía y obtengo un enlace para esa persona.
2. **DADO** ese enlace, **CUANDO** lo abre, **ENTONCES** entra en su casa, sin ningún dato de la mía, y puede invitar a los suyos.
3. **CUANDO** miro la lista, **ENTONCES** veo el nombre de cada casa, quién la lleva y cuándo entró por última vez. No veo sus compras ni a quién ha invitado.
4. **CUANDO** quito el acceso a una casa, **ENTONCES** nadie de esa casa puede entrar, sus datos se conservan y las demás casas siguen igual.
5. **CUANDO** creo un enlace nuevo para una casa, **ENTONCES** la persona que la lleva recupera el acceso y su enlace anterior no vale.

## Requisitos

- **FR-001** Solo la sesión del enlace del operador crea, lista, renueva o cierra casas. No hay registro público.
- **FR-002** Quien lleva una casa administra solo los accesos de esa casa.
- **FR-003** Nadie puede quitarse a sí mismo la administración, y quien lleva una casa no aparece como persona que se pueda quitar en ella.
- **FR-004** Crear la casa, la persona y el enlace ocurre en una sola transacción. Máximo 20 casas.
- **FR-005** La lista de casas no incluye compras, importes, perfiles ni personas invitadas.
- **FR-006** Cerrar una casa anula a la vez todos sus enlaces y sesiones, también frente a entradas simultáneas.
- **FR-007** El cambio de base de datos solo añade una tabla. Los accesos existentes no cambian.

## Criterios de éxito

- **SC-001** Cada escenario tiene prueba automática y la concurrencia se prueba en PostgreSQL.
- **SC-002** Las pruebas existentes de acceso y aislamiento pasan sin cambiar sus comprobaciones.

## Fuera de alcance

Borrar una casa con sus datos, mover a alguien de casa, pertenecer a dos casas y comparar gastos entre casas. Quien opera el servidor y la base de datos sigue pudiendo acceder a los datos por esa vía; la app no los muestra.
