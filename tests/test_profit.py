import json, shutil, subprocess, unittest
from adi import profit
from adi.db import ROOT

CASE = dict(sale_price=40, product_cost=10, shipping_cost=4, payment_fee_pct=5, payment_fee_fixed=.3, tax_pct=3, return_rate=5,
            return_shipping=4, product_recovered_pct=50, refund_rate=2, fixed_monthly=100, target_margin_pct=10, supplier_fee_pct=3, cac=6, orders_month=20)


class PerOrder(unittest.TestCase):
    def test_by_hand(self):
        r = profit.per_order(sale_price=100, product_cost=40, shipping_cost=10, payment_fee_pct=6, tax_pct=4, return_rate=10, return_shipping=10)
        self.assertAlmostEqual(r["gross_margin"], 50)
        self.assertAlmostEqual(r["returns"], .1 * (96 + 10))          # reintegro sin impuesto + vuelta
        self.assertAlmostEqual(r["contribution"], 50 - 6 - 4 - 10.6)

    def test_break_even_price_gives_zero(self):
        for extra in ({}, {"shipping_charged": 5}):
            r = profit.per_order(**CASE, **extra)
            z = profit.per_order(**{**CASE, **extra, "sale_price": r["break_even_price"]})
            self.assertAlmostEqual(z["contribution"], 0)

    def test_loss_has_no_cac_nor_break_even_orders(self):
        r = profit.per_order(sale_price=10, product_cost=20, fixed_monthly=5)
        self.assertEqual((r["max_cac"], r["break_even_orders"]), (0, None))

    def test_net_and_roas(self):
        r = profit.per_order(sale_price=100, product_cost=60, cac=10, fixed_monthly=200, orders_month=20, target_margin_pct=20)
        self.assertEqual((r["contribution"], r["net_profit"], r["break_even_roas"], r["target_roas"]), (40, 20, 2.5, 5))

    def test_invalid(self):
        for kw in (dict(sale_price=-1), dict(sale_price=float("nan")), dict(return_rate=80, refund_rate=30)):
            self.assertRaises(ValueError, profit.per_order, **kw)
        self.assertRaises(TypeError, profit.per_order, precio=1)


class Capital(unittest.TestCase):
    def test_all_orders_before_payout(self):
        r = profit.working_capital(5, 100, 60, 90, payout_days=10)
        self.assertAlmostEqual(r["capital_needed"], 300)
        self.assertEqual((r["peak_day"], r["final_cash"]), (4, 150))

    def test_payouts_recycle(self):
        self.assertLess(profit.working_capital(20, 100, 60, 90, 3)["capital_needed"], 20 * 60)

    def test_instant_payout_needs_nothing(self):
        self.assertAlmostEqual(profit.working_capital(5, 100, 60, 90, 0)["capital_needed"], 0)

    def test_worse_scenarios_need_more(self):
        s = profit.simulate(100, 60, 90, 10)
        for a, b, c in zip(s["base"], s["demora"], s["estres"]):
            self.assertLessEqual(a["capital_needed"], b["capital_needed"])
            self.assertLessEqual(b["capital_needed"], c["capital_needed"])

    def test_never_recovers_when_losing(self):
        self.assertIsNone(profit.working_capital(5, 100, 95, 90, 5)["recovered_day"])


@unittest.skipUnless(shutil.which("node"), "sin node")
class Parity(unittest.TestCase):
    def test_js_matches_python(self):
        wc = [dict(orders=n, sale_price=40, supplier_cost=14, net_payout=36, payout_days=7, orders_per_day=q, **s)
              for n in profit.SIZES for q in (1, 3, .5) for s in profit.SCENARIOS.values()]
        code = ("require(process.argv[1]);const [a,b]=JSON.parse(require('fs').readFileSync(0));"
                "console.log(JSON.stringify([Calc.perOrder(a),b.map(Calc.workingCapital)]))")
        out = subprocess.run(["node", "-e", code, str(ROOT / "dashboard/calc.js")], input=json.dumps([CASE, wc]),
                             capture_output=True, text=True, check=True).stdout
        js_order, js_wc = json.loads(out)
        py = profit.per_order(**CASE)
        self.assertEqual(set(py), set(js_order))
        for k in py:
            self.assertAlmostEqual(py[k], js_order[k], msg=k)
        for a, kw in zip(js_wc, wc):
            b = profit.working_capital(**kw)
            for k in ("capital_needed", "peak_day", "recovered_day", "final_cash"):
                self.assertAlmostEqual(a[k], b[k], msg=(k, kw)) if b[k] is not None else self.assertIsNone(a[k])
