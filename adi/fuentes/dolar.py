"""Cotización del dólar oficial en Argentina (DolarAPI, dato de Ámbito). Sin clave."""
import json

CLAVE = None
URL = "https://dolarapi.com/v1/ambito/dolares/oficial"


def probar(get):
    recolectar({}, get)


def recolectar(busquedas, get):
    d = json.loads(get(URL))
    return [dict(market="AR", compra=d["compra"], venta=d["venta"], actualizado=d["fechaActualizacion"], url=URL)]
