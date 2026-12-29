# Plan: reconocer productos con IA

> **Sustituida en parte**: la revisión manual se construyó en [703](../703-manual-product-review/spec.md) y la fase con IA se redefine en [704](../704-ai-proposal-privacy-budget/spec.md). No programar la IA a partir de este documento.

**Especificación**: [spec.md](spec.md) · **Fecha**: 2026-12-29

## Resumen

Primero se construye la revisión manual, útil sin IA. Después se añade Claude como fuente de propuestas, y se activa solo si supera la prueba comparativa.

## Contexto técnico

- Python 3.12 o superior, FastAPI, SQLAlchemy 2, PostgreSQL y SQLite; React y TypeScript en `web/`.
- Dependencia nueva: SDK oficial `anthropic`, con versión acotada al implementarlo.
- Modelo inicial: `claude-sonnet-5-6`. `claude-haiku-5-5` se mide como alternativa más barata. Los dos quedan sin retención por defecto según la [documentación consultada el 2026-12-29](https://platform.claude.com/docs/en/build-with-claude/api-and-data-retention); se vuelve a comprobar antes de activar.
- Pruebas: pytest, PostgreSQL en CI y recorrido de navegador con respuestas simuladas. CI no llama a Claude ni guarda claves.

## Comprobación de reglas

| Regla | Cómo se cumple |
|---|---|
| INV-SDD-001 | Planificación en el primer commit; contratos y pruebas antes del código dependiente |
| INV-004, BR-007 | La familia sale del token; toda consulta une revisión, línea y ticket con esa familia |
| INV-005 | Resolver una línea es una única transacción |
| BR-013, INV-008 | La captura de fotos no se modifica |
| POL-004 | Conjunto de prueba enteramente sintético |

## Diseño

### Rutas

| Ruta | Función |
|---|---|
| `GET /api/v1/product-reviews` | Líneas pendientes propias, con propuesta si existe |
| `GET /api/v1/products` | Buscar en el catálogo visible |
| `POST /api/v1/product-reviews/{id}/resolve` | Elegir un producto existente o crear uno |
| `POST /api/v1/receipts/{id}/product-suggestions` | Pedir propuestas para un ticket confirmado |
| `GET` y `PUT /api/v1/ai/settings` | Consultar y cambiar el permiso de la familia |

La pantalla pide las propuestas al abrir la revisión. Así no hace falta un proceso en segundo plano que pueda perder trabajo al reiniciar.

### Consulta de propuestas

1. Una transacción corta comprueba permisos, ticket confirmado y límite de gasto; registra la reserva y termina.
2. Se eligen hasta 8 candidatos por línea con la similitud actual y sin umbral. Máximo 60 líneas por consulta y 200 caracteres por texto.
3. Se llama a Claude con salida estructurada: código de línea, código de candidato o nombre nuevo, o ninguno. Tiempo máximo de 20 segundos y un reintento.
4. Se rechaza cualquier respuesta con parada distinta de `end_turn`, códigos desconocidos o repetidos, o nombres vacíos o demasiado largos.
5. Otra transacción vuelve a comprobar que las líneas siguen pendientes, guarda las propuestas y ajusta el coste.

No se pide al modelo una cifra de confianza, porque no estaría calibrada.

### Datos

- `normalization_reviews.ai_proposal` guarda la propuesta validada. `status` usa `pending` y `resolved`. No requiere columnas nuevas.
- Tabla nueva `ai_settings`: permiso y fecha por familia.
- Tabla nueva `ai_calls`: familia, ticket, modelo, estado, tokens, coste reservado y real. Impide dos consultas simultáneas del mismo ticket; una reserva abandonada caduca.
- Las tablas se crean con `init-db`, de forma explícita. Deben añadirse a `NEW_TABLES` en `migrations.py`; si no, una base existente se rechazaría por incompleta.

### Configuración del operador

`PRODUCT_AI_ENABLED`, `ANTHROPIC_API_KEY`, `PRODUCT_AI_MODEL` y `PRODUCT_AI_MONTHLY_LIMIT_USD`. Sin una configuración completa, el servicio queda apagado y la revisión manual funciona.

## Archivos afectados

- `app/domain/normalization/`: puerto de propuestas por lote y sus tipos.
- `app/application/`: `product_reviews.py` y `product_suggestions.py`, nuevos; `receipt_ingestion.py` pierde la aceptación automática.
- `app/infrastructure/ai/claude.py`: adaptador nuevo.
- `app/infrastructure/db/`: tablas y migración.
- `app/api/product_reviews.py`: rutas nuevas.
- `web/src/`: revisión y permiso.
- `tests/`, `scripts/evaluate_product_ai.py`, `docs/data-privacy.md`, `.spectra/` y nueva baseline en `docs/brownfield/`.

`tests/test_ingestion.py` contiene pruebas de la aceptación automática. Se reescriben porque cambia BR-004, y conservan la comprobación de aprendizaje mediante confirmación humana.

## Riesgos

| Riesgo | Respuesta |
|---|---|
| Un error confirmado falsea precios | Se muestra el texto original junto a la propuesta; deshacer queda como mejora posterior |
| El conjunto sintético no refleja tickets reales | Se declara el límite; probar con tickets propios exige un entorno privado y permiso |
| Cambian precios o política de datos | Precios en configuración y comprobación antes de activar |

## Orden y vuelta atrás

US1 puede entregarse sola. US2 y US3 van juntas y quedan apagadas. Para volver atrás se apaga `PRODUCT_AI_ENABLED`; las líneas ya confirmadas se conservan.

El control de CI exige una carpeta de cambio nueva en cada pull request. Por eso el código debe ir en este mismo pull request, sin fusionar antes la planificación.
