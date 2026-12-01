"""News site feeds (RSS or Atom). Only feeds switched on in engine/feeds.csv are read, and only
after their terms were checked (docs/data_sources.md). Stored: headline, a short summary, link,
the feed's time and our first seen time. Article pages are never fetched."""
import csv
import email.utils
import hashlib
import re
import xml.etree.ElementTree as ET
from pathlib import Path

from .. import companies
from ..config import iso
from ..db import insert_item
from ..net import FetchError, fetch
from . import interval_due

NAME = "rss"
FEEDS = Path(__file__).resolve().parent.parent / "feeds.csv"
ATOM = "{http://www.w3.org/2005/Atom}"


def feeds():
    with FEEDS.open() as f:
        return [r for r in csv.DictReader(f) if r["enabled"].strip() == "1"]


def due(now_ams, state, con=None):
    return interval_due(now_ams, state, day_minutes=30, night_minutes=120)


def to_utc(text):
    if not text:
        return None
    try:
        return iso(email.utils.parsedate_to_datetime(text))
    except (TypeError, ValueError):
        try:
            from datetime import datetime
            return iso(datetime.fromisoformat(text.replace("Z", "+00:00")))
        except ValueError:
            return None


def clean(text, limit=400):
    t = re.sub(r"<[^>]+>", " ", text or "")
    return re.sub(r"\s+", " ", t).strip()[:limit]


def entries(root):
    for it in root.iter("item"):
        yield (it.findtext("title"), it.findtext("link"), it.findtext("description"),
               it.findtext("pubDate"), it.findtext("guid"))
    for it in root.iter(ATOM + "entry"):
        link = it.find(ATOM + "link")
        yield (it.findtext(ATOM + "title"), link.get("href") if link is not None else None,
               it.findtext(ATOM + "summary"), it.findtext(ATOM + "updated") or it.findtext(ATOM + "published"),
               it.findtext(ATOM + "id"))


def run(ctx):
    new = 0
    failed = []
    for f in feeds():
        try:
            status, _, body = fetch("rss_" + f["name"], f["url"])
        except FetchError as e:
            failed.append(f"{f['name']} {e}")
            continue
        ctx.calls += 1
        ctx.http_status = status
        for title, link, summary, pub, guid in entries(ET.fromstring(body)):
            if not link:
                continue
            title, summary = clean(title, 300), clean(summary)
            found = companies.mentions(ctx.con, f"{title} {summary}")
            sid = f"{f['name']}|" + (guid or hashlib.sha1(link.encode()).hexdigest())
            if insert_item(ctx.con, ctx, sid, kind="news", title=title, url=link, issuer_raw=f["name"],
                           company_isin=found[0]["isin"] if found else None,
                           match_info={"mentions": found} if found else None,
                           published_raw=pub, published_utc=to_utc(pub),
                           raw={"feed": f["name"], "language": f["language"], "summary": summary}):
                new += 1
    if failed and len(failed) == len(feeds()):
        raise FetchError(0, "; ".join(failed)[:300])
    ctx.note = f"feeds {len(feeds())}" + (f", failed: {'; '.join(failed)}" if failed else "")
    return new
