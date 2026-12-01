"""Daily source test report (docs/backlog.md step 1, "Daily report").

    python3 -m engine.report [--since 2026-12-02]

Writes numbers only to docs/source_test_report.md (committed) and at most 5 example titles per
source and day to data/source_test_examples.md (never committed). Backfill items and items with a
date only (time 00:00) are left out of all delay numbers. A measured delay can never be shorter
than the gap between two polls, so the median poll gap is shown next to every delay.
"""
import json
import statistics
import sys
from collections import Counter, defaultdict
from datetime import date, datetime, timedelta

from . import db
from .config import AMS, DATA, ROOT, iso, now_utc

TEST_START = "2026-12-02"
REPORT = ROOT / "docs" / "source_test_report.md"
EXAMPLES = DATA / "source_test_examples.md"
ROUTINE_FR = {"MRQ", "DVA"}  # takeover dealing forms and voting rights totals


def ams_day(ts):
    return datetime.fromisoformat(ts).astimezone(AMS).date().isoformat()


def minutes(a, b):
    return (datetime.fromisoformat(a) - datetime.fromisoformat(b)).total_seconds() / 60


def pct(values, q):
    if not values:
        return None
    v = sorted(values)
    return v[min(len(v) - 1, int(q * len(v)))]


def fmt_min(m):
    if m is None:
        return "n/a"
    if abs(m) >= 120:
        return f"{m / 60:.1f} h"
    return f"{m:.0f} min"


def day_items(con, day):
    lo = datetime.fromisoformat(day + "T00:00:00").replace(tzinfo=AMS)
    hi = lo + timedelta(days=1)
    return con.execute("""SELECT * FROM items WHERE backfill=0 AND first_seen >= ? AND first_seen < ?""",
                       (iso(lo), iso(hi))).fetchall()


def source_block(con, day, items):
    by = defaultdict(list)
    for r in items:
        by[r["source"]].append(r)
    lines = ["| Source | New items | Companies | Delay median | Delay 90% | Poll gap median |",
             "| --- | --- | --- | --- | --- | --- |"]
    for src in sorted(by):
        rs = by[src]
        delays = [minutes(r["first_seen"], r["published_utc"]) for r in rs
                  if r["published_utc"] and not r["published_utc"].endswith("T00:00:00+00:00")]
        gaps = [minutes(r["first_seen"], r["prev_poll"]) for r in rs if r["prev_poll"]]
        comp = len({r["company_isin"] for r in rs if r["company_isin"]})
        lines.append(f"| {src} | {len(rs)} | {comp} | {fmt_min(statistics.median(delays) if delays else None)} | "
                     f"{fmt_min(pct(delays, 0.9))} | {fmt_min(statistics.median(gaps) if gaps else None)} |")
    return lines, by


def details(con, day, by):
    out = []
    news = by.get("eodhd_news", [])
    if news:
        matched = sum(1 for r in news if json.loads(r["match_info"] or "{}").get("matched"))
        out.append(f"* EODHD news relevance: {matched} of {len(news)} articles mention the company "
                   f"({100 * matched / len(news):.0f}%).")
    fr = by.get("financialreports", [])
    if fr:
        kinds = Counter(r["kind"] for r in fr)
        listed = sum(1 for r in fr if r["company_isin"])
        routine = sum(1 for r in fr if r["kind"] in ROUTINE_FR)
        out.append(f"* FinancialReports: {listed} of {len(fr)} filings from Amsterdam listed companies; "
                   f"{routine} routine forms (takeover dealing forms, voting rights). Types: "
                   + ", ".join(f"{k} {v}" for k, v in kinds.most_common(8)) + ".")
    ins = by.get("afm_inside", [])
    if ins:
        lags = []
        fmt = "%m/%d/%Y %I:%M:%S %p"
        for r in ins:
            raw = json.loads(r["raw_json"] or "{}")
            try:
                pub = datetime.strptime(raw["publicationdate"], fmt).replace(tzinfo=AMS)
                rel = datetime.strptime(raw["releasedate"], fmt).replace(tzinfo=AMS)
                lags.append((rel - pub).total_seconds() / 60)
            except (KeyError, ValueError, TypeError):
                pass
        out.append(f"* AFM inside information: {len(ins)} announcements; AFM release after the company's own "
                   f"publication: median {fmt_min(statistics.median(lags) if lags else None)}, "
                   f"90% {fmt_min(pct(lags, 0.9))}.")
    mar = by.get("afm_mar19", [])
    if mar:
        ids = [r["source_id"] for r in mar]
        q = "SELECT kind, COUNT(DISTINCT meldingid) FROM mar19_rows WHERE table_kind='transaction' AND meldingid IN ({}) GROUP BY kind"
        kinds = con.execute(q.format(",".join("?" * len(ids))), ids).fetchall()
        lags = []
        for r in mar:
            try:
                td = datetime.strptime(r["published_raw"].split(" ")[0], "%m/%d/%Y").date()
                lags.append((date.fromisoformat(ams_day(r["first_seen"])) - td).days)
            except (AttributeError, ValueError):
                pass
        out.append(f"* AFM MAR 19: {len(mar)} new notices; types: "
                   + (", ".join(f"{k} {n}" for k, n in kinds) or "detail pages pending")
                   + f"; days from transaction to first seen: median {statistics.median(lags) if lags else 'n/a'}.")
    bar = con.execute("SELECT MIN(first_seen) FROM prices WHERE exchange='AS' AND date=?", (day,)).fetchone()[0]
    if bar:
        out.append(f"* Price bar for {day} first seen at {datetime.fromisoformat(bar).astimezone(AMS):%H:%M} Amsterdam time.")
    langs = Counter()
    for src in ("rss", "gdelt"):
        for r in by.get(src, []):
            langs[(json.loads(r["raw_json"] or "{}").get("language") or "?")] += 1
    if langs:
        out.append("* Languages (feeds and GDELT): " + ", ".join(f"{k} {v}" for k, v in langs.most_common(6)) + ".")
    runs = con.execute("""SELECT source, COUNT(*) n, SUM(ok=0) failed, SUM(calls) calls, SUM(credits) credits
                          FROM runs WHERE substr(started,1,10)=? AND source NOT IN ('collector') GROUP BY source""",
                       (day,)).fetchall()
    out.append("* Runs (UTC day): " + "; ".join(
        f"{r['source']} {r['n']} runs, {r['calls'] or 0} calls" + (f", {r['credits']} credits" if r["credits"] else "")
        + (f", {r['failed']} failed" if r["failed"] else "") for r in runs) + ".")
    mx = con.execute("SELECT note FROM runs WHERE source='marketaux' AND substr(started,1,10)=? AND ok=1", (day,)).fetchall()
    if mx:
        out.append(f"* Marketaux: {mx[-1]['note']} (last run).")
    return out


def movers_check(con, day):
    """For every stock that moved more than 5% against the AEX on `day`: which sources had an item on it
    in the 24 hours before the close (17:30 Amsterdam time)."""
    prev = con.execute("SELECT MAX(date) FROM prices WHERE code='AEX' AND exchange='INDX' AND date < ?", (day,)).fetchone()[0]
    aex = dict(con.execute("SELECT date, close FROM prices WHERE code='AEX' AND exchange='INDX' AND date IN (?,?)", (prev, day)).fetchall())
    if not prev or day not in aex:
        return []
    aex_ret = aex[day] / aex[prev] - 1
    close = datetime.fromisoformat(day + "T17:30:00").replace(tzinfo=AMS)
    lo, hi = iso(close - timedelta(hours=24)), iso(close)
    out = []
    for r in con.execute("""SELECT c.ticker, c.isin, a.close c1, b.close c0 FROM companies c
            JOIN prices a ON a.code=c.ticker AND a.exchange='AS' AND a.date=?
            JOIN prices b ON b.code=c.ticker AND b.exchange='AS' AND b.date=?""", (day, prev)):
        rel = r["c1"] / r["c0"] - 1 - aex_ret if r["c0"] else 0
        if abs(rel) > 0.05:
            srcs = [s for (s,) in con.execute("""SELECT DISTINCT source FROM items WHERE company_isin=? AND
                    COALESCE(published_utc, first_seen) >= ? AND first_seen < ?""", (r["isin"], lo, hi))]
            out.append(f"| {r['ticker']} | {rel * 100:+.1f}% | {', '.join(srcs) or 'none'} |")
    return out


def main():
    since = sys.argv[sys.argv.index("--since") + 1] if "--since" in sys.argv else TEST_START
    con = db.connect()
    today = now_utc().astimezone(AMS).date()
    days = []
    d = date.fromisoformat(since)
    while d <= today:
        days.append(d.isoformat())
        d += timedelta(days=1)
    md = ["# Source test report", "",
          f"Generated {now_utc().astimezone(AMS):%d %B %Y %H:%M} Amsterdam time by `python3 -m engine.report`. "
          "Numbers only; example titles are in `data/source_test_examples.md`, not in git.", "",
          "Delay = our first seen time minus the source's published time. It can never be shorter than the poll gap. "
          "Backfill items and date only items are left out.", ""]
    ex = ["# Source test examples (not in git)", ""]
    for day in reversed(days):
        items = day_items(con, day)
        md.append(f"## {day}")
        md.append("")
        lines, by = source_block(con, day, items)
        md += lines + [""] + details(con, day, by) + [""]
        mv = movers_check(con, day)
        if mv:
            md += ["Stocks that moved more than 5% against the AEX, and which sources had an item on them in the "
                   "24 hours before the close:", "", "| Stock | Move against AEX | Sources |", "| --- | --- | --- |"] + mv + [""]
        ex.append(f"## {day}")
        for src, rs in sorted(by.items()):
            ex.append(f"* {src}: " + " / ".join((r["title"] or "")[:90] for r in rs[:5]))
        ex.append("")
    REPORT.write_text("\n".join(md) + "\n")
    EXAMPLES.write_text("\n".join(ex) + "\n")
    print("written", REPORT, "and", EXAMPLES)


if __name__ == "__main__":
    main()
