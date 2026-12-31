# Metodología de investigación

## Qué lleva cada dato

Valor, estado, URL, fecha de consulta y una nota si hace falta. El país sale del registro al que pertenece. El formato exacto está en [CONTRATO.md](data/CONTRATO.md).

| Estado | Cuándo se usa | Equivale en el pedido a |
|---|---|---|
| `CONFIRMADO` | Se leyó en la fuente y cualquiera puede repetirlo: un precio publicado, una vista de video | Dato confirmado |
| `DECLARACION_PROVEEDOR` | Lo dice el interesado sobre sí mismo: plazos, stock, comisiones | Dato confirmado a medias: falta prueba |
| `ESTIMACION` | Se calculó o vino de una fuente secundaria | Estimación |
| `HIPOTESIS` | Razonamiento propio sin fuente | Hipótesis |
| `DESCONOCIDO` | No se encontró | Información pendiente |

La confiabilidad sale de ese estado y resta puntos: lo confirmado no resta y lo desconocido resta el máximo.

## Orden de las fuentes

1. Fuente oficial o página del producto.
2. Dato de una API oficial.
3. Medio o informe con autor y fecha.
4. Blog o comparador: alcanza para estimar, no para confirmar.

Si dos fuentes se contradicen, se carga la de mayor nivel y la otra va en la nota con su URL.

## Cuándo la demanda está comprobada

Hacen falta dos señales independientes, y una tiene que ser de compra:

- **De compra:** puesto en más vendidos, unidades vendidas publicadas, reseñas con fecha reciente.
- **De interés:** Google Trends, tendencias de Mercado Libre, comentarios que preguntan precio o dónde comprar.

Que muchas tiendas ofrezcan un producto muestra oferta, no ventas. Las vistas de un video tampoco son ventas.

## Proveedores

| Pedido | Nivel en el sistema |
|---|---|
| No verificado | 1 |
| Parcialmente verificado | 2 y 3 |
| Verificado | 4 a 6. Pide `verification_evidence`: respuesta por escrito, cuenta creada o pedido de prueba |
| Descartado | Se anota el motivo y no se le asignan productos |

Un directorio que solo conecta con vendedores no es proveedor de fulfillment. Para serlo tiene que guardar y despachar.

## Decisión

Un puntaje alto no aprueba nada por sí solo. Para aprobar un producto hacen falta demanda con datos, margen calculado con todos los costos, más de una referencia de precio y proveedor en nivel 4 o más.
