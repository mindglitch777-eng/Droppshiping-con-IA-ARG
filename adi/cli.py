"""python3 -m adi <comando>. `python3 -m adi actualizar` y después `python3 -m adi dashboard`."""
import argparse
import datetime as dt
import json
import sys

from . import automations, db, export, fuentes, reports, respaldo, scoring
from .importer import Importer


def refresh(con, data_dir):
    summary = Importer(con, data_dir).run()
    ranked = scoring.run(con, export.load_config())
    return summary, ranked


def main(argv=None):
    ap = argparse.ArgumentParser(prog="adi", description="Inteligencia comercial para dropshipping. Solo lectura e investigación.")
    ap.add_argument("--db")
    ap.add_argument("--data", default=str(db.ROOT / "data"))
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("actualizar", help="importa la investigación, valida, puntúa y rehace los informes")
    d = sub.add_parser("dashboard", help="abre el panel local")
    d.add_argument("--port", type=int, default=8000)
    r = sub.add_parser("ranking", help="mejores productos")
    r.add_argument("-n", type=int, default=15)
    p = sub.add_parser("precios", help="vuelve a mirar precios y stock en las páginas de origen")
    p.add_argument("--limit", type=int)
    sub.add_parser("proveedores", help="comprueba que los sitios respondan")
    n = sub.add_parser("nuevos", help="productos agregados en los últimos días")
    n.add_argument("--dias", type=int, default=7)
    sub.add_parser("ideas", help="completa borradores de ideas de video hasta 20 por producto")
    b = sub.add_parser("exportar", help="paquete estático del panel y CSV")
    b.add_argument("--out", default=str(db.ROOT / "dist"))
    c = sub.add_parser("recolectar", help="consulta las APIs configuradas y guarda la respuesta en data/crudo/")
    c.add_argument("--fuente", choices=sorted(fuentes.TODAS), action="append", help="se puede repetir; sin esto, todas")
    c.add_argument("--busquedas", default=str(db.ROOT / "config" / "busquedas.json"))
    sub.add_parser("fuentes", help="muestra qué fuentes responden desde esta máquina y qué claves faltan")
    y = sub.add_parser("youtube", help="suma a videos.jsonl un archivo de YouTube bajado en otro lado (GitHub Actions)")
    y.add_argument("archivo")
    q = sub.add_parser("recuperar", help="rehace los .jsonl a partir de un data.json exportado")
    q.add_argument("archivo")
    q.add_argument("--out", default=str(db.ROOT / "data"))
    a = ap.parse_args(argv)
    if a.cmd == "dashboard":
        from .server import serve
        return serve(a.port, a.db, a.data)
    if a.cmd == "recolectar":
        res = fuentes.recolectar(a.fuente, json.loads(open(a.busquedas, encoding="utf-8").read()), a.data)
        print(json.dumps(res, ensure_ascii=False, indent=1))
        return 0 if any(r["estado"] == "ok" for r in res.values()) else 1
    if a.cmd == "fuentes":
        for name, state in fuentes.diagnostico().items():
            print(f"{name:<14} {state}")
        return 0
    if a.cmd == "youtube":
        print(json.dumps(fuentes.youtube.incorporar(a.archivo, a.data, dt.date.today()), ensure_ascii=False, indent=1))
        return 0
    if a.cmd == "recuperar":
        print(json.dumps(respaldo.restore(a.archivo, a.out), ensure_ascii=False, indent=1))
        return 0
    con = db.connect(a.db)
    show = lambda x: print(json.dumps(x, ensure_ascii=False, indent=1))
    if a.cmd == "actualizar":
        summary, ranked = refresh(con, a.data)
        reports.write_all(con)
        show(summary)
        bad = con.execute("SELECT severity, COUNT(*) FROM issues GROUP BY 1").fetchall()
        print(f"{len(ranked)} productos puntuados. Observaciones:", dict(map(tuple, bad)) or "ninguna")
        return 1 if any(s["rechazados"] for s in summary.values()) else 0
    if a.cmd == "ranking":
        for i, r in enumerate(export.table(con, "ranking")[:a.n], 1):
            print(f"{i:>3} {r['total']:5.1f}  {r['classification']:<15} {r['market']}  {r['name']}")
    elif a.cmd == "precios":
        show(automations.update_prices(con, automations.Fetcher(), a.limit))
    elif a.cmd == "proveedores":
        show(automations.check_suppliers(con, automations.Fetcher()))
    elif a.cmd == "nuevos":
        show(automations.new_products(con, (dt.date.today() - dt.timedelta(days=a.dias)).isoformat()))
    elif a.cmd == "ideas":
        print(automations.draft_ideas(con), "borradores creados")
    elif a.cmd == "exportar":
        export.build(con, export.load_config(), a.data, a.out)
        export.write_csvs(con, a.out + "/csv")
        print("Listo en", a.out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
