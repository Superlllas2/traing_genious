"""Daily digests (docs/backlog.md step 3), rule based, no AI. Style: "Telegram message style" in CLAUDE.md.

    python3 -m engine.digest morning|evening          print the digest, send nothing
    python3 -m engine.digest morning|evening --send   send it to Ilia and log it

The collector calls due_digests() every run: the morning digest after 08:30 on weekdays, the evening
digest after 18:15 on weekdays once today's closing prices are in (at the latest at 23:00 without them).
Every digest and the items in it are logged (tables digests and digest_items, append only).
"""
import html
import json
import re
import statistics
import sys
from datetime import datetime, timedelta

from . import db
from .config import AMS, iso, now_utc
from .notify import link, plain, send

MIN_TRADED_EUR = 250_000  # minimum traded value for the movers list (the app's choice)
MAX_FILINGS = 8
MAX_DEALINGS = 6
PREVIEW_BACKFILL = 0  # 1 only in previews (--include-backfill); live digests never use backfill items

SCHEMA = """
CREATE TABLE IF NOT EXISTS digests (
    id INTEGER PRIMARY KEY, kind TEXT, day TEXT, created TEXT, text TEXT, delivered INTEGER);
CREATE TABLE IF NOT EXISTS digest_items (
    digest_id INTEGER, ref_type TEXT, ref TEXT, section TEXT);
"""

GROUPS = [
    ("Results", r"\b(results?|q[1-4]|quarter|half[- ]year|h1|h2|trading update|full[- ]year|annual report|"
                r"jaarcijfers|halfjaar|kwartaal|resultaten|omzet)\b"),
    ("Outlook or warning", r"\b(outlook|guidance|profit warning|expects?|verwacht|vooruitzicht|winstwaarschuwing)\b"),
    ("Share buybacks", r"\b(buy[- ]?back|repurchase|own shares|inkoop|eigen aandelen)\b"),
    ("Large shareholders", r"\b(major shareholding|substantial|deelneming|voting rights|stemrechten)\b"),
    ("Management changes", r"\b(ceo|cfo|chair|appoint\w*|benoem\w*|steps? down|board|bestuur|commissaris|supervisory)\b"),
]
SKIP = re.compile(r"\b(form 8|8\.3|8\.5|net asset value|nav\b|transaction in own shares)", re.I)
GLOSSARY = {
    "director": "<b>Director deal</b>: a board member or top manager buys or sells shares of their own company. "
                "They must report it to the AFM, the Dutch market regulator.",
    "buyback": "<b>Share buyback</b>: the company buys its own shares on the stock exchange. Fewer shares remain, "
               "so each remaining share owns a bit more of the company.",
    "index": "<b>AEX</b>: the average price move of the 25 biggest Dutch companies. Used as \"the market\".",
    "volume": "<b>Volume</b>: how many shares changed hands. \"3x usual\" means three times the daily average "
              "of the last 20 trading days.",
}


def e(text):
    return html.escape(text or "", quote=False)


def company_names(con):
    return {r["isin"]: (r["ticker"], r["name"]) for r in con.execute("SELECT isin, ticker, name FROM companies")}


def short(name):
    return re.sub(r"\s+(N\.?V\.?|NV|PLC|plc|SA|SE|AG|B\.?V\.?|Ltd\.?|Group|Holding|Groep)\b.*$", "", name or "").strip() or name


# ---------- morning ----------

def dealings(con, since):
    names = company_names(con)
    out = []
    rows = con.execute("""SELECT i.source_id, i.company_isin, i.title, i.url, i.published_raw, r.kind, r.price, r.quantity, r.unit, r.venue
        FROM items i JOIN mar19_rows r ON r.meldingid=i.source_id AND r.table_kind='transaction'
        WHERE i.source='afm_mar19' AND i.backfill<=? AND i.first_seen >= ? AND i.company_isin IS NOT NULL
        ORDER BY i.first_seen""", (PREVIEW_BACKFILL, since)).fetchall()
    seen = set()
    for r in rows:
        if r["source_id"] in seen or r["kind"] not in ("Koop", "Verkoop"):
            continue
        seen.add(r["source_id"])
        verb = "bought" if r["kind"] == "Koop" else "sold"
        value = (r["price"] or 0) * (r["quantity"] or 0)
        who = r["title"] or "A manager"
        comp = short(names.get(r["company_isin"], ("", ""))[1])
        money = f"{r['unit'] or ''} {value:,.0f}".strip() if value else "no price given"
        out.append((value, f"📌 <b>{e(comp)}</b>: {e(who)} {verb} {r['quantity'] or 0:,.0f} shares "
                           f"at {r['price'] or 0:,.2f} {e(r['unit'] or '')} (about {e(money)}) <i>(AFM)</i>{link(r['url'])}",
                    ("afm_mar19", r["source_id"])))
    wft = con.execute("""SELECT source_id, company_isin, title, raw_json FROM items WHERE source='afm_wft' AND backfill<=?
                         AND first_seen >= ? AND company_isin IS NOT NULL""", (PREVIEW_BACKFILL, since)).fetchall()
    for r in wft:
        raw = json.loads(r["raw_json"] or "{}")
        ch = raw.get("Wijzigingen", {}).get("Wijziging") if isinstance(raw.get("Wijzigingen"), dict) else None
        ch = ch if isinstance(ch, list) else [ch] if ch else []
        shares = [c for c in ch if isinstance(c, dict) and c.get("SoortEffect") == "Gewoon aandeel"]
        if not shares:
            continue
        qty = sum(float(c.get("AantalEffecten") or 0) for c in shares)
        price = float(shares[0].get("WaardePerAandeel") or 0)

        def held(block, tag):
            b = raw.get(block, {})
            p = b.get(tag) if isinstance(b, dict) else None
            p = p if isinstance(p, list) else [p] if p else []
            return sum(float(x.get("AantalEffecten") or 0) for x in p
                       if isinstance(x, dict) and x.get("SoortEffect") == "Gewoon aandeel")

        before, after = held("Voorposities", "Voorpositie"), held("Naposities", "Napositie")
        direction = "raised" if after > before else "lowered" if after < before else "changed"
        comp = short(names.get(r["company_isin"], ("", ""))[1])
        how = f"at {price:,.2f} EUR a share" if price else "at no price (likely a staff share plan or a transfer)"
        out.append((qty * price, f"📌 <b>{e(comp)}</b>: board member {e(' '.join((r['title'] or '').split()))} "
                                 f"{direction} their holding by {qty:,.0f} shares, {how}, now {after:,.0f} shares "
                                 f"<i>(AFM)</i>", ("afm_wft", r["source_id"])))
    out.sort(key=lambda x: -x[0])
    return out[:MAX_DEALINGS], len(out)


def filings(con, since):
    names = company_names(con)
    rows = con.execute("""SELECT source, source_id, company_isin, title, url, kind FROM items
        WHERE source IN ('afm_inside','financialreports') AND backfill<=? AND first_seen >= ?
        AND company_isin IS NOT NULL ORDER BY first_seen""", (PREVIEW_BACKFILL, since)).fetchall()
    kept, urls = {}, {}
    for r in rows:
        title = r["title"] or ""
        if SKIP.search(title) or (r["source"] == "financialreports" and r["kind"] in ("MRQ", "DVA")):
            continue
        key = (r["company_isin"], re.sub(r"\W+", "", title.lower())[:40])
        if r["url"] and key not in urls:
            urls[key] = r["url"]  # the AFM copy has no web address; a FinancialReports copy of the same release does
        if key not in kept:
            kept[key] = r
    grouped = {}
    for key, r in kept.items():
        title = r["title"] or ""
        group = next((g for g, pat in GROUPS if re.search(pat, title, re.I)), "Other news from companies")
        comp = short(names.get(r["company_isin"], ("", ""))[1])
        src = "AFM" if r["source"] == "afm_inside" else "FinancialReports"
        grouped.setdefault(group, []).append((f"📌 <b>{e(comp)}</b>: {e(title[:140])} <i>({src})</i>{link(r["url"] or urls.get(key))}",
                                              (r["source"], r["source_id"])))
    order = [g for g, _ in GROUPS] + ["Other news from companies"]
    out, total = [], sum(len(v) for v in grouped.values())
    for g in order:
        for line in grouped.get(g, []):
            if len(out) < MAX_FILINGS:
                out.append((g, line))
    return out, total


def morning(con, now_ams):
    last = con.execute("SELECT MAX(created) FROM digests WHERE kind='morning'").fetchone()[0]
    since = last or iso(now_ams - timedelta(hours=24))
    deal, n_deal = dealings(con, since)
    fil, n_fil = filings(con, since)
    parts = [f"<b>Overnight in Dutch stocks</b>", f"<i>{now_ams:%A %d %B}, since the last morning digest</i>", ""]
    bottom = []
    if n_deal:
        bottom.append(f"{n_deal} director deal{'s' if n_deal != 1 else ''}")
    if n_fil:
        bottom.append(f"{n_fil} company announcement{'s' if n_fil != 1 else ''}")
    parts += ["<b>Bottom line</b>", ("Overnight: " + " and ".join(bottom) + ". Nothing here is a trade idea yet; "
              "the app only flags patterns from the research list.") if bottom else "A quiet night: no director deals "
              "or company announcements from Amsterdam listed companies.", ""]
    refs = []
    if deal:
        parts.append("<b>Director deals</b>")
        for _, line, ref in deal:
            parts.append(line)
            refs.append(("dealing",) + ref)
        if n_deal > len(deal):
            parts.append(f"<i>and {n_deal - len(deal)} more</i>")
        parts.append("")
    current = None
    for group, (line, ref) in fil:
        if group != current:
            parts.append(f"<b>{group}</b>")
            current = group
        parts.append(line)
        refs.append(("filing",) + ref)
    if n_fil > len(fil):
        parts.append(f"<i>and {n_fil - len(fil)} more</i>")
    words = []
    if deal:
        words.append(GLOSSARY["director"])
    if any(g == "Share buybacks" for g, _ in fil):
        words.append(GLOSSARY["buyback"])
    if words:
        parts += ["", "<b>Words used</b>", "<blockquote expandable>" + "\n".join(words) + "</blockquote>"]
    parts += ["", "Context, not advice."]
    return fit("\n".join(parts)), refs


# ---------- evening ----------

def movers(con, day):
    prev = con.execute("SELECT MAX(date) FROM prices WHERE code='AEX' AND exchange='INDX' AND date < ?", (day,)).fetchone()[0]
    aex = dict(con.execute("SELECT date, close FROM prices WHERE code='AEX' AND exchange='INDX' AND date IN (?,?)", (prev, day)).fetchall())
    if not prev or day not in aex:
        return None, []
    aex_ret = aex[day] / aex[prev] - 1
    names = company_names(con)
    rows = []
    for r in con.execute("""SELECT c.isin, c.ticker, a.close c1, a.volume v1, b.close c0 FROM companies c
            JOIN prices a ON a.code=c.ticker AND a.exchange='AS' AND a.date=?
            JOIN prices b ON b.code=c.ticker AND b.exchange='AS' AND b.date=?""", (day, prev)):
        if not r["c0"] or (r["c1"] or 0) * (r["v1"] or 0) < MIN_TRADED_EUR:
            continue
        vols = [v for (v,) in con.execute("""SELECT volume FROM prices WHERE code=? AND exchange='AS' AND date < ?
                                             ORDER BY date DESC LIMIT 20""", (r["ticker"], day))]
        avg = statistics.mean(vols) if vols else None
        ret = r["c1"] / r["c0"] - 1
        rows.append(dict(isin=r["isin"], ticker=r["ticker"], name=short(names[r["isin"]][1]), ret=ret,
                         rel=ret - aex_ret, close=r["c1"], prev=r["c0"], vol_x=(r["v1"] / avg) if avg else None))
    rows.sort(key=lambda x: x["rel"])
    return aex_ret, rows


def news_today(con, isin, day):
    lo = iso(datetime.fromisoformat(day + "T00:00:00").replace(tzinfo=AMS))
    hi = iso(datetime.fromisoformat(day + "T17:30:00").replace(tzinfo=AMS))
    rows = con.execute("""SELECT source, title, url, match_info FROM items WHERE company_isin=? AND
        COALESCE(published_utc, first_seen) >= ? AND first_seen <= ?
        AND source IN ('afm_inside','financialreports','eodhd_news','rss','gnews','gdelt','marketaux')""",
                       (isin, lo, hi)).fetchall()
    rows = [r for r in rows if r["source"] != "eodhd_news" or json.loads(r["match_info"] or "{}").get("matched")]
    # the headline shown: official sources first, then one with a web address
    official = ("afm_inside", "financialreports")
    rows.sort(key=lambda r: (r["source"] not in official, not r["url"]))
    return rows


def mover_line(con, m, day):
    arrow = "▲" if m["ret"] >= 0 else "▼"
    vol = f", volume {m['vol_x']:.1f}x usual" if m["vol_x"] else ""
    n = news_today(con, m["isin"], day)
    if n:
        srcs = sorted({r["source"] for r in n})
        url = n[0]["url"] or next((r["url"] for r in n if r["url"] and r["title"] == n[0]["title"]), None)
        why = f"news found: {e(n[0]['title'][:80])} <i>({', '.join(srcs)})</i>{link(url)}"
    else:
        why = "no news found in our sources"
    rel = m["rel"] * 100
    vs = f"{abs(rel):.1f} points {'more' if rel >= 0 else 'less'} than the market"
    return (f"📌 <b>{e(m['name'])}</b> {arrow} {m['ret'] * 100:+.1f}% (from {m['prev']:.2f} to {m['close']:.2f}), {vs}{vol}\n"
            f"     {why}")


def pattern_a_today(con, since):
    """New MAR 19 notices today that pass the pattern A filters (docs/decisions.md)."""
    names = company_names(con)
    out = []
    for r in con.execute("""SELECT i.source_id, i.company_isin, i.title, i.url, i.raw_json,
            SUM(r.price*r.quantity) v FROM items i JOIN mar19_rows r ON r.meldingid=i.source_id
            WHERE i.source='afm_mar19' AND i.backfill<=? AND i.first_seen >= ? AND r.table_kind='transaction'
            AND r.kind='Koop' AND r.price > 0 AND r.unit='EUR' AND COALESCE(r.venue,'OTC') != 'OTC'
            AND i.company_isin IS NOT NULL GROUP BY i.source_id HAVING v >= 10000""", (PREVIEW_BACKFILL, since)):
        out.append((names[r["company_isin"]][1], r["title"], r["v"], r["url"]))
    return out


def evening_ready(con, day):
    """Today's AEX close and most company bars are in."""
    aex = con.execute("SELECT 1 FROM prices WHERE code='AEX' AND exchange='INDX' AND date=?", (day,)).fetchone()
    n = con.execute("SELECT COUNT(*) FROM companies c JOIN prices p ON p.code=c.ticker AND p.exchange='AS' AND p.date=?",
                    (day,)).fetchone()[0]
    total = con.execute("SELECT COUNT(*) FROM companies").fetchone()[0]
    return bool(aex) and n >= 0.8 * total


def evening(con, now_ams):
    day = now_ams.date().isoformat()
    aex_ret, rows = movers(con, day)
    parts = ["<b>Today in Dutch stocks</b>", f"<i>{now_ams:%A %d %B}, closing prices</i>", ""]
    refs = []
    if aex_ret is None:
        parts += ["Today's closing prices are not in yet, so there is no movers list.", "", "Context, not advice."]
        return "\n".join(parts), refs
    ups = [m for m in reversed(rows) if m["rel"] > 0][:5]
    downs = [m for m in rows if m["rel"] < 0][:5]
    big = [m for m in rows if abs(m["rel"]) > 0.05]
    parts += ["<b>Bottom line</b>",
              f"The Dutch market (AEX) {'rose' if aex_ret >= 0 else 'fell'} {abs(aex_ret) * 100:.1f}%. "
              + (f"{len(big)} stock{'s' if len(big) != 1 else ''} moved more than 5% more than the market." if big
                 else "No stock moved more than 5% more than the market."), ""]
    for title, group in (("Biggest risers", ups), ("Biggest fallers", downs)):
        if not group:
            continue
        parts.append(f"<b>{title}</b> (compared with the market)")
        for m in group[:3]:
            parts.append(mover_line(con, m, day))
            refs.append(("mover", "prices", f"{m['ticker']}|{day}"))
        if group[3:]:
            parts.append("<blockquote expandable>" + "\n".join(mover_line(con, m, day) for m in group[3:]) + "</blockquote>")
            refs += [("mover", "prices", f"{m['ticker']}|{day}") for m in group[3:]]
        parts.append("")
    since = iso(datetime.fromisoformat(day + "T00:00:00").replace(tzinfo=AMS))
    pa = pattern_a_today(con, since)
    if pa:
        parts.append("<b>Matches a researched pattern</b>")
        for comp, who, v, url in pa:
            parts.append(f"📌 <b>{e(short(comp))}</b>: {e(who)} bought shares for about €{v:,.0f} <i>(AFM)</i>{link(url)}")
        parts.append("📚 Shares bought by their own top managers beat the market by about 4.5% over the next year "
                     "(US shares 1975 to 1994, paper P6936). Not tested on Dutch shares yet.")
        parts.append("")
    parts.append(f"<i>Only stocks with at least €{MIN_TRADED_EUR:,.0f} traded today. \"No news found\" means our sources "
                 "had nothing, not that there was no news.</i>")
    parts += ["", "<b>Words used</b>", "<blockquote expandable>" + GLOSSARY["index"] + "\n" + GLOSSARY["volume"]
              + ("\n" + GLOSSARY["director"] if pa else "") + "</blockquote>", "", "Context, not advice."]
    return fit("\n".join(parts)), refs


def fit(text, limit=3900):
    """Drop list lines (from the end of the longest section) until the digest fits one message."""
    lines = text.split("\n")
    dropped = 0
    while len(plain("\n".join(lines))) > limit:  # visible text; link addresses do not count
        idx = [i for i, l in enumerate(lines) if l.startswith("📌") or l.startswith("     ")]
        if not idx:
            break
        i = idx[-1]
        if lines[i].startswith("     ") and i > 0:
            del lines[i]
        else:
            del lines[i]
            dropped += 1
    if dropped:
        lines.insert(len(lines) - 2, f"<i>{dropped} more items left out to fit one message.</i>")
    return "\n".join(lines)


def log_digest(con, kind, now_ams, text, refs, delivered):
    con.executescript(SCHEMA)
    cur = con.execute("INSERT INTO digests (kind, day, created, text, delivered) VALUES (?,?,?,?,?)",
                      (kind, now_ams.date().isoformat(), iso(now_utc()), text, 1 if delivered else 0))
    con.executemany("INSERT INTO digest_items (digest_id, ref_type, ref, section) VALUES (?,?,?,?)",
                    [(cur.lastrowid, ref_type, ref, section) for section, ref_type, ref in refs])
    con.commit()


def deliver(con, kind, now_ams, text, refs, log):
    ok, err = send(text)
    if ok:
        log_digest(con, kind, now_ams, text, refs, True)
        log(f"digest {kind} sent" + (f" ({err})" if err else ""))
        return
    con.execute("INSERT INTO alerts (sent, kind, text, delivered) VALUES (?,?,?,0)",
                (iso(now_utc()), f"digest_{kind}_failed", err))
    tries = con.execute("SELECT COUNT(*) FROM alerts WHERE kind=? AND substr(sent,1,10)=?",
                        (f"digest_{kind}_failed", now_utc().date().isoformat())).fetchone()[0]
    log(f"digest {kind} NOT sent ({err}), try {tries}")
    if tries >= 3:
        log_digest(con, kind, now_ams, text, refs, False)
        send(f"The {kind} digest could not be delivered after 3 tries ({err[:100]}). It is saved in the database.",
             html=False)


def due_digests(con, now_ams, log=print):
    """Called by the collector. Sends at most one digest of each kind per weekday; a failed send is
    retried on the next run (at most 3 times) and only a delivered digest closes the day."""
    con.executescript(SCHEMA)
    if now_ams.weekday() >= 5:
        return
    day = now_ams.date().isoformat()
    sent = {k for (k,) in con.execute("SELECT kind FROM digests WHERE day=?", (day,))}
    if "morning" not in sent and (now_ams.hour, now_ams.minute) >= (8, 30) and now_ams.hour < 12:
        text, refs = morning(con, now_ams)
        deliver(con, "morning", now_ams, text, refs, log)
    if "evening" not in sent and (now_ams.hour, now_ams.minute) >= (18, 15) and evening_ready(con, day):
        text, refs = evening(con, now_ams)
        deliver(con, "evening", now_ams, text, refs, log)


def main():
    kind = sys.argv[1] if len(sys.argv) > 1 else "morning"
    con = db.connect()
    con.executescript(SCHEMA)
    now_ams = now_utc().astimezone(AMS)
    global PREVIEW_BACKFILL
    if "--include-backfill" in sys.argv and "--send" not in sys.argv:
        PREVIEW_BACKFILL = 1
    if "--day" in sys.argv:
        d = datetime.fromisoformat(sys.argv[sys.argv.index("--day") + 1] + "T19:00:00").replace(tzinfo=AMS)
        now_ams = d
    text, refs = (morning if kind == "morning" else evening)(con, now_ams)
    if "--send" in sys.argv:
        ok, err = send(text)
        log_digest(con, kind, now_ams, text, refs, ok)
        print("sent" if ok else "NOT sent " + err)
    else:
        print(text)


if __name__ == "__main__":
    main()
