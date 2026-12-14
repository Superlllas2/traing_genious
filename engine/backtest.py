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
  * entry at the first close after the AFM release time, the earliest moment the app could have seen it
    (same day if before 17:30, else next day). When the release time is more than 3 days after the company's
    publication time (older announcements were moved into a new register around 26 to 30 November 2024),
    the publication time plus one business day is used instead;
  * window 12 months (365 days); expected direction: beats the AEX.
Pattern H, new shares issued (inside information register, title matches placement, rights issue, capital
  increase and similar, but not sales of existing shares by shareholders): entry as G; window 12 months;
  expected direction: trails the AEX. H is a warning, so no "net after costs" is shown for it.
Pattern AW, insider buying in the Wft directors register (added 14 December 2026, rule written before any
  return was computed; reported on its own, not merged into A). The register has no transaction type, venue
  or role (it covers board members only), so a buy is inferred:
  * issuer matched to a company on today's Amsterdam list;
  * a change line in ordinary shares or depositary receipts ("Gewoon aandeel", "Certificaat van aandeel")
    with a quantity above 0, a value per share above 0, in EUR, not under discretionary management
    ("VrijeHandBeheer" Nee); value of the notice at least EUR 10,000;
  * not an option exercise or vesting: no other holding (options, awards, units) falls between the
    positions before and after, and no change line in another instrument is negative;
  * value per share within 5% of that day's trading range; a missing price bar fails (in this register it
    is the only sign of a market trade);
  * not a group: 3 or more persons buying shares of the same issuer on the same date;
  * entry: the obligation date ("DatumMeldingsplicht") plus 3 business days, as for A (live notices so far
    were first seen a median of 1 day after that date, 90% within 3 days, only 17 notices);
  * window 6 months (182 days); expected direction: beats the AEX.
  * Not split into routine and opportunistic buyers (needs 3 years of each person's trades, playbook A).
    Added before any return was seen, after counting matches: one controlling shareholder of Heineken
    Holding made 300 of the 866 raw buys (almost daily, mostly 2010 to 2014). So the report also shows a
    row without frequent buyers: persons with more than 20 raw buys in total (the app's choice).
Rule changes: on 2 December 2026, after the first run had been seen, the release time rule above and the
exclusion of sales by shareholders were added, based on reading a sample of matched titles.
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
from . import patterns
from .watch import COMPLETED, FEE_EUR, ISSUE, SPREAD

REPORT = ROOT / "docs" / "backtest_report.md"
SECONDARY = re.compile(r"shareholders? (complete|sell|launch)|selling shareholder|secondary|existing shares", re.I)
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
    """Pattern A with the shared live rules (engine/patterns.py)."""
    out = []
    for c in patterns.pattern_a(con):
        c["entry_day"] = add_business_days(c["tdate"], 3).isoformat()
        out.append(c)
    return out


WFT_SHARES = ("Gewoon aandeel", "Certificaat van aandeel")


def _aslist(x):
    return x if isinstance(x, list) else [x] if x else []


def _num(x):
    try:
        return float(str(x).replace(",", "."))
    except (TypeError, ValueError):
        return 0.0


def events_aw(con, stats=None):
    """Pattern AW (Wft directors register), rules in the module docstring."""
    stats = stats if stats is not None else defaultdict(int)
    listed = {r["isin"]: r["ticker"] for r in con.execute("SELECT isin, ticker FROM companies")}
    cands = []
    for r in con.execute("SELECT source_id, company_isin, raw_json FROM items WHERE source='afm_wft'"):
        stats["notices"] += 1
        if r["company_isin"] not in listed:
            continue
        stats["listed"] += 1
        d = json.loads(r["raw_json"] or "{}")
        changes = _aslist((d.get("Wijzigingen") or {}).get("Wijziging"))
        buy = [w for w in changes if w.get("SoortEffect") in WFT_SHARES and _num(w.get("AantalEffecten")) > 0]
        if not buy:
            continue
        stats["share increase"] += 1
        buy = [w for w in buy if _num(w.get("WaardePerAandeel")) > 0 and w.get("Valuta") == "EUR"
               and w.get("VrijeHandBeheer") == "Nee"]
        value = sum(_num(w["AantalEffecten"]) * _num(w["WaardePerAandeel"]) for w in buy)
        if not buy or value < 10_000:
            continue
        stats["priced, EUR, own account, at least EUR 10,000"] += 1
        before = {p.get("SoortEffect"): _num(p.get("AantalEffecten"))
                  for p in _aslist((d.get("Voorposities") or {}).get("Voorpositie"))}
        after = {p.get("SoortEffect"): _num(p.get("AantalEffecten"))
                 for p in _aslist((d.get("Naposities") or {}).get("Napositie"))}
        if any(k not in WFT_SHARES and after.get(k, 0) < v for k, v in before.items()) or any(
                w.get("SoortEffect") not in WFT_SHARES and _num(w.get("AantalEffecten")) < 0 for w in changes):
            continue
        stats["no exercise or vesting"] += 1
        try:
            td = datetime.strptime(d["DatumMeldingsplicht"], "%m/%d/%Y").date()
        except (KeyError, ValueError):
            continue
        qty = sum(_num(w["AantalEffecten"]) for w in buy)
        cands.append(dict(id=r["source_id"], isin=r["company_isin"], ticker=listed[r["company_isin"]], tdate=td,
                          value=value, price=value / qty, person=d.get("Meldingsplichtige") or ""))
    group = defaultdict(set)
    for c in cands:
        group[(c["isin"], c["tdate"])].add(c["person"])
    out = []
    for c in cands:
        if len(group[(c["isin"], c["tdate"])]) >= 3:
            continue
        stats["not a group"] += 1
        bar = con.execute("SELECT low, high FROM prices WHERE code=? AND exchange='AS' AND date=?",
                          (c["ticker"], c["tdate"].isoformat())).fetchone()
        if not (bar and bar["low"] and bar["high"] and bar["low"] * 0.95 <= c["price"] <= bar["high"] * 1.05):
            continue
        stats["price within the day's range"] += 1
        c["entry_day"] = add_business_days(c["tdate"], 3).isoformat()
        out.append(c)
    return out


def wft_mar19_overlap(con, evs):
    """How many AW events also have a MAR 19 notice (same issuer, surname, within 5 days)."""
    mar = defaultdict(list)
    for r in con.execute("SELECT company_isin, raw_json FROM items WHERE source='afm_mar19' AND company_isin IS NOT NULL"):
        d = json.loads(r["raw_json"] or "{}")
        td = patterns.tdate(d)
        sur = (d.get("person_surname") or (d.get("person") or "").split(" ")[0]).strip(", ").lower()
        if td and sur:
            mar[r["company_isin"]].append((td, sur))
    hits = 0
    for e in evs:
        name = e["person"].lower()
        if any(abs((td - e["tdate"]).days) <= 5 and sur in name for td, sur in mar.get(e["isin"], [])):
            hits += 1
    return hits


def events_inside(con, pattern):
    listed = {r["isin"]: r["ticker"] for r in con.execute("SELECT isin, ticker FROM companies")}
    out = []
    fmt = "%m/%d/%Y %I:%M:%S %p"
    for r in con.execute("SELECT source_id, company_isin, title, json_extract(raw_json,'$.releasedate') rel, "
                         "json_extract(raw_json,'$.publicationdate') pub FROM items WHERE source='afm_inside' "
                         "AND company_isin IS NOT NULL"):
        t = r["title"] or ""
        hit = COMPLETED.search(t) if pattern == "G" else (ISSUE.search(t) and not COMPLETED.search(t)
                                                          and not SECONDARY.search(t))
        if not hit or r["company_isin"] not in listed:
            continue
        try:
            pub = datetime.strptime(r["pub"], fmt)
            rel = datetime.strptime(r["rel"], fmt)
        except (TypeError, ValueError):
            continue
        # the AFM release time of older announcements is often the date they moved into a new register
        # (many fall on 26 to 30 November 2024); then use the publication time plus one business day
        pub = rel if rel - pub <= timedelta(days=3) else datetime.combine(add_business_days(pub.date(), 1), pub.time())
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


def fmt_row(label, s, warning=False):
    if not s:
        return f"| {label} | 0 | | | | | | | |"
    net = "n/a (warning)" if warning else f"{s['net'] * 100:+.1f}"
    return (f"| {label} | {s['n']} | {s['companies']} | {s['hit'] * 100:.0f}% | {s['mean'] * 100:+.1f} | "
            f"{s['median'] * 100:+.1f} | {(s['mean_all'] or 0) * 100:+.1f} | {net} | {s['t']:.1f} |")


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
          "with detail pages. Before 2020 most notices have no role, price or ISIN, so pattern A finds few buys "
          "in those years (see A2).",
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
               "| --- | --- | --- | --- | --- | --- | --- | --- | --- |", fmt_row("All", s, code == "H")]
        if s:
            md.append(f"| Company and year pairs (rough count of independent cases) | {s['clusters']} | | | | | | | |")
        for size in ("large", "mid", "small"):
            md.append(fmt_row(f"Size {size}", summary([r for r in rows if r["size"] == size], direction), code == "H"))
        for y in sorted({r["year"] for r in rows}):
            md.append(fmt_row(f"Year {y}", summary([r for r in rows if r["year"] == y], direction), code == "H"))
        md.append("")
    # Separate check, added 14 December 2026 after the results above were seen: before 2020 the AFM register
    # leaves the role empty in almost every notice, so pattern A finds nothing in those years. Kept apart from
    # the fixed rule above and never used live.
    evs = [dict(c, entry_day=add_business_days(c["tdate"], 3).isoformat()) for c in patterns.pattern_a_role_missing(con)]
    rows = evaluate(evs, px, 182, "beats", last_day)
    s = summary(rows, "beats")
    md += ["## A2. Insider buying, role not given (separate check, not the fixed rule)", "",
           "Added on 14 December 2026, after the results above were seen. Before 2020 the AFM register leaves the "
           "role empty in almost every notice, so pattern A cannot find buys in those years. Old notices also often "
           "lack the price or the ISIN, or give OTC as the venue (2019: 258 of 384 purchase rows), and those still "
           "fail. This check accepts an "
           "empty role when the notice is not filed for a closely associated person (a relative or a holding "
           "company of the manager). Every other pattern A filter is unchanged. Without a role these may include "
           "large shareholders or lower managers, so treat it as a rough check, not as evidence for pattern A.", "",
           f"Raw matches: {len(evs)}.", "",
           "| Group | n | Companies | Hit | Mean | Median | Vs all | Net after costs | t |",
           "| --- | --- | --- | --- | --- | --- | --- | --- | --- |", fmt_row("All", s)]
    if s:
        md.append(f"| Company and year pairs (rough count of independent cases) | {s['clusters']} | | | | | | | |")
    for size in ("large", "mid", "small"):
        md.append(fmt_row(f"Size {size}", summary([r for r in rows if r["size"] == size], "beats")))
    for y in sorted({r["year"] for r in rows}):
        md.append(fmt_row(f"Year {y}", summary([r for r in rows if r["year"] == y], "beats")))
    md.append("")
    st = defaultdict(int)
    evs = events_aw(con, st)
    per_person = defaultdict(int)
    for e in evs:
        per_person[e["person"]] += 1
    frequent = {p for p, n in per_person.items() if n > 20}
    rows = evaluate(evs, px, 182, "beats", last_day)
    s = summary(rows, "beats")
    rows_nf = evaluate([e for e in evs if e["person"] not in frequent], px, 182, "beats", last_day)
    funnel = ", ".join(f"{k} {v}" for k, v in st.items())
    md += ["## AW. Insider buying in the Wft directors register (P634, P6936, P5477), expected: beats the AEX", "",
           "Rule in the box above (pattern AW). The register has no transaction type, venue or role, so a buy is "
           "inferred from a rise in the share position with a price per share. Reported apart from A.", "",
           f"* Funnel: {funnel}.",
           f"* Also in the MAR 19 register (same issuer, surname, within 5 days, approximate): "
           f"{wft_mar19_overlap(con, evs)} of {len(evs)}.",
           f"* Frequent buyers (more than 20 raw buys): {len(frequent)} persons, "
           f"{sum(per_person[p] for p in frequent)} raw buys.", "",
           "| Group | n | Companies | Hit | Mean | Median | Vs all | Net after costs | t |",
           "| --- | --- | --- | --- | --- | --- | --- | --- | --- |", fmt_row("All", s)]
    if s:
        md.append(f"| Company and year pairs (rough count of independent cases) | {s['clusters']} | | | | | | | |")
    md.append(fmt_row("Without frequent buyers", summary(rows_nf, "beats")))
    for size in ("large", "mid", "small"):
        md.append(fmt_row(f"Size {size}", summary([r for r in rows if r["size"] == size], "beats")))
        md.append(fmt_row(f"Size {size}, without frequent buyers",
                          summary([r for r in rows_nf if r["size"] == size], "beats")))
    for y in sorted({r["year"] for r in rows}):
        md.append(fmt_row(f"Year {y}", summary([r for r in rows if r["year"] == y], "beats")))
    md.append("")
    REPORT.write_text("\n".join(md) + "\n")
    print("written", REPORT, "| detail rows imported:", added)


if __name__ == "__main__":
    main()
