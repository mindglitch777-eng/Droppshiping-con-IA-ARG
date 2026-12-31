"""Importa los JSONL de investigación (data/CONTRATO.md) y los valida.

Un valor sin respaldo no se descarta en silencio ni se acepta tal cual: se degrada y queda
anotado en la tabla `issues`, que el dashboard muestra.
"""
import datetime as dt
import json
import re
from pathlib import Path

STATUSES = {"CONFIRMADO", "DECLARACION_PROVEEDOR", "ESTIMACION", "HIPOTESIS", "DESCONOCIDO"}
CORE = {"id", "name", "market", "niche_id", "supplier_id", "product_id", "supplier_ids_alt",
        "verification_level", "verification_evidence"}
META = {"summary", "type", "verification_status", "products_researched"}   # notas internas de la investigación
MONEY = {"sale_price", "equivalent_price", "supplier_price", "shipping_cost"}
ORDER = [("suppliers", ("suppliers_ar", "suppliers_us")), ("niches", ("niches_ar", "niches_us")),
         ("products", ("products_ar", "products_us")), ("content_signals", ("content_signals",)),
         ("videos", ("videos", "youtube/videos_descubrimiento")), ("content_ideas", ("content_ideas",))]
VIDEO_FIELDS = ["id", "product_id", "niche_id", "platform", "url", "title", "channel", "views", "published",
                "duration_s", "format", "hook", "structure", "comment_signals"]
IDEA_FIELDS = ["product_id", "n", "hook", "development", "demo", "cta", "duration_s", "format", "resources"]


def number(v):
    """Número o None. No interpreta textos: '$ 12.500' es ambiguo y no se adivina."""
    if isinstance(v, bool) or v is None:
        return None
    if isinstance(v, (int, float)):
        return float(v)
    return float(v) if isinstance(v, str) and re.fullmatch(r"-?\d+(\.\d+)?", v.strip()) else None


def text(v):
    if v is None or isinstance(v, str):
        return v
    if isinstance(v, dict) and "value" in v:
        return text(v["value"])
    if isinstance(v, list) and all(not isinstance(x, (dict, list)) for x in v):
        return "; ".join(str(x) for x in v)
    return json.dumps(v, ensure_ascii=False)


def scalar(v):
    return v["value"] if isinstance(v, dict) and "value" in v else v


def empty(v):
    return v is None or v == "" or v == [] or v == {}


def observations(rows):
    """Lista de observaciones con su propia URL: [{"store","price","currency","url","accessed"}]."""
    if not (isinstance(rows, list) and rows and all(isinstance(r, dict) and (r.get("url") or r.get("source_url")) for r in rows)):
        return None
    parts = []
    for r in rows:
        url = r.get("url") or r.get("source_url")
        rest = [str(r[k]) for k in ("store", "price", "currency") if r.get(k) is not None] or \
               [f"{k}: {text(v)}" for k, v in r.items() if k not in ("url", "source_url", "accessed") and v is not None]
        parts.append(f"{' '.join(rest)} ({url})")
    first = rows[0]
    return dict(value="; ".join(parts), status="CONFIRMADO" if all(r.get("accessed") for r in rows) else "HIPOTESIS",
                source_url=first.get("url") or first.get("source_url"), accessed=first.get("accessed"))


def clean_fact(field, raw, warn):
    """Normaliza un {"value":…}. `warn(msg)` registra lo que hubo que corregir."""
    raw = observations(raw) or raw
    if not isinstance(raw, dict) or "value" not in raw:
        if empty(raw):
            raw = {"value": None, "status": "DESCONOCIDO"}
        else:
            warn(f"{field}: valor suelto, sin estado ni fuente; queda como HIPOTESIS")
            raw = {"value": raw, "status": "HIPOTESIS"}
    v, status = raw.get("value"), raw.get("status")
    status = str(status or "").strip().upper().replace(" ", "_").replace("Ó", "O")
    if status not in STATUSES:
        warn(f"{field}: estado inválido {raw.get('status')!r}; queda como HIPOTESIS")
        status = "HIPOTESIS"
    url = raw.get("source_url") or None
    if isinstance(url, list):
        url = url[0] if url else None
    if url and not re.match(r"https?://", str(url)):
        warn(f"{field}: la fuente no es una URL ({url!r})")
        url = None
    if empty(v):
        status = "DESCONOCIDO"
    elif status == "DESCONOCIDO":
        warn(f"{field}: tiene valor pero dice DESCONOCIDO; queda como HIPOTESIS")
        status = "HIPOTESIS"
    if status in ("CONFIRMADO", "DECLARACION_PROVEEDOR") and not url:
        warn(f"{field}: {status} sin fuente; queda como HIPOTESIS")
        status = "HIPOTESIS"
    if status in ("CONFIRMADO", "DECLARACION_PROVEEDOR") and not raw.get("accessed"):
        warn(f"{field}: falta la fecha de consulta")
    num, cur = number(v), raw.get("currency")
    if field in MONEY and status != "DESCONOCIDO":
        if num is None or num < 0:
            warn(f"{field}: precio no numérico o negativo ({v!r}); se ignora para los cálculos")
            num = None
        elif cur not in ("ARS", "USD"):
            warn(f"{field}: moneda faltante o inválida ({cur!r}); se ignora para los cálculos")
            num = None
    level = raw.get("level")
    if level is not None and (isinstance(level, bool) or not isinstance(level, int) or not 1 <= level <= 5):
        warn(f"{field}: level fuera de 1 a 5 ({level!r}); se ignora")
        level = None
    if status == "DESCONOCIDO":
        level = None
    flag = raw.get("bool")
    if flag is None and isinstance(v, bool):
        flag = v
    return dict(value_num=num, value_text=text(v), currency=cur, level=level,
                days_min=number(raw.get("days_min")), days_max=number(raw.get("days_max")),
                flag=None if flag is None else int(bool(flag)), status=status, source_url=url,
                accessed=raw.get("accessed"), note=text(raw.get("note")))


class Importer:
    def __init__(self, con, data_dir, today=None):
        self.con, self.dir = con, Path(data_dir)
        self.today = today or dt.date.today().isoformat()
        self.where = ("", 0, "")

    def issue(self, severity, message):
        self.con.execute("INSERT INTO issues VALUES(?,?,?,?,?)", (*self.where, severity, message))

    def warn(self, message):
        self.issue("aviso", message)

    def run(self):
        """Reconstruye las tablas de investigación. Conserva historial de precios y fecha de alta."""
        c = self.con
        seen = {t: {tuple(r)[:-1]: r["first_seen"] for r in c.execute(f"SELECT {k}, first_seen FROM {t}")}
                for t, k in (("suppliers", "id"), ("products", "id"), ("niches", "id, market"))}
        self.seen = seen
        with c:
            for t in ("suppliers", "products", "niches", "facts", "videos", "content_ideas", "scores", "issues"):
                c.execute(f"DELETE FROM {t}")
            summary = {}
            for kind, stems in ORDER:
                for stem in stems:
                    path = self.dir / f"{stem}.jsonl"
                    if path.exists():
                        summary[path.name] = self.load(path, kind)
            self.check_references()
        return summary

    def load(self, path, kind):
        ok = bad = 0
        for i, line in enumerate(path.read_text("utf-8-sig").splitlines(), 1):
            if not line.strip():
                continue
            self.where = (path.name, i, "")
            try:
                rec = json.loads(line)
                if not isinstance(rec, dict):
                    raise ValueError("no es un objeto")
                self.where = (path.name, i, str(scalar(rec.get("id")) or scalar(rec.get("product_id")) or ""))
                getattr(self, "add_" + kind)(rec)
                ok += 1
            except (ValueError, KeyError, TypeError) as e:
                self.issue("error", f"registro rechazado: {e}")
                bad += 1
        self.con.execute("INSERT INTO imports VALUES(?,?,?,?)",
                         (dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"), path.name, ok, bad))
        return {"importados": ok, "rechazados": bad}

    # -- entidades ---------------------------------------------------------------
    def core(self, rec, prefix):
        out = {k: scalar(rec.get(k)) for k in ("id", "name", "market")}
        for k, v in out.items():
            if empty(v) or not isinstance(v, str):
                raise ValueError(f"falta {k}")
        if not out["id"].startswith(prefix):
            raise ValueError(f"id {out['id']!r} no empieza con {prefix!r}")
        m = out["market"].strip().upper()
        out["market"] = {"ARGENTINA": "AR", "ESTADOS UNIDOS": "US", "EEUU": "US", "USA": "US"}.get(m, m)
        if out["market"] not in ("AR", "US"):
            raise ValueError(f"mercado inválido {m!r}")
        return out

    def exists(self, table, where, args):
        if self.con.execute(f"SELECT 1 FROM {table} WHERE {where}", args).fetchone():
            raise ValueError("identificador repetido")

    def facts(self, entity, rec):
        for field, raw in rec.items():
            if field in CORE or (field in META and not isinstance(raw, dict)):
                continue
            if field == "website" and isinstance(raw, str) and raw.startswith("http"):
                raw = dict(value=raw, status="CONFIRMADO", source_url=raw, accessed=self.today)
            f = clean_fact(field, raw, self.warn)
            self.con.execute(
                "INSERT INTO facts VALUES(:entity,:field,:value_num,:value_text,:currency,:level,:days_min,"
                ":days_max,:flag,:status,:source_url,:accessed,:note)", dict(f, entity=entity, field=field))
            if field in MONEY and f["value_num"] is not None:
                self.con.execute("INSERT OR IGNORE INTO price_history VALUES(?,?,?,?,?,?)",
                                 (entity, field, f["value_num"], f["currency"], f["accessed"] or self.today,
                                  "investigacion"))

    def add_suppliers(self, rec):
        c = self.core(rec, "sup-")
        self.exists("suppliers", "id=?", (c["id"],))
        lvl = number(scalar(rec.get("verification_level")))
        lvl = int(lvl) if lvl is not None else 1
        if not 1 <= lvl <= 6:
            raise ValueError(f"verification_level {lvl} fuera de 1 a 6")
        if lvl > 2 and empty(scalar(rec.get("verification_evidence"))):
            self.warn(f"nivel de verificación {lvl} sin verification_evidence; se limita a 2")
            lvl = 2
        self.con.execute("INSERT INTO suppliers VALUES(?,?,?,?,?,?)",
                         (c["id"], c["name"], c["market"], lvl,
                          self.seen["suppliers"].get((c["id"],), self.today), self.today))
        self.facts(c["id"], rec)

    def add_products(self, rec):
        c = self.core(rec, "prd-")
        self.exists("products", "id=?", (c["id"],))
        alt = scalar(rec.get("supplier_ids_alt")) or []
        self.con.execute("INSERT INTO products VALUES(?,?,?,?,?,?,?,?)",
                         (c["id"], c["name"], c["market"], scalar(rec.get("niche_id")) or None,
                          scalar(rec.get("supplier_id")) or None, json.dumps(alt if isinstance(alt, list) else [alt]),
                          self.seen["products"].get((c["id"],), self.today), self.today))
        self.facts(c["id"], rec)

    def add_niches(self, rec):
        c = self.core(rec, "nch-")
        self.exists("niches", "id=? AND market=?", (c["id"], c["market"]))
        self.con.execute("INSERT INTO niches VALUES(?,?,?,?,?)",
                         (c["id"], c["market"], c["name"],
                          self.seen["niches"].get((c["id"], c["market"]), self.today), self.today))
        self.facts(f"{c['id']}@{c['market']}", rec)

    def add_content_signals(self, rec):
        ref = scalar(rec.get("product_id")) or scalar(rec.get("niche_id"))
        if not ref:
            raise ValueError("falta product_id o niche_id")
        self.exists("facts", "entity=?", (f"sig:{ref}",))
        self.facts(f"sig:{ref}", rec)

    def add_videos(self, rec):
        if rec.get("contenido_india"):      # la búsqueda "de EE. UU." los trae igual, y su público es otro mercado
            return
        v = {k: scalar(rec.get(k)) for k in VIDEO_FIELDS}
        cs = v["comment_signals"]
        if isinstance(cs, dict) and cs.get("muestra"):
            v["comment_signals"] = (f"De {cs['muestra']} comentarios, {cs.get('mencionan_compra_o_precio', 0)} mencionan compra o "
                                    f"precio y {cs.get('mencionan_problema', 0)}, problemas (conteo por palabras, estimado)")
        if not v["id"] or not v["url"]:
            raise ValueError("falta id o url")
        self.exists("videos", "id=?", (v["id"],))
        for k in ("views", "duration_s"):
            if v[k] is not None and number(v[k]) is None:
                self.warn(f"{k} no numérico ({v[k]!r}); queda vacío")
            v[k] = number(v[k])
        for k in VIDEO_FIELDS:
            if k not in ("views", "duration_s"):
                v[k] = text(v[k])
        if (rec.get("origin") == "youtube_api" or rec.get("stats_vencen")) and v["views"] is not None:
            age = (dt.date.fromisoformat(self.today) - dt.date.fromisoformat(rec["accessed"])).days
            if age >= 30:
                self.warn("vistas de YouTube con 30 días o más: se ocultan hasta volver a consultarlas")
                v["views"] = None
        extra = {k: x for k, x in rec.items() if k not in VIDEO_FIELDS}
        self.con.execute(f"INSERT INTO videos VALUES({','.join('?' * 15)})",
                         [*v.values(), json.dumps(extra, ensure_ascii=False)])

    def add_content_ideas(self, rec):
        v = {k: scalar(rec.get(k)) for k in IDEA_FIELDS}
        if not v["product_id"] or number(v["n"]) is None:
            raise ValueError("falta product_id o n")
        v["n"], v["duration_s"] = int(number(v["n"])), number(v["duration_s"])
        self.exists("content_ideas", "product_id=? AND n=?", (v["product_id"], v["n"]))
        self.con.execute(f"INSERT INTO content_ideas VALUES({','.join('?' * 9)})",
                         [x if isinstance(x, (int, float)) else text(x) for x in v.values()])

    def check_references(self):
        q = self.con.execute
        sup = {r[0] for r in q("SELECT id FROM suppliers")}
        prd = {r[0] for r in q("SELECT id FROM products")}
        nch = {(r[0], r[1]) for r in q("SELECT id, market FROM niches")}
        for r in q("SELECT id, market, niche_id, supplier_id FROM products").fetchall():
            self.where = ("products", 0, r["id"])
            if r["supplier_id"] and r["supplier_id"] not in sup:
                self.warn(f"proveedor inexistente {r['supplier_id']}")
            if r["niche_id"] and (r["niche_id"], r["market"]) not in nch:
                self.warn(f"nicho inexistente {r['niche_id']} en {r['market']}")
        for t in ("videos", "content_ideas"):
            for r in q(f"SELECT product_id, COUNT(*) n FROM {t} WHERE product_id IS NOT NULL GROUP BY 1").fetchall():
                if r["product_id"] not in prd:
                    self.where = (t, 0, r["product_id"])
                    self.warn(f"{r['n']} registros apuntan a un producto inexistente")
