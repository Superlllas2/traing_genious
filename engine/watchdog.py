"""Silent watchdog: alerts once when no collector run finished in the last 90 minutes, and once
when runs are back. Cron runs it every 30 minutes. It cannot help when the whole Spark is down."""
from datetime import datetime

from . import db
from .config import WATCHDOG_MINUTES, iso, now_utc
from .notify import send


def main():
    con = db.connect()
    last = con.execute("SELECT MAX(finished) FROM runs WHERE source='collector' AND ok=1").fetchone()[0]
    st = db.state(con, "watchdog")
    late = last is None or (now_utc() - datetime.fromisoformat(last)).total_seconds() > WATCHDOG_MINUTES * 60
    if late and not st["alerted"]:
        ok, _ = send(f"<b>Data collection seems to have stopped</b>\nNo successful run since {last or 'ever'} (UTC). "
                     "Check the Spark, or ask Claude to look at data/source_test.log.")
        con.execute("UPDATE source_state SET alerted=1, last_attempt=? WHERE source='watchdog'", (iso(now_utc()),))
    elif not late and st["alerted"]:
        send("<b>Data collection runs again</b>\nThe watchdog sees new runs. Nothing for you to do.")
        con.execute("UPDATE source_state SET alerted=0, last_attempt=? WHERE source='watchdog'", (iso(now_utc()),))
    con.commit()


if __name__ == "__main__":
    main()
