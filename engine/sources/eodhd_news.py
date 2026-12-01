"""EODHD news per Amsterdam company (a news request costs 5 API calls; 100,000 a day allowed).

EODHD can return unrelated articles for a ticker (CLAUDE.md), so every article gets a match
check: does the title or the first 500 characters mention the company name or ticker, and which
variant matched. The article text itself is not stored.
"""
import json
import re
import urllib.parse
from datetime import datetime, timedelta

from ..companies import norm
from ..config import AMS, load_env
from ..db import insert_item
from ..net import FetchError, fetch
from . import interval_due

NAME = "eodhd_news"
GENERIC = {"group", "holding", "holdings", "international", "industries", "bank", "energy", "capital",
           "global", "royal", "koninklijke", "europe", "european", "netherlands", "dutch", "investments"}


def due(now_ams, state, con=None):
    return interval_due(now_ams, state, day_minutes=120, night_minutes=480)


def variants(name, ticker):
    n = norm(name)
    words = [w for w in n.split() if len(w) >= 4 and w not in GENERIC]
    out = {"name": n}
    if words:
        out["first_word"] = words[0]
    out["ticker"] = ticker
    return out


def match(text_title, text_start, name, ticker):
    v = variants(name, ticker)
    t, s = norm(text_title), norm(text_start)
    for where, txt in (("title", t), ("start", s)):
        if v["name"] and f" {v['name']} " in f" {txt} ":
            return {"matched": True, "variant": "name", "where": where}
    for where, txt in (("title", t), ("start", s)):
        if v.get("first_word") and re.search(rf"\b{re.escape(v['first_word'])}\b", txt):
            return {"matched": True, "variant": "first_word:" + v["first_word"], "where": where}
    raw = f"{text_title} {text_start}"
    if len(ticker) >= 3 and re.search(rf"(?<![A-Za-z]){re.escape(ticker)}(?![A-Za-z])", raw):
        return {"matched": True, "variant": "ticker", "where": "title or start"}
    return {"matched": False}


def run(ctx):
    key = load_env()["EODHD_API_KEY"]
    since = (datetime.fromisoformat(ctx.seen).astimezone(AMS) - timedelta(days=3)).date().isoformat()
    new = 0
    errors = 0
    for c in ctx.con.execute("SELECT isin, ticker, name FROM companies ORDER BY ticker").fetchall():
        q = urllib.parse.urlencode({"s": f"{c['ticker']}.AS", "limit": 20, "from": since, "api_token": key, "fmt": "json"})
        try:
            status, _, body = fetch("eodhd", f"https://eodhd.com/api/news?{q}")
        except FetchError:
            errors += 1
            if errors >= 5:
                raise
            continue
        ctx.calls += 1
        ctx.http_status = status
        for a in json.loads(body) or []:
            link = a.get("link")
            if not link:
                continue
            m = match(a.get("title") or "", (a.get("content") or "")[:500], c["name"], c["ticker"])
            raw = {k: a.get(k) for k in ("date", "title", "link", "symbols", "tags", "sentiment")}
            if insert_item(ctx.con, ctx, f"{link}|{c['ticker']}", kind="news", title=a.get("title"), url=link,
                           issuer_raw=c["name"], company_isin=c["isin"], match_info=m,
                           published_raw=a.get("date"), published_utc=a.get("date"), raw=raw):
                new += 1
    ctx.note = f"companies {ctx.calls}, failed {errors}"
    return new
