# Automatizaciones

| Pedido | Comando | Estado |
|---|---|---|
| Actualización de datos | `actualizar` | Funciona |
| Clasificación de oportunidades | `actualizar` | Funciona |
| Generación de informes | `actualizar` | Funciona |
| Actualización de precios | `precios` | Funciona donde la tienda publica datos estructurados |
| Control de stock | `precios` | Igual que precios. El stock dentro del panel de un proveedor necesita una cuenta |
| Revisión de proveedores | `proveedores` | Comprueba que el sitio responda. Las condiciones se revisan a mano |
| Productos nuevos | `nuevos` | Detecta los que entraron a la base. No recorre catálogos enteros |
| Ideas de videos | `ideas` | Borradores armados con los datos del producto |

`precios` y `proveedores` respetan robots.txt, esperan entre pedidos y no saltean bloqueos. Un precio nuevo se suma al historial, pero no reemplaza el dato investigado.

## Programarlas

En Linux o Termux con cron, una vez por semana:

```
0 9 * * 1 cd ~/droppshiping-con-ia-arg && python3 -m adi precios && python3 -m adi actualizar
```

## Próxima etapa, no activada

Requieren cuentas comerciales con su titular legal y autorización expresa:

- Leer catálogo, costo y stock desde la cuenta del proveedor.
- Crear productos en la tienda como borrador, para aprobarlos a mano.
- Pasar pedidos pagados al proveedor y devolver el tracking al cliente.

Las claves van en variables de entorno, nunca en el repositorio.
