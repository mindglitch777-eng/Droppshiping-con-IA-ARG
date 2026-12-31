"""Google Trends, "Tendencias ahora" por país, en RSS. No necesita clave.

Muestra lo que explota hoy en general (fútbol, noticias): sirve para detectar temas, no para medir la demanda de un
producto. Para eso está la exportación manual de Google Trends (docs/FUENTES.md).
"""
import xml.etree.ElementTree as ET

CLAVE = None
URL = "https://trends.google.com/trending/rss?geo="
NS = "{https://trends.google.com/trending/rss}"


def items(get, geo):
    xml = get(URL + geo)
    if "<!DOCTYPE" in xml or "<!ENTITY" in xml:
        raise ValueError("no es el RSS esperado")
    try:
        return list(ET.fromstring(xml).iter("item"))
    except ET.ParseError as e:
        raise ValueError("no es el RSS esperado") from e


def probar(get):
    items(get, "AR")


def recolectar(busquedas, get):
    return [dict(market=m, posicion=i, keyword=x.findtext("title"), trafico_aprox=x.findtext(NS + "approx_traffic"),
                 publicado=x.findtext("pubDate"), url=URL + m)
            for m in ("AR", "US") for i, x in enumerate(items(get, m), 1)]
