"""One time (and repeatable) download of daily price history from EODHD into the prices table.

    python3 -m engine.history [--from 2005-01-01]

Covers every company on the list, the AEX index and the benchmark ETF (IWDA). One call per line,
one a second. Existing rows are updated with the latest values; first_seen stays the time of the
first download. Needed for the digests (20 day averages), the mover check and the test on past
data (docs/backlog.md step 5). Note: lines that EODHD no longer lists (delisted companies) are not
covered, so a test on this data has survivorship bias until delisted lines are added.
"""
import json
import sys
import urllib.parse

from . import db
from .config import iso, load_env, now_utc
from .net import FetchError, fetch
from .sources.eodhd_prices import upsert


def refresh(con, start="2005-01-01", log=print):
    key = load_env()["EODHD_API_KEY"]
    total = 0
    lines = [(r["ticker"], "AS") for r in con.execute("SELECT ticker FROM companies ORDER BY ticker")]
    lines += [("IWDA", "AS"), ("AEX", "INDX")]
    seen = iso(now_utc())
    for code, ex in lines:
        q = urllib.parse.urlencode({"from": start, "api_token": key, "fmt": "json"})
        try:
            _, _, body = fetch("eodhd", f"https://eodhd.com/api/eod/{code}.{ex}?{q}")
        except FetchError as err:
            log(f"history {code} failed {err}")
            continue
        for r in json.loads(body) or []:
            upsert(con, code, ex, r, seen)
            total += 1
        con.commit()
    return total


# collector interface: a weekly full refresh, Sunday early morning
NAME = "price_history"


def due(now_ams, state, con=None):
    from datetime import datetime
    if now_ams.weekday() != 6 or not (4 <= now_ams.hour < 7):
        return False
    last = state.get("last_success")
    return not last or (now_ams - datetime.fromisoformat(last).astimezone(now_ams.tzinfo)).days >= 6


def run(ctx):
    n = refresh(ctx.con)
    ctx.calls = 112
    ctx.note = f"rows {n}"
    return 0


def main():
    start = sys.argv[sys.argv.index("--from") + 1] if "--from" in sys.argv else "2005-01-01"
    key = load_env()["EODHD_API_KEY"]
    con = db.connect()
    lines = [(r["ticker"], "AS") for r in con.execute("SELECT ticker FROM companies ORDER BY ticker")]
    lines += [("IWDA", "AS"), ("AEX", "INDX")]
    seen = iso(now_utc())
    total = 0
    for code, ex in lines:
        q = urllib.parse.urlencode({"from": start, "api_token": key, "fmt": "json"})
        try:
            _, _, body = fetch("eodhd", f"https://eodhd.com/api/eod/{code}.{ex}?{q}")
        except FetchError as e:
            print(code, "failed", e)
            continue
        rows = json.loads(body) or []
        for r in rows:
            upsert(con, code, ex, r, seen)
        con.commit()
        total += len(rows)
        print(code, ex, len(rows), rows[0]["date"] if rows else "-", flush=True)
    print("rows", total)


if __name__ == "__main__":
    main()
