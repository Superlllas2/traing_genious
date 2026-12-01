"""Google News search feeds, at human scale (Ilia's decision of 1 December 2026, terms risk accepted).

Rules (the numbers are the app's choice, docs/backlog.md step 1b):
* at most 30 searches a day, one per collector run (so at least 15 minutes apart);
* only for companies that moved more than 5% against the AEX on the last trading day, or that have
  an open watch entry (table watch_next, once it exists);
* the company name in Dutch and in English editions; the same company and edition at most once a day;
* stored: headline, outlet, Google link, publisher time and our first seen time. Articles are never
  fetched through Google;
* honest User Agent; on 403, 429 or a challenge page the reader stops for 24 hours and tells Ilia.
"""
import email.utils
import urllib.parse
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta

from ..config import AMS, iso
from ..db import insert_item
from ..net import Blocked, FetchError, fetch

NAME = "gnews"
DAILY_CAP = 30
EDITIONS = [("nl", "NL", "NL:nl"), ("en", "US", "US:en")]


def movers(con, threshold=0.05):
    """Companies whose last close moved more than threshold against the AEX."""
    last_two = [r[0] for r in con.execute(
        "SELECT DISTINCT date FROM prices WHERE code='AEX' AND exchange='INDX' ORDER BY date DESC LIMIT 2")]
    if len(last_two) < 2:
        return []
    d1, d0 = last_two
    aex = {r["date"]: r["close"] for r in con.execute(
        "SELECT date, close FROM prices WHERE code='AEX' AND exchange='INDX' AND date IN (?,?)", (d0, d1))}
    aex_ret = aex[d1] / aex[d0] - 1
    out = []
    for r in con.execute("""SELECT c.isin, c.name, a.close c1, b.close c0 FROM companies c
                            JOIN prices a ON a.code=c.ticker AND a.exchange='AS' AND a.date=?
                            JOIN prices b ON b.code=c.ticker AND b.exchange='AS' AND b.date=?""", (d1, d0)):
        if r["c0"] and r["c1"]:
            rel = r["c1"] / r["c0"] - 1 - aex_ret
            if abs(rel) > threshold:
                out.append((abs(rel), r["isin"], r["name"], d1))
    return [(isin, name, day) for _, isin, name, day in sorted(out, reverse=True)]


def watched(con):
    try:
        from ..watch import open_entries
    except ImportError:
        return []
    out, seen = [], set()
    for en in open_entries(con):
        if en["company_isin"] and en["company_isin"] not in seen:
            seen.add(en["company_isin"])
            r = con.execute("SELECT name FROM companies WHERE isin=?", (en["company_isin"],)).fetchone()
            if r:
                out.append((en["company_isin"], r["name"], None))
    return out


def search_name(con, isin, name):
    """The first short name from engine/company_names.csv, else the name without legal words."""
    import csv
    from ..companies import NAMES_FILE, norm
    t = con.execute("SELECT ticker FROM companies WHERE isin=?", (isin,)).fetchone()
    with NAMES_FILE.open() as f:
        for r in csv.DictReader(f):
            if t and r["ticker"] == t["ticker"] and r["short_names"]:
                return r["short_names"].split("|")[0]
    return " ".join(norm(name).split()[:3]) or name


def searches_today(con, now_ams):
    return con.execute("SELECT COALESCE(SUM(calls),0) FROM runs WHERE source=? AND substr(started,1,10)=?",
                       (NAME, now_ams.date().isoformat())).fetchone()[0]


def next_query(con, ctx_extra, now_ams):
    done = ctx_extra.setdefault("done", {})
    today = now_ams.date().isoformat()
    for k in [k for k, v in done.items() if v != today]:
        del done[k]
    for isin, name, _ in watched(con) + movers(con):
        for hl, gl, ceid in EDITIONS:
            key = f"{isin}|{hl}"
            if key not in done:
                return isin, name, hl, gl, ceid, key
    return None


def due(now_ams, state, con=None):
    if not (7 <= now_ams.hour < 23):
        return False
    stop = (state.get("extra") or {}).get("stopped_until")
    if stop and now_ams < datetime.fromisoformat(stop):
        return False
    if con is not None:
        if searches_today(con, now_ams) >= DAILY_CAP:
            return False
        return next_query(con, dict(state.get("extra") or {}), now_ams) is not None
    return True


def run(ctx):
    now_ams = datetime.fromisoformat(ctx.seen).astimezone(AMS)
    q = next_query(ctx.con, ctx.extra, now_ams)
    if q is None:
        ctx.note = "nothing to search"
        return 0
    isin, name, hl, gl, ceid, key = q
    query = f'"{search_name(ctx.con, isin, name)}"'
    url = "https://news.google.com/rss/search?" + urllib.parse.urlencode({"q": query, "hl": hl, "gl": gl, "ceid": ceid})
    try:
        status, _, body = fetch(NAME, url, tries=1)
    except FetchError as e:
        if e.status in (403, 429) or e.status == 0:
            ctx.extra["stopped_until"] = (now_ams + timedelta(hours=24)).isoformat(timespec="seconds")
            ctx.note = "blocked, stopped for 24 hours"
            raise Blocked(e.status, f"Google News refused the request ({e}); stopped for 24 hours")
        raise
    ctx.calls += 1
    ctx.http_status = status
    if b"<rss" not in body[:500]:
        ctx.extra["stopped_until"] = (now_ams + timedelta(hours=24)).isoformat(timespec="seconds")
        raise Blocked(status, "Google News sent a page that is not a feed (a check page?); stopped for 24 hours")
    ctx.extra["done"][key] = now_ams.date().isoformat()
    new = 0
    for it in ET.fromstring(body).iter("item"):
        link, title = it.findtext("link"), it.findtext("title")
        pub = it.findtext("pubDate")
        try:
            pub_utc = iso(email.utils.parsedate_to_datetime(pub))
        except (TypeError, ValueError):
            pub_utc = None
        if insert_item(ctx.con, ctx, it.findtext("guid") or link, kind="news", title=title, url=link,
                       issuer_raw=it.findtext("source"), company_isin=isin,
                       match_info={"query": query, "edition": hl}, published_raw=pub, published_utc=pub_utc,
                       raw={"outlet": it.findtext("source"), "query": query, "edition": ceid}):
            new += 1
    ctx.note = f"query {query} ({hl})"
    return new
