"""Base SQLite. Cada valor investigado vive en `facts` con su estado, fuente y fecha."""
import sqlite3
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DB_PATH = ROOT / "database" / "adi.db"

SCHEMA = """
CREATE TABLE IF NOT EXISTS suppliers(
  id TEXT PRIMARY KEY, name TEXT NOT NULL, market TEXT NOT NULL,
  verification_level INTEGER NOT NULL DEFAULT 1, first_seen TEXT, last_seen TEXT);
CREATE TABLE IF NOT EXISTS products(
  id TEXT PRIMARY KEY, name TEXT NOT NULL, market TEXT NOT NULL, niche_id TEXT, supplier_id TEXT,
  supplier_ids_alt TEXT DEFAULT '[]', first_seen TEXT, last_seen TEXT);
CREATE TABLE IF NOT EXISTS niches(
  id TEXT NOT NULL, market TEXT NOT NULL, name TEXT NOT NULL, first_seen TEXT, last_seen TEXT,
  PRIMARY KEY(id, market));
-- entity: 'prd-ar-001', 'sup-us-003', 'nch-mascotas@AR', 'sig:prd-ar-001'
CREATE TABLE IF NOT EXISTS facts(
  entity TEXT NOT NULL, field TEXT NOT NULL, value_num REAL, value_text TEXT, currency TEXT,
  level INTEGER, days_min REAL, days_max REAL, flag INTEGER,
  status TEXT NOT NULL, source_url TEXT, accessed TEXT, note TEXT,
  PRIMARY KEY(entity, field));
CREATE TABLE IF NOT EXISTS price_history(
  entity TEXT NOT NULL, field TEXT NOT NULL, value REAL NOT NULL, currency TEXT, observed TEXT NOT NULL,
  origin TEXT NOT NULL, UNIQUE(entity, field, value, observed));
CREATE TABLE IF NOT EXISTS stock_checks(
  entity TEXT NOT NULL, url TEXT NOT NULL, availability TEXT NOT NULL, observed TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS supplier_checks(
  supplier_id TEXT NOT NULL, url TEXT NOT NULL, result TEXT NOT NULL, observed TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS videos(
  id TEXT PRIMARY KEY, product_id TEXT, niche_id TEXT, platform TEXT, url TEXT, title TEXT, channel TEXT,
  views INTEGER, published TEXT, duration_s REAL, format TEXT, hook TEXT, structure TEXT,
  comment_signals TEXT, extra TEXT);
CREATE TABLE IF NOT EXISTS content_ideas(
  product_id TEXT NOT NULL, n INTEGER NOT NULL, hook TEXT, development TEXT, demo TEXT, cta TEXT,
  duration_s REAL, format TEXT, resources TEXT, PRIMARY KEY(product_id, n));
CREATE TABLE IF NOT EXISTS scores(
  product_id TEXT PRIMARY KEY, total REAL NOT NULL, raw REAL NOT NULL, classification TEXT NOT NULL,
  coverage REAL NOT NULL, detail TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS issues(
  file TEXT, line INTEGER, entity TEXT, severity TEXT, message TEXT);
CREATE TABLE IF NOT EXISTS imports(
  ran_at TEXT, file TEXT, records INTEGER, rejected INTEGER);
"""


def connect(path=None):
    path = Path(path or DB_PATH)
    path.parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(path)
    con.row_factory = sqlite3.Row
    con.executescript(SCHEMA)
    return con


def facts_of(con, entity):
    return {r["field"]: dict(r) for r in con.execute("SELECT * FROM facts WHERE entity=?", (entity,))}
