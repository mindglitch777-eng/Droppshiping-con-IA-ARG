# Fuentes de datos y herramientas

Auditoría del 31/12/2026. "Sin verificar" significa que no pude leer la fuente oficial; no lo tomes como cierto.

## Automatizadas en este repositorio

| Fuente | Qué aporta | Costo y límite | Clave | Límite real del dato |
|---|---|---|---|---|
| [YouTube Data API](https://developers.google.com/youtube/v3/determine_quota_cost) | Videos, vistas, me gusta, comentarios | Cupo gratuito: 100 búsquedas y 10.000 unidades por día | `YOUTUBE_API_KEY` | [No se pueden guardar estadísticas de terceros más de 30 días ni calcular métricas propias con ellas](https://developers.google.com/youtube/terms/developer-policies) |
| [Mercado Libre: tendencias](https://global-selling.mercadolibre.com/devsite/trends-gs) y [más vendidos](https://developers.mercadolibre.com.ar/mas-vendidos-en-mercado-libre) | 50 búsquedas por semana y 20 más vendidos por categoría | La documentación leída no menciona precio | `ML_ACCESS_TOKEN` | Da posiciones, no unidades vendidas. Un usuario sin permiso recibe 403 |
| Google Trends, "Tendencias ahora" (RSS) | Lo que explota hoy en cada país | Sin clave. Formato sin documentación encontrada | No | Son temas generales, no demanda de productos |
| [Wikipedia, visitas](https://doc.wikimedia.org/generated-data-platform/aqs/analytics-api/documentation/access-policy.html) | Interés por tema y estacionalidad | Sin clave, licencia CC0, un pedido por vez | No | Por idioma, no por país. Señal indirecta |
| [DolarAPI](https://dolarapi.com/docs/argentina/ambito) | Dólar oficial | Sin clave. Límites no publicados en la página leída | No | Proyecto de terceros. La fuente de referencia sigue siendo el Banco Nación |

Los recolectores se probaron con respuestas simuladas, armadas según la documentación. Falta la primera corrida contra las APIs reales: el entorno donde se escribieron tiene bloqueados esos sitios.

## Útiles, pero a mano o con condiciones

| Fuente | Situación |
|---|---|
| Google Trends por término | La [API oficial](https://developers.google.com/search/apis/trends) sigue en alfa y se entra por solicitud. Mientras tanto, exportar el CSV desde la web |
| Meta Ad Library | La [API](https://transparency.meta.com/researchtools/ad-library-tools) cubre anuncios políticos y los entregados en la Unión Europea. Para anuncios comerciales de Argentina o EE. UU. hay que mirar la web a mano |
| Reddit | [Pide aprobación previa y el uso gratuito es no comercial](https://www.activepieces.com/blog/reddit-api-access-in-2026-how-to-get-started) (fuente secundaria). Este proyecto es comercial: no se automatiza. Leerlo a mano sirve |
| Amazon | [PA-API quedó dada de baja](https://affiliate-program.amazon.com/creatorsapi/docs/en-us/paapiv5-deprecation); la reemplaza Creators API, del programa de afiliados. Requisitos sin verificar |
| eBay | [Los permisos de producción se tramitan con contrato de socio](https://www.developer.ebay.com/api-docs/buy/buy-requirements.html). No conviene en esta etapa |
| CJ Dropshipping | [API con 1 pedido por segundo en cuentas gratuitas](https://developers.cjdropshipping.com/en/api/start/limit.html) y cupo diario por puntos. Sirve para costo y stock en EE. UU., pero hay que crear una cuenta |
| TikTok, Pinterest, Google Shopping, Instagram | Sin una API gratuita verificada para esto. Lectura manual de páginas públicas |

## Herramientas conectadas a Claude

| Herramienta | Estado al 31/12/2026 |
|---|---|
| Búsqueda y lectura web | Funciona. Es la vía principal hoy. Varios sitios, Mercado Libre entre ellos, rechazan la lectura |
| vidIQ | 0 créditos. El plan repone hasta 150 el 15/01/2027 |
| Apify, HasData, Composio | Cobran por uso. No se usaron |
| Canva, Netlify, Supabase, Cloudflare | Disponibles para marca, tienda y base en línea. No hacen falta todavía |
| Contenedor de trabajo | Python 3.13, Node 22 y navegador para pruebas. Bloquea casi todos los sitios de investigación, por eso los recolectores están pensados para GitHub Actions o tu máquina |

## Cobros en Estados Unidos

- [Shopify Payments no admite Argentina](https://help.shopify.com/en/manual/payments/shopify-payments/supported-countries): vender a EE. UU. desde acá exige un procesador externo.
- [PayPal cobra 5,40 % + USD 0,30](https://www.paypal.com/ar/webapps/mpp/merchant-fees) a un vendedor argentino con comprador del exterior, y 3,50 % más al retirar a un banco de EE. UU. La calculadora suma los dos.
- [Shopify Basic](https://www.shopify.com/pricing?section=1): USD 39 por mes más 2 % por venta con cobro externo.
- Pendiente: plazo de acreditación de PayPal. El impuesto sobre las ventas se toma en cero porque [suele obligar recién desde USD 100.000 por estado](https://taxcloud.com/blog/sales-tax-nexus-by-state/); lo tiene que validar un contador.

## Cómo conseguir las claves

**YouTube.** En [Google Cloud](https://console.cloud.google.com/): crear un proyecto, habilitar "YouTube Data API v3" y crear una clave de API en "Credenciales". Conviene restringirla a esa API.

**Mercado Libre.** Crear una aplicación en [Mercado Libre Developers](https://developers.mercadolibre.com.ar/) con una cuenta propia y generar el token. Pasos y duración del token sin verificar: esa parte de la documentación no se pudo leer.

**Dónde cargarlas.** En tu máquina, como variable de entorno. En GitHub: [Settings, Secrets and variables, Actions, New repository secret](https://docs.github.com/en/actions/security-for-github-actions/security-guides/using-secrets-in-github-actions). Nunca en un archivo ni en un chat.

## Repositorio público y GitHub Actions

En un repositorio público, los archivos y registros de cada corrida quedan a la vista. Por eso `recolectar.yml` no recolecta nada mientras este lo sea. Con el repositorio privado, el plan gratuito incluye [USD 12 de cómputo y 500 MB por mes](https://docs.github.com/en/billing/concepts/product-billing/github-actions), y sin medio de pago cargado se frena al agotarse en lugar de cobrar.
