"""Rehace los JSONL de investigación desde un data.json exportado por el panel (camino inverso de export.py)."""
import json
from pathlib import Path

NAMES = dict(n="value", v="value", c="currency", l="level", d0="days_min", d1="days_max", b="bool",
             s="status", u="source_url", a="accessed", o="note")
SKIP = {"facts", "signal", "score", "first_seen", "last_seen"}


def fact(f):
    out = {NAMES[k]: x for k, x in f.items() if k != "b"}
    if isinstance(out.get("value"), float) and out["value"].is_integer():
        out["value"] = int(out["value"])
    out.setdefault("value", None)
    if "b" in f:
        out["bool"] = bool(f["b"])
    return out


def record(row):
    return {**{k: v for k, v in row.items() if k not in SKIP and v not in (None, [])},
            **{k: fact(f) for k, f in row.get("facts", {}).items()}}


def restore(source, out):
    """No pisa archivos existentes: si el destino ya tiene investigación, se frena antes de escribir."""
    d, out = json.loads(Path(source).read_text("utf-8")), Path(out)
    files = {}
    for kind in ("suppliers", "niches", "products"):
        for m in ("AR", "US"):
            files[f"{kind}_{m.lower()}.jsonl"] = [record(r) for r in d[kind] if r["market"] == m]
    files["videos.jsonl"], files["content_ideas.jsonl"] = d["videos"], d["ideas"]
    files["content_signals.jsonl"] = [dict(product_id=p["id"], **{k: fact(f) for k, f in p["signal"].items()})
                                      for p in d["products"] if p.get("signal")]
    text = {n: "\n".join(json.dumps(r, ensure_ascii=False) for r in rows) + "\n" for n, rows in files.items() if rows}
    text.update({r["id"] + ".md": r["md"] for r in d["reports"] if r["id"].startswith("report_")})
    clash = [n for n in text if (out / n).exists()]
    if clash:
        raise SystemExit(f"Ya existen en {out}: {', '.join(clash)}. Movelos o usá --out con otra carpeta.")
    out.mkdir(parents=True, exist_ok=True)
    for n, t in text.items():
        (out / n).write_text(t, "utf-8")
    return {n: len(files[n]) if n in files else "informe" for n in text}
