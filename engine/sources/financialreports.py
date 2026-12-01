"""FinancialReports filings for companies registered in NL.

Budget: 500 free credits a month, hard stop at 400 (CLAUDE.md). The free AFM registers carry
the 30 minute timing, so this source is paced: the day's allowance is the credits left this
month divided by the days left, and it polls about every 90 minutes by day.
A list call costs 1 credit; a missing X-Credits-Charged header is counted as 1.
"""
import calendar
import json
import urllib.parse

from .. import companies
from ..config import FR_MAX_PAGES, FR_MAX_PAGES_FIRST_RUN, FR_MONTHLY_CREDIT_STOP, load_env
from ..db import insert_item, known
from ..net import fetch
from . import interval_due

NAME = "financialreports"
URL = "https://api.financialreports.eu/filings/"


def credits_used(con, now_ams, day_only=False):
    month = now_ams.strftime("%Y-%m")
    if day_only:
        q = "SELECT COALESCE(SUM(credits),0) FROM runs WHERE source=? AND substr(started,1,10)=?"
        return con.execute(q, (NAME, now_ams.date().isoformat())).fetchone()[0]
    q = "SELECT COALESCE(SUM(credits),0) FROM runs WHERE source=? AND substr(started,1,7)=?"
    return con.execute(q, (NAME, month)).fetchone()[0]


def allowance_left_today(con, now_ams):
    used_month = credits_used(con, now_ams)
    left_month = FR_MONTHLY_CREDIT_STOP - used_month
    days_left = calendar.monthrange(now_ams.year, now_ams.month)[1] - now_ams.day + 1
    per_day = left_month / days_left
    return min(left_month, per_day - credits_used(con, now_ams, day_only=True))


def due(now_ams, state, con=None):
    if not interval_due(now_ams, state, day_minutes=90, night_minutes=360):
        return False
    return con is None or allowance_left_today(con, now_ams) >= 1


def run(ctx):
    key = load_env()["FR_API_KEY"]
    max_pages = FR_MAX_PAGES_FIRST_RUN if ctx.backfill else FR_MAX_PAGES
    new = 0
    page = 1
    while page <= max_pages:
        q = urllib.parse.urlencode({"countries": "NL", "page_size": 100, "page": page})
        status, headers, body = fetch(NAME, f"{URL}?{q}", headers={"x-api-key": key})
        ctx.calls += 1
        ctx.http_status = status
        charged = headers.get("X-Credits-Charged") or headers.get("x-credits-charged")
        ctx.credits += int(charged) if charged and str(charged).isdigit() else 1
        data = json.loads(body)
        hit_known = False
        for f in data.get("results", []):
            if known(ctx.con, NAME, f["id"]):
                hit_known = True
                continue
            comp = f.get("company") or {}
            isin = next((i for i in comp.get("isins") or [] if companies.isin_known(ctx.con, i)), None)
            if isin:
                companies.set_lei(ctx.con, isin, comp.get("lei"))
            elif comp.get("lei"):
                isin = companies.by_lei(ctx.con, comp.get("lei"))
            ft = f.get("filing_type") or {}
            if insert_item(ctx.con, ctx, f["id"], kind=ft.get("code"), title=f.get("title"),
                           url=f.get("viewer_url") or f.get("document_url"), issuer_raw=comp.get("name"),
                           company_isin=isin, published_raw=f.get("release_datetime"),
                           published_utc=f.get("release_datetime"), raw=f):
                new += 1
        if hit_known or not data.get("next"):
            break
        page += 1
    ctx.note = f"pages {min(page, max_pages)}"
    return new
