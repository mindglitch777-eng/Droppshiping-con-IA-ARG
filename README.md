# AI Dropshipping Intelligence

Sistema de investigación y análisis para elegir un nicho, un proveedor y productos de dropshipping en Argentina y Estados Unidos. Importa la investigación, la valida, puntúa cada producto de 0 a 100, calcula margen y capital de trabajo, y muestra todo en un panel local.

No compra, publica, contrata, manda mensajes ni acepta pedidos.

## Usarlo

Hace falta Python 3.9 o más nuevo. No hay nada para instalar.

```
python3 -m adi actualizar
python3 -m adi dashboard
```

Abrí http://localhost:8000.

En Android: instalá Termux desde F-Droid, corré `pkg install python git`, cloná el repositorio y usá los mismos comandos.

Este repositorio lleva solo el código. La investigación no se publica: copiá tus archivos `.jsonl` en `data/`, con el formato de [CONTRATO.md](data/CONTRATO.md), antes de correr `actualizar`.

## Comandos

| Comando | Qué hace |
|---|---|
| `actualizar` | Importa `data/*.jsonl`, valida, puntúa y rehace los informes |
| `dashboard` | Abre el panel en esta máquina |
| `ranking -n 20` | Muestra los mejores productos en la terminal |
| `precios` | Vuelve a mirar precio y stock en las páginas de origen y guarda el historial |
| `proveedores` | Comprueba que los sitios de los proveedores respondan |
| `nuevos --dias 7` | Lista productos agregados hace poco |
| `ideas` | Completa hasta 20 ideas de video por producto, marcadas como borrador |
| `fuentes` | Dice qué fuentes responden desde tu máquina y qué claves faltan |
| `recolectar` | Consulta YouTube, Mercado Libre, tendencias, Wikipedia y dólar; guarda la respuesta en `data/crudo/` |
| `youtube archivo` | Suma a `videos.jsonl` un archivo de YouTube bajado en otro lado, por ejemplo en GitHub Actions |
| `recuperar data.json` | Rehace los `.jsonl` desde un panel exportado |
| `exportar` | Genera el panel estático y los CSV en `dist/` |

Tests: `python3 -m unittest`

## Más información

- [Arquitectura, puntaje y cuentas](docs/ARQUITECTURA.md)
- [Automatizaciones](docs/AUTOMATIZACIONES.md)
- [Formato de los datos](data/CONTRATO.md)
- [Fuentes de datos, APIs y sus límites](docs/FUENTES.md)
- [Metodología de investigación](RESEARCH_METHODOLOGY.md)
- [Hoja de ruta](ROADMAP.md)
- [Avance](PROGRESS.md)
