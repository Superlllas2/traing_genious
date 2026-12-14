"""Watch items with follow up (docs/backlog.md step 4) and the thread watcher (step 4b).

Patterns (only these, from the step 4 table; directions, windows and papers come from there):
  A  insider buying        AFM MAR 19 notice passing the pattern A filters  beats AEX  6 months  P634, P6936, P5477
  G  buyback completed     announcement says a buyback programme is done    beats AEX 12 months  P488 (research card)
  H  new share issue       placement, rights issue or capital increase      trails    12 months  P483, P5777 (warning)
  N  no news monthly drop  largest monthly fallers with no news found       beats AEX  1 month   P88 (log only, never sent)

Tables (all append only; state is derived from the event logs):
  watch_items      one row per match, also matches that are not shown
  watch_events     start (first close after first seen), check (result at window end)
  watch_next       "watch next" entries, ready for the watch tree (parent, depth, interval, worth, anchor)
  watch_next_log   every change of a watch_next entry (matched, reminded, extended, closed)

Evidence for every pattern is US data and untested on Dutch shares; every message says so.
"""
import html
import json
import re
import statistics
from datetime import date, datetime, timedelta

from . import db, patterns
from .config import AMS, iso, now_utc
from .notify import link, send

SCHEMA = """
CREATE TABLE IF NOT EXISTS watch_items (
    id INTEGER PRIMARY KEY, created TEXT, company_isin TEXT, ticker TEXT, pattern TEXT, paper TEXT,
    direction TEXT, window_months INTEGER, item_source TEXT, item_id TEXT, item_first_seen TEXT,
    shown INTEGER, size_label TEXT, est_cost_pct REAL, cost_note TEXT, note TEXT,
    UNIQUE (pattern, item_source, item_id));
CREATE TABLE IF NOT EXISTS watch_events (
    id INTEGER PRIMARY KEY, watch_id INTEGER, time TEXT, kind TEXT, data TEXT);
CREATE TABLE IF NOT EXISTS watch_next (
    id INTEGER PRIMARY KEY, created TEXT, thread_id INTEGER, parent_id INTEGER, depth INTEGER DEFAULT 0,
    company_isin TEXT, what TEXT, keyword TEXT, due_date TEXT, check_minutes INTEGER, worth REAL,
    anchor_source TEXT, anchor_id TEXT, origin TEXT);
CREATE TABLE IF NOT EXISTS watch_next_log (
    id INTEGER PRIMARY KEY, entry_id INTEGER, time TEXT, kind TEXT, data TEXT);
"""

PATTERNS = {
    "A": dict(name="Insider buying", direction="beats", months=6, shown=True,
              paper="P634, P6936, P5477",
              evidence="Shares bought by their own top managers beat the market by about 4.5% over the next year "
                       "(US shares 1975 to 1994, paper P6936), and about 0.4% a month (US 1975 to 1996, P634); "
                       "still visible 2004 to 2021 (P5477)."),
    "G": dict(name="Share buyback completed", direction="beats", months=12, shown=True, paper="P488",
              evidence="After a company finished a buyback, its shares beat comparable shares by about 0.67% a month "
                       "for 12 months (US shares 1979 to 2010, paper P488, before trading costs). Research card, "
                       "not a playbook core signal."),
    "H": dict(name="New shares issued (warning)", direction="trails", months=12, shown=True, paper="P483, P5777",
              evidence="Companies that issued new shares tended to do worse than similar companies for years "
                       "afterwards (US shares 1970 to 2003, papers P483 and P5777, before trading costs)."),
    "N": dict(name="No news monthly drop", direction="beats", months=1, shown=False, paper="P88",
              evidence="Large monthly losers without news gained 0.56% the next month (US 1980 to 2000, P88). "
                       "Logged only: far below small stock trading costs."),
}
COMPLETED = re.compile(r"(buy[- ]?back|repurchase|inkoop)\S*.{0,80}\b(complet\w*|finish\w*|afgerond|voltooid|beëindigd)"
                       r"|\b(complet\w*|finish\w*|afgerond|voltooid)\b.{0,80}(buy[- ]?back|repurchase|inkoop)", re.I)
ISSUE = re.compile(r"private placement|rights issue|rights offering|capital increase|accelerated book ?build|"
                   r"new shares|share issue|emissie|claimemissie|kapitaalverhoging|aandelenemissie|equity raise", re.I)
ROUTINE = re.compile(r"transaction in own shares|share buy ?back (update|transactions)|progress on .*buy ?back|"
                     r"buyback update|weekly share transactions|inkoop eigen aandelen|form 8|net asset value|"
                     r"total voting rights|acquisition of shares from", re.I)
FEE_EUR = 3.0                           # assumption until Ilia picks a broker
SPREAD = {"large": 0.10, "mid": 0.30, "small": 1.00}  # half spread per side in %, assumption, not measured


def e(t):
    return html.escape(t or "", quote=False)


def setup(con):
    con.executescript(SCHEMA)


def size_and_cost(con, ticker):
    vals = [c * v for c, v in con.execute("""SELECT close, volume FROM prices WHERE code=? AND exchange='AS'
                                              ORDER BY date DESC LIMIT 20""", (ticker,)) if c and v]
    traded = statistics.mean(vals) if vals else 0
    size = "large" if traded >= 20e6 else "mid" if traded >= 2e6 else "small"
    pct = 2 * SPREAD[size] + 2 * FEE_EUR / 5000 * 100  # round trip on an example position of EUR 5,000
    return size, round(pct, 2), (f"assumption: {SPREAD[size]}% half spread per side for a {size} stock "
                                 f"(average traded EUR {traded / 1e6:.1f}m a day) plus EUR {FEE_EUR:.0f} fee per trade "
                                 f"on EUR 5,000; not measured, no broker chosen yet")


def ticker_of(con, isin):
    r = con.execute("SELECT ticker, name FROM companies WHERE isin=?", (isin,)).fetchone()
    return (r["ticker"], r["name"]) if r else (None, None)


def voided(con):
    """Watch items voided after the fact (a 'void' event; the item itself is never edited)."""
    return {r[0] for r in con.execute("SELECT watch_id FROM watch_events WHERE kind='void'")}


def void(con, wid, reason):
    """Void a watch item and close its open entries. Append only: adds rows, changes none."""
    con.execute("INSERT INTO watch_events (watch_id, time, kind, data) VALUES (?,?,?,?)",
                (wid, iso(now_utc()), "void", json.dumps({"reason": reason})))
    for (eid,) in con.execute("SELECT id FROM watch_next WHERE thread_id=?", (wid,)).fetchall():
        if entry_state(con, eid)[0] != "closed":
            con.execute("INSERT INTO watch_next_log (entry_id, time, kind, data) VALUES (?,?,?,?)",
                        (eid, iso(now_utc()), "closed", json.dumps({"by": "void", "reason": reason})))


def shown_late(con):
    """Watch items first hidden by mistake and shown later (a 'shown_late' event)."""
    return {r[0] for r in con.execute("SELECT watch_id FROM watch_events WHERE kind='shown_late'")}


def show_late(con, wid, reason):
    """Show a watch item that was hidden by mistake: add the event and open its follow up entries."""
    w = con.execute("SELECT * FROM watch_items WHERE id=?", (wid,)).fetchone()
    con.execute("INSERT INTO watch_events (watch_id, time, kind, data) VALUES (?,?,?,?)",
                (wid, iso(now_utc()), "shown_late", json.dumps({"reason": reason})))
    end = (datetime.fromisoformat(w["item_first_seen"]).astimezone(AMS)
           + timedelta(days=round(30.44 * w["window_months"]))).date()
    add_watch_next(con, thread_id=wid, company_isin=w["company_isin"], what="company_news", keyword=None, due=None,
                   anchor=(w["item_source"], w["item_id"]), origin=f"watch item {wid} (shown late)")
    add_watch_next(con, thread_id=wid, company_isin=w["company_isin"], what="date", keyword=None, due=end.isoformat(),
                   anchor=(w["item_source"], w["item_id"]), origin=f"window end of watch item {wid}")


def create(con, pattern, isin, item_source, item_id, item_first_seen, note):
    ticker, name = ticker_of(con, isin)
    if not ticker:
        return None
    size, cost, cost_note = size_and_cost(con, ticker)
    p = PATTERNS[pattern]
    shown = p["shown"]
    lo = iso(datetime.fromisoformat(item_first_seen) - timedelta(days=30))
    dup = con.execute("""SELECT id FROM watch_items WHERE company_isin=? AND pattern=?
                         AND (shown=1 OR id IN (SELECT watch_id FROM watch_events WHERE kind='shown_late'))
                         AND item_first_seen >= ? AND item_first_seen <= ?
                         AND id NOT IN (SELECT watch_id FROM watch_events WHERE kind='void') ORDER BY id LIMIT 1""",
                      (isin, pattern, lo, item_first_seen)).fetchone()
    if dup:
        # the same event from a second source, or a repeat within 30 days: logged, not shown again
        shown = False
        note = f"Duplicate of #{dup['id']} within 30 days: {note}"
    cur = con.execute("""INSERT OR IGNORE INTO watch_items (created, company_isin, ticker, pattern, paper, direction,
            window_months, item_source, item_id, item_first_seen, shown, size_label, est_cost_pct, cost_note, note)
            VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                      (iso(now_utc()), isin, ticker, pattern, p["paper"], p["direction"], p["months"], item_source,
                       str(item_id), item_first_seen, 1 if shown else 0, size, cost, cost_note, note))
    if cur.rowcount != 1:
        return None
    wid = cur.lastrowid
    if not shown:
        return wid
    end = (datetime.fromisoformat(item_first_seen).astimezone(AMS) + timedelta(days=round(30.44 * p["months"]))).date()
    add_watch_next(con, thread_id=wid, company_isin=isin, what="company_news", keyword=None, due=None,
                   anchor=(item_source, str(item_id)), origin=f"watch item {wid}")
    add_watch_next(con, thread_id=wid, company_isin=isin, what="date", keyword=None, due=end.isoformat(),
                   anchor=(item_source, str(item_id)), origin=f"window end of watch item {wid}")
    return wid


def add_watch_next(con, thread_id, company_isin, what, keyword, due, anchor, origin, parent=None, depth=0, worth=None):
    cur = con.execute("""INSERT INTO watch_next (created, thread_id, parent_id, depth, company_isin, what, keyword,
            due_date, check_minutes, worth, anchor_source, anchor_id, origin) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                      (iso(now_utc()), thread_id, parent, depth, company_isin, what, keyword, due, 15, worth,
                       anchor[0], anchor[1], origin))
    con.execute("INSERT INTO watch_next_log (entry_id, time, kind, data) VALUES (?,?,?,?)",
                (cur.lastrowid, iso(now_utc()), "open", json.dumps({"origin": origin})))
    return cur.lastrowid


def entry_state(con, entry_id):
    r = con.execute("SELECT kind, data FROM watch_next_log WHERE entry_id=? AND kind IN ('open','closed','extended') "
                    "ORDER BY id DESC LIMIT 1", (entry_id,)).fetchone()
    return (r["kind"], json.loads(r["data"] or "{}")) if r else ("open", {})


def open_entries(con):
    out = []
    for r in con.execute("SELECT * FROM watch_next ORDER BY id"):
        st, data = entry_state(con, r["id"])
        if st != "closed":
            d = dict(r)
            if st == "extended":
                d["due_date"] = data.get("due_date", d["due_date"])
            out.append(d)
    return out


# ---------- pattern detection ----------

def detect(con):
    """Scan new items (not backfill) since the last scan for pattern matches. Returns new watch ids."""
    setup(con)
    st = db.state(con, "watch_scan")
    since = st.get("last_success") or iso(now_utc() - timedelta(hours=1))
    created = []
    # A: MAR 19 purchases that pass the shared pattern A rules (engine/patterns.py). Notices are rescanned for
    # 3 days because their detail pages can arrive in a later run; the unique key stops double entries.
    rescan = iso(datetime.fromisoformat(since) - timedelta(days=3))
    for c in patterns.pattern_a(con, "i.backfill=0 AND i.first_seen >= ?", (rescan,)):
        wid = create(con, "A", c["isin"], "afm_mar19", c["id"], c["first_seen"],
                     f"{c['person']} ({c['role']}) bought shares for about EUR {c['value']:,.0f}; "
                     "routine or one off buyer not yet known")
        if wid:
            created.append(wid)
    # G and H: announcements and filings
    for r in con.execute("""SELECT source, source_id, company_isin, first_seen, title, kind FROM items
            WHERE source IN ('afm_inside','financialreports') AND backfill=0 AND first_seen >= ?
            AND company_isin IS NOT NULL""", (since,)).fetchall():
        title = r["title"] or ""
        if COMPLETED.search(title):
            wid = create(con, "G", r["company_isin"], r["source"], r["source_id"], r["first_seen"], title[:200])
            if wid:
                created.append(wid)
        elif ISSUE.search(title) or (r["source"] == "financialreports" and r["kind"] == "CAP" and ISSUE.search(title)):
            wid = create(con, "H", r["company_isin"], r["source"], r["source_id"], r["first_seen"], title[:200])
            if wid:
                created.append(wid)
    con.execute("UPDATE source_state SET last_success=? WHERE source='watch_scan'", (iso(now_utc()),))
    return created


# ---------- prices ----------

def close_on_or_after(con, code, exchange, day):
    return con.execute("""SELECT date, adjusted_close FROM prices WHERE code=? AND exchange=? AND date>=?
                          ORDER BY date LIMIT 1""", (code, exchange, day)).fetchone()


def close_on_or_before(con, code, exchange, day):
    return con.execute("""SELECT date, adjusted_close FROM prices WHERE code=? AND exchange=? AND date<=?
                          ORDER BY date DESC LIMIT 1""", (code, exchange, day)).fetchone()


def start_day(first_seen):
    """The first close after first seen: the same day if seen before 17:30 Amsterdam time, else the next day."""
    t = datetime.fromisoformat(first_seen).astimezone(AMS)
    d = t.date() if (t.hour, t.minute) < (17, 30) else t.date() + timedelta(days=1)
    return d.isoformat()


def all_stocks_return(con, d0, d1):
    rets = []
    for (code,) in con.execute("SELECT ticker FROM companies WHERE isin NOT LIKE 'EODHD:%'"):
        a, b = close_on_or_before(con, code, "AS", d0), close_on_or_before(con, code, "AS", d1)
        if a and b and a["date"] == d0 and a["adjusted_close"] and b["adjusted_close"]:
            rets.append(b["adjusted_close"] / a["adjusted_close"] - 1)
    return statistics.mean(rets) if rets else None


def fix_starts(con):
    """Record the start close for watch items whose first close after first seen now exists."""
    done = {r[0] for r in con.execute("SELECT watch_id FROM watch_events WHERE kind IN ('start','void')")}
    for w in con.execute("SELECT * FROM watch_items").fetchall():
        if w["id"] in done:
            continue
        day = start_day(w["item_first_seen"])
        s = close_on_or_after(con, w["ticker"], "AS", day)
        a = close_on_or_after(con, "AEX", "INDX", day)
        if s and a and s["date"] == a["date"]:
            con.execute("INSERT INTO watch_events (watch_id, time, kind, data) VALUES (?,?,?,?)",
                        (w["id"], iso(now_utc()), "start", json.dumps({"date": s["date"], "price": s["adjusted_close"],
                                                                       "aex": a["adjusted_close"]})))


def window_end(w, start_date):
    return (date.fromisoformat(start_date) + timedelta(days=round(30.44 * w["window_months"]))).isoformat()


# ---------- messages ----------

def watch_message(con, wid):
    w = con.execute("SELECT * FROM watch_items WHERE id=?", (wid,)).fetchone()
    p = PATTERNS[w["pattern"]]
    _, name = ticker_of(con, w["company_isin"])
    end = (datetime.fromisoformat(w["item_first_seen"]) + timedelta(days=round(30.44 * w["window_months"]))).date()
    verb = "do better than" if w["direction"] == "beats" else "do worse than"
    src = con.execute("SELECT url FROM items WHERE source=? AND source_id=?", (w["item_source"], w["item_id"])).fetchone()
    note, late = w["note"], ""
    if wid in shown_late(con):  # hidden first as a duplicate of a watch item that was voided later
        note = re.sub(r"^Duplicate of #\d+ within 30 days: ", "", note)
        late = ("<i>Sent late: on " + datetime.fromisoformat(w["item_first_seen"]).astimezone(AMS).strftime("%d %B")
                + " this was wrongly hidden as a repeat of a false watch item.</i>\n\n")
    return (f"<b>WATCH #{wid} {e(name)}</b>\n<i>{p['name']}</i>\n\n{late}"
            f"<b>Bottom line</b>\nThis matches a pattern from the research list. If the pattern holds, "
            f"{e(name)} should {verb} the Dutch market (AEX) until about {end:%d %B %Y}. The app will check "
            f"and tell you.\n\n"
            f"<b>What happened</b>\n📌 {e(note)} <i>({'AFM' if w['item_source'].startswith('afm') else 'FinancialReports'})</i>"
            f"{link(src['url'] if src else None)}\n\n"
            f"<b>Why it could matter</b>\n📚 {p['evidence']} Evidence is from US shares and untested on Dutch shares.\n\n"
            f"<b>Costs</b>\n💭 Buying and later selling would cost about {w['est_cost_pct']:.1f}% of the money put in. "
            f"This is a rough guess until you choose a broker.\n<blockquote expandable>{e(w['cost_note'])}</blockquote>\n\n"
            f"<b>What would prove it wrong</b>\n💭 The share {'trails' if w['direction'] == 'beats' else 'beats'} "
            f"the AEX by the end date, or new facts break the story (watched automatically).\n\n"
            f"Expect: {w['direction']} the AEX by {end:%d %B %Y}.\n\nContext, not advice.")


def tally(con, pattern=None):
    rows = con.execute("""SELECT w.pattern, ev.data FROM watch_events ev JOIN watch_items w ON w.id=ev.watch_id
                          WHERE ev.kind='check'
                          AND w.id NOT IN (SELECT watch_id FROM watch_events WHERE kind='void')""").fetchall()
    out = {}
    for r in rows:
        d = json.loads(r["data"])
        t = out.setdefault(r["pattern"], [0, 0])
        t[0] += 1 if d["hit"] else 0
        t[1] += 1
    return out


def check_message(con, w, d):
    _, name = ticker_of(con, w["company_isin"])
    hit = "HIT" if d["hit"] else "MISSED"
    t = tally(con)
    lines = [f"<b>CHECK #{w['id']} {e(name)}: {hit}</b>", f"<i>{PATTERNS[w['pattern']]['name']}, "
             f"{d['start_date']} to {d['end_date']}</i>", "",
             "<b>Bottom line</b>",
             f"The share {'did better' if d['vs_aex'] > 0 else 'did worse'} than the Dutch market by "
             f"{abs(d['vs_aex']) * 100:.1f} points. The pattern expected it to "
             f"{'do better' if w['direction'] == 'beats' else 'do worse'}.", "",
             f"📌 Share {d['stock'] * 100:+.1f}%, AEX {d['aex'] * 100:+.1f}%"
             + (f", average Amsterdam share {d['all'] * 100:+.1f}%" if d.get("all") is not None else "")
             + " <i>(EODHD; share prices adjusted for dividends and splits, the AEX is a price index without dividends)</i>",
             f"💭 After estimated costs of {w['est_cost_pct']:.1f}%: {(d['stock'] - d['aex']) * 100 - w['est_cost_pct']:+.1f} points against the AEX.",
             ""]
    news = con.execute("""SELECT title, url FROM items WHERE company_isin=? AND source IN ('afm_inside','financialreports')
                          AND first_seen >= ? AND first_seen <= ? ORDER BY first_seen LIMIT 3""",
                       (w["company_isin"], d["start_date"], d["end_date"] + "T23:59:59")).fetchall()
    if news:
        lines.append("<b>News in the window</b>")
        lines += [f"📌 {e(n['title'][:120])}{link(n['url'])}" for n in news]
        lines.append("")
    lines.append("<b>Running tally</b>")
    for pat, (hits, n) in sorted(t.items()):
        lines.append(f"{PATTERNS[pat]['name']}: {hits} of {n} hit")
    total = sum(n for _, n in t.values())
    lines.append(f"<i>💭 About 200 independent checks are needed to tell a 60% hit rate from 50%; there are {total} so far.</i>")
    lines += ["", "Context, not advice."]
    return "\n".join(lines)


def run_checks(con, log=print):
    """Each morning: check watch items whose window has ended."""
    starts = {r["watch_id"]: json.loads(r["data"]) for r in con.execute("SELECT watch_id, data FROM watch_events WHERE kind='start'")}
    checked = {r[0] for r in con.execute("SELECT watch_id FROM watch_events WHERE kind IN ('check','void')")}
    today = now_utc().astimezone(AMS).date().isoformat()
    for w in con.execute("SELECT * FROM watch_items").fetchall():
        if w["id"] in checked or w["id"] not in starts:
            continue
        s = dict(starts[w["id"]])
        # recompute from today's table: the weekly history refresh keeps one dividend and split adjusted basis
        p0 = close_on_or_before(con, w["ticker"], "AS", s["date"])
        a0 = close_on_or_before(con, "AEX", "INDX", s["date"])
        if p0 and a0:
            s["price"], s["aex"] = p0["adjusted_close"], a0["adjusted_close"]
        end = window_end(w, s["date"])
        if end >= today:
            continue
        b = close_on_or_before(con, w["ticker"], "AS", end)
        a = close_on_or_before(con, "AEX", "INDX", end)
        if not b or not a:
            continue
        stock = b["adjusted_close"] / s["price"] - 1
        aex = a["adjusted_close"] / s["aex"] - 1
        d = dict(start_date=s["date"], end_date=b["date"], stock=stock, aex=aex, vs_aex=stock - aex,
                 all=all_stocks_return(con, s["date"], b["date"]))
        d["hit"] = (d["vs_aex"] > 0) if w["direction"] == "beats" else (d["vs_aex"] < 0)
        con.execute("INSERT INTO watch_events (watch_id, time, kind, data) VALUES (?,?,?,?)",
                    (w["id"], iso(now_utc()), "check", json.dumps(d)))
        con.commit()
        if w["shown"] or w["id"] in shown_late(con):
            ok, err = send(check_message(con, w, d))
            log(f"watch check #{w['id']} {'sent' if ok else 'NOT sent ' + err}")


# ---------- thread watcher ----------

def match_watch_next(con, log=print):
    """Match new items against open watch_next entries; date reminders each morning."""
    now_ams = now_utc().astimezone(AMS)
    for en in open_entries(con):
        last = con.execute("SELECT MAX(time) FROM watch_next_log WHERE entry_id=? AND kind IN ('open','matched','extended')",
                           (en["id"],)).fetchone()[0]
        if en["what"] == "date":
            if en["due_date"] and en["due_date"] <= now_ams.date().isoformat() and now_ams.hour >= 8:
                reminded = con.execute("SELECT 1 FROM watch_next_log WHERE entry_id=? AND kind='reminded' AND time >= ?",
                                       (en["id"], en["due_date"])).fetchone()
                if not reminded:
                    _, name = ticker_of(con, en["company_isin"])
                    send(f"<b>Reminder: {e(name)} ({'watch #' + str(en['thread_id']) if en['thread_id'] else 'your /watch'})</b>\nThe date you were watching for has come "
                         f"({en['due_date']}). If nothing else happened, reply <code>/close {en['id']}</code> or "
                         f"<code>/extend {en['id']} 2027-03-31</code>.\n\nContext, not advice.")
                    con.execute("INSERT INTO watch_next_log (entry_id, time, kind, data) VALUES (?,?,?,?)",
                                (en["id"], iso(now_utc()), "reminded", "{}"))
            continue
        sent_today = con.execute("SELECT 1 FROM watch_next_log WHERE entry_id=? AND kind='matched' AND time >= ?",
                                 (en["id"], iso(now_ams.replace(hour=0, minute=0, second=0)))).fetchone()
        if sent_today:
            continue  # at most one message per entry per day; new items are picked up tomorrow
        # automatic entries look at official sources only; Ilia's /watch entries with a keyword also at news
        sources = ("'afm_inside','financialreports','afm_mar19','afm_wft'" if en["thread_id"] or not en["keyword"]
                   else "'afm_inside','financialreports','afm_mar19','afm_wft','rss','gnews','gdelt'")
        rows = con.execute(f"""SELECT id, source, title, url FROM items WHERE company_isin=? AND backfill=0 AND first_seen > ?
                AND source IN ({sources}) AND NOT (source=? AND source_id=?) ORDER BY first_seen""",
                           (en["company_isin"], last, en["anchor_source"], en["anchor_id"])).fetchall()
        if en["keyword"]:
            rows = [r for r in rows if re.search(re.escape(en["keyword"]), r["title"] or "", re.I)]
        else:
            rows = [r for r in rows if not ROUTINE.search(r["title"] or "")]
        if rows:
            _, name = ticker_of(con, en["company_isin"])
            body = "\n".join(f"📌 {e((r['title'] or '')[:120])} <i>({r['source']})</i>{link(r['url'])}" for r in rows[:3])
            more = f"\n<i>and {len(rows) - 3} more</i>" if len(rows) > 3 else ""
            label = f"watch #{en['thread_id']}" if en["thread_id"] else f"your /watch entry #{en['id']}"
            send(f"<b>Something you were watching happened: {e(name)}</b>\n<i>{label}"
                 + (f", keyword \"{e(en['keyword'])}\"" if en["keyword"] else "") + f"</i>\n\n{body}{more}\n\nContext, not advice.")
            con.execute("INSERT INTO watch_next_log (entry_id, time, kind, data) VALUES (?,?,?,?)",
                        (en["id"], iso(now_utc()), "matched", json.dumps({"items": [r["id"] for r in rows]})))
            log(f"watch_next #{en['id']} matched {len(rows)} items")


def tick(con, log=print):
    """Called by the collector every run."""
    setup(con)
    for wid in detect(con):
        w = con.execute("SELECT shown FROM watch_items WHERE id=?", (wid,)).fetchone()
        con.commit()
        if w["shown"]:
            ok, err = send(watch_message(con, wid))
            log(f"watch #{wid} {'sent' if ok else 'NOT sent ' + err}")
    fix_starts(con)
    now_ams = now_utc().astimezone(AMS)
    if now_ams.hour >= 8:
        st = db.state(con, "watch_checks")
        last = st.get("last_success")
        if not last or datetime.fromisoformat(last).astimezone(AMS).date() < now_ams.date():
            run_checks(con, log)
            con.execute("UPDATE source_state SET last_success=? WHERE source='watch_checks'", (iso(now_utc()),))
    match_watch_next(con, log)
    con.commit()
