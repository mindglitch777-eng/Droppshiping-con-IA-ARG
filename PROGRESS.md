# Avance

Última actualización: 2026-12-31

## Completado
- Base SQLite con estado, fuente y fecha por dato.
- Importador con validación.
- Calculadora por pedido y simulación de capital de trabajo (5, 10 y 20 pedidos, tres escenarios).
- Puntaje de 0 a 100 con penalizaciones y justificación.
- Panel web con nueve secciones, local y para celular.
- Automatizaciones de lectura.
- Investigación de Argentina integrada, con comisiones y tipo de cambio.
- Tests: `python3 -m unittest`.

## Pendiente
- Integrar la investigación de Estados Unidos y contenido.
- Cargar comisiones e impuestos de Estados Unidos en `config/parametros.json`.
- Marcas, informe estratégico y respuestas finales.

## Fuentes consultadas
Cada dato lleva su URL y fecha en `data/*.jsonl`. Se ven en la ficha de cada producto y proveedor.

## Resultados
Todavía no hay conclusiones: falta investigación por integrar.

## Problemas encontrados
- El repositorio es público por decisión del usuario: lleva solo el código. La investigación, los informes y las marcas quedan en el proyecto privado.
- El impuesto se modela como un porcentaje único. Necesita validación de un contador.

## Próximos pasos
1. Integrar los datos a medida que llegan.
2. Revisar qué productos quedan como candidatos y qué falta verificar con sus proveedores.
