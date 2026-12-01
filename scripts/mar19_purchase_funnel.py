"""Count how many AFM MAR 19 notices pass each pattern A filter (backlog step 4).

Reads data/afm.db (filled by scripts/afm_backfill.py) and the Amsterdam common
stock list from EODHD. Prints the funnel per year and writes the notices that
pass every filter to data/pattern_a_candidates.csv (data/ is git ignored).

Filters, in order (all are the app's choices from docs/decisions.md):
  1. purchase ("Koop") of a share on the Amsterdam list (by ISIN, or by the
     issuer's LEI when the ISIN in the notice is mistyped or old)
  2. price above 0, unit EUR, venue is not OTC
  3. value of the notice at least EUR 10,000
  4. not a share plan group: 3 or more persons, same issuer, same day, same price
  5. role looks like a director, top manager or a party related to one
  6. price within 5% of that day's trading range (EODHD daily bar)

Usage: python3 scripts/mar19_purchase_funnel.py [--no-prices]
Source of the notices: AFM register "Transacties leidinggevenden MAR 19".
"""
import collections
import csv
import json
import re
import sqlite3
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
CACHE = DATA / "prices_cache"
UA = "TradingGenious/0.1 (personal research app)"
MIN_VALUE = 10_000
ROLE_WORDS = re.compile(
    r"ceo|cfo|chief|bestuur|director|directeur|board|commissaris|supervisory|executive|"
    r"management|voorzitter|chair|president|raad van", re.I)


def env():
    out = {}
    for line in (ROOT / ".env").read_text().splitlines():
        if "=" in line and not line.lstrip().startswith("#"):
            k, v = line.split("=", 1)
            out[k.strip()] = v.strip().strip('"').strip("'")
    return out


def eodhd(path, params, key):
    q = urllib.parse.urlencode({**params, "api_token": key, "fmt": "json"})
    req = urllib.request.Request(f"https://eodhd.com/api/{path}?{q}", headers={"User-Agent": UA})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return json.loads(r.read())
    except Exception as e:  # never print the URL, it holds the key
        print(f"EODHD {path.split('/')[0]} failed: {type(e).__name__} {getattr(e, 'code', '')}")
        return None


def amsterdam_list(key):
    f = DATA / "as_common.json"
    if not f.exists():
        rows = eodhd("exchange-symbol-list/AS", {}, key) or []
        f.write_text(json.dumps([x for x in rows if x.get("Type") == "Common Stock"]))
    return {x["Isin"]: x for x in json.loads(f.read_text()) if x.get("Isin")}


def bars(code, key):
    CACHE.mkdir(exist_ok=True)
    f = CACHE / f"{code}.AS.json"
    if not f.exists():
        d = eodhd(f"eod/{code}.AS", {"from": "2025-01-01"}, key)
        time.sleep(1)
        if not isinstance(d, list):
            return {}
        f.write_text(json.dumps(d))
    return {r["date"]: r for r in json.loads(f.read_text())}


def main():
    use_prices = "--no-prices" not in sys.argv
    key = env()["EODHD_API_KEY"]
    listed = amsterdam_list(key)
    con = sqlite3.connect(DATA / "afm.db")
    con.row_factory = sqlite3.Row
    rows = con.execute("""
        SELECT n.meldingid, n.transaction_date d, n.issuer, n.person, n.role,
               n.closely_associated_with assoc, n.lei, r.isin, r.kind, r.venue, r.price, r.quantity, r.unit
        FROM mar19_notices n JOIN mar19_rows r USING (meldingid)
        WHERE r.table_kind = 'transaction' AND n.detail_status = 200""").fetchall()

    notices = collections.defaultdict(list)
    for r in rows:
        notices[r["meldingid"]].append(r)

    # Filers sometimes mistype the ISIN or use an old one. Learn each issuer's
    # ticker from the notices whose ISIN is on the list, then match the rest by LEI.
    lei_votes = collections.defaultdict(collections.Counter)
    for r in rows:
        if r["isin"] in listed and r["lei"]:
            lei_votes[r["lei"]][r["isin"]] += 1
    lei_isin = {lei: c.most_common(1)[0][0] for lei, c in lei_votes.items()}

    def share_isin(r):
        if r["isin"] in listed:
            return r["isin"]
        if (r["isin"] or "")[:2] not in ("US", "XS") and r["lei"] in lei_isin:
            return lei_isin[r["lei"]]
        return None

    steps = ["all notices", "1 purchase, Amsterdam share", "2 price above 0, EUR, on a venue",
             "3 value at least EUR 10,000", "4 not a share plan group", "5 director, top manager or related party",
             "6 price within 5% of the day's range"]
    funnel = {s: collections.Counter() for s in steps}
    stage = {}

    for mid, rs in notices.items():
        year = rs[0]["d"][:4]
        funnel[steps[0]][year] += 1
        buy = [r for r in rs if r["kind"] == "Koop" and share_isin(r)]
        if not buy:
            continue
        funnel[steps[1]][year] += 1
        buy = [r for r in buy if (r["price"] or 0) > 0 and r["unit"] == "EUR" and (r["venue"] or "OTC") != "OTC"]
        if not buy:
            continue
        funnel[steps[2]][year] += 1
        value = sum(r["price"] * r["quantity"] for r in buy)
        if value < MIN_VALUE:
            continue
        funnel[steps[3]][year] += 1
        avg = value / sum(r["quantity"] for r in buy)
        stage[mid] = dict(meldingid=mid, date=rs[0]["d"], issuer=rs[0]["issuer"], person=rs[0]["person"],
                          role=rs[0]["role"], closely_associated_with=rs[0]["assoc"], isin=share_isin(buy[0]),
                          ticker=listed[share_isin(buy[0])]["Code"], value_eur=round(value), avg_price=round(avg, 4))

    # 4: share plan groups (3 or more persons, same issuer, day and price to the cent)
    group = collections.defaultdict(set)
    for c in stage.values():
        group[(c["isin"], c["date"], round(c["avg_price"], 2))].add(c["person"])
    keep = {}
    for mid, c in stage.items():
        if len(group[(c["isin"], c["date"], round(c["avg_price"], 2))]) >= 3:
            continue
        funnel[steps[4]][c["date"][:4]] += 1
        if not ROLE_WORDS.search(c["role"] or ""):
            continue
        funnel[steps[5]][c["date"][:4]] += 1
        keep[mid] = c

    final = []
    for c in keep.values():
        if use_prices:
            b = bars(c["ticker"], key).get(c["date"])
            if b is None:
                c["price_check"] = "no price bar that day"
            elif b["low"] * 0.95 <= c["avg_price"] <= b["high"] * 1.05:
                c["price_check"] = "ok"
            else:
                c["price_check"] = f"outside range {b['low']} to {b['high']}"
                continue
        funnel[steps[6]][c["date"][:4]] += 1
        final.append(c)

    years = sorted({y for s in funnel.values() for y in s})
    print("step".ljust(40), *[y.rjust(6) for y in years])
    for s in steps:
        print(s.ljust(40), *[str(funnel[s][y]).rjust(6) for y in years])
    for y in years:
        fy = [c for c in final if c["date"].startswith(y)]
        print(f"{y}: {len(fy)} notices, {len({c['ticker'] for c in fy})} companies, "
              f"{len({(c['ticker'], c['person']) for c in fy})} company and person pairs, "
              f"{len({(c['ticker'], c['date'][:7]) for c in fy})} company and month pairs")

    final.sort(key=lambda c: c["date"], reverse=True)
    out = DATA / "pattern_a_candidates.csv"
    with out.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(final[0]) if final else ["meldingid"], extrasaction="ignore")
        w.writeheader()
        w.writerows(final)
    print(f"wrote {len(final)} rows to {out}")
    for c in final[:12]:
        print(c["date"], c["ticker"].ljust(7), (c["person"] or "")[:24].ljust(24), str(c["value_eur"]).rjust(10),
              (c["role"] or "")[:40], "|", c.get("price_check", ""))


if __name__ == "__main__":
    main()
