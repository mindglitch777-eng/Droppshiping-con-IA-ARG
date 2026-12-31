"""Arma el JSON que consume el dashboard, los CSV y el paquete estático para el celular."""
import csv
import datetime as dt
import io
import json
import shutil
from pathlib import Path

from . import db, profit, scoring

DASH = db.ROOT / "dashboard"
REPORTS = db.ROOT / "reports"
RESEARCH_REPORTS = [("primeras_oportunidades.md", "Primeras oportunidades"), ("report_ar.md", "Investigación de Argentina"), ("report_us.md", "Investigación de Estados Unidos"),
                    ("youtube/report_youtube.md", "Qué llama la atención en YouTube"), ("report_content.md", "Análisis de contenido viral")]


def load_config():
    return json.loads((db.ROOT / "config" / "parametros.json").read_text("utf-8"))


def fact_out(f):
    """Solo lo que tiene contenido, con nombres cortos, para que el celular baje menos."""
    names = dict(value_num="n", value_text="v", currency="c", level="l", days_min="d0", days_max="d1", flag="b",
                 status="s", source_url="u", accessed="a", note="o")
    out = {b: f[a] for a, b in names.items() if f[a] is not None}
    if "n" in out:
        out.pop("v", None)
    return out


def report_list(data_dir):
    out = []
    for name, title in RESEARCH_REPORTS:
        p = Path(data_dir) / name
        if p.exists():
            out.append(dict(id=p.stem, title=title, md=p.read_text("utf-8")))
    for p in sorted(REPORTS.glob("*.md")):
        body = p.read_text("utf-8")
        out.append(dict(id=p.stem, title=body.lstrip("# ").splitlines()[0], md=body))
    return out


def payload(con, cfg, data_dir):
    facts = {}
    for r in con.execute("SELECT * FROM facts"):
        facts.setdefault(r["entity"], {})[r["field"]] = fact_out(r)
    rows = lambda q: [dict(r) for r in con.execute(q)]
    scores = {r["product_id"]: dict(r, detail=json.loads(r["detail"])) for r in con.execute("SELECT * FROM scores")}
    products = [dict(p, supplier_ids_alt=json.loads(p["supplier_ids_alt"]), facts=facts.get(p["id"], {}),
                     signal=facts.get("sig:" + p["id"], {}), score=scores.get(p["id"]))
                for p in rows("SELECT * FROM products ORDER BY id")]
    brands = db.ROOT / "config" / "marcas.json"
    return dict(
        generated=dt.datetime.now(dt.timezone.utc).isoformat(timespec="minutes"),
        products=products,
        suppliers=[dict(s, facts=facts.get(s["id"], {})) for s in rows("SELECT * FROM suppliers ORDER BY id")],
        niches=[dict(n, facts=facts.get(f"{n['id']}@{n['market']}", {})) for n in rows("SELECT * FROM niches ORDER BY name")],
        videos=[{k: v for k, v in r.items() if k != "extra" and v is not None} for r in rows("SELECT * FROM videos ORDER BY views DESC")],
        ideas=rows("SELECT * FROM content_ideas ORDER BY product_id, n"),
        issues=rows("SELECT * FROM issues"), config=cfg, scenarios=profit.SCENARIOS, sizes=profit.SIZES, weights=scoring.weights_of(cfg),
        brands=json.loads(brands.read_text("utf-8")) if brands.exists() else [],
        reports=report_list(data_dir))


def to_csv(rows):
    buf = io.StringIO()
    if rows:
        w = csv.DictWriter(buf, fieldnames=list(dict.fromkeys(k for r in rows for k in r)))
        w.writeheader()
        # Un texto que empieza con = + - @ se ejecuta como fórmula al abrirlo en Excel
        guard = lambda v: "'" + v if isinstance(v, str) and v[:1] in "=+-@" else v
        w.writerows({k: guard(v) for k, v in r.items()} for r in rows)
    return buf.getvalue()


def table(con, kind):
    """Tabla plana con una columna por campo, y al lado su estado y su fuente."""
    if kind == "ranking":
        return [dict(r) for r in con.execute(
            "SELECT s.product_id, p.name, p.market, p.niche_id, p.supplier_id, s.total, s.raw, s.classification, "
            "s.coverage FROM scores s JOIN products p ON p.id=s.product_id ORDER BY s.total DESC")]
    if kind in ("videos", "content_ideas", "issues", "price_history"):
        return [dict(r) for r in con.execute(f"SELECT * FROM {kind}")]
    if kind not in ("products", "suppliers", "niches"):
        raise KeyError(kind)
    out = []
    for r in con.execute(f"SELECT * FROM {kind}"):
        row = dict(r)
        for name, f in db.facts_of(con, r["id"] + ("@" + r["market"] if kind == "niches" else "")).items():
            row[name] = f["value_num"] if f["value_num"] is not None else f["value_text"]
            if f["currency"]:
                row[name + "_moneda"] = f["currency"]
            row[name + "_estado"], row[name + "_fuente"], row[name + "_fecha"] = f["status"], f["source_url"], f["accessed"]
        out.append(row)
    return out


CSV_KINDS = ("ranking", "products", "suppliers", "niches", "videos", "content_ideas", "price_history", "issues")


def build(con, cfg, data_dir, out):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    for f in DASH.iterdir():
        if f.is_file():
            shutil.copy(f, out / f.name)
    (out / "data.json").write_text(json.dumps(payload(con, cfg, data_dir), ensure_ascii=False), "utf-8")
    return out


def write_csvs(con, out):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    for k in CSV_KINDS:
        (out / f"{k}.csv").write_text(to_csv(table(con, k)), "utf-8-sig")
    return out
