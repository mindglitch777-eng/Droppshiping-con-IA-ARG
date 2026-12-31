"""Automatizaciones de lectura. Ninguna compra, publica, contrata ni manda mensajes.

Las que miran la web respetan robots.txt, van de a una y no intentan saltear bloqueos: si un sitio
no deja, queda registrado como bloqueado.
"""
import datetime as dt
import json
import re
import time
import urllib.error
import urllib.request
import urllib.robotparser
from urllib.parse import urlsplit

AGENT = "adi-research/1.0"
IDEA_FORMATS = ["Problema y solución", "Demostración", "Antes y después", "Descubrimiento", "Curiosidad",
                "Comparación", "Situación cotidiana", "Storytelling", "UGC", "Reseña"]


def today():
    return dt.date.today().isoformat()


class Fetcher:
    def __init__(self, pause=2.0, opener=None):
        self.pause, self.robots, self.open = pause, {}, opener or self._open

    @staticmethod
    def _open(url):
        with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": AGENT}), timeout=20) as r:
            return r.status, r.read(3_000_000).decode(r.headers.get_content_charset() or "utf-8", "replace")

    def allowed(self, url):
        u = urlsplit(url)
        base = f"{u.scheme}://{u.netloc}"
        if base not in self.robots:
            rp = urllib.robotparser.RobotFileParser()
            try:
                rp.parse(self.open(base + "/robots.txt")[1].splitlines())
            except urllib.error.HTTPError as e:
                rp.parse(["User-agent: *", "Disallow: /"] if e.code in (401, 403) else [])
            except Exception:
                rp = None
            self.robots[base] = rp
        rp = self.robots[base]
        return rp is not None and rp.can_fetch(AGENT, url)

    def get(self, url):
        """(resultado, html). resultado: ok | bloqueado | http NNN | sin respuesta"""
        if not self.allowed(url):
            return "bloqueado por robots.txt o sin acceso", None
        time.sleep(self.pause)
        try:
            return "ok", self.open(url)[1]
        except urllib.error.HTTPError as e:
            return ("bloqueado" if e.code in (401, 403, 429) else f"http {e.code}"), None
        except Exception:
            return "sin respuesta", None


def json_ld_offer(html):
    """Precio, moneda y disponibilidad que la propia tienda publica como datos estructurados."""
    for block in re.findall(r'<script[^>]+application/ld\+json[^>]*>(.*?)</script>', html, re.S | re.I):
        try:
            todo = [json.loads(block)]
        except ValueError:
            continue
        while todo:
            x = todo.pop(0)
            if isinstance(x, list):
                todo += x
            elif isinstance(x, dict):
                kind = x.get("@type")
                if "Product" in (kind if isinstance(kind, list) else [kind]):
                    offers = x.get("offers")
                    offers = offers if isinstance(offers, list) else [offers]
                    # Con varias variantes y precios distintos no hay forma de saber cuál se había mirado
                    prices = {str(o.get("price", o.get("lowPrice"))) for o in offers if isinstance(o, dict)}
                    o = next((o for o in offers if isinstance(o, dict)), {})
                    try:
                        price = float(next(iter(prices))) if len(prices) == 1 else None
                    except ValueError:
                        price = None
                    return dict(price=price, currency=o.get("priceCurrency"),
                                availability=str(o.get("availability") or "").rsplit("/", 1)[-1] or None)
                todo += [v for v in x.values() if isinstance(v, (dict, list))]
    return None


def update_prices(con, fetcher, limit=None):
    """Vuelve a mirar la página de cada precio. Guarda la observación en el historial y avisa diferencias;
    no pisa el dato investigado. También registra stock cuando la tienda lo publica."""
    out, cache = [], {}
    rows = con.execute("SELECT entity, field, value_num, currency, source_url FROM facts WHERE field IN "
                       "('sale_price','supplier_price') AND value_num IS NOT NULL AND source_url IS NOT NULL").fetchall()
    for r in rows[:limit]:
        url = r["source_url"]
        if url not in cache:
            res, html = fetcher.get(url)
            offer = json_ld_offer(html) if html else None
            cache[url] = (res if not html else ("ok" if offer else "sin datos estructurados"), offer)
        res, offer = cache[url]
        item = dict(entity=r["entity"], field=r["field"], antes=r["value_num"], ahora=None, resultado=res, url=url)
        if offer:
            if offer["price"] is not None and offer["currency"] == r["currency"]:
                item["ahora"] = offer["price"]
                con.execute("INSERT OR IGNORE INTO price_history VALUES(?,?,?,?,?,?)",
                            (r["entity"], r["field"], offer["price"], offer["currency"], today(), "automatico"))
            if offer["availability"]:
                item["stock"] = offer["availability"]
                con.execute("INSERT INTO stock_checks VALUES(?,?,?,?)", (r["entity"], url, offer["availability"], today()))
        out.append(item)
    con.commit()
    return out


def check_suppliers(con, fetcher):
    """Comprueba que el sitio de cada proveedor siga respondiendo. No cambia su nivel de verificación."""
    out = []
    for r in con.execute("SELECT s.id, s.name, f.value_text url FROM suppliers s JOIN facts f ON f.entity=s.id "
                         "AND f.field='website' WHERE f.value_text LIKE 'http%'").fetchall():
        res, _ = fetcher.get(r["url"])
        con.execute("INSERT INTO supplier_checks VALUES(?,?,?,?)", (r["id"], r["url"], res, today()))
        out.append(dict(r, resultado=res))
    con.commit()
    return out


def new_products(con, since):
    return [dict(r) for r in con.execute("SELECT id, name, market, first_seen FROM products WHERE first_seen>=? "
                                         "ORDER BY first_seen DESC, id", (since,))]


def draft_ideas(con, target=20):
    """Completa hasta 20 ideas por producto con borradores armados desde sus datos. Los marca como borrador."""
    made = 0
    for p in con.execute("SELECT id, name FROM products").fetchall():
        facts = {r["field"]: r["value_text"] for r in con.execute(
            "SELECT field, value_text FROM facts WHERE entity=? AND status!='DESCONOCIDO'", (p["id"],))}
        used = {r[0] for r in con.execute("SELECT n FROM content_ideas WHERE product_id=?", (p["id"],))}
        problem = facts.get("problem")
        if not problem or not used and not facts.get("visual_demo"):
            continue
        for n in range(1, target + 1):
            if n in used:
                continue
            fmt = IDEA_FORMATS[(n - 1) % len(IDEA_FORMATS)]
            con.execute("INSERT INTO content_ideas VALUES(?,?,?,?,?,?,?,?,?)", (
                p["id"], n, f"BORRADOR AUTOMÁTICO ({fmt.lower()}): abrir con el problema en pantalla",
                f"Mostrar este problema: {problem}", f"Mostrar en uso real: {facts.get('visual_demo') or p['name']}",
                "Link en el perfil", 20 if n % 2 else 30, fmt, f"Una unidad de {p['name']} o video autorizado del proveedor"))
            made += 1
    con.commit()
    return made
