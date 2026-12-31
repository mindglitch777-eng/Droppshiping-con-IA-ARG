"""Datos FICTICIOS, solo para tests. Se escriben en carpetas temporales y nunca en data/."""
import json
from pathlib import Path

URL = "https://example.com/prueba"


def f(value, status="CONFIRMADO", **kw):
    return dict(value=value, status=status, source_url=URL, accessed="2026-01-01", **kw)


def supplier(id="sup-us-001", market="US", level=2, **kw):
    return dict(dict(id=id, name="Proveedor ficticio", market=market, verification_level=level, website=f(URL),
                     min_order=f(1), tracking=f("sí", bool=True), returns=f("30 días", bool=True),
                     delivery_time=f("2 a 5 días", days_min=2, days_max=5)), **kw)


def product(id="prd-us-001", market="US", cur="USD", **kw):
    return dict(dict(id=id, name="Producto ficticio", market=market, niche_id="nch-prueba",
                     supplier_id="sup-us-001" if market == "US" else "sup-ar-001",
                     problem=f("un problema"), visual_demo=f("se ve", level=5), sale_price=f(40, currency=cur),
                     supplier_price=f(10, currency=cur), shipping_cost=f(4, currency=cur), demand=f("alta", level=5),
                     trend=f("sube", level=4), content_potential=f("alto", level=5), competitors=f("pocos", level=1),
                     return_risk=f("bajo", level=1), branding=f("sí", level=5)), **kw)


def niche(market="US", **kw):
    return dict(dict(id="nch-prueba", name="Nicho ficticio", market=market, demand=f("alta", level=4),
                     saturation=f("baja", level=1), expansion=f("amplia", level=5)), **kw)


def signal(id="prd-us-001"):
    return dict(product_id=id, demand_signal=f("sí", level=5), purchase_intent=f("preguntan precio", level=5))


def cfg():
    side = lambda cur: dict(currency=cur, **{k: dict(value=v, status="CONFIRMADO") for k, v in dict(
        payment_fee_pct=5, payment_fee_fixed=.3, store_fee_pct=0, tax_pct=3, payout_days=5, fixed_monthly=0,
        return_rate=5, refund_rate=2).items()})
    return dict(fx_ars_usd=dict(value=1000, status="ESTIMACION"), AR=side("ARS"), US=side("USD"))


def write(folder, **files):
    for name, rows in files.items():
        (Path(folder) / f"{name}.jsonl").write_text(
            "\n".join(r if isinstance(r, str) else json.dumps(r, ensure_ascii=False) for r in rows), "utf-8")
