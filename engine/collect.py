"""The collector. Cron runs it every 15 minutes; each source decides itself if it is due.

    python3 -m engine.collect            normal run
    python3 -m engine.collect --force S  run source S now, due or not (for tests)

* A lock file stops two runs overlapping.
* One failing source never stops the others.
* Alerts go out on a change only: a source failing twice in a row, and one message when it
  works again. A crash of the collector itself also alerts. No routine "still alive" message
  (Ilia's choice, 1 December 2026); engine.watchdog warns when runs stop.
* Every run writes a row to the runs table and a line to data/source_test.log. Keys never appear.
"""
import fcntl
import sqlite3
import sys
import traceback
from datetime import datetime

from . import companies, db
from .config import AMS, DATA, LOCK_PATH, LOG_PATH, iso, now_utc
from .net import Blocked, FetchError, scrub
from .notify import send
from .sources import afm, eodhd_news, eodhd_prices, financialreports, gdelt, gnews, marketaux, rss, wikipedia

# (source name, module). Order: free official sources first, paced paid source last.
SOURCES = [
    ("afm_inside", afm),
    ("afm_mar19", afm),
    ("afm_wft", afm),
    ("eodhd_prices", eodhd_prices),
    ("marketaux", marketaux),
    ("eodhd_news", eodhd_news),
    ("financialreports", financialreports),
    ("rss", rss),
    ("wikipedia", wikipedia),
    ("gnews", gnews),
    ("gdelt", gdelt),
    ("price_history", __import__("engine.history", fromlist=["x"])),
]

READABLE = {
    "afm_inside": "the AFM register of company announcements",
    "afm_mar19": "the AFM register of managers' share deals",
    "afm_wft": "the AFM register of board members' shareholdings",
    "eodhd_prices": "EODHD share prices",
    "marketaux": "Marketaux news",
    "eodhd_news": "EODHD news",
    "financialreports": "FinancialReports filings",
    "rss": "the news site feeds",
    "gnews": "Google News",
    "wikipedia": "Wikipedia page views",
    "gdelt": "the GDELT news files",
    "price_history": "the weekly price history refresh",
}


class Ctx:
    def __init__(self, con, source, seen, prev_poll, backfill, extra):
        self.con, self.source, self.seen, self.prev_poll, self.backfill = con, source, seen, prev_poll, backfill
        self.extra = extra
        self.calls = self.credits = 0
        self.http_status = None
        self.note = ""


def log(line):
    text = f"{iso(now_utc())} {scrub(line)}"
    with LOG_PATH.open("a") as f:
        f.write(text + "\n")
    print(text, flush=True)


def alert(con, kind, text):
    ok, err = send(text)
    con.execute("INSERT INTO alerts (sent, kind, text, delivered) VALUES (?,?,?,?)",
                (iso(now_utc()), kind, text, 1 if ok else 0))
    log(f"alert {kind} {'sent' if ok else 'NOT sent ' + err}")


def migrate_afm_backfill(con):
    """Move the MAR 19 notices downloaded on 1 December 2026 (data/afm.db) into tg.db once."""
    st = db.state(con, "migrate_afm")
    old = DATA / "afm.db"
    if st["backfill_done"] or not old.exists():
        return
    src = sqlite3.connect(old)
    src.row_factory = sqlite3.Row
    n = 0
    for r in src.execute("SELECT * FROM mar19_notices"):
        raw = dict(r)
        isin = companies.by_lei(con, r["lei"]) or companies.by_name(con, r["issuer"])
        cur = con.execute("""INSERT OR IGNORE INTO items (source, source_id, kind, title, url, issuer_raw, company_isin,
                published_raw, published_utc, first_seen, prev_poll, backfill, raw_json)
                VALUES ('afm_mar19',?,?,?,?,?,?,?,NULL,?,NULL,1,json(?))""",
                (r["meldingid"], "mar19", f"{r['person']} ({r['role']})", afm.DETAIL + r["meldingid"], r["issuer"],
                 isin, r["transaction_date"], r["first_seen"], __import__("json").dumps(raw, ensure_ascii=False)))
        n += cur.rowcount
    rows = src.execute("SELECT * FROM mar19_rows").fetchall()
    con.executemany("INSERT OR IGNORE INTO mar19_rows VALUES (?,?,?,?,?,?,?,?,?,?,?,?)", [tuple(r) for r in rows])
    con.execute("UPDATE source_state SET backfill_done=1 WHERE source='migrate_afm'")
    mar = db.state(con, "afm_mar19")
    if not mar["backfill_done"]:
        con.execute("UPDATE source_state SET backfill_done=1, last_success=? WHERE source='afm_mar19'",
                    ("2026-12-01T14:49:37+00:00",))
    con.commit()
    log(f"migrated {n} MAR 19 notices and {len(rows)} detail rows from data/afm.db")


def refresh_companies(con, now_ams):
    st = db.state(con, "companies")
    last = st.get("last_success")
    if last and datetime.fromisoformat(last).astimezone(AMS).date() == now_ams.date():
        return
    started = iso(now_utc())
    try:
        n = companies.refresh(con)
        companies.rematch(con)
        con.execute("UPDATE source_state SET last_attempt=?, last_success=?, failures=0 WHERE source='companies'",
                    (started, started))
        db.log_run(con, "companies", started, True, new_items=0, calls=1, note=f"{n} companies")
        log(f"companies refreshed: {n}")
    except FetchError as e:
        con.execute("UPDATE source_state SET last_attempt=? WHERE source='companies'", (started,))
        db.log_run(con, "companies", started, False, http_status=e.status, error=str(e))
        log(f"companies refresh failed: {e}")
    con.commit()


def run_source(con, name, module, now_ams, force=False):
    st = db.state(con, name)
    due = module.due(now_ams, st, con)
    if not (due or force):
        return None
    started = iso(now_utc())
    con.execute("UPDATE source_state SET last_attempt=? WHERE source=?", (started, name))
    con.commit()
    ctx = Ctx(con, name, started, st.get("last_success"), not st["backfill_done"], st["extra"])
    try:
        new = module.run(ctx)
        db.save_extra(con, name, ctx.extra)
        con.execute("UPDATE source_state SET last_success=?, failures=0, backfill_done=1 WHERE source=?",
                    (started, name))
        db.log_run(con, name, started, True, ctx.http_status, new, ctx.calls, ctx.credits,
                   ("backfill, " if ctx.backfill else "") + ctx.note)
        con.commit()
        log(f"{name} ok new={new} http={ctx.http_status} calls={ctx.calls} credits={ctx.credits} {ctx.note}")
        if st["alerted"]:
            con.execute("UPDATE source_state SET alerted=0 WHERE source=?", (name,))
            alert(con, "recovered", f"<b>Data collection works again</b>\n{READABLE.get(name, name).capitalize()} answers again. Nothing for you to do.")
        return new
    except Exception as e:
        con.rollback()
        status = getattr(e, "status", None)
        msg = scrub(str(e) if isinstance(e, FetchError) else f"{type(e).__name__}: {e}")
        failures = st["failures"] + 1
        db.save_extra(con, name, ctx.extra)
        con.execute("UPDATE source_state SET failures=? WHERE source=?", (failures, name))
        db.log_run(con, name, started, False, status, 0, ctx.calls, ctx.credits, ctx.note, msg[:500])
        con.commit()
        log(f"{name} FAILED ({failures} in a row) {msg}")
        if isinstance(e, Blocked) and not st["alerted"]:
            con.execute("UPDATE source_state SET alerted=1 WHERE source=?", (name,))
            alert(con, "blocked", f"<b>A source refused the app</b>\n{msg[:200]}\nThe app does not try to get around it. "
                                  "It tries again in 24 hours. You get a message when it works again.")
        elif failures >= 2 and not st["alerted"]:
            con.execute("UPDATE source_state SET alerted=1 WHERE source=?", (name,))
            alert(con, "source_failing",
                  f"<b>Data collection problem</b>\nThe app could not read {READABLE.get(name, name)} twice in a row "
                  f"(error: {msg[:120]}).\nThe other sources keep running. You get a message when it works again.")
        con.commit()
        return None


def check_credits(con, now_ams):
    used = financialreports.credits_used(con, now_ams)
    st = db.state(con, "fr_credits")
    month = now_ams.strftime("%Y-%m")
    if used > 400 and st["extra"].get("alerted_month") != month:
        db.save_extra(con, "fr_credits", {"alerted_month": month})
        alert(con, "credits", f"<b>FinancialReports credit limit</b>\n{used} of the 500 free credits used this month. "
                              "The app has stopped asking for more until next month.")
        con.commit()


def main():
    DATA.mkdir(exist_ok=True)
    force = sys.argv[sys.argv.index("--force") + 1] if "--force" in sys.argv else None
    lock = open(LOCK_PATH, "w")
    try:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        log("another run is still busy, skipping")
        return
    con = db.connect()
    started = iso(now_utc())
    try:
        now_ams = now_utc().astimezone(AMS)
        refresh_companies(con, now_ams)
        migrate_afm_backfill(con)
        ran = []
        for name, module in SOURCES:
            if force and force not in (name, "all"):
                continue
            if run_source(con, name, module, now_ams, force=bool(force)) is not None:
                ran.append(name)
        check_credits(con, now_ams)
        for label, step in (("watch", "watch"), ("commands", "commands"), ("digest", "digest")):
            try:
                mod = __import__(f"engine.{step}", fromlist=["x"])
                (mod.due_digests(con, now_ams, log=log) if step == "digest" else mod.tick(con, log=log))
                con.commit()
            except Exception as e:
                con.rollback()
                log(f"{label} FAILED " + scrub(f"{type(e).__name__}: {e}"))
        db.log_run(con, "collector", started, True, note="ran: " + (", ".join(ran) or "nothing due"))
        st = db.state(con, "collector")
        con.execute("UPDATE source_state SET last_success=?, failures=0 WHERE source='collector'", (started,))
        if st["alerted"]:
            con.execute("UPDATE source_state SET alerted=0 WHERE source='collector'")
            alert(con, "recovered", "<b>Data collection works again</b>\nThe collector runs normally again.")
        con.commit()
    except Exception as e:
        msg = scrub("".join(traceback.format_exception_only(type(e), e)).strip())
        log("collector CRASHED " + msg + "\n" + scrub(traceback.format_exc()))
        try:
            con.rollback()
            db.log_run(con, "collector", started, False, error=msg[:500])
            st = db.state(con, "collector")
            if not st["alerted"]:
                con.execute("UPDATE source_state SET alerted=1 WHERE source='collector'")
                alert(con, "crash", f"<b>Data collection stopped with an error</b>\n{msg[:300]}\n"
                                    "It will try again in 15 minutes. You get a message when it works again.")
            con.commit()
        except Exception:
            pass
        raise
    finally:
        con.close()
        fcntl.flock(lock, fcntl.LOCK_UN)
        lock.close()


if __name__ == "__main__":
    main()
