# 08 · Agentes
- AG-001 SHOULD · Asistente de compras: actor asistido que transcribe, identifica dudas y presenta resultados. La transcripción es revisable; no dispone de autoridad implícita para despliegues, confirmar inventario ni ejecutar pagos. AC-005.
No se incorpora un agente autónomo ejecutable. El único proveedor de IA es la conexión con Claude descrita abajo, sin clave instalada. El antiguo NullAIProposer se retiró en 0.13.0.

- AG-002 SHOULD · Asesor acotado de compras: lee perfil, recopila fuentes, valida, compara, explica y registra. Máximo una llamada por adaptador, sin bucle autónomo, sin compra/pago. `llm_used=false` en 0.3.0; no se presenta una regla como inferencia de un modelo. AC-013.

- AG-003 SHOULD · Claude para reconocer productos: propone un candidato, un nombre o «no lo sabe» para cada texto aprobado. Una llamada por envío, sin herramientas, memoria ni bucle, sin leer la base de datos ni confirmar nada. Apagado sin `PRODUCT_AI_API_KEY`. AC-025.
