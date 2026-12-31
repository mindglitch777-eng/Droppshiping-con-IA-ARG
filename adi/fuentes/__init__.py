"""Recolectores de datos. Cada fuente es un módulo independiente con:

  CLAVE            variable de entorno que necesita, o None
  recolectar(busquedas, get) -> filas
  probar(get)      un pedido mínimo para saber si responde

Guardan la respuesta cruda con fecha en data/crudo/. No puntúan ni pisan la investigación: alguien tiene
que leer el dato y cargarlo con su fuente. Si una falla, las demás siguen.
"""
import datetime as dt
import json
import os
import urllib.error
import urllib.request
from pathlib import Path

from . import dolar, mercadolibre, tendencias, wikipedia, youtube

TODAS = {m.__name__.rsplit(".", 1)[-1]: m for m in (dolar, mercadolibre, tendencias, wikipedia, youtube)}
AGENT = "adi-research/1.0 (python-urllib)"


def get(url, headers=None):
    req = urllib.request.Request(url, headers={"User-Agent": AGENT, **(headers or {})})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read(5_000_000).decode("utf-8", "replace")


def intentar(mod, fn, *args):
    """(estado, resultado). El estado nunca incluye la URL ni la clave."""
    if mod.CLAVE and not os.environ.get(mod.CLAVE):
        return f"falta {mod.CLAVE}", None
    try:
        return "ok", fn(*args)
    except urllib.error.HTTPError as e:
        return f"http {e.code}", None
    except (urllib.error.URLError, TimeoutError, ConnectionError):
        return "sin acceso desde esta máquina", None
    except (ValueError, KeyError, TypeError) as e:
        return f"respuesta inesperada ({type(e).__name__})", None


def diagnostico(get=get):
    return {n: intentar(m, m.probar, get)[0] for n, m in TODAS.items()}


def recolectar(names, busquedas, data_dir, get=get, today=None):
    today = today or dt.date.today()
    out, folder = {}, Path(data_dir) / "crudo"
    borrados = vencer(folder, today)
    for name in names or TODAS:
        estado, rows = intentar(TODAS[name], TODAS[name].recolectar, busquedas, get)
        out[name] = dict(estado=estado, filas=len(rows or []))
        if rows:
            folder.mkdir(parents=True, exist_ok=True)
            path = folder / f"{name}_{today}.jsonl"
            path.write_text("".join(json.dumps({**r, "fuente": name, "consultado": str(today)}, ensure_ascii=False) + "\n"
                                    for r in rows), "utf-8")
            out[name]["archivo"] = str(path)
    if borrados:
        out["youtube_vencidos"] = dict(estado="borrados", filas=borrados)
    return out


def vencer(folder, today):
    """Las políticas de YouTube no dejan guardar estadísticas de terceros más de 30 días."""
    n = 0
    for p in folder.glob("youtube_*.jsonl"):
        if (today - dt.date.fromisoformat(p.stem.split("_")[1])).days >= 30:
            p.unlink()
            n += 1
    return n
