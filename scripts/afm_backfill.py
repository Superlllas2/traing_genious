"""Backfill AFM managers' transactions (MAR 19) detail pages into SQLite.

Reads the AFM MAR 19 XML export, then fetches the detail page of every notice
with a transaction date in the chosen years that is not yet stored. Polite: one
page every 3 seconds, backs off on 429 and 5xx, stops after repeated errors.

Usage:
  python3 scripts/afm_backfill.py --from-year 2025 [--to-year 2026] [--notify]

Writes:
  data/afm.db                   tables mar19_notices, mar19_rows
  data/afm_detail/<id>.html.gz  raw detail pages (data/ is git ignored)
  data/afm_backfill.log         run log
Source: AFM register "Transacties leidinggevenden MAR 19" (www.afm.nl).
"""
import argparse
import gzip
import html
import re
import sqlite3
import sys
import time
import urllib.error
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
DB = DATA / "afm.db"
RAW = DATA / "afm_detail"
LOG = DATA / "afm_backfill.log"
UA = "TradingGenious/0.1 (personal research app)"
EXPORT = "https://www.afm.nl/export.aspx?type=0ee836dc-5520-459d-bcf4-a4a689de6614&format=xml"
DETAIL = ("https://www.afm.nl/nl-nl/sector/registers/meldingenregisters/"
          "transacties-leidinggevenden-mar19-/details?id=")
PAUSE = 3.0


def now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def log(msg):
    line = f"{now()} {msg}"
    print(line, flush=True)
    with LOG.open("a") as f:
        f.write(line + "\n")


def fetch(url, tries=4):
    wait = 30
    for attempt in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=60) as r:
                return r.status, r.read()
        except urllib.error.HTTPError as e:
            if e.code == 429 or e.code >= 500:
                log(f"HTTP {e.code}, waiting {wait}s")
                time.sleep(wait)
                wait *= 2
                continue
            return e.code, b""
        except Exception as e:
            log(f"error {type(e).__name__}, waiting {wait}s")
            time.sleep(wait)
            wait *= 2
    return 0, b""


def setup(con):
    con.executescript("""
    CREATE TABLE IF NOT EXISTS mar19_notices (
        meldingid TEXT PRIMARY KEY,
        transaction_date TEXT,
        issuer TEXT,
        person TEXT,
        person_surname TEXT,
        closely_associated_with TEXT,
        role TEXT,
        lei TEXT,
        first_seen TEXT,
        backfill INTEGER,
        detail_status INTEGER,
        detail_fetched TEXT
    );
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
    """)


def num(s):
    s = (s or "").strip().replace(".", "").replace(",", ".")
    try:
        return float(s)
    except ValueError:
        return None


def parse_rows(page):
    """Return list of (table_kind, row dict). First table: transactions,
    second: aggregated information. Cells carry a mobile title label, which
    is used as the field name (the second table's labels are shifted on the
    AFM site, so the header order is used for it instead)."""
    out = []
    tables = re.findall(r"<table.*?</table>", page, flags=re.S)
    for t_no, t in enumerate(tables[:2]):
        kind = "transaction" if t_no == 0 else "aggregate"
        heads = [html.unescape(re.sub(r"<[^>]+>", "", h)).strip()
                 for h in re.findall(r"<th[^>]*>(.*?)</th>", t, flags=re.S)]
        for r_no, row in enumerate(re.findall(r"<tr>(.*?)</tr>", re.sub(r"<thead>.*?</thead>", "", t, flags=re.S), flags=re.S)):
            cells = re.findall(r"<td[^>]*>(.*?)</td>", row, flags=re.S)
            vals = [html.unescape(re.sub(r"<span class=\"cc-mobile-title\">.*?</span>|<[^>]+>", "", c, flags=re.S)).strip()
                    for c in cells]
            if not vals:
                continue
            d = dict(zip(heads, vals))
            out.append((kind, r_no, d))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--from-year", type=int, required=True)
    ap.add_argument("--to-year", type=int, default=2100)
    ap.add_argument("--notify", action="store_true")
    a = ap.parse_args()

    DATA.mkdir(exist_ok=True)
    RAW.mkdir(exist_ok=True)
    con = sqlite3.connect(DB)
    setup(con)

    log(f"start backfill {a.from_year} to {a.to_year}")
    status, body = fetch(EXPORT)
    if status != 200:
        log(f"export failed, HTTP {status}")
        sys.exit(1)
    root = ET.fromstring(body)
    seen = now()
    first_run = con.execute("SELECT COUNT(*) FROM mar19_notices").fetchone()[0] == 0
    for v in root.findall("vermelding"):
        mid = v.findtext("meldingid")
        td = v.findtext("transactiedatum") or ""
        try:
            tdate = datetime.strptime(td.split(" ")[0], "%m/%d/%Y").date().isoformat()
        except ValueError:
            tdate = None
        con.execute("""INSERT OR IGNORE INTO mar19_notices
            (meldingid, transaction_date, issuer, person, person_surname,
             closely_associated_with, role, lei, first_seen, backfill)
            VALUES (?,?,?,?,?,?,?,?,?,?)""",
            (mid, tdate, v.findtext("uitgevendeinstelling"), v.findtext("meldingsplichtige"),
             v.findtext("meldingsplichtigeachternaam"), v.findtext("nauwgelieerdaan"),
             v.findtext("functie"), v.findtext("lei"), seen, 1 if first_run else 0))
    con.commit()

    todo = [r[0] for r in con.execute(
        """SELECT meldingid FROM mar19_notices
           WHERE (detail_status IS NULL OR detail_status != 200)
             AND substr(transaction_date,1,4) BETWEEN ? AND ?
           ORDER BY transaction_date DESC""", (str(a.from_year), str(a.to_year)))]
    log(f"{len(todo)} detail pages to fetch, about {len(todo) * PAUSE / 3600:.1f} hours")

    done = errors = 0
    for mid in todo:
        status, body = fetch(DETAIL + mid)
        if status == 200:
            page = body.decode("utf-8", "replace")
            (RAW / f"{mid}.html.gz").write_bytes(gzip.compress(body))
            for kind, r_no, d in parse_rows(page):
                con.execute("""INSERT OR REPLACE INTO mar19_rows VALUES (?,?,?,?,?,?,?,?,?,?,?,?)""",
                    (mid, kind, r_no, d.get("Type instrument"), d.get("ISIN"), d.get("Aard transactie"),
                     d.get("Soort transactie"), d.get("Aandelenoptie programma"), d.get("Plaats van handel"),
                     num(d.get("Prijs")), num(d.get("Aantal")), d.get("Eenheid")))
            errors = 0
        else:
            errors += 1
        con.execute("UPDATE mar19_notices SET detail_status=?, detail_fetched=? WHERE meldingid=?",
                    (status, now(), mid))
        done += 1
        if done % 100 == 0:
            con.commit()
            log(f"{done}/{len(todo)} fetched")
        if errors >= 10:
            log("10 errors in a row, stopping")
            break
        time.sleep(PAUSE)
    con.commit()

    stopped = errors >= 10
    summary = summarise(con, a.from_year, a.to_year)
    if stopped:
        summary = "AFM backfill STOPPED after 10 errors in a row; rerun to retry.\n" + summary
    log("done\n" + summary)
    if a.notify:
        sys.path.insert(0, str(ROOT / "scripts"))
        from telegram_send import load_env, send
        ok, err = send(summary, load_env())
        log("telegram " + ("sent" if ok else "FAILED " + err))


def summarise(con, y0, y1):
    q = lambda sql, *p: con.execute(sql, p).fetchone()[0]
    yr = (str(y0), str(y1))
    base = "FROM mar19_notices n WHERE substr(n.transaction_date,1,4) BETWEEN ? AND ?"
    total = q("SELECT COUNT(*) " + base, *yr)
    fetched = q("SELECT COUNT(*) " + base + " AND detail_status=200", *yr)
    koop = q("""SELECT COUNT(DISTINCT r.meldingid) FROM mar19_rows r JOIN mar19_notices n USING(meldingid)
                WHERE r.table_kind='transaction' AND r.kind='Koop' AND substr(n.transaction_date,1,4) BETWEEN ? AND ?""", *yr)
    koop10 = q("""SELECT COUNT(*) FROM (SELECT r.meldingid, SUM(r.price*r.quantity) v FROM mar19_rows r
                JOIN mar19_notices n USING(meldingid)
                WHERE r.table_kind='transaction' AND r.kind='Koop' AND r.price>0 AND r.unit='EUR'
                  AND substr(n.transaction_date,1,4) BETWEEN ? AND ? GROUP BY r.meldingid) WHERE v>=10000""", *yr)
    return (f"AFM backfill finished ({y0} to {y1}).\n"
            f"Notices: {total}, detail pages fetched: {fetched}\n"
            f"Notices with a purchase (Koop): {koop}\n"
            f"Purchases in EUR with price above 0 and value of at least EUR 10,000: {koop10}\n"
            f"Not yet filtered for share plans or roles. Source: AFM register MAR 19.\n"
            f"Context, not advice.")


if __name__ == "__main__":
    main()
