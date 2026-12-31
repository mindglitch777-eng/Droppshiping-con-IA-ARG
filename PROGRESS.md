# Avance

Última actualización: 2026-12-31

El repositorio es público, así que acá no hay resultados de la investigación: están en el panel y en los archivos privados del proyecto.

## Completado
- Auditoría de herramientas, fuentes y APIs: [docs/FUENTES.md](docs/FUENTES.md).
- Base SQLite con estado, fuente y fecha por dato, e importador con validación.
- Puntaje de 0 a 100 con pesos editables desde el panel.
- Calculadora: margen bruto, contribución, ganancia neta, ROAS mínimo, costo máximo por cliente, precio mínimo y punto de equilibrio.
- Capital de trabajo para 5, 10, 20 y 50 pedidos en tres escenarios.
- Panel para celular, con riesgos y pendientes.
- Recolectores independientes: YouTube, Mercado Libre, tendencias de Google, Wikipedia y dólar.
- Entrada de archivos de YouTube bajados en otro repositorio.
- Recuperación de la investigación desde un panel exportado.
- Metodología y hoja de ruta.
- Primera tanda de Argentina, Estados Unidos y YouTube integrada al panel privado.

## En curso
- Costos de proveedor en Estados Unidos y segunda señal de demanda en Argentina.

## Falta
- Primera corrida real de los recolectores de este repositorio: solo se probaron con respuestas simuladas.
- Plazo de acreditación de PayPal y costo de proveedor en Estados Unidos: sin eso no hay margen.
- Fases 5 a 8. Detalle en [ROADMAP.md](ROADMAP.md).

## Problemas
- El entorno de desarrollo bloquea casi todas las fuentes. Los recolectores corren en GitHub Actions o en una máquina propia.
- En un repositorio público, los resultados de Actions quedan a la vista: `recolectar.yml` no recolecta mientras lo sea.
- Mercado Libre pide token hasta para leer tendencias.
- Shopify Payments no admite Argentina, lo que encarece cobrar en Estados Unidos.
- El impuesto se modela como un porcentaje único. Lo tiene que validar un contador.

## Decisiones
- Se amplió el sistema existente en lugar de rehacerlo con la estructura de carpetas sugerida: un producto con su proveedor, nicho y videos vive en una sola base, sin copias por carpeta.
- Sin ningún dato de demanda, un producto queda en "Faltan datos": no puede ser candidato ni descartarse por puntaje.
- Si hay un equivalente 15 % más barato, el producto no puede ser candidato hasta aclararlo.
- Un costo desconocido se avisa y bloquea la aprobación.
- Los recolectores guardan datos crudos y no puntúan solos. Con YouTube, además, sus políticas lo prohíben.
- No se automatiza Reddit: el acceso gratuito es para uso no comercial.

## Próximos pasos
1. Conseguir costo y despacho por unidad de los productos mejor encaminados.
2. Comparar con Mercado Libre el precio de todos los que hoy dan ganancia.
3. Buscar una segunda señal de demanda para cada candidato.
