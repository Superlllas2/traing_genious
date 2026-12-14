"""One off: void the watch items made from old AFM press releases that the AFM re-registered under new ids.

The weekly full AFM export of Sunday 13 December 2026 (00:30 UTC) stored 16,160 press releases from 2021 to
2024 as new items. They made 117 watch items in that run. This adds a 'void' event to each of them and closes
their follow-up entries. Append only: nothing is edited or deleted.

Usage: python3 scripts/void_afm_reissue.py [--db PATH] [--apply]   (without --apply: only counts)
"""
import sqlite3
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from engine import watch  # noqa: E402
from engine.config import DB_PATH  # noqa: E402

REASON = ("made from an old AFM press release (published 2021 to 2024) that the AFM re-registered under a new id; "
          "picked up by the weekly full export of 13 December 2026")

db = Path(sys.argv[sys.argv.index("--db") + 1]) if "--db" in sys.argv else DB_PATH
con = sqlite3.connect(db)
con.row_factory = sqlite3.Row
rows = con.execute("""SELECT w.id FROM watch_items w JOIN items i ON i.source=w.item_source AND i.source_id=w.item_id
    WHERE i.source='afm_inside' AND i.first_seen LIKE '2026-12-13T00:30%'
    AND julianday(i.first_seen) - julianday(i.published_utc) > 7""").fetchall()
ids = [r["id"] for r in rows if r["id"] not in watch.voided(con)]
print(f"{len(ids)} watch items to void")
if "--apply" in sys.argv:
    for wid in ids:
        watch.void(con, wid, REASON)
    con.commit()
    open_left = [e for e in watch.open_entries(con) if e["thread_id"] in set(ids)]
    print(f"voided {len(ids)}; open entries left on them: {len(open_left)}")
