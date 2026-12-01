"""EODHD daily prices: all Amsterdam lines in one bulk call, plus the AEX index and the
benchmark ETF (IWDA.AS is in the bulk file). Weekdays only. From 17:45 Amsterdam time every
15 minutes until today's bar appears (its first seen time is kept), then once more at 23:00
to take the final values."""
import json
import urllib.parse
from datetime import datetime, timedelta

from ..config import AMS, iso, load_env, now_utc
from ..net import fetch

NAME = "eodhd_prices"


def has_bar(con, day):
    """Today's AEX close and most company bars are in."""
    aex = con.execute("SELECT 1 FROM prices WHERE code='AEX' AND exchange='INDX' AND date=?", (day,)).fetchone()
    n = con.execute("SELECT COUNT(*) FROM companies c JOIN prices p ON p.code=c.ticker AND p.exchange='AS' AND p.date=?",
                    (day,)).fetchone()[0]
    total = con.execute("SELECT COUNT(*) FROM companies").fetchone()[0] or 1
    return bool(aex) and n >= 0.8 * total


def due(now_ams, state, con=None):
    if now_ams.weekday() >= 5:
        return False
    today = now_ams.date().isoformat()
    last = state.get("last_attempt")
    last_ams = datetime.fromisoformat(last).astimezone(AMS) if last else None
    if now_ams.hour >= 23:
        return not last_ams or last_ams.date() < now_ams.date() or last_ams.hour < 23
    if (now_ams.hour, now_ams.minute) >= (17, 45):
        if con is not None and has_bar(con, today):
            return False
        return not last_ams or now_ams - last_ams >= timedelta(minutes=13)
    return False


def upsert(con, code, exchange, r, seen):
    con.execute("""INSERT INTO prices (code, exchange, date, open, high, low, close, adjusted_close, volume, first_seen)
                   VALUES (?,?,?,?,?,?,?,?,?,?)
                   ON CONFLICT(code, exchange, date) DO UPDATE SET open=excluded.open, high=excluded.high,
                       low=excluded.low, close=excluded.close, adjusted_close=excluded.adjusted_close,
                       volume=excluded.volume""",
                (code, exchange, r["date"], r.get("open"), r.get("high"), r.get("low"), r.get("close"),
                 r.get("adjusted_close"), r.get("volume"), seen))


def run(ctx):
    key = load_env()["EODHD_API_KEY"]
    seen = ctx.seen
    q = urllib.parse.urlencode({"api_token": key, "fmt": "json"})
    status, _, body = fetch("eodhd", f"https://eodhd.com/api/eod-bulk-last-day/AS?{q}")
    ctx.calls += 1
    ctx.http_status = status
    rows = json.loads(body)
    before = ctx.con.execute("SELECT COUNT(*) FROM prices").fetchone()[0]
    for r in rows:
        upsert(ctx.con, r["code"], "AS", r, seen)
    since = (now_utc() - timedelta(days=10)).date().isoformat()
    q = urllib.parse.urlencode({"from": since, "api_token": key, "fmt": "json"})
    _, _, body = fetch("eodhd", f"https://eodhd.com/api/eod/AEX.INDX?{q}")
    ctx.calls += 1
    for r in json.loads(body):
        upsert(ctx.con, "AEX", "INDX", r, seen)
    # The AEX daily bar often arrives hours later than the share bars. Use the delayed live quote for
    # today's close when the market has closed; the official daily bar replaces it when it comes.
    q = urllib.parse.urlencode({"api_token": key, "fmt": "json"})
    _, _, body = fetch("eodhd", f"https://eodhd.com/api/real-time/AEX.INDX?{q}")
    ctx.calls += 1
    rt = json.loads(body)
    if isinstance(rt, dict) and rt.get("timestamp"):
        t = datetime.fromtimestamp(int(rt["timestamp"]), tz=AMS)
        has = ctx.con.execute("SELECT 1 FROM prices WHERE code='AEX' AND exchange='INDX' AND date=?",
                              (t.date().isoformat(),)).fetchone()
        now_ams = datetime.fromisoformat(seen).astimezone(AMS)
        if not has and t.date() == now_ams.date() and (now_ams.hour, now_ams.minute) >= (17, 45):
            upsert(ctx.con, "AEX", "INDX", {"date": t.date().isoformat(), "open": rt.get("open"), "high": rt.get("high"),
                                             "low": rt.get("low"), "close": rt.get("close"),
                                             "adjusted_close": rt.get("close"), "volume": rt.get("volume")}, seen)
    new = ctx.con.execute("SELECT COUNT(*) FROM prices").fetchone()[0] - before
    dates = sorted({r["date"] for r in rows})
    ctx.note = f"bulk rows {len(rows)}, latest date {dates[-1] if dates else None}"
    return new
