"""Rentabilidad por pedido y capital de trabajo. dashboard/calc.js replica estas cuentas;
tests/test_profit.py comprueba que las dos versiones den lo mismo."""
import math

DEFAULTS = dict(
    sale_price=0, shipping_charged=0, product_cost=0, shipping_cost=0,
    supplier_fee_pct=0, supplier_fee_fixed=0, store_fee_pct=0, payment_fee_pct=0, payment_fee_fixed=0,
    tax_pct=0, other_per_order=0,
    return_rate=0, return_shipping=0, product_recovered_pct=0, refund_rate=0,
    fixed_monthly=0, target_margin_pct=0, cac=0, orders_month=0)


def per_order(**kw):
    """Porcentajes en puntos (6.5 = 6,5 %). Devuelve importes esperados por pedido, sin publicidad.

    return_rate: el cliente devuelve; se reintegra todo, se paga la vuelta y se recupera
      product_recovered_pct del costo. refund_rate: se reintegra sin recuperar nada (pérdida, contracargo).
    cac: publicidad por pedido. orders_month: pedidos entre los que se reparten los costos fijos (0 = no repartir).
    contribution no descuenta ninguno de los dos; net_profit descuenta ambos.
    En ambos casos se supone que las comisiones de cobro no se devuelven y el impuesto sobre la venta sí.
    """
    unknown = set(kw) - set(DEFAULTS)
    if unknown:
        raise TypeError(f"parámetros desconocidos: {sorted(unknown)}")
    p = {**DEFAULTS, **kw}
    for k, v in p.items():
        if not math.isfinite(v) or v < 0:
            raise ValueError(f"{k} debe ser un número mayor o igual a 0")
    if p["return_rate"] + p["refund_rate"] > 100:
        raise ValueError("devoluciones y reembolsos suman más de 100 %")
    pct = lambda k: p[k] / 100
    rev = p["sale_price"] + p["shipping_charged"]
    gross = rev - p["product_cost"] - p["shipping_cost"]
    supplier_fee = p["product_cost"] * pct("supplier_fee_pct") + p["supplier_fee_fixed"]
    store_fee = rev * pct("store_fee_pct")
    payment_fee = rev * pct("payment_fee_pct") + p["payment_fee_fixed"]
    tax = rev * pct("tax_pct")
    refunded = rev * (1 - pct("tax_pct"))
    returns = pct("return_rate") * (refunded + p["return_shipping"] - p["product_cost"] * pct("product_recovered_pct"))
    refunds = pct("refund_rate") * refunded
    contribution = gross - supplier_fee - store_fee - payment_fee - tax - returns - refunds - p["other_per_order"]
    # contribución = a * precio - b, así que el precio de equilibrio sale directo
    lost = pct("return_rate") + pct("refund_rate")
    a = (1 - pct("tax_pct")) * (1 - lost) - pct("store_fee_pct") - pct("payment_fee_pct")
    b = a * rev - contribution
    target_cac = max(contribution - rev * pct("target_margin_pct"), 0)
    fixed_share = p["fixed_monthly"] / p["orders_month"] if p["orders_month"] else 0
    net = contribution - p["cac"] - fixed_share
    return dict(
        revenue=rev, gross_margin=gross, gross_margin_pct=100 * gross / rev if rev else None,
        supplier_fee=supplier_fee, store_fee=store_fee, payment_fee=payment_fee, tax=tax,
        returns=returns, refunds=refunds, other=p["other_per_order"],
        contribution=contribution, contribution_pct=100 * contribution / rev if rev else None,
        max_cac=max(contribution, 0),
        target_cac=target_cac, fixed_share=fixed_share,
        net_profit=net, net_margin_pct=100 * net / rev if rev else None,
        # ROAS = venta / publicidad. Por debajo de break_even_roas cada venta paga pierde plata
        break_even_roas=rev / contribution if contribution > 0 else None,
        target_roas=rev / target_cac if target_cac > 0 else None,
        break_even_price=max(b / a - p["shipping_charged"], 0) if a > 0 else None,
        break_even_orders=(math.ceil(round(p["fixed_monthly"] / contribution, 9)) if contribution > 0 else None),
        monthly_profit_per_100=100 * contribution - p["fixed_monthly"])


def working_capital(orders, sale_price, supplier_cost, net_payout, payout_days, orders_per_day=1,
                    extra_delay_days=0, cancel_pct=0, refund_pct=0, refund_day=10, reserve_pct=0,
                    reserve_days=90, round_up=False):
    """Caja día por día. El proveedor cobra al recibir el pedido; la pasarela acredita después.

    supplier_cost: producto + envío + comisión del proveedor. net_payout: venta menos comisiones e impuestos.
    Cancelación: caso malo, el proveedor ya cobró y hay que devolverle la plata al cliente antes de acreditar.
    Reembolso: se devuelve la venta completa `refund_day` días después de la compra.
    Devuelve la plata que hay que tener (el pozo más hondo) y cuándo se recupera.
    """
    if orders < 1 or orders_per_day <= 0:
        raise ValueError("orders y orders_per_day deben ser positivos")
    count = (lambda pct: min(orders, math.ceil(round(orders * pct / 100, 9)))) if round_up else (lambda pct: orders * pct / 100)
    share_cancel, share_refund = count(cancel_pct) / orders, count(refund_pct) / orders
    if share_cancel + share_refund > 1:
        raise ValueError("cancelaciones y reembolsos superan los pedidos")
    flows = {}
    add = lambda day, x: flows.__setitem__(day, flows.get(day, 0) + x)
    for i in range(orders):
        day = int(i // orders_per_day)
        paid = net_payout * (1 - share_cancel)
        add(day, -supplier_cost)
        add(day + payout_days + extra_delay_days, paid * (1 - reserve_pct / 100))
        if reserve_pct:
            add(day + payout_days + extra_delay_days + reserve_days, paid * reserve_pct / 100)
        if share_refund:
            add(day + refund_day, -sale_price * share_refund)
    cash = low = 0
    low_day, series = 0, []
    for day in sorted(flows):
        cash += flows[day]
        series.append([day, cash])
        if cash < low - 1e-9:
            low, low_day = cash, day
    recovered = next((d for i, (d, c) in enumerate(series)
                      if d >= low_day and all(x[1] >= -1e-9 for x in series[i:])), None)
    return dict(orders=orders, capital_needed=-low, peak_day=low_day, recovered_day=recovered,
                final_cash=cash, series=series)


SIZES = (5, 10, 20, 50)
SCENARIOS = {
    # Supuestos de simulación, no datos observados. Editables en el dashboard.
    "base": dict(cancel_pct=2, refund_pct=3),
    "demora": dict(cancel_pct=2, refund_pct=3, extra_delay_days=14),
    "estres": dict(cancel_pct=5, refund_pct=10, extra_delay_days=14, reserve_pct=10, round_up=True),
}


def simulate(sale_price, supplier_cost, net_payout, payout_days, orders_per_day=1, sizes=SIZES):
    return {name: [working_capital(n, sale_price, supplier_cost, net_payout, payout_days, orders_per_day, **cfg)
                   for n in sizes] for name, cfg in SCENARIOS.items()}
