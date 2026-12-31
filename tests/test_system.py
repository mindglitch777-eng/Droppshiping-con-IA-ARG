import json, tempfile, threading, unittest, urllib.error, urllib.request
from http.server import ThreadingHTTPServer
from pathlib import Path

from adi import automations, db, export, scoring, server
from adi.importer import Importer
from tests import fixtures as fx


class Base(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.dir = Path(t.name)
        self.con = db.connect(self.dir / "t.db")
        self.addCleanup(self.con.close)

    def load(self, **files):
        fx.write(self.dir, **files)
        return Importer(self.con, self.dir, today="2026-01-02").run()

    def issues(self):
        return [r["message"] for r in self.con.execute("SELECT message FROM issues")]

    def score(self, prod=None, sup=None, cfg=None, sig=True):
        self.load(suppliers_us=[sup or fx.supplier()], niches_us=[fx.niche()], products_us=[prod or fx.product()],
                  content_signals=[fx.signal()] if sig else [])
        return scoring.run(self.con, cfg or fx.cfg())[0][1]


class ImporterTest(Base):
    def test_bad_lines_do_not_stop_the_rest(self):
        s = self.load(products_us=["{roto", dict(name="sin id"), fx.product(), fx.product(), fx.product(id="otro-1")])
        self.assertEqual(s["products_us.jsonl"], {"importados": 1, "rechazados": 4})

    def test_confirmed_without_source_is_downgraded(self):
        self.load(products_us=[fx.product(demand={"value": "alta", "status": "CONFIRMADO"})])
        self.assertEqual(db.facts_of(self.con, "prd-us-001")["demand"]["status"], "HIPOTESIS")

    def test_price_text_is_never_guessed(self):
        self.load(products_us=[fx.product(sale_price=fx.f("$ 12.500", currency="ARS"), supplier_price=fx.f(3))])
        f = db.facts_of(self.con, "prd-us-001")
        self.assertIsNone(f["sale_price"]["value_num"])
        self.assertIsNone(f["supplier_price"]["value_num"])   # sin moneda

    def test_observation_list_keeps_its_source(self):
        self.load(products_us=[fx.product(vistos=[dict(store="A", price=5, currency="USD", url=fx.URL, accessed="2026-01-01")])])
        f = db.facts_of(self.con, "prd-us-001")["vistos"]
        self.assertEqual((f["status"], f["source_url"], f["value_text"]), ("CONFIRMADO", fx.URL, f"A 5 USD ({fx.URL})"))
        self.assertFalse([m for m in self.issues() if "vistos" in m])

    def test_null_is_unknown(self):
        self.load(products_us=[fx.product(sale_price=fx.f(None))])
        self.assertEqual(db.facts_of(self.con, "prd-us-001")["sale_price"]["status"], "DESCONOCIDO")

    def test_verification_level_needs_evidence(self):
        self.load(suppliers_us=[fx.supplier(level=4), fx.supplier(id="sup-us-002", level=4, verification_evidence="mail del proveedor")])
        self.assertEqual([r[0] for r in self.con.execute("SELECT verification_level FROM suppliers ORDER BY id")], [2, 4])

    def test_broken_reference_is_reported(self):
        self.load(products_us=[fx.product()])
        self.assertTrue(any("proveedor inexistente" in m for m in self.issues()))

    def test_reimport_keeps_history_and_first_seen(self):
        self.load(products_us=[fx.product()])
        fx.write(self.dir, products_us=[fx.product(sale_price=dict(fx.f(45, currency="USD"), accessed="2026-02-01"))])
        Importer(self.con, self.dir, today="2026-02-01").run()
        self.assertEqual(self.con.execute("SELECT first_seen FROM products").fetchone()[0], "2026-01-02")
        self.assertEqual(self.con.execute("SELECT COUNT(*) FROM price_history WHERE field='sale_price'").fetchone()[0], 2)

    def test_same_niche_in_both_markets(self):
        self.load(niches_us=[fx.niche()], niches_ar=[fx.niche("AR")])
        self.assertEqual(self.con.execute("SELECT COUNT(*) FROM niches").fetchone()[0], 2)


class ScoringTest(Base):
    def test_weights_add_up(self):
        self.assertEqual(sum(scoring.WEIGHTS.values()), 100)

    def test_good_product_is_not_approved_without_verified_supplier(self):
        r = self.score()
        self.assertGreater(r["total"], 70)
        self.assertEqual(r["classification"], "CANDIDATO")

    def test_approved_with_verified_supplier(self):
        self.assertEqual(self.score(sup=fx.supplier(level=4, verification_evidence="x"))["classification"], "APROBADO")

    def test_no_supplier_never_candidate(self):
        r = self.score(prod=fx.product(supplier_id=None))
        self.assertNotIn(r["classification"], ("APROBADO", "CANDIDATO"))

    def test_missing_price_scores_zero_and_says_so(self):
        r = self.score(prod=fx.product(supplier_price=fx.f(None)))
        self.assertEqual(r["detail"]["componentes"]["rentabilidad"]["puntos"], 0)
        self.assertIn("rentabilidad", r["detail"]["faltantes"])
        self.assertEqual(r["classification"], "DATOS INSUFICIENTES")

    def test_unknown_payment_fee_blocks_margin(self):
        c = fx.cfg(); c["US"]["payment_fee_pct"]["value"] = None
        self.assertIn("payment_fee_pct", self.score(cfg=c)["detail"]["economia"]["missing"])

    def test_losing_money_is_discarded(self):
        self.assertEqual(self.score(prod=fx.product(supplier_price=fx.f(60, currency="USD")))["classification"], "DESCARTADO")

    def test_weak_evidence_scores_less(self):
        strong = self.score()["total"]
        weak = {k: dict(v, status="HIPOTESIS") if isinstance(v, dict) else v for k, v in fx.product().items()}
        self.assertLess(self.score(prod=weak)["total"], strong)

    def test_currency_conversion(self):
        p = fx.product(id="prd-ar-001", market="AR", cur="ARS", sale_price=fx.f(40000, currency="ARS"),
                       supplier_price=fx.f(10, currency="USD"), shipping_cost=fx.f(4000, currency="ARS"))
        self.load(products_ar=[p])
        e = scoring.run(self.con, fx.cfg())[0][1]["detail"]["economia"]
        self.assertAlmostEqual(e["product_cost"], 10000)
        self.assertAlmostEqual(e["contribution_usd"], e["contribution"] / 1000)

    def test_single_price_reference_is_not_a_candidate(self):
        see = lambda n: [dict(store="A", price=40, currency="USD", url=fx.URL, accessed="2026-01-01")] * n
        self.assertEqual(self.score(prod=fx.product(sale_price_observations=see(1)))["classification"], "EN OBSERVACION")
        self.assertEqual(self.score(prod=fx.product(sale_price_observations=see(2)))["classification"], "CANDIDATO")

    def test_bounds(self):
        for p in (fx.product(), dict(id="prd-us-001", name="vacío", market="US")):
            self.assertTrue(0 <= self.score(prod=p)["total"] <= 100)


class OutputTest(Base):
    def test_payload_and_csv(self):
        self.score()
        p = export.payload(self.con, fx.cfg(), self.dir)
        json.dumps(p, allow_nan=False)
        self.assertEqual(p["products"][0]["facts"]["sale_price"]["u"], fx.URL)
        for k in export.CSV_KINDS:
            export.to_csv(export.table(self.con, k))
        self.assertIn("'=1+1", export.to_csv([{"a": "=1+1"}]))

    def test_server_is_read_only_and_contained(self):
        self.score()
        srv = ThreadingHTTPServer(("127.0.0.1", 0), server.make_handler(self.dir / "t.db", self.dir))
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        self.addCleanup(srv.server_close); self.addCleanup(srv.shutdown)
        op = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        get = lambda p, **k: op.open(urllib.request.Request(f"http://127.0.0.1:{srv.server_port}{p}", **k))
        self.assertEqual(len(json.load(get("/data.json"))["products"]), 1)
        self.assertIn(b"<nav", get("/").read())
        self.assertIn(b"prd-us-001", get("/csv/products.csv").read())
        for path, kw in (("/../adi/db.py", {}), ("/%2e%2e/config/parametros.json", {}), ("/csv/sqlite_master.csv", {}), ("/data.json", {"data": b"x"})):
            with self.assertRaises(urllib.error.HTTPError) as cm:
                get(path, **kw)
            cm.exception.close()

    def test_real_data_folder_has_no_fixtures(self):
        for p in (db.ROOT / "data").glob("*.jsonl"):
            self.assertNotIn("ficticio", p.read_text("utf-8"), p.name)
            self.assertNotIn("example.com/prueba", p.read_text("utf-8"), p.name)


LD = '<script type="application/ld+json">{"@graph":[{"@type":"Product","offers":{"price":"44.5","priceCurrency":"USD","availability":"https://schema.org/InStock"}}]}</script>'


class AutomationTest(Base):
    def fetcher(self, robots="", page=LD):
        self.calls = []
        def op(url):
            self.calls.append(url)
            return 200, robots if url.endswith("robots.txt") else page
        return automations.Fetcher(pause=0, opener=op)

    def test_price_update_adds_history_without_overwriting(self):
        self.load(products_us=[fx.product()])
        r = automations.update_prices(self.con, self.fetcher())
        self.assertEqual({x["ahora"] for x in r}, {44.5})
        self.assertEqual(db.facts_of(self.con, "prd-us-001")["sale_price"]["value_num"], 40)
        self.assertEqual(self.con.execute("SELECT availability FROM stock_checks").fetchone()[0], "InStock")
        self.assertEqual(len(self.calls), 2)      # robots + una sola visita a la página

    def test_robots_is_respected(self):
        self.load(products_us=[fx.product()])
        r = automations.update_prices(self.con, self.fetcher("User-agent: *\nDisallow: /"))
        self.assertTrue(all("bloqueado" in x["resultado"] for x in r))
        self.assertEqual(len(self.calls), 1)

    def test_ambiguous_variants_have_no_price(self):
        h = '<script type="application/ld+json">{"@type":"Product","offers":[{"price":1},{"price":2}]}</script>'
        self.assertIsNone(automations.json_ld_offer(h)["price"])

    def test_draft_ideas_are_marked(self):
        self.load(products_us=[fx.product()])
        self.assertEqual(automations.draft_ideas(self.con), 20)
        self.assertTrue(all("BORRADOR" in r[0] for r in self.con.execute("SELECT hook FROM content_ideas")))
        self.assertEqual(automations.draft_ideas(self.con), 0)


if __name__ == "__main__":
    unittest.main()
