"""One SQLite database (data/tg.db) with stable tables, shaped as the engine will use them.

Rules (CLAUDE.md, docs/roadmap.md):
* Two timestamps on every item: the source's published time (raw and UTC) and our first seen time.
* first_seen is never overwritten: items are inserted once per (source, source_id).
* Every item keeps its raw record (no article text for news sources).
* Items are kept even when no company matches (company_isin is then empty).
"""
import json
from datetime import datetime, timedelta
import sqlite3

from .config import DATA, DB_PATH, iso, now_utc

SCHEMA = """
CREATE TABLE IF NOT EXISTS companies (
    isin TEXT PRIMARY KEY,
    ticker TEXT,
    name TEXT,
    exchange TEXT,
    currency TEXT,
    nl_isin INTEGER,
    lei TEXT,
    index_label TEXT,
    main_venue TEXT,
    first_seen TEXT,
    last_seen TEXT
);
CREATE TABLE IF NOT EXISTS company_aliases (
    alias TEXT PRIMARY KEY,      -- normalised issuer name as written by a source
    isin TEXT,                   -- empty when checked and not on the Amsterdam list
    checked INTEGER DEFAULT 0,   -- 1 when a person checked the match
    note TEXT
);
CREATE TABLE IF NOT EXISTS items (
    id INTEGER PRIMARY KEY,
    source TEXT NOT NULL,
    source_id TEXT NOT NULL,
    kind TEXT,
    title TEXT,
    url TEXT,
    issuer_raw TEXT,
    company_isin TEXT,
    match_info TEXT,
    published_raw TEXT,
    published_utc TEXT,
    first_seen TEXT NOT NULL,
    prev_poll TEXT,
    backfill INTEGER NOT NULL DEFAULT 0,
    raw_json TEXT,
    UNIQUE (source, source_id)
);
CREATE INDEX IF NOT EXISTS items_company ON items (company_isin, first_seen);
CREATE INDEX IF NOT EXISTS items_source_seen ON items (source, first_seen);
CREATE TABLE IF NOT EXISTS mar19_rows (
    meldingid TEXT,
    table_kind TEXT,
    row_no INTEGER,
    instrument TEXT,
    isin TEXT,
    nature TEXT,
    kind TEXT,
    option_programme TEXT,
    venue TEXT,
    price REAL,
    quantity REAL,
    unit TEXT,
    PRIMARY KEY (meldingid, table_kind, row_no)
);
CREATE TABLE IF NOT EXISTS prices (
    code TEXT,
    exchange TEXT,
    date TEXT,
    open REAL, high REAL, low REAL, close REAL, adjusted_close REAL, volume REAL,
    first_seen TEXT,
    PRIMARY KEY (code, exchange, date)
);
CREATE TABLE IF NOT EXISTS runs (
    id INTEGER PRIMARY KEY,
    source TEXT,
    started TEXT,
    finished TEXT,
    ok INTEGER,
    http_status INTEGER,
    new_items INTEGER,
    calls INTEGER,
    credits INTEGER,
    note TEXT,
    error TEXT
);
CREATE INDEX IF NOT EXISTS runs_source ON runs (source, started);
CREATE TABLE IF NOT EXISTS source_state (
    source TEXT PRIMARY KEY,
    last_attempt TEXT,
    last_success TEXT,
    failures INTEGER DEFAULT 0,
    alerted INTEGER DEFAULT 0,
    backfill_done INTEGER DEFAULT 0,
    extra TEXT
);
CREATE TABLE IF NOT EXISTS attention_daily (
    company_isin TEXT,
    day TEXT,
    source TEXT,          -- for example wikipedia_nl, wikipedia_en
    metric TEXT,          -- for example views
    value REAL,
    first_seen TEXT,
    PRIMARY KEY (company_isin, day, source, metric)
);
CREATE TABLE IF NOT EXISTS alerts (
    id INTEGER PRIMARY KEY,
    sent TEXT,
    kind TEXT,
    text TEXT,
    delivered INTEGER
);
"""


def connect():
    DATA.mkdir(exist_ok=True)
    con = sqlite3.connect(DB_PATH, timeout=60)
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA journal_mode=WAL")
    con.executescript(SCHEMA)
    return con


def state(con, source):
    row = con.execute("SELECT * FROM source_state WHERE source=?", (source,)).fetchone()
    if row is None:
        con.execute("INSERT INTO source_state (source) VALUES (?)", (source,))
        row = con.execute("SELECT * FROM source_state WHERE source=?", (source,)).fetchone()
    d = dict(row)
    d["extra"] = json.loads(d["extra"]) if d.get("extra") else {}
    return d


def save_extra(con, source, extra):
    con.execute("UPDATE source_state SET extra=? WHERE source=?", (json.dumps(extra), source))


# Sources with a reliable publication time. An item from these published more than STALE_DAYS before we first
# see it is old content (for example the AFM re-registering old press releases under new ids, found
# 13 December 2026) and is stored as backfill, so it never counts as news.
STALE_SOURCES = ("afm_inside",)
STALE_DAYS = 7


def is_stale(source, published_utc, seen):
    if source not in STALE_SOURCES or not published_utc or not seen:
        return False
    try:
        return datetime.fromisoformat(seen) - datetime.fromisoformat(published_utc) > timedelta(days=STALE_DAYS)
    except ValueError:
        return False


def insert_item(con, ctx, source_id, *, kind=None, title=None, url=None, issuer_raw=None,
                company_isin=None, match_info=None, published_raw=None, published_utc=None, raw=None):
    """Insert once. Returns True when the item is new. Existing rows are never changed."""
    backfill = ctx.backfill or is_stale(ctx.source, published_utc, ctx.seen)
    cur = con.execute(
        """INSERT OR IGNORE INTO items (source, source_id, kind, title, url, issuer_raw, company_isin,
               match_info, published_raw, published_utc, first_seen, prev_poll, backfill, raw_json)
           VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
        (ctx.source, str(source_id), kind, title, url, issuer_raw, company_isin,
         json.dumps(match_info, ensure_ascii=False) if isinstance(match_info, (dict, list)) else match_info,
         published_raw, published_utc, ctx.seen, ctx.prev_poll, 1 if backfill else 0,
         json.dumps(raw, ensure_ascii=False) if raw is not None else None))
    return cur.rowcount == 1


def known(con, source, source_id):
    return con.execute("SELECT 1 FROM items WHERE source=? AND source_id=?", (source, str(source_id))).fetchone() is not None


def log_run(con, source, started, ok, http_status=None, new_items=0, calls=0, credits=0, note=None, error=None):
    con.execute("""INSERT INTO runs (source, started, finished, ok, http_status, new_items, calls, credits, note, error)
                   VALUES (?,?,?,?,?,?,?,?,?,?)""",
                (source, started, iso(now_utc()), 1 if ok else 0, http_status, new_items, calls, credits, note, error))
