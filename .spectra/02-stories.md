# 02 · Historias
- US-001 MUST: Como responsable de compras quiero interpretar texto de un ticket para revisar importes y campos ambiguos. Observado; AC-001 y AC-002.
- US-002 MUST: Como responsable de compras quiero conservar líneas y normalizar productos para comparar precios propios. Servicio interno observado; AC-003.
- US-003 MUST: Como responsable de compras quiero guardar un ticket desde la aplicación para no depender de archivos manuales. Implementado en API autenticada 0.2.0 con compras pendientes/confirmadas; AC-004. No demuestra conexión del prototipo visual.
- US-004 SHOULD: Como responsable de compras quiero conservar una compra documentada aunque falte su fecha sin atribuirla a un mes incorrecto. Registro manual; AC-005.
- US-005 SHOULD: Como responsable de compras quiero que una compra confirmada actualice las existencias. Proyección de compras confirmadas implementada transaccionalmente en 0.2.0; consumo/reservas fuera de alcance. AC-006.

- US-006 MUST: Como responsable de compras quiero comparar hasta tres ofertas vigentes por cadena y globales para mi cesta y CP, separando referencias sin localización. AC-011 y AC-012. Candidato 0.3.0; cobertura por cadena explícita.
- US-007 SHOULD: Como responsable de compras quiero un asesor que calcule el desembolso de mi cesta sin comprar ni inventar ahorro conseguido. AC-013. Asesor determinista inicial, sin modelo de lenguaje.

- US-008 MUST: Como familia nueva quiero configurar y editar mi propio nombre, zona, tiendas y cesta sin heredar preferencias ajenas ni una demostración. AC-014. Contrato de privacidad vigente.

- US-009 MUST: Como familia quiero navegar Inicio, Despensa, Captura, Menús y Ahorro, con el comparador integrado y datos privados reales o estados vacíos honestos. AC-015.
- US-010 MUST: Como familia quiero obtener un borrador desde una foto y corregir solo lo que se haya leído mal antes de guardar una compra. AC-016 y AC-026.

- US-011 MUST: Como familia quiero decir qué producto es una línea que la app no reconoce para no volver a responderlo en esa tienda. AC-018. Resolución manual 0.5.0, sin IA.

- US-012 MUST: Como persona de la familia quiero entrar tocando mi propio enlace, sin contraseña, y seguir dentro al recargar; como responsable quiero invitar y quitar el acceso de cada persona. AC-019. Contrato 705.

- US-013 MUST: Como familia quiero decidir si se usa la IA, sabiendo antes qué datos salen, quién los recibe y cuánto se puede gastar, y apagarla cuando quiera. AC-020. Contrato 706.

- US-014 MUST: Como familia quiero ver los textos y nombres de productos exactos que saldrían hacia la IA, y quitar los que quiera, antes de enviar nada. AC-022. Contrato 707.

- US-015 MUST: Como persona que estrena la app quiero empezar creando mi casa desde el enlace de la beta, para usarla con mis propios datos; como operador quiero repartir un solo enlace y poder apagarlo. AC-023 y AC-024. Contratos 708 y 710.

- US-017 MUST: Como familia quiero corregir un ticket mal leído, apuntar compras de cualquier tienda y borrar un ticket repetido o equivocado, para que mis gastos sean los reales. AC-026 y AC-027. Contrato 711.

- US-016 MUST: Como familia quiero enviar los textos que he revisado y recibir propuestas que puedo aceptar con un toque, para reconocer productos con menos trabajo sin perder la decisión. AC-025. Contrato 710.
