"""Informes Markdown que salen de la base. Los números no se escriben a mano."""
from . import export
from .db import ROOT, facts_of

OUT = ROOT / "reports"
MARKETS = {"AR": "Argentina", "US": "Estados Unidos"}


def cell(x):
    return "sin dato" if x in (None, "") else str(x).replace("|", "/").replace("\n", " ")


def table(head, rows):
    return "\n".join(["| " + " | ".join(head) + " |", "|" + "---|" * len(head)] +
                     ["| " + " | ".join(cell(c) for c in r) + " |" for r in rows])


def val(f, money=False):
    if not f or f["status"] == "DESCONOCIDO":
        return None
    v = f["value_num"] if f["value_num"] is not None else f["value_text"]
    if isinstance(v, float):
        v = f"{v:,.2f}".rstrip("0").rstrip(".")
    return f"{f['currency']} {v}" if money and f["currency"] else v


def ranking(con):
    rows = export.table(con, "ranking")
    return "# Ranking de oportunidades\n\nPuntaje de 0 a 100. El detalle de cada punto está en el dashboard. Los márgenes son estimados: el costo sale de catálogos públicos y el envío, de tarifas de referencia. Hay que confirmarlos con el proveedor.\n\n" + table(
        ["#", "Producto", "Mercado", "Puntaje", "Clasificación", "Cobertura de datos"],
        [[i, r["name"], MARKETS[r["market"]], r["total"], r["classification"], f"{r['coverage']:.0f} %"]
         for i, r in enumerate(rows, 1)]) + "\n"


def suppliers(con):
    out = ["# Directorio de proveedores y comparación logística", "",
           "Nivel 2 significa que solo se leyó información pública: todavía no hay condiciones verificadas con el proveedor."]
    for m, name in MARKETS.items():
        rows = []
        for s in con.execute("SELECT * FROM suppliers WHERE market=? ORDER BY verification_level DESC, name", (m,)):
            f = facts_of(con, s["id"])
            rows.append([s["name"], s["verification_level"], *(val(f.get(k), k in ("subscription", "shipping")) for k in
                        ("warehouse_location", "min_order", "subscription", "shipping", "processing_time", "delivery_time",
                         "tracking", "returns", "integrations"))])
        if rows:
            out += ["", f"## {name}", "", table(["Proveedor", "Nivel", "Depósito", "Mínimo", "Suscripción", "Envío", "Proceso",
                                                 "Entrega", "Tracking", "Devoluciones", "Integraciones"], rows)]
    return "\n".join(out) + "\n"


def niches(con):
    rows = []
    for n in con.execute("SELECT * FROM niches ORDER BY id, market"):
        f = facts_of(con, f"{n['id']}@{n['market']}")
        s = con.execute("SELECT COUNT(*) c, AVG(total) a, MAX(total) m FROM scores s JOIN products p ON p.id=s.product_id "
                        "WHERE p.niche_id=? AND p.market=?", (n["id"], n["market"])).fetchone()
        lv = lambda k: (f.get(k) or {}).get("level")
        rows.append([n["name"], n["market"], lv("demand"), lv("competition"), lv("saturation"), lv("viral_potential"),
                     s["c"], s["a"] and round(s["a"], 1), s["m"]])
    rows.sort(key=lambda r: -(r[7] or 0))
    return ("# Comparación de nichos\n\nNiveles de 1 a 5, donde 5 es mucho.\n\n" +
            table(["Nicho", "Mercado", "Demanda", "Competencia", "Saturación", "Viral", "Productos", "Puntaje medio", "Mejor puntaje"], rows) + "\n")


def write_all(con):
    OUT.mkdir(exist_ok=True)
    for name, fn, t in (("ranking", ranking, "products"), ("proveedores", suppliers, "suppliers"), ("nichos", niches, "niches")):
        if con.execute(f"SELECT 1 FROM {t} LIMIT 1").fetchone():
            (OUT / f"{name}.md").write_text(fn(con), "utf-8")
