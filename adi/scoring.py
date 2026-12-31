"""Puntaje de 0 a 100 por producto, con la justificación de cada punto.

Reglas de honestidad:
- Un componente sin ningún dato vale 0 y se lista como faltante. Nunca se rellena con un promedio.
- Evidencia floja (estimación, hipótesis) suma, pero paga penalización por calidad de datos.
- Sin ningún dato de demanda no hay candidato ni descarte: queda como DATOS INSUFICIENTES.
- APROBADO exige proveedor con condiciones verificadas (nivel 4). Leer su web da como máximo nivel 2.
"""
import json

from . import profit

WEIGHTS = dict(demanda=20, viral=20, rentabilidad=20, proveedor=15, competencia=10, logistica=10, branding=5)
SOFTNESS = dict(CONFIRMADO=0, DECLARACION_PROVEEDOR=.1, ESTIMACION=.4, HIPOTESIS=.7, DESCONOCIDO=1)
DATA_PENALTY_MAX = 10
APPROVED_LEVEL = 4
MIN_COVERAGE = 50
PRICE_GAP = .85        # un equivalente por debajo de este porcentaje del precio de venta lo pone en duda
NAMES = dict(sale_price="precio de venta", supplier_price="precio del proveedor", shipping_cost="costo de envío",
             payment_fee_pct="comisión de cobro",
             payment_fee_fixed="cargo fijo de cobro", store_fee_pct="comisión de la tienda", tax_pct="impuestos",
             return_rate="devoluciones", refund_rate="reembolsos")


def ramp(x, zero, one):
    """0 en `zero`, 1 en `one`, lineal en el medio. Sirve también decreciente."""
    return max(0.0, min(1.0, (x - zero) / (one - zero)))


class Signals:
    """Junta señales (peso, valor 0-1, estado, texto) de un componente."""

    def __init__(self):
        self.items = []

    def add(self, label, weight, value, fact=None, shown=None, status=None):
        status = status or (fact or {}).get("status") or "DESCONOCIDO"
        if value is None:
            status = "DESCONOCIDO"
        self.items.append(dict(senal=label, peso=weight, valor=value, estado=status, dato=shown,
                               fuente=(fact or {}).get("source_url"), fecha=(fact or {}).get("accessed")))

    def level(self, label, weight, fact, invert=False, factor=1):
        lvl = (fact or {}).get("level")
        v = None if lvl is None else ((5 - lvl if invert else lvl - 1) / 4) * factor
        self.add(label, weight, v, fact, None if lvl is None else f"nivel {lvl} de 5")

    def result(self):
        known = [i for i in self.items if i["valor"] is not None]
        w = sum(i["peso"] for i in known)
        total = sum(i["peso"] for i in self.items)
        soft = sum(i["peso"] * SOFTNESS[i["estado"]] for i in self.items) / total
        return (sum(i["peso"] * i["valor"] for i in known) / w if w else None, w / total, soft)


def param(cfg, market, key):
    v = (cfg.get(market) or {}).get(key) or {}
    return v.get("value"), v.get("status", "DESCONOCIDO")


def to_market(f, cur, fx):
    v = f.get("value_num")
    return v if v is None or f.get("currency") == cur else None if not fx else (v * fx if cur == "ARS" else v / fx)


def economics(facts, market, cfg):
    """Cuenta por pedido con los precios investigados y los parámetros del mercado."""
    cur = cfg[market]["currency"]
    fx = (cfg.get("fx_ars_usd") or {}).get("value")
    missing, values, zeroed = [], {}, []
    for field in ("sale_price", "supplier_price", "shipping_cost"):
        v = to_market(facts.get(field) or {}, cur, fx)
        if v is None:
            missing.append(field)
        values[field] = v
    if values["sale_price"] == 0:
        missing.append("sale_price")
    kw = {}
    for k in ("payment_fee_pct", "payment_fee_fixed", "store_fee_pct", "tax_pct", "return_rate", "refund_rate"):
        v, _ = param(cfg, market, k)
        if v is None and k == "payment_fee_pct":
            missing.append(k)
        elif v is None:
            zeroed.append(k)
        kw[k] = v or 0
    if missing:
        return dict(missing=missing, currency=cur)
    kw.update(product_cost=values["supplier_price"], shipping_cost=values["shipping_cost"],
              return_shipping=values["shipping_cost"])
    r = profit.per_order(sale_price=values["sale_price"], **kw)
    low = to_market(facts.get("equivalent_price") or {}, cur, fx)
    if low and low < values["sale_price"] * PRICE_GAP:
        r["equivalente"] = dict(precio=low, contribution=profit.per_order(sale_price=low, **kw)["contribution"])
    r.update(currency=cur, missing=[], zeroed=zeroed, sale_price=values["sale_price"], product_cost=values["supplier_price"],
             shipping_cost=values["shipping_cost"],
             contribution_usd=r["contribution"] if cur == "USD" else (r["contribution"] / fx if fx else None))
    return r


def score_product(product, facts, supplier, sfacts, niche, signal, cfg):
    """product/supplier: filas; el resto, dicts de facts. Devuelve total, clasificación y detalle."""
    parts = {k: Signals() for k in WEIGHTS}
    weights = weights_of(cfg)
    f, n, s = facts.get, niche.get, sfacts.get

    d = parts["demanda"]
    if (f("demand") or {}).get("level") is not None or n("demand") is None:
        d.level("Demanda del producto", 60, f("demand"))
    else:
        d.level("Demanda heredada del nicho (vale 70 %)", 60, n("demand"), factor=.7)
    d.level("Tendencia", 20, f("trend") if (f("trend") or {}).get("level") else n("trends"))
    d.level("Intención de compra en contenido", 20, signal.get("purchase_intent"))

    v = parts["viral"]
    v.level("Potencial de contenido", 40, f("content_potential"))
    v.level("Demostración visual", 30, f("visual_demo"))
    v.level("Señal de demanda en videos", 30, signal.get("demand_signal"))

    eco = economics(facts, product["market"], cfg)
    r = parts["rentabilidad"]
    price_status = max((facts[k]["status"] for k in ("sale_price", "supplier_price", "shipping_cost") if k in facts),
                       key=SOFTNESS.get, default="DESCONOCIDO")
    eco["evidence"] = price_status       # el dato más flojo de los tres precios manda
    if eco["missing"]:
        r.add("Margen de contribución", 60, None, shown="falta " + ", ".join(NAMES[m] for m in eco["missing"]))
        r.add("Contribución por pedido", 40, None)
    else:
        r.add("Margen de contribución (0 en 5 %, máximo en 35 %)", 60, ramp(eco["contribution_pct"], 5, 35),
              facts["supplier_price"], f"{eco['contribution_pct']:.1f} %", price_status)
        usd = eco["contribution_usd"]
        r.add("Contribución por pedido (0 en USD 2, máximo en USD 15)", 40, None if usd is None else ramp(usd, 2, 15),
              facts["supplier_price"], None if usd is None else f"USD {usd:.2f}", price_status)

    p = parts["proveedor"]
    lvl = supplier["verification_level"] if supplier else None
    p.add("Nivel de verificación", 40, None if lvl is None else (lvl - 1) / 5, shown=lvl and f"nivel {lvl} de 6",
          status="CONFIRMADO")
    for field, label, w in (("tracking", "Tracking", 15), ("returns", "Política de devoluciones", 15)):
        x = s(field) or {}
        val = x["flag"] if x.get("flag") is not None else (.5 if x.get("value_text") else None)
        p.add(label, w, val, x, x.get("value_text"))
    mo = s("min_order") or {}
    p.add("Pedido mínimo de una unidad", 30, None if mo.get("value_num") is None else ramp(mo["value_num"], 10, 1),
          mo, mo.get("value_text"))

    c = parts["competencia"]
    c.level("Competidores (menos es mejor)", 60, f("competitors"), invert=True)
    c.level("Saturación del nicho (menos es mejor)", 40, n("saturation") or n("competition"), invert=True)

    g = parts["logistica"]
    dt = s("delivery_time") or {}
    days = dt.get("days_max") if dt.get("days_max") is not None else dt.get("days_min")
    g.add("Plazo de entrega (máximo en 3 días, 0 en 15)", 60, None if days is None else ramp(days, 15, 3), dt,
          None if days is None else f"hasta {days:g} días")
    ratio = None if eco["missing"] else 100 * eco["shipping_cost"] / eco["sale_price"]
    g.add("Peso del envío en el precio (máximo en 5 %, 0 en 40 %)", 40, None if ratio is None else ramp(ratio, 40, 5),
          f("shipping_cost"), None if ratio is None else f"{ratio:.0f} %")

    b = parts["branding"]
    b.level("Posibilidad de marca", 60, f("branding"))
    b.level("Ampliación de catálogo", 40, n("expansion"))

    detail, missing = {}, []
    for k, w in weights.items():
        val, cov, soft = parts[k].result()
        if val is None:
            missing.append(k)
        detail[k] = dict(puntos=round(w * (val or 0), 1), maximo=round(w, 1), valor=val, cobertura=cov, blandura=soft,
                         senales=parts[k].items)

    pen = []
    def penal(name, pts, why):
        pen.append(dict(motivo=name, puntos=pts, porque=why))
    if days is not None and days > 10:
        penal("Riesgo logístico", 5 if days > 15 else 3, f"entrega de hasta {days:g} días")
    if not product["supplier_id"]:
        penal("Sin proveedor identificado", 8, "nadie puede despachar el producto todavía")
    elif not json.loads(product["supplier_ids_alt"] or "[]"):
        penal("Dependencia de un proveedor", 3, "no hay alternativa registrada")
    for fact, table, name in ((n("saturation"), {4: 3, 5: 5}, "Saturación"),
                              (f("return_risk"), {3: 1, 4: 4, 5: 6}, "Devoluciones")):
        l = (fact or {}).get("level")
        if l in table:
            penal(name, table[l], f"nivel {l} de 5")
    blockers = []
    if not supplier:
        blockers.append("el proveedor todavía no está cargado" if product["supplier_id"] else "no tiene proveedor identificado")
    elif lvl < APPROVED_LEVEL:
        blockers.append(f"el proveedor está en nivel {lvl} y hace falta nivel {APPROVED_LEVEL} (condiciones verificadas)")
    if eco["missing"]:
        blockers.append("no se puede calcular el margen: falta " + ", ".join(NAMES[m] for m in eco["missing"]))
    elif eco["zeroed"]:
        blockers.append("el margen está inflado, todavía no descuenta: " + ", ".join(NAMES[m] for m in eco["zeroed"]))
    if "demanda" in missing:
        blockers.append("no hay ningún dato de demanda")
    seen = (f("sale_price_observations") or {}).get("value_text") or ""
    thin_price = seen.count("(http") == 1
    if thin_price:
        penal("Precio de venta con una sola referencia", 3, "un solo comercio visto con ese precio")
        blockers.append("el precio de venta sale de un solo comercio: hay que buscar más referencias")
    rival = eco.get("equivalente")
    if rival:
        blockers.append(f"hay un equivalente a {eco['currency']} {rival['precio']:,.0f}: a ese precio la contribución sería "
                        f"{eco['currency']} {rival['contribution']:,.0f}".replace(",", "."))
    losing = not eco["missing"] and eco["contribution"] <= 0
    if losing:
        blockers.append("pierde plata en cada pedido con los costos conocidos")
    rules = dict(pierde_plata=losing, sin_margen=bool(eco["missing"]), sin_demanda="demanda" in missing,
                 sin_proveedor=not supplier, precio_dudoso=thin_price or bool(rival), bloqueado=bool(blockers),
                 cobertura_minima=MIN_COVERAGE, penal_datos_max=DATA_PENALTY_MAX)
    v = verdict(detail, pen, rules, weights)
    fixed = list(pen)
    if v["data"]:
        penal("Falta de datos o evidencia floja", v["data"], f"cobertura de señales {v['coverage']:.0f} %")
    return dict(total=v["total"], raw=round(v["raw"], 1), classification=v["cls"], coverage=round(v["coverage"], 1),
                detail=dict(componentes=detail, penalizaciones=pen, fijas=fixed, reglas=rules, bloqueos=blockers,
                            faltantes=missing, economia=eco))


def weights_of(cfg):
    """Pesos de config/parametros.json, o los del pedido original. Se llevan a una suma de 100."""
    w = {**WEIGHTS, **(cfg.get("pesos") or {})}
    if set(w) != set(WEIGHTS) or any(x < 0 for x in w.values()) or not sum(w.values()):
        raise ValueError(f"pesos inválidos en config/parametros.json: {w}")
    return {k: 100 * x / sum(w.values()) for k, x in w.items()}


def verdict(comps, pens, rules, weights):
    """Puntaje y clasificación a partir de los componentes. dashboard/calc.js la replica para probar otros pesos."""
    raw = sum(w * (comps[k]["valor"] or 0) for k, w in weights.items())
    coverage = sum(w * comps[k]["cobertura"] for k, w in weights.items())
    data = round(rules["penal_datos_max"] * sum(w * comps[k]["blandura"] for k, w in weights.items()) / 100, 1)
    total = max(0, round(raw - sum(x["puntos"] for x in pens) - data, 1))
    if rules["pierde_plata"]:
        cls = "DESCARTADO"
    elif coverage < rules["cobertura_minima"] or rules["sin_margen"] or rules["sin_demanda"]:
        cls = "DATOS INSUFICIENTES"      # no es malo: todavía no se puede juzgar
    elif total < 35:
        cls = "DESCARTADO"
    elif total >= 70 and not rules["bloqueado"]:
        cls = "APROBADO"
    elif total >= 50 and not rules["sin_proveedor"] and not rules["precio_dudoso"]:
        cls = "CANDIDATO"
    else:
        cls = "EN OBSERVACION"
    return dict(total=total, raw=raw, coverage=coverage, data=data, cls=cls)


def run(con, cfg):
    facts = {}
    for r in con.execute("SELECT * FROM facts"):
        facts.setdefault(r["entity"], {})[r["field"]] = dict(r)
    sup = {r["id"]: dict(r) for r in con.execute("SELECT * FROM suppliers")}
    out = []
    for p in map(dict, con.execute("SELECT * FROM products")):
        sig = facts.get(f"sig:{p['id']}") or {}
        r = score_product(p, facts.get(p["id"], {}), sup.get(p["supplier_id"]), facts.get(p["supplier_id"], {}),
                          facts.get(f"{p['niche_id']}@{p['market']}", {}), sig, cfg)
        out.append((p["id"], r))
    with con:
        con.execute("DELETE FROM scores")
        con.executemany("INSERT INTO scores VALUES(?,?,?,?,?,?)",
                        [(i, r["total"], r["raw"], r["classification"], r["coverage"],
                          json.dumps(r["detail"], ensure_ascii=False)) for i, r in out])
    return sorted(out, key=lambda x: -x[1]["total"])
