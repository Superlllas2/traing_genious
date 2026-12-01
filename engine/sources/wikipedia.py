"""Wikipedia page views per company and day (Dutch and English Wikipedia), a rough and free
attention gauge, mostly useful for large companies (Ilia's decision, 1 December 2026).

Articles are found through the Wikidata search API by ISIN (property P946), refreshed weekly
(the Wikidata query service refuses apps without contact details in the User Agent). Page views come
from the Wikimedia REST API, once a day for the last 7 days (values for past days may be
corrected; the first value seen is kept as first_seen, the latest value is stored).
"""
import json
import urllib.parse
from datetime import datetime, timedelta

from ..config import AMS, iso
from ..net import FetchError, fetch

NAME = "wikipedia"
API = "https://www.wikidata.org/w/api.php"
VIEWS = ("https://wikimedia.org/api/rest_v1/metrics/pageviews/per-article/{project}/all-access/user/"
         "{title}/daily/{start}/{end}")


ENABLED = False  # Wikimedia rate limits clients without contact details in the User Agent (HTTP 429,
                 # 2 December 2026). Off until Ilia decides which contact to give (never his private email).


def due(now_ams, state, con=None):
    if not ENABLED:
        return False
    if now_ams.hour < 6:
        return False
    last = state.get("last_success")
    return not last or datetime.fromisoformat(last).astimezone(AMS).date() < now_ams.date()


def titles(ctx, now_ams):
    t = ctx.extra.get("titles")
    refreshed = ctx.extra.get("titles_refreshed")
    if t and refreshed and (now_ams - datetime.fromisoformat(refreshed)).days < 7:
        return t
    isins = [r["isin"] for r in ctx.con.execute("SELECT isin FROM companies WHERE isin NOT LIKE 'EODHD:%'")]
    qids = {}
    for isin in isins:
        url = API + "?" + urllib.parse.urlencode({"action": "query", "list": "search", "format": "json",
                                                  "srsearch": f"haswbstatement:P946={isin}", "srlimit": 1})
        _, _, body = fetch("wikidata", url)
        ctx.calls += 1
        hits = json.loads(body)["query"]["search"]
        if hits:
            qids[hits[0]["title"]] = isin
    t = {}
    ids = list(qids)
    for k in range(0, len(ids), 50):
        url = API + "?" + urllib.parse.urlencode({"action": "wbgetentities", "ids": "|".join(ids[k:k + 50]),
                                                  "props": "sitelinks", "sitefilter": "nlwiki|enwiki", "format": "json"})
        _, _, body = fetch("wikidata", url)
        ctx.calls += 1
        for qid, ent in json.loads(body)["entities"].items():
            links = ent.get("sitelinks") or {}
            entry = {lang: links[f"{lang}wiki"]["title"] for lang in ("nl", "en") if f"{lang}wiki" in links}
            if entry:
                t[qids[qid]] = entry
    ctx.extra["titles"] = t
    ctx.extra["titles_refreshed"] = now_ams.isoformat(timespec="seconds")
    return t


def run(ctx):
    now_ams = datetime.fromisoformat(ctx.seen).astimezone(AMS)
    end = (now_ams - timedelta(days=1)).strftime("%Y%m%d")
    start = (now_ams - timedelta(days=7)).strftime("%Y%m%d")
    stored = 0
    missing = 0
    for isin, langs in titles(ctx, now_ams).items():
        for lang, title in langs.items():
            url = VIEWS.format(project=f"{lang}.wikipedia", title=urllib.parse.quote(title, safe=""),
                               start=start, end=end)
            try:
                _, _, body = fetch("wikimedia", url)
            except FetchError as e:
                if e.status == 404:
                    missing += 1
                    continue
                raise
            ctx.calls += 1
            for it in json.loads(body).get("items", []):
                day = datetime.strptime(it["timestamp"][:8], "%Y%m%d").date().isoformat()
                ctx.con.execute("""INSERT INTO attention_daily (company_isin, day, source, metric, value, first_seen)
                                   VALUES (?,?,?,?,?,?) ON CONFLICT(company_isin, day, source, metric)
                                   DO UPDATE SET value=excluded.value""",
                                (isin, day, f"wikipedia_{lang}", "views", it["views"], ctx.seen))
                stored += 1
    ctx.note = f"articles {sum(len(v) for v in ctx.extra.get('titles', {}).values())}, no data {missing}"
    return stored
