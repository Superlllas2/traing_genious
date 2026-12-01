"""Marketaux free plan: news for the Netherlands, for comparison with EODHD.
100 requests a day; the free plan returns only a few articles per call, so returned and found
counts are logged per run. Daytime only."""
import json
import urllib.parse

from ..config import MARKETAUX_DAILY_LIMIT, load_env
from ..db import insert_item
from ..net import fetch
from . import interval_due, is_day

NAME = "marketaux"


def due(now_ams, state, con=None):
    if not is_day(now_ams):
        return False
    if con is not None:
        today = con.execute("SELECT COUNT(*) FROM runs WHERE source=? AND substr(started,1,10)=?",
                            (NAME, now_ams.date().isoformat())).fetchone()[0]
        if today >= MARKETAUX_DAILY_LIMIT - 5:
            return False
    return interval_due(now_ams, state, day_minutes=30, night_minutes=10_000)


def run(ctx):
    key = load_env()["MARKETAUX_API_KEY"]
    q = urllib.parse.urlencode({"countries": "nl", "language": "en,nl", "api_token": key})
    status, _, body = fetch(NAME, f"https://api.marketaux.com/v1/news/all?{q}")
    ctx.calls += 1
    ctx.http_status = status
    data = json.loads(body)
    new = 0
    tickers = {r["ticker"]: r["isin"] for r in ctx.con.execute("SELECT ticker, isin FROM companies")}
    for a in data.get("data", []):
        syms = [e.get("symbol", "") for e in a.get("entities") or []]
        isin = next((tickers[s.split(".")[0]] for s in syms if s.endswith(".AS") and s.split(".")[0] in tickers), None)
        raw = {k: a.get(k) for k in ("uuid", "title", "url", "published_at", "source", "language")}
        raw["entity_symbols"] = syms
        if insert_item(ctx.con, ctx, a.get("uuid"), kind="news", title=a.get("title"), url=a.get("url"),
                       company_isin=isin, published_raw=a.get("published_at"),
                       published_utc=a.get("published_at"), raw=raw):
            new += 1
    meta = data.get("meta") or {}
    ctx.note = f"returned {meta.get('returned')} of found {meta.get('found')}"
    return new
