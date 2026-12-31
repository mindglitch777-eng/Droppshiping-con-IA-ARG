"""YouTube Data API v3. Clave gratuita en Google Cloud (docs/FUENTES.md).

Límite: search.list, 100 búsquedas por día; el resto, 10.000 unidades diarias.
Las políticas prohíben calcular métricas propias con estos datos (por ejemplo, me gusta sobre vistas), así que
se guarda lo que devuelve la API y nada más.
"""
import datetime as dt
import json
import os
import re
from pathlib import Path
from urllib.parse import urlencode

CLAVE = "YOUTUBE_API_KEY"
API = "https://www.googleapis.com/youtube/v3/"


def fila(v, market=None, busqueda=None):
    """Un elemento de videos.list, tal como lo devuelve la API, a una fila simple."""
    sn, st = v["snippet"], v.get("statistics", {})
    num = lambda k: int(st[k]) if k in st else None     # hay canales que ocultan me gusta o comentarios
    return dict(market=market, busqueda=busqueda, id=v["id"], url="https://www.youtube.com/watch?v=" + v["id"],
                title=sn["title"], channel=sn["channelTitle"], published=sn["publishedAt"][:10],
                duration=v.get("contentDetails", {}).get("duration"), views=num("viewCount"), likes=num("likeCount"),
                comments=num("commentCount"))


def leer(path):
    """Filas de un archivo de YouTube: el .jsonl de `recolectar`, o la respuesta de videos.list en JSON."""
    text = Path(path).read_text("utf-8-sig")
    try:
        docs = [json.loads(text)]
    except ValueError:
        docs = [json.loads(l) for l in text.splitlines() if l.strip()]
    out = []
    for d in (x for doc in docs for x in (doc if isinstance(doc, list) else [doc])):
        out += [fila(v) for v in d["items"]] if "items" in d else [fila(d) if "snippet" in d else d]
    return out


def segundos(iso):
    m = re.fullmatch(r"P(?:(\d+)D)?T(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?", iso or "")
    return sum(int(x or 0) * k for x, k in zip(m.groups(), (86400, 3600, 60, 1))) if m else None


def incorporar(path, data_dir, today):
    """Suma los videos nuevos a videos.jsonl y actualiza los que ya estaban. No toca gancho, formato ni nicho."""
    dest = Path(data_dir) / "videos.jsonl"
    rows = [json.loads(l) for l in dest.read_text("utf-8").splitlines() if l.strip()] if dest.exists() else []
    clave = lambda url: (re.search(r"(?:v=|shorts/|youtu\.be/)([\w-]{11})", url or "") or [None, url])[1]
    known = {clave(r["url"]): r for r in rows}
    last = max([int(m[1]) for r in rows if (m := re.fullmatch(r"vid-(\d+)", str(r["id"])))], default=0)
    new = upd = 0
    for v in leer(path):
        r = known.get(clave(v["url"]))
        if r is None:
            last += 1
            r = known[clave(v["url"])] = dict(id=f"vid-{last:04d}", platform="YouTube", url=v["url"])
            rows.append(r)
            new += 1
        else:
            upd += 1
        r.update(title=v["title"], channel=v["channel"], published=v["published"], views=v["views"], likes=v["likes"],
                 comments=v["comments"], duration_s=segundos(v["duration"]), origin="youtube_api",
                 accessed=v.get("consultado") or str(today))
        for k in ("market", "busqueda"):
            if v.get(k):
                r[k] = v[k]
    tmp = dest.with_suffix(".tmp")
    tmp.parent.mkdir(parents=True, exist_ok=True)
    tmp.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), "utf-8")
    tmp.replace(dest)
    return dict(nuevos=new, actualizados=upd, archivo=str(dest))


def call(get, path, **params):
    # La clave va en un encabezado para que no aparezca en errores ni registros
    return json.loads(get(API + path + "?" + urlencode(params), {"X-Goog-Api-Key": os.environ.get(CLAVE, "")}))


def probar(get):
    call(get, "videoCategories", part="snippet", regionCode="AR")


def recolectar(busquedas, get):
    cfg = busquedas["youtube"]
    since = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=cfg["dias"])).strftime("%Y-%m-%dT%H:%M:%SZ")
    rows = {}
    for market, lang in (("AR", "es"), ("US", "en")):
        for q in cfg["terminos"][market]:
            found = call(get, "search", part="snippet", type="video", q=q, regionCode=market, relevanceLanguage=lang,
                         order="viewCount", videoDuration="short", publishedAfter=since, maxResults=cfg["por_busqueda"])
            ids = [i["id"]["videoId"] for i in found.get("items", [])]
            if not ids:
                continue
            for v in call(get, "videos", part="snippet,statistics,contentDetails", id=",".join(ids))["items"]:
                rows.setdefault((market, v["id"]), fila(v, market, q))
    return list(rows.values())
