"""Mercado Libre: 50 búsquedas en tendencia por semana y 20 más vendidos por categoría.

Pide un token de aplicación (docs/FUENTES.md). El orden de más vendidos es una señal de ventas reales, pero la API
no dice cuántas unidades se vendieron.
"""
import json
import os

CLAVE = "ML_ACCESS_TOKEN"
API = "https://api.mercadolibre.com/"


def call(get, path):
    return json.loads(get(API + path, {"Authorization": "Bearer " + os.environ.get(CLAVE, "")}))


def probar(get):
    call(get, "trends/MLA")


def recolectar(busquedas, get):
    rows = []
    cats = busquedas["mercadolibre"]["categorias"]
    for cat in [None, *cats]:
        for i, t in enumerate(call(get, "trends/MLA" + (f"/{cat}" if cat else "")), 1):
            # Según la documentación: 1 a 10 crecen más, 11 a 30 más buscadas, 31 a 50 más populares
            tipo = "crecimiento" if i <= 10 else "mas_buscada" if i <= 30 else "popular"
            rows.append(dict(market="AR", tipo=tipo, categoria=cat, posicion=i, keyword=t["keyword"], url=t["url"]))
    for cat in cats:
        for x in call(get, f"highlights/MLA/category/{cat}")["content"]:
            rows.append(dict(market="AR", tipo="mas_vendido", categoria=cat, posicion=x["position"], id=x["id"],
                             clase=x["type"]))
    return rows
