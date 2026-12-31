"""Visitas mensuales a artículos de Wikipedia. Gratis y sin clave.

Es una señal indirecta de interés y estacionalidad por tema. Va por idioma, no por país: el español suma a toda
Hispanoamérica y España. Nunca alcanza por sí sola para dar por comprobada la demanda.
"""
import datetime as dt
import json
from urllib.parse import quote

CLAVE = None
API = "https://wikimedia.org/api/rest_v1/metrics/pageviews/per-article/{}.wikipedia/all-access/user/{}/monthly/{}/{}"


def visits(get, lang, article, months):
    end = dt.date.today().replace(day=1)                      # solo meses completos
    y, m = divmod(end.year * 12 + end.month - 1 - months, 12)
    url = API.format(lang, quote(article.replace(" ", "_"), safe=""), f"{y}{m + 1:02d}0100", f"{end:%Y%m%d}00")
    return url, json.loads(get(url))["items"]


def probar(get):
    visits(get, "es", "Perro", 2)


def recolectar(busquedas, get):
    cfg, rows = busquedas["wikipedia"], []
    for lang, articles in cfg["articulos"].items():
        for a in articles:
            url, months = visits(get, lang, a, cfg["meses"])
            rows += [dict(idioma=lang, articulo=a, mes=f"{x['timestamp'][:4]}-{x['timestamp'][4:6]}", visitas=x["views"],
                          url=url) for x in months]
    return rows
