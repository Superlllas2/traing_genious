"""GDELT bulk files, one week test (Ilia's decision, 1 December 2026). Terms: "available for
unlimited and unrestricted use" with a citation to the GDELT Project and a link
(https://www.gdeltproject.org/about.html).

Every 15 minutes GDELT publishes a Global Knowledge Graph file for English news and one for news
translated from 65 languages. Each collector run reads the newest file of each kind it has not read,
keeps only articles that name a company on the Amsterdam list among the article's organisations,
and stores the link, outlet, language, the article's GDELT time and our first seen time.
The files themselves are not kept. The test stops by itself on TEST_END.

What the week must show (written before the test, docs/backlog.md step 1b): articles naming an
Amsterdam company per day; share of companies with at least one article; and for every stock that
moved more than 5% against the AEX, whether GDELT had an article in the 24 hours before the close
that EODHD and the feeds did not have. Proposed bar: keep GDELT if it adds such an article in at
least 1 of 10 mover cases.
"""
import csv
import io
import re
import sys
import zipfile
from datetime import datetime, timedelta, timezone

from .. import companies
from ..config import iso
from ..db import insert_item
from ..net import FetchError, fetch

NAME = "gdelt"
TEST_END = "2026-12-09"
LISTS = {"en": "https://data.gdeltproject.org/gdeltv2/lastupdate.txt",
         "translation": "https://data.gdeltproject.org/gdeltv2/lastupdate-translation.txt"}
csv.field_size_limit(sys.maxsize)


def due(now_ams, state, con=None):
    return now_ams.date().isoformat() < TEST_END


def gkg_url(listing):
    for line in listing.decode().splitlines():
        parts = line.split()
        if parts and parts[-1].endswith(".gkg.csv.zip"):
            return parts[-1].replace("http://", "https://")
    return None


def org_index(con):
    idx = {}
    for isin, phrase, variant in companies.mention_index(con)["phrases"]:
        idx.setdefault(phrase, (isin, variant))
    return idx


def latest_ts(listing):
    url = gkg_url(listing)
    return re.search(r"/(\d{14})\.", url).group(1) if url else None


def process(ctx, url, idx):
    """Read one GKG file. Returns (new items, rows scanned), or None when the file is not there yet."""
    try:
        status, _, body = fetch(NAME, url, timeout=300)
    except FetchError as e:
        if e.status == 404:
            return None
        raise
    ctx.calls += 1
    ctx.http_status = status
    new = scanned = 0
    with zipfile.ZipFile(io.BytesIO(body)) as z:
        with z.open(z.namelist()[0]) as f:
            for row in csv.reader(io.TextIOWrapper(f, encoding="utf-8", errors="replace"), delimiter="\t"):
                scanned += 1
                if len(row) < 14 or not row[13]:
                    continue
                hits = {}
                for org in row[13].split(";"):
                    key = companies.light(org)
                    if key not in idx:
                        key = companies.norm(org)
                        key = key if key in idx and idx[key][1] == "alias" else None
                    if key and idx[key][0] not in hits:
                        hits[idx[key][0]] = {"org": org, "variant": idx[key][1]}
                if not hits:
                    continue
                title = re.search(r"<PAGE_TITLE>(.*?)</PAGE_TITLE>", row[26] if len(row) > 26 else "")
                lang = re.search(r"srclc:(\w+)", row[25] if len(row) > 25 else "")
                try:
                    pub = iso(datetime.strptime(row[1], "%Y%m%d%H%M%S").replace(tzinfo=timezone.utc))
                except ValueError:
                    pub = None
                for isin, m in hits.items():
                    if insert_item(ctx.con, ctx, f"{row[0]}|{isin}", kind="news",
                                   title=title.group(1)[:300] if title else None, url=row[4],
                                   issuer_raw=row[3], company_isin=isin, match_info=m,
                                   published_raw=row[1], published_utc=pub,
                                   raw={"outlet": row[3], "language": lang.group(1) if lang else "eng"}):
                        new += 1
    return new, scanned


def run(ctx):
    """Catch up file by file from the last one read to the newest listed (at most 4 per kind and run).
    A listed file that is not downloadable yet is tried again on the next run."""
    idx = org_index(ctx.con)
    new = scanned = 0
    for kind, list_url in LISTS.items():
        _, _, listing = fetch(NAME, list_url)
        ctx.calls += 1
        newest = latest_ts(listing)
        if not newest:
            continue
        newest_dt = datetime.strptime(newest, "%Y%m%d%H%M%S")
        last = ctx.extra.get(f"last_{kind}")
        t = datetime.strptime(last, "%Y%m%d%H%M%S") + timedelta(minutes=15) if last else newest_dt - timedelta(hours=2)
        for _ in range(4):
            if t > newest_dt:
                break
            ts = t.strftime("%Y%m%d%H%M%S")
            suffix = ".gkg.csv.zip" if kind == "en" else ".translation.gkg.csv.zip"
            res = process(ctx, f"https://data.gdeltproject.org/gdeltv2/{ts}{suffix}", idx)
            if res is None:
                if newest_dt - t > timedelta(hours=3):
                    # still missing after 3 hours: count it as lost and move on
                    ctx.extra.setdefault("missing", []).append(f"{kind} {ts}")
                    ctx.extra[f"last_{kind}"] = ts
                    t += timedelta(minutes=15)
                    continue
                break
            new += res[0]
            scanned += res[1]
            ctx.extra[f"last_{kind}"] = ts
            t += timedelta(minutes=15)
    ctx.note = f"rows scanned {scanned}"
    return new
