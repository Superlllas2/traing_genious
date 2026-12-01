"""On demand web search for one thread (Tavily free tier test; Ilia accepted the terms risk on
1 December 2026: the terms license "internal business purposes" and bar "AI Functionality or Outputs"
in "financial investment decisions", section 6.4, scope unclear; Tavily keeps the queries).

    python3 -m engine.research "<query>" --thread <thread id> [--company <ticker>] [--days 14]

Budget (app's choice): at most 30 searches a day and 10 per thread. Results are stored as items
(source 'tavily': title, link, publisher date, first 300 characters of the snippet) with the thread
id, so the test can measure whether a search added a sourced fact our own sources did not have.
"""
import argparse
import json
import sys
from datetime import datetime

from . import db
from .companies import by_ticker
from .config import AMS, iso, load_env, now_utc
from .net import fetch

DAILY_CAP = 30
THREAD_CAP = 10


class Ctx:
    def __init__(self, con, prev_poll):
        self.con, self.source, self.seen, self.prev_poll, self.backfill = con, "tavily", iso(now_utc()), prev_poll, False


def search(query, thread, company=None, days=14):
    con = db.connect()
    today = now_utc().astimezone(AMS).date().isoformat()
    used_today = con.execute("SELECT COUNT(*) FROM runs WHERE source='tavily' AND substr(started,1,10)=?", (today,)).fetchone()[0]
    used_thread = con.execute("SELECT COUNT(*) FROM runs WHERE source='tavily' AND note LIKE ?", (f"thread {thread}|%",)).fetchone()[0]
    if used_today >= DAILY_CAP or used_thread >= THREAD_CAP:
        return None, f"budget reached (today {used_today}/{DAILY_CAP}, thread {used_thread}/{THREAD_CAP})"
    isin = by_ticker(con, company) if company else None
    started = iso(now_utc())
    body = json.dumps({"query": query, "max_results": 8, "search_depth": "basic", "topic": "news", "days": days}).encode()
    status, _, raw = fetch("tavily", "https://api.tavily.com/search", data=body,
                           headers={"Content-Type": "application/json", "Authorization": "Bearer " + load_env()["TAVILY_API_KEY"]})
    data = json.loads(raw)
    last = con.execute("SELECT MAX(started) FROM runs WHERE source='tavily'").fetchone()[0]
    ctx = Ctx(con, last)
    new = 0
    for r in data.get("results", []):
        if db.insert_item(con, ctx, f"{thread}|{r['url']}", kind="search", title=r.get("title"), url=r.get("url"),
                          company_isin=isin, match_info={"thread": thread, "query": query, "score": r.get("score")},
                          published_raw=r.get("published_date"), published_utc=None,
                          raw={"snippet": (r.get("content") or "")[:300], "thread": thread, "query": query}):
            new += 1
    db.log_run(con, "tavily", started, True, status, new, 1, 1, f"thread {thread}|{query[:150]}")
    con.commit()
    return data.get("results", []), f"{new} new results"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("query")
    ap.add_argument("--thread", required=True)
    ap.add_argument("--company")
    ap.add_argument("--days", type=int, default=14)
    a = ap.parse_args()
    results, note = search(a.query, a.thread, a.company, a.days)
    print(note)
    for r in results or []:
        print((r.get("published_date") or "")[:16], "|", r["url"].split("/")[2], "|", r["title"][:90])


if __name__ == "__main__":
    main()
