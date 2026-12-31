# Arquitectura

```
adi/fuentes/ → data/crudo/ → (una persona lo lee y lo carga)
                                   ↓
data/*.jsonl  →  importer  →  SQLite  →  scoring  →  dashboard, informes, CSV
config/parametros.json (comisiones, impuestos, tipo de cambio) ─┘
```

| Carpeta | Contenido |
|---|---|
| `data/` | Investigación original: proveedores, productos, nichos, videos, ideas e informes |
| `config/` | Comisiones e impuestos por mercado, con estado y fuente. Propuestas de marca |
| `adi/` | Código: importador, puntaje, rentabilidad, automatizaciones, servidor |
| `adi/fuentes/` | Un módulo por API. Cada uno funciona solo: si falla o falta la clave, los demás siguen |
| `dashboard/` | Panel web, sin framework ni compilación |
| `database/` | Base SQLite. Se regenera con `actualizar`; el historial de precios vive ahí |
| `reports/` | Informes generados e informe estratégico |
| `tests/` | Tests. Los datos ficticios solo existen acá |

La estructura original separaba carpetas por país y por tema. Se cambió por una base única, porque el mismo dato (un producto con su proveedor, su nicho y sus videos) tenía que aparecer en varias carpetas a la vez.

Se usa solo la biblioteca estándar de Python. FastAPI y React no hacían falta para un panel de lectura, y sin ellos corre en un celular.

## Evidencia

Cada dato guarda estado, URL y fecha. El importador no acepta afirmaciones sin respaldo:

- "Confirmado" o "declaración del proveedor" sin URL baja a hipótesis.
- Un precio escrito como texto o sin moneda no entra en los cálculos.
- Un proveedor no pasa de nivel 2 si no hay `verification_evidence`, por ejemplo la respuesta por escrito del proveedor.

Cada corrección queda en la tabla `issues` y se ve en el Resumen del panel.

## Puntaje

| Componente | Peso | Señales |
|---|---|---|
| Demanda | 20 | Demanda del producto, tendencia, intención de compra en comentarios |
| Potencial viral | 20 | Potencial de contenido, demostración visual, señal en videos |
| Rentabilidad | 20 | Margen de contribución (5 a 35 %) y contribución por pedido (USD 2 a 15) |
| Proveedor | 15 | Nivel de verificación, pedido mínimo, tracking, devoluciones |
| Competencia | 10 | Competidores y saturación, al revés: menos es mejor |
| Logística | 10 | Plazo máximo (3 a 15 días) y peso del envío en el precio |
| Marca | 5 | Posibilidad de marca y de ampliar catálogo |

Los pesos se cambian en `config/parametros.json` (`pesos`), o en el panel para probar sin tocar el ranking guardado. Si no suman 100, se ajustan en proporción.

Los rangos entre paréntesis son criterio propio, no un dato de mercado. Se cambian en `adi/scoring.py`.

Penalizaciones: entrega de más de 10 días (3) o 15 (5), proveedor único (3), sin proveedor (8), saturación (3 a 5), devoluciones (1 a 6) y datos flojos o faltantes (hasta 10).

Si falta parte de un componente, se calcula con lo que hay y paga la penalización por datos. Si falta entero, vale 0.

| Clasificación | Condición |
|---|---|
| Aprobado | 70 o más, margen calculado y proveedor en nivel 4 o más |
| Candidato | 50 o más, con margen y proveedor |
| En observación | 35 o más, o precio de venta en duda: una sola referencia, o un equivalente 15 % más barato |
| Faltan datos | No hay ningún dato de demanda, no se puede calcular el margen o hay menos de la mitad de las señales |
| Descartado | Pierde plata, o menos de 35 |

## Rentabilidad

Contribución = venta − producto − envío − comisiones − impuestos − devoluciones esperadas − reembolsos esperados − otros. No incluye publicidad ni costos fijos: por eso coincide con el costo máximo para conseguir un cliente.

Ganancia neta = contribución − publicidad por pedido − costos fijos repartidos entre los pedidos del mes. ROAS mínimo = venta ÷ contribución.

Si falta un costo de mercado (impuestos, comisión de la tienda), la cuenta lo toma como cero, lo avisa en la ficha y el producto no puede quedar aprobado.

Se supone que ante una devolución la comisión de cobro no vuelve y el impuesto sobre la venta sí. El impuesto es un porcentaje único y estimado; lo tiene que validar un contador.

## Capital de trabajo

Simula la caja día por día. El proveedor cobra al entrar el pedido y la pasarela acredita después. El resultado es el pozo más hondo. Se simulan 5, 10, 20 y 50 pedidos.

| Escenario | Cancelaciones | Reembolsos | Demora extra | Retención |
|---|---|---|---|---|
| Normal | 2 % | 3 % | 0 | 0 |
| Demora | 2 % | 3 % | 14 días | 0 |
| Estrés | 5 % | 10 % | 14 días | 10 % por 90 días |

Son supuestos de simulación, no estadísticas.
