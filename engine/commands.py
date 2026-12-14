"""Telegram commands from Ilia, read on every collector run (so answers come within 15 minutes).
Only messages from Ilia's own chats (TELEGRAM_CHAT_ID, TELEGRAM_EXTRA_CHAT_IDS) are answered, in the chat
that asked. Others get no answer; their chat id and name are kept in the state so Ilia can add his own
new account later.

  /status                         numbers of the last day: items per source, failures, open watches
  /threads                        open watch items and watch entries with their next date
  /watch <TICKER> <keyword> <YYYY-MM-DD>   watch a company for a keyword until a date
  /extend <entry id> <YYYY-MM-DD> move the date of a watch entry
  /close <entry id>               stop watching an entry
"""
import html
import json
import urllib.parse
from datetime import date, timedelta

from . import db, watch
from .config import AMS, chat_ids, iso, load_env, now_utc
from .net import FetchError, fetch
from .notify import send


def e(t):
    return html.escape(str(t or ""), quote=False)


def updates(offset):
    token = load_env()["TELEGRAM_BOT_TOKEN"]
    q = urllib.parse.urlencode({"offset": offset, "timeout": 0, "allowed_updates": json.dumps(["message"])})
    _, _, body = fetch("telegram", f"https://api.telegram.org/bot{token}/getUpdates?{q}", tries=1)
    return json.loads(body).get("result", [])


def status(con):
    since = iso(now_utc() - timedelta(hours=24))
    rows = con.execute("""SELECT source, COUNT(*) n FROM items WHERE first_seen >= ? AND backfill=0
                          GROUP BY source ORDER BY n DESC""", (since,)).fetchall()
    fails = con.execute("SELECT source, COUNT(*) FROM runs WHERE ok=0 AND started >= ? GROUP BY source", (since,)).fetchall()
    watches = con.execute("""SELECT COUNT(*) FROM watch_items
                             WHERE (shown=1 OR id IN (SELECT watch_id FROM watch_events WHERE kind='shown_late'))
                             AND id NOT IN (SELECT watch_id FROM watch_events WHERE kind='void')""").fetchone()[0]
    last = con.execute("SELECT MAX(finished) FROM runs WHERE source='collector' AND ok=1").fetchone()[0]
    lines = ["<b>Status, last 24 hours</b>", f"Last successful run: {e(last)} (UTC)", ""]
    lines += [f"📌 {e(r['source'])}: {r['n']} new items" for r in rows] or ["No new items."]
    if fails:
        lines += ["", "<b>Failed runs</b>"] + [f"{e(s)}: {n}" for s, n in fails]
    lines += ["", f"Watch items so far: {watches}"]
    return "\n".join(lines)


def threads(con):
    entries = watch.open_entries(con)
    if not entries:
        return "No open watch entries yet."
    lines = ["<b>Open watch entries</b>"]
    for en in entries[:30]:
        _, name = watch.ticker_of(con, en["company_isin"])
        what = {"date": f"date {en['due_date']}", "company_news": "any new announcement or news"}.get(en["what"], en["what"])
        kw = f", keyword \"{e(en['keyword'])}\"" if en["keyword"] else ""
        due = f", until {en['due_date']}" if en["due_date"] and en["what"] != "date" else ""
        lines.append(f"#{en['id']} {e(name)}: {e(what)}{kw}{due} (watch #{en['thread_id']})")
    return "\n".join(lines)


def handle(con, text):
    parts = text.strip().split()
    cmd = parts[0].lower().split("@")[0] if parts else ""
    if cmd == "/status":
        return status(con)
    if cmd == "/threads":
        return threads(con)
    if cmd == "/watch" and len(parts) >= 3:
        ticker, until = parts[1].upper(), parts[-1]
        keyword = " ".join(parts[2:-1]) or None
        try:
            date.fromisoformat(until)
        except ValueError:
            return "Usage: /watch TICKER keyword YYYY-MM-DD"
        r = con.execute("SELECT isin, name FROM companies WHERE ticker=?", (ticker,)).fetchone()
        if not r:
            return f"Unknown ticker {e(ticker)}."
        eid = watch.add_watch_next(con, thread_id=None, company_isin=r["isin"], what="company_news", keyword=keyword,
                                   due=until, anchor=("ilia", "telegram"), origin="Ilia via /watch")
        watch.add_watch_next(con, thread_id=None, company_isin=r["isin"], what="date", keyword=None, due=until,
                             anchor=("ilia", "telegram"), origin=f"end of /watch entry {eid}")
        return f"Watching {e(r['name'])}" + (f" for \"{e(keyword)}\"" if keyword else "") + f" until {until} (entry #{eid})."
    if cmd in ("/extend", "/close") and len(parts) >= 2 and parts[1].lstrip("#").isdigit():
        eid = int(parts[1].lstrip("#"))
        if not con.execute("SELECT 1 FROM watch_next WHERE id=?", (eid,)).fetchone():
            return f"No entry #{eid}."
        if cmd == "/close":
            con.execute("INSERT INTO watch_next_log (entry_id, time, kind, data) VALUES (?,?,?,?)",
                        (eid, iso(now_utc()), "closed", json.dumps({"by": "Ilia"})))
            return f"Entry #{eid} closed."
        try:
            new = date.fromisoformat(parts[2]).isoformat()
        except (IndexError, ValueError):
            return "Usage: /extend <entry id> YYYY-MM-DD"
        con.execute("INSERT INTO watch_next_log (entry_id, time, kind, data) VALUES (?,?,?,?)",
                    (eid, iso(now_utc()), "extended", json.dumps({"due_date": new, "by": "Ilia"})))
        return f"Entry #{eid} now runs until {new}."
    return ("Commands: /status, /threads, /watch TICKER keyword YYYY-MM-DD, "
            "/extend ID YYYY-MM-DD, /close ID")


def tick(con, log=print):
    watch.setup(con)
    allowed = set(chat_ids())
    st = db.state(con, "telegram_commands")
    offset = st["extra"].get("offset", 0)
    unknown = st["extra"].get("unknown_chats", {})
    try:
        ups = updates(offset)
    except FetchError as err:
        log(f"telegram commands: {err}")
        return
    for u in ups:
        offset = max(offset, u["update_id"] + 1)
        m = u.get("message") or {}
        c = m.get("chat") or {}
        cid = str(c.get("id"))
        if cid not in allowed:
            if c.get("id") is not None:
                unknown[cid] = {"name": c.get("first_name") or c.get("title") or "", "username": c.get("username") or "",
                                "last_seen": iso(now_utc())}
            continue
        if not (m.get("text") or "").startswith("/"):
            continue
        reply = handle(con, m["text"])
        con.commit()
        send(reply, chat=cid)
        log(f"telegram command {m['text'].split()[0]} answered")
    db.save_extra(con, "telegram_commands", {"offset": offset, "unknown_chats": unknown})
    con.commit()
