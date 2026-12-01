"""Test on past data (docs/backlog.md step 5). History, not a promise.

    python3 -m engine.backtest

Rules are fixed here, before any result is looked at, and are copied into the report:

Pattern A, insider buying (AFM MAR 19 register, notices with detail pages):
  * a purchase ("Koop") of a share of a company on today's Amsterdam list (ISIN, or the issuer's LEI);
  * price above 0, in EUR, on a trading venue (not OTC), value of the notice at least EUR 10,000;
  * not a share plan group (3 or more persons, same issuer, same transaction date, same price);
  * role looks like a director, top manager or a related party;
  * entry: the register has no publication time, so the earliest possible first seen is the transaction
    date plus 3 business days (the legal reporting window); entry at the first close on or after that day;
  * window 6 months (182 days); expected direction: beats the AEX.
Pattern G, buyback completed (AFM inside information register, title matches "completed" and "buyback"):
  * entry at the first close after the company's publication time (same day if before 17:30, else next day);
  * window 12 months (365 days); expected direction: beats the AEX.
Pattern H, new shares issued (inside information register, title matches placement, rights issue, capital
  increase and similar): entry as G; window 12 months; expected direction: trails the AEX.
For all: one event per company and pattern within 30 days (the first one counts). Only windows that have
ended are counted. Returns use EODHD adjusted closes (dividends and splits included); the AEX is a price
index without dividends, so the comparison favours the share by roughly the dividend yield. Second
comparison: the equal weighted average of all Amsterdam shares on today's list with prices on both dates.
Costs: the placeholder model of the live app (assumption, not measured).

Known limits: only companies that are on today's list and still have EODHD prices (survivorship bias);
events are counted as independent although windows of the same company overlap.
"""
import json
import re
import sqlite3
import statistics
from collections import defaultdict
from datetime import date, datetime, timedelta
from pathlib import Path

from . import db
from .config import AMS, DATA, ROOT, now_utc
from .watch import COMPLETED, FEE_EUR, ISSUE, SPREAD

REPORT = ROOT / "docs" / "backtest_report.md"
ROLE = re.compile(r"ceo|cfo|chief|bestuur|director|directeur|board|commissaris|supervisory|executive|"
                  r"management|voorzitter|chair|president|raad van", re.I)


def import_old_details(con):
    old = DATA / "afm.db"
    if not old.exists():
        return 0
    src = sqlite3.connect(old)
    rows = src.execute("SELECT * FROM mar19_rows").fetchall()
    before = con.execute("SELECT COUNT(*) FROM mar19_rows").fetchone()[0]
    con.executemany("INSERT OR IGNORE INTO mar19_rows VALUES (?,?,?,?,?,?,?,?,?,?,?,?)", rows)
    con.commit()
    return con.execute("SELECT COUNT(*) FROM mar19_rows").fetchone()[0] - before


class Prices:
    def __init__(self, con):
        self.s = defaultdict(dict)
        for code, ex, d, adj, close, vol in con.execute(
                "SELECT code, exchange, date, adjusted_close, close, volume FROM prices"):
            self.s[(code, ex)][d] = (adj or close, (close or 0) * (vol or 0))
        self.dates = {k: sorted(v) for k, v in self.s.items()}
        self.aex = ("AEX", "INDX")

    def on_or_after(self, key, day):
        ds = self.dates.get(key, [])
        import bisect
        i = bisect.bisect_left(ds, day)
        return ds[i] if i < len(ds) else None

    def on_or_before(self, key, day):
        ds = self.dates.get(key, [])
        import bisect
        i = bisect.bisect_right(ds, day) - 1
        return ds[i] if i >= 0 else None

    def ret(self, key, d0, d1):
        a, b = self.s[key].get(d0), self.s[key].get(d1)
        return b[0] / a[0] - 1 if a and b and a[0] else None

    def traded(self, key, day):
        ds = [d for d in self.dates.get(key, []) if d < day][-20:]
        v = [self.s[key][d][1] for d in ds]
        return statistics.mean(v) if v else 0


def add_business_days(d, n):
    while n:
        d += timedelta(days=1)
        if d.weekday() < 5:
            n -= 1
    return d


def events_a(con):
    listed = {r["isin"]: r["ticker"] for r in con.execute("SELECT isin, ticker FROM companies")}
    lei = {}
    for r in con.execute("SELECT DISTINCT i.raw_json, r.isin FROM items i JOIN mar19_rows r ON r.meldingid=i.source_id "
                         "WHERE i.source='afm_mar19'"):
        l = json.loads(r["raw_json"] or "{}").get("lei")
        if l and r["isin"] in listed:
            lei[l] = r["isin"]
    rows = con.execute("""SELECT i.source_id id, i.raw_json, i.published_raw, r.isin, r.kind, r.venue, r.price, r.quantity, r.unit
        FROM items i JOIN mar19_rows r ON r.meldingid=i.source_id AND r.table_kind='transaction'
        WHERE i.source='afm_mar19'""").fetchall()
    notices = defaultdict(list)
    for r in rows:
        notices[r["id"]].append(r)
    cands = []
    for nid, rs in notices.items():
        raw = json.loads(rs[0]["raw_json"] or "{}")
        buy = []
        for r in rs:
            isin = r["isin"] if r["isin"] in listed else lei.get(raw.get("lei")) if (r["isin"] or "")[:2] not in ("US", "XS") else None
            if r["kind"] == "Koop" and isin and (r["price"] or 0) > 0 and r["unit"] == "EUR" and (r["venue"] or "OTC") != "OTC":
                buy.append((isin, r["price"], r["quantity"]))
        if not buy:
            continue
        value = sum(p * q for _, p, q in buy)
        if value < 10_000 or not ROLE.search(raw.get("role") or raw.get("functie") or ""):
            continue
        td = raw.get("transaction_date") or raw.get("transactiedatum")
        try:
            tdate = date.fromisoformat(td) if "-" in (td or "") else datetime.strptime(td.split(" ")[0], "%m/%d/%Y").date()
        except (TypeError, ValueError):
            continue
        avg = value / sum(q for _, _, q in buy)
        cands.append(dict(isin=buy[0][0], ticker=listed[buy[0][0]], tdate=tdate, person=raw.get("person") or raw.get("meldingsplichtige"),
                          price=round(avg, 2), value=value, id=nid))
    group = defaultdict(set)
    for c in cands:
        group[(c["isin"], c["tdate"], c["price"])].add(c["person"])
    out = []
    for c in cands:
        if len(group[(c["isin"], c["tdate"], c["price"])]) >= 3:
            continue
        c["entry_day"] = add_business_days(c["tdate"], 3).isoformat()
        out.append(c)
    return out


def events_inside(con, pattern):
    listed = {r["isin"]: r["ticker"] for r in con.execute("SELECT isin, ticker FROM companies")}
    out = []
    fmt = "%m/%d/%Y %I:%M:%S %p"
    for r in con.execute("SELECT source_id, company_isin, title, published_raw FROM items WHERE source='afm_inside' "
                         "AND company_isin IS NOT NULL"):
        t = r["title"] or ""
        hit = COMPLETED.search(t) if pattern == "G" else (ISSUE.search(t) and not COMPLETED.search(t))
        if not hit or r["company_isin"] not in listed:
            continue
        try:
            pub = datetime.strptime(r["published_raw"], fmt)
        except (TypeError, ValueError):
            continue
        day = pub.date() if (pub.hour, pub.minute) < (17, 30) else pub.date() + timedelta(days=1)
        out.append(dict(isin=r["company_isin"], ticker=listed[r["company_isin"]], tdate=pub.date(),
                        entry_day=day.isoformat(), title=t[:120], id=r["source_id"]))
    return out


def evaluate(events, px, days, direction, last_day):
    events.sort(key=lambda e: e["entry_day"])
    last_by_company = {}
    out = []
    for ev in events:
        prev = last_by_company.get(ev["isin"])
        if prev and (date.fromisoformat(ev["entry_day"]) - date.fromisoformat(prev)).days < 30:
            continue
        key = (ev["ticker"], "AS")
        d0 = px.on_or_after(key, ev["entry_day"])
        if not d0 or d0 not in px.s[px.aex]:
            d0 = px.on_or_after(px.aex, ev["entry_day"])
            if not d0 or d0 not in px.s[key]:
                continue
        end = (date.fromisoformat(d0) + timedelta(days=days)).isoformat()
        if end > last_day:
            continue
        d1 = px.on_or_before(key, end)
        a1 = px.on_or_before(px.aex, end)
        if not d1 or d1 != a1:
            d1 = a1 if a1 in px.s[key] else None
        if not d1 or d1 <= d0:
            continue
        r_s, r_a = px.ret(key, d0, d1), px.ret(px.aex, d0, d1)
        if r_s is None or r_a is None:
            continue
        alls = [px.ret((c, "AS"), d0, d1) for c in ALL_CODES]
        alls = [x for x in alls if x is not None]
        traded = px.traded(key, d0)
        size = "large" if traded >= 20e6 else "mid" if traded >= 2e6 else "small"
        cost = 2 * SPREAD[size] / 100 + 2 * FEE_EUR / 5000
        ex = r_s - r_a
        hit = ex > 0 if direction == "beats" else ex < 0
        last_by_company[ev["isin"]] = ev["entry_day"]
        out.append(dict(ev, d0=d0, d1=d1, stock=r_s, aex=r_a, all=statistics.mean(alls) if alls else None,
                        ex=ex, ex_all=(r_s - statistics.mean(alls)) if alls else None, hit=hit, size=size, cost=cost,
                        year=d0[:4]))
    return out


def summary(rows, direction):
    if not rows:
        return None
    sign = 1 if direction == "beats" else -1
    ex = [r["ex"] for r in rows]
    ex_all = [r["ex_all"] for r in rows if r["ex_all"] is not None]
    net = [sign * r["ex"] - r["cost"] for r in rows]
    sd = statistics.stdev(ex) if len(ex) > 1 else 0
    t = statistics.mean(ex) / (sd / len(ex) ** 0.5) if sd else 0
    return dict(n=len(rows), companies=len({r["isin"] for r in rows}),
                clusters=len({(r["isin"], r["d0"][:4]) for r in rows}),
                hit=sum(r["hit"] for r in rows) / len(rows), mean=statistics.mean(ex), median=statistics.median(ex),
                mean_all=statistics.mean(ex_all) if ex_all else None, net=statistics.mean(net), t=t)


def fmt_row(label, s):
    if not s:
        return f"| {label} | 0 | | | | | | | |"
    return (f"| {label} | {s['n']} | {s['companies']} | {s['hit'] * 100:.0f}% | {s['mean'] * 100:+.1f} | "
            f"{s['median'] * 100:+.1f} | {(s['mean_all'] or 0) * 100:+.1f} | {s['net'] * 100:+.1f} | {s['t']:.1f} |")


ALL_CODES = []


def main():
    con = db.connect()
    added = import_old_details(con)
    px = Prices(con)
    global ALL_CODES
    ALL_CODES = [r["ticker"] for r in con.execute("SELECT ticker FROM companies WHERE isin NOT LIKE 'EODHD:%'")]
    last_day = max(px.dates[px.aex])
    det = con.execute("""SELECT COUNT(DISTINCT meldingid) FROM mar19_rows""").fetchone()[0]
    total = con.execute("SELECT COUNT(*) FROM items WHERE source='afm_mar19'").fetchone()[0]
    specs = [("A", "Insider buying", events_a(con), 182, "beats", "P634, P6936, P5477"),
             ("G", "Buyback completed", events_inside(con, "G"), 365, "beats", "P488"),
             ("H", "New shares issued (warning)", events_inside(con, "H"), 365, "trails", "P483, P5777")]
    doc = __doc__.split("Rules are fixed here", 1)[1].split("Known limits", 0)[0]
    md = ["# Test on past data", "", "**History, not a promise.** Generated "
          f"{now_utc().astimezone(AMS):%d %B %Y} by `python3 -m engine.backtest`. Numbers only.", "",
          "## Rules (fixed before the results were looked at)", "", "```", "Rules are fixed here" + doc.rstrip(), "```", "",
          "## Data", "",
          f"* Prices: EODHD daily, last date {last_day}. Only companies on today's Amsterdam list (survivorship bias: "
          "companies that were delisted, taken over or went bankrupt are missing, which usually flatters results).",
          f"* AFM MAR 19 notices: {total}; with detail pages (transaction type): {det}. Pattern A only uses notices "
          "with detail pages, so years without them are missing.",
          "* **Read the \"Vs all\" column first.** Share returns include dividends but the AEX is a price index "
          "without dividends, so \"Mean\" (share minus AEX) is flattered by roughly the dividend yield, about 3% a year. "
          "\"Vs all\" compares with the average Amsterdam share, dividends on both sides.",
          "* Columns: n = events, companies, hit = share of events in the expected direction, mean and median = share "
          "minus AEX in percentage points, vs all = share minus the equal weighted Amsterdam average, net = mean in the "
          "expected direction minus estimated round trip costs, t = mean divided by its standard error (overlapping "
          "windows make it look stronger than it is).", ""]
    for code, name, evs, days, direction, paper in specs:
        rows = evaluate(evs, px, days, direction, last_day)
        s = summary(rows, direction)
        md += [f"## {code}. {name} ({paper}), expected: {direction} the AEX", "",
               f"Raw matches before the 30 day rule and the ended window rule: {len(evs)}.", "",
               "| Group | n | Companies | Hit | Mean | Median | Vs all | Net after costs | t |",
               "| --- | --- | --- | --- | --- | --- | --- | --- | --- |", fmt_row("All", s)]
        if s:
            md.append(f"| Company and year pairs (rough count of independent cases) | {s['clusters']} | | | | | | | |")
        for size in ("large", "mid", "small"):
            md.append(fmt_row(f"Size {size}", summary([r for r in rows if r["size"] == size], direction)))
        for y in sorted({r["year"] for r in rows}):
            md.append(fmt_row(f"Year {y}", summary([r for r in rows if r["year"] == y], direction)))
        md.append("")
    REPORT.write_text("\n".join(md) + "\n")
    print("written", REPORT, "| detail rows imported:", added)


if __name__ == "__main__":
    main()
