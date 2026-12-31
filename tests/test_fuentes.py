"""Recolectores, respaldo y pesos editables. Ningún test sale a la red."""
import contextlib
import datetime as dt
import io
import json
import os
import shutil
import subprocess
import tempfile
import unittest
import urllib.error
from pathlib import Path
from unittest import mock

from adi import db, export, fuentes, respaldo, scoring
from adi.cli import main
from adi.importer import Importer
from tests import fixtures as fx

RSS = ('<rss xmlns:ht="https://trends.google.com/trending/rss"><channel><item><title>tema</title>'
       '<ht:approx_traffic>200+</ht:approx_traffic></item></channel></rss>')


def fake(url, headers=None):
    if "youtube/v3/search" in url:
        return json.dumps(dict(items=[dict(id=dict(videoId="abc"))]))
    if "youtube/v3/videos" in url:
        return json.dumps(dict(items=[dict(id="abc", snippet=dict(title="t", channelTitle="c", publishedAt="2026-01-02T00:00:00Z"),
                                           statistics=dict(viewCount="10"), contentDetails=dict(duration="PT20S"))]))
    if "/trends/MLA" in url:
        return json.dumps([dict(keyword=f"k{i}", url="https://x") for i in range(50)])
    if "/highlights/" in url:
        return json.dumps(dict(content=[dict(id="MLA1", position=1, type="ITEM")]))
    if "trending/rss" in url:
        return RSS
    if "wikimedia" in url:
        return json.dumps(dict(items=[dict(timestamp="2026010100", views=5)]))
    if "dolarapi" in url:
        return json.dumps(dict(compra=1, venta=2, fechaActualizacion="2026-01-01"))
    raise AssertionError(url)


BUSQ = json.loads((db.ROOT / "config/busquedas.json").read_text("utf-8"))
BUSQ["mercadolibre"] = dict(categorias=["MLA1"])
KEYS = {"YOUTUBE_API_KEY": "secreta", "ML_ACCESS_TOKEN": "secreto"}


class Fuentes(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir = Path(tmp.name)

    def test_all_sources_write_raw_rows(self):
        with mock.patch.dict(os.environ, KEYS):
            out = fuentes.recolectar(None, BUSQ, self.dir, fake)
        self.assertEqual({k: v["estado"] for k, v in out.items()}, dict.fromkeys(fuentes.TODAS, "ok"))
        yt = [json.loads(l) for l in Path(out["youtube"]["archivo"]).read_text("utf-8").splitlines()]
        self.assertEqual(len(yt), 2)                       # el mismo video en muchas búsquedas entra una vez por mercado
        self.assertEqual((yt[0]["views"], yt[0]["likes"]), (10, None))
        self.assertEqual(out["mercadolibre"]["filas"], 101)

    def test_missing_key_or_failure_does_not_stop_others(self):
        def broken(url, headers=None):
            if "dolarapi" in url:
                raise urllib.error.HTTPError(url, 403, "no", {}, io.BytesIO())
            if "wikimedia" in url:
                raise urllib.error.URLError("sin red")
            return fake(url, headers)
        with mock.patch.dict(os.environ, {"YOUTUBE_API_KEY": "", "ML_ACCESS_TOKEN": ""}):
            out = fuentes.recolectar(None, BUSQ, self.dir, broken)
        self.assertEqual({k: v["estado"] for k, v in out.items()}, dict(
            youtube="falta YOUTUBE_API_KEY", mercadolibre="falta ML_ACCESS_TOKEN", dolar="http 403",
            wikipedia="sin acceso desde esta máquina", tendencias="ok"))

    def test_key_goes_in_header_not_in_url(self):
        seen = []
        with mock.patch.dict(os.environ, KEYS):
            fuentes.diagnostico(lambda url, headers=None: (seen.append((url, headers)), "[]")[1])
        self.assertFalse([u for u, _ in seen if "secret" in u])
        self.assertIn("secreta", str([h for _, h in seen]))

    def test_youtube_file_from_elsewhere(self):
        old = dict(id="vid-0007", url="https://www.youtube.com/shorts/abcdefghijk", hook="gancho a mano", views=1)
        fx.write(self.dir, videos=[old])
        item = lambda i: dict(id=i, snippet=dict(title="t", channelTitle="c", publishedAt="2026-01-02T00:00:00Z"),
                              statistics=dict(viewCount="10"), contentDetails=dict(duration="PT1M5S"))
        (self.dir / "api.json").write_text(json.dumps(dict(items=[item("abcdefghijk"), item("zzzzzzzzzzz")])))
        r = fuentes.youtube.incorporar(self.dir / "api.json", self.dir, dt.date(2026, 1, 5))
        self.assertEqual((r["nuevos"], r["actualizados"]), (1, 1))
        for today, views in (("2026-01-06", 10), ("2026-02-10", None)):
            con = db.connect(":memory:")
            Importer(con, self.dir, today).run()
            rows = con.execute("SELECT id, views, hook, duration_s FROM videos ORDER BY id").fetchall()
            self.assertEqual([tuple(x) for x in rows], [("vid-0007", views, "gancho a mano", 65), ("vid-0008", views, None, 65)])
            con.close()

    def test_discovery_videos(self):
        (self.dir / "youtube").mkdir()
        v = lambda i, **k: json.dumps(dict(id=f"vid-{i}", url="https://y/" + str(i), views=5, accessed="2026-01-01", stats_vencen="2026-01-31",
                                           comment_signals=dict(muestra=9, mencionan_compra_o_precio=2), **k))
        (self.dir / "youtube/videos_descubrimiento.jsonl").write_text(v(1) + "\n" + v(2, contenido_india=True))
        con = db.connect(":memory:")
        self.addCleanup(con.close)
        Importer(con, self.dir, "2026-01-02").run()
        rows = con.execute("SELECT id, views, comment_signals FROM videos").fetchall()
        self.assertEqual([r["id"] for r in rows], ["vid-1"])
        self.assertIn("De 9 comentarios, 2 mencionan compra", rows[0]["comment_signals"])

    def test_youtube_files_expire(self):
        d = self.dir / "crudo"
        d.mkdir()
        for name in ("youtube_2026-01-01", "youtube_2026-01-20", "dolar_2020-01-01"):
            (d / f"{name}.jsonl").write_text("{}")
        self.assertEqual(fuentes.vencer(d, dt.date(2026, 1, 31)), 1)
        self.assertEqual(len(list(d.iterdir())), 2)


class Sistema(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir = Path(tmp.name)
        fx.write(self.dir, suppliers_us=[fx.supplier(level=2)], niches_us=[fx.niche()], content_signals=[fx.signal()],
                 products_us=[fx.product(), fx.product("prd-us-002", demand=fx.f(None, "DESCONOCIDO"), trend=None),
                              fx.product("prd-us-003", supplier_price=fx.f(90, currency="USD"))])

    def load(self, folder, cfg=None):
        con = db.connect(":memory:")
        self.addCleanup(con.close)
        Importer(con, folder).run()
        cfg = cfg or fx.cfg()
        return con, dict(scoring.run(con, cfg)), cfg

    def test_restore_is_the_inverse_of_export(self):
        con, scores, cfg = self.load(self.dir)
        (self.dir / "data.json").write_text(json.dumps(export.payload(con, cfg, self.dir)), "utf-8")
        respaldo.restore(self.dir / "data.json", self.dir / "copia")
        con2, again, _ = self.load(self.dir / "copia")
        self.assertEqual(scores, again)
        q = "SELECT * FROM facts ORDER BY entity, field"
        self.assertEqual([tuple(r) for r in con.execute(q)], [tuple(r) for r in con2.execute(q)])
        with self.assertRaises(SystemExit):                # no pisa lo que ya está
            respaldo.restore(self.dir / "data.json", self.dir / "copia")

    def test_no_demand_data_is_never_a_candidate(self):
        fx.write(self.dir, niches_us=[fx.niche(demand=None, trends=None)], content_signals=[])
        _, s, _ = self.load(self.dir)
        self.assertEqual(s["prd-us-002"]["classification"], "DATOS INSUFICIENTES")
        self.assertIn("no hay ningún dato de demanda", s["prd-us-002"]["detail"]["bloqueos"])

    def test_cheaper_equivalent_puts_the_price_in_doubt(self):
        for price, status in ((38, None), (12, "EN OBSERVACION")):
            fx.write(self.dir, products_us=[fx.product(equivalent_price=fx.f(price, currency="USD"))],
                     suppliers_us=[fx.supplier(level=4, verification_evidence="mail")])
            _, s, _ = self.load(self.dir)
            r = s["prd-us-001"]
            self.assertEqual(r["classification"], status or "APROBADO")
            self.assertEqual(any("equivalente" in b for b in r["detail"]["bloqueos"]), bool(status))

    def test_unknown_costs_are_announced(self):
        cfg = fx.cfg()
        cfg["US"]["tax_pct"] = dict(value=None, status="DESCONOCIDO")
        _, s, _ = self.load(self.dir, cfg)
        self.assertTrue([b for b in s["prd-us-001"]["detail"]["bloqueos"] if "impuestos" in b])

    def test_weights_from_config(self):
        _, s, _ = self.load(self.dir, dict(fx.cfg(), pesos=dict.fromkeys(scoring.WEIGHTS, 0) | dict(demanda=5)))
        self.assertAlmostEqual(s["prd-us-001"]["raw"], 95)            # demanda 5, tendencia 4, intención 5
        with self.assertRaises(ValueError):
            scoring.weights_of(dict(pesos=dict(demanda=-1)))

    @unittest.skipUnless(shutil.which("node"), "sin node")
    def test_js_verdict_matches_python(self):
        _, s, _ = self.load(self.dir)
        cases = []
        for w in (scoring.WEIGHTS, dict(scoring.WEIGHTS, rentabilidad=60), dict(demanda=1, viral=0, rentabilidad=3, proveedor=0, competencia=0, logistica=1, branding=0)):
            for r in s.values():
                d = r["detail"]
                cases.append(([d["componentes"], d["fijas"], d["reglas"], w],
                              scoring.verdict(d["componentes"], d["fijas"], d["reglas"], scoring.weights_of(dict(pesos=w)))))
        code = ("require(process.argv[1]);const c=JSON.parse(require('fs').readFileSync(0));"
                "console.log(JSON.stringify(c.map(a=>Calc.verdict(...a))))")
        js = json.loads(subprocess.run(["node", "-e", code, str(db.ROOT / "dashboard/calc.js")], capture_output=True, check=True,
                                       text=True, input=json.dumps([c for c, _ in cases])).stdout)
        for a, (_, b) in zip(js, cases):
            self.assertEqual(a["cls"], b["cls"])
            self.assertAlmostEqual(a["total"], b["total"], delta=.11)

    def test_cli_reports_missing_access(self):
        with mock.patch.object(fuentes, "diagnostico", lambda: dict(youtube="falta YOUTUBE_API_KEY")), \
                contextlib.redirect_stdout(io.StringIO()) as out:
            self.assertEqual(main(["fuentes"]), 0)
        self.assertIn("falta YOUTUBE_API_KEY", out.getvalue())
