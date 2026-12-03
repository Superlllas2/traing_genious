"""AFM registers (www.afm.nl). Free XML exports; the AFM must be credited as source.

Three readers share this module:
* afm_mar19   managers' transactions (MAR 19). No publication time; transaction date only.
              New notices get their detail page (type, price, volume) fetched, a few per run.
* afm_wft     directors and supervisory board register (Wft 5:48), large caps included.
              Obligation date only; positions before and after, value per share.
* afm_inside  inside information press releases: the issuer's publication time and the
              AFM release time.

`DateFrom=dd-mm-yyyy` filters on the transaction, obligation or publication date. A 60 day
window catches late filings; the first run and a weekly run (Sunday night) take the full export.
"""
import gzip
import html
import re
import time
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta

from .. import companies
from ..config import AFM_DETAIL_PAUSE, AFM_DETAIL_PER_RUN, AFM_RAW, AFM_WINDOW_DAYS, AMS, iso
from ..db import insert_item
from ..net import fetch
from . import interval_due

EXPORT = "https://www.afm.nl/export.aspx?type={type}&format=xml"
DETAIL = ("https://www.afm.nl/nl-nl/sector/registers/meldingenregisters/"
          "transacties-leidinggevenden-mar19-/details?id=")
INSIDE_DETAIL = ("https://www.afm.nl/nl-nl/sector/registers/meldingenregisters/"
                 "openbaarmaking-voorwetenschap/details?id=")  # one page per press release, keyed by formid
TYPES = {
    "afm_mar19": "0ee836dc-5520-459d-bcf4-a4a689de6614",
    "afm_wft": "1b934036-12ad-4950-9773-31361d5adbd9",
    "afm_inside": "fb94a1d1-ee14-4103-b6ca-02ad6ec9d8b6",
}


def element_dict(e):
    kids = list(e)
    if not kids:
        return (e.text or "").strip()
    out = {}
    for k in kids:
        out.setdefault(k.tag, []).append(element_dict(k))
    return {k: v[0] if len(v) == 1 else v for k, v in out.items()}


def due(now_ams, state, con=None):
    return interval_due(now_ams, state, day_minutes=30, night_minutes=120)


def full_export_due(now_ams, ctx):
    if ctx.backfill:
        return True
    last_full = ctx.extra.get("last_full")
    if now_ams.weekday() == 6 and now_ams.hour < 6:
        return not last_full or (now_ams - datetime.fromisoformat(last_full)).days >= 6
    return False


def export(ctx, now_ams):
    url = EXPORT.format(type=TYPES[ctx.source])
    full = full_export_due(now_ams, ctx)
    if not full:
        url += "&DateFrom=" + (now_ams - timedelta(days=AFM_WINDOW_DAYS)).strftime("%d-%m-%Y")
    status, _, body = fetch("afm", url, min_interval=2.0, timeout=300)
    ctx.calls += 1
    ctx.http_status = status
    if full:
        ctx.extra["last_full"] = now_ams.isoformat(timespec="seconds")
    ctx.note = "full export" if full else f"window {AFM_WINDOW_DAYS} days"
    return ET.fromstring(body).findall("vermelding")


def local_to_utc(text, fmt):
    try:
        return iso(datetime.strptime(text, fmt).replace(tzinfo=AMS))
    except (TypeError, ValueError):
        return None


# ---------- MAR 19 ----------

def num(s):
    s = (s or "").strip().replace(".", "").replace(",", ".")
    try:
        return float(s)
    except ValueError:
        return None


def parse_rows(page):
    """(table_kind, row_no, fields). First table: transactions; second: aggregated information.
    Fields follow the header order (the AFM site shifts the mobile labels in the second table)."""
    out = []
    for t_no, t in enumerate(re.findall(r"<table.*?</table>", page, flags=re.S)[:2]):
        kind = "transaction" if t_no == 0 else "aggregate"
        heads = [html.unescape(re.sub(r"<[^>]+>", "", h)).strip()
                 for h in re.findall(r"<th[^>]*>(.*?)</th>", t, flags=re.S)]
        body = re.sub(r"<thead>.*?</thead>", "", t, flags=re.S)
        for r_no, row in enumerate(re.findall(r"<tr>(.*?)</tr>", body, flags=re.S)):
            cells = re.findall(r"<td[^>]*>(.*?)</td>", row, flags=re.S)
            vals = [html.unescape(re.sub(r"<span class=\"cc-mobile-title\">.*?</span>|<[^>]+>", "", c, flags=re.S)).strip()
                    for c in cells]
            if vals:
                out.append((kind, r_no, dict(zip(heads, vals))))
    return out


def fetch_details(ctx, limit):
    todo = [r["source_id"] for r in ctx.con.execute(
        """SELECT i.source_id FROM items i WHERE i.source='afm_mar19' AND i.backfill=0
           AND NOT EXISTS (SELECT 1 FROM mar19_rows r WHERE r.meldingid=i.source_id)
           AND COALESCE(json_extract(i.raw_json,'$._detail_tries'),0) < 3
           ORDER BY i.first_seen DESC, i.source_id DESC LIMIT ?""", (limit,))]
    AFM_RAW.mkdir(parents=True, exist_ok=True)
    done = 0
    for mid in todo:
        status, _, body = fetch("afm", DETAIL + mid, min_interval=AFM_DETAIL_PAUSE)
        ctx.calls += 1
        rows = parse_rows(body.decode("utf-8", "replace")) if status == 200 else []
        if rows:
            (AFM_RAW / f"{mid}.html.gz").write_bytes(gzip.compress(body))
            for kind, r_no, d in rows:
                ctx.con.execute("INSERT OR REPLACE INTO mar19_rows VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
                                (mid, kind, r_no, d.get("Type instrument"), d.get("ISIN"), d.get("Aard transactie"),
                                 d.get("Soort transactie"), d.get("Aandelenoptie programma"), d.get("Plaats van handel"),
                                 num(d.get("Prijs")), num(d.get("Aantal")), d.get("Eenheid")))
            done += 1
        else:
            # a page without a table is retried on later runs, at most 3 times
            ctx.con.execute("""UPDATE items SET raw_json=json_set(raw_json,'$._detail_tries',
                               COALESCE(json_extract(raw_json,'$._detail_tries'),0)+1)
                               WHERE source='afm_mar19' AND source_id=?""", (mid,))
        time.sleep(0)
    return done


def run_mar19(ctx, now_ams):
    new = 0
    for v in export(ctx, now_ams):
        d = element_dict(v)
        isin = companies.by_lei(ctx.con, d.get("lei")) or companies.by_name(ctx.con, d.get("uitgevendeinstelling"))
        if insert_item(ctx.con, ctx, d.get("meldingid"), kind="mar19",
                       title=f"{d.get('meldingsplichtige')} ({d.get('functie')})",
                       url=DETAIL + d.get("meldingid", ""), issuer_raw=d.get("uitgevendeinstelling"),
                       company_isin=isin, published_raw=d.get("transactiedatum"), published_utc=None, raw=d):
            new += 1
    details = fetch_details(ctx, AFM_DETAIL_PER_RUN)
    ctx.note += f", detail pages {details}"
    return new


def run_wft(ctx, now_ams):
    new = 0
    for v in export(ctx, now_ams):
        d = element_dict(v)
        isin = companies.by_name(ctx.con, d.get("UitgevendeInstelling"))
        if insert_item(ctx.con, ctx, d.get("meldingid"), kind="wft",
                       title=d.get("Meldingsplichtige"), issuer_raw=d.get("UitgevendeInstelling"),
                       company_isin=isin, published_raw=d.get("DatumMeldingsplicht"), published_utc=None, raw=d):
            new += 1
    return new


def run_inside(ctx, now_ams):
    new = 0
    fmt = "%m/%d/%Y %I:%M:%S %p"
    for v in export(ctx, now_ams):
        d = element_dict(v)
        isin = companies.by_name(ctx.con, d.get("statutairenaam"))
        if insert_item(ctx.con, ctx, d.get("formid"), kind="inside", title=d.get("titel"),
                       url=INSIDE_DETAIL + d["formid"] if d.get("formid") else None,
                       issuer_raw=d.get("statutairenaam"), company_isin=isin,
                       published_raw=d.get("publicationdate"),
                       published_utc=local_to_utc(d.get("publicationdate"), fmt), raw=d):
            new += 1
    return new


RUNNERS = {"afm_mar19": run_mar19, "afm_wft": run_wft, "afm_inside": run_inside}


def run(ctx):
    now_ams = datetime.fromisoformat(ctx.seen).astimezone(AMS)
    return RUNNERS[ctx.source](ctx, now_ams)
