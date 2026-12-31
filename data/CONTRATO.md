# Contrato de datos compartido (v1)
Cuatro frentes trabajan en paralelo. Cada uno escribe SOLO sus archivos; el frente Sistema los importa a SQLite.
Formato: JSONL UTF-8, un objeto por línea. Informes en Markdown, en español.

| Archivo en data/ | Dueño |
|---|---|
| suppliers_ar.jsonl, products_ar.jsonl, niches_ar.jsonl, report_ar.md | Argentina |
| suppliers_us.jsonl, products_us.jsonl, niches_us.jsonl, report_us.md | Estados Unidos |
| videos.jsonl, content_ideas.jsonl, content_signals.jsonl, report_content.md | Contenido |
| código, base, scoring, dashboard, PROGRESS.md, informe final | Sistema |

## Reglas
- Todo valor investigado es {"value":…, "status":…, "source_url":…, "accessed":"AAAA-MM-DD", "note":…}.
- status: CONFIRMADO | DECLARACION_PROVEEDOR | ESTIMACION | HIPOTESIS | DESCONOCIDO. Si falta: value null + DESCONOCIDO. Nunca completar con inventos.
- Dinero: value numérico, más "currency" (ARS|USD).
- Identificadores: sup-ar-001, sup-us-001, prd-ar-001, prd-us-001, nch-<slug> (mismo slug en ambos mercados), vid-0001.

## Campos (id, name, market, niche_id, supplier_id y product_id son texto simple)
- suppliers: id, name, market, website, warehouse_location, categories, catalog, costs, min_order, subscription, commissions, shipping, processing_time, delivery_time, tracking, packaging, white_label, returns, warranty, integrations, api, order_automation, eligibility, verification_level (1-6 del pedido original; solo leer su web da como máximo 2)
- products: id, name, market, niche_id, supplier_id, description, problem, sale_price, supplier_price, shipping_cost, competitors, demand, trend, interest_evidence, visual_demo, content_potential, return_risk, branding
- niches: id, name, market, demand, trends, problems, popular_products, competition, saturation, avg_price, differentiation, viral_potential, expansion
- content_signals: product_id o niche_id, demand_signal, purchase_intent, formats, top_hooks
- videos: id, product_id, niche_id, platform, url, title, channel, views, published, duration_s, format, hook, structure, comment_signals
- content_ideas: product_id, n, hook, development, demo, cta, duration_s, format, resources

Agregar campos está bien; renombrarlos no.

Los videos que vienen de la API de YouTube llevan `origin: "youtube_api"` y `accessed`. También se lee `youtube/videos_descubrimiento.jsonl`; los marcados `contenido_india: true` no entran al panel. A los 30 días el importador oculta sus vistas hasta volver a consultarlas.

## v1.1: agregado opcional para que el scoring sea calculable (frente Sistema)
Lo de arriba sigue igual. Son campos extra DENTRO del mismo objeto {"value":…}. Si no hay evidencia, no lo pongas: el sistema lo cuenta como dato faltante.
- "level": entero 1 a 5 = cuánto hay de lo que nombra el campo (5 = muchísimo), siempre apoyado en lo que dice value/note.
  - products: demand, trend, visual_demo, content_potential, competitors (5 = muy competido), return_risk (5 = muy riesgoso), branding
  - niches: demand, trends, competition, saturation, differentiation, viral_potential, expansion
  - content_signals: demand_signal, purchase_intent
- "days_min" y "days_max": números, en suppliers.delivery_time y suppliers.processing_time.
- "bool": true/false, en suppliers.tracking, white_label, returns y api, cuando se sabe.
- suppliers.min_order: value numérico en unidades si se sabe (1 = desde una unidad).
- suppliers.subscription: value numérico MENSUAL con "currency" y, si hay plan gratis útil, 0.
- products.shipping_cost: lo que cuesta mandar UN pedido al cliente, en la moneda del mercado. Si el precio al público ya incluye envío, decilo en note.
- products: "equivalent_price" opcional, con moneda: el equivalente más barato visto. Si está 15 % o más por debajo de sale_price, el producto no puede ser candidato hasta aclararlo.
- products: "weight_g" opcional, y "supplier_ids_alt" (lista de ids) si hay proveedor alternativo; baja la penalización por dependencia.
- Comisiones de cobro, tienda e impuestos: en el informe de cada mercado, con fuente. De ahí se cargan en la calculadora.
