"""Shared pattern rules, used by the live watch items (engine/watch.py) and the test on past data
(engine/backtest.py), so both always apply the same "live rules".

Pattern A filters (docs/decisions.md, "Pattern A filters", the app's choices, not from a paper):
  a purchase ("Koop") of a share of a company on the Amsterdam list (by ISIN, or by the issuer's LEI when
  the ISIN in the notice is mistyped or old); price above 0, in EUR, on a trading venue (not OTC);
  value of the notice at least EUR 10,000; role looks like a director, top manager or a related party;
  not a share plan group (3 or more persons, same issuer, same transaction date, same price);
  average price within 5% of that day's trading range.
"""
import json
import re
from collections import defaultdict
from datetime import date, datetime

ROLE = re.compile(r"ceo|cfo|chief|bestuur|director|directeur|board|commissaris|supervisory|executive|"
                  r"management|voorzitter|chair|president|raad van", re.I)
MIN_VALUE_EUR = 10_000


def tdate(raw):
    td = raw.get("transaction_date") or raw.get("transactiedatum") or ""
    try:
        return date.fromisoformat(td) if "-" in td[:5] else datetime.strptime(td.split(" ")[0], "%m/%d/%Y").date()
    except ValueError:
        return None


def pattern_a(con, where="1=1", params=()):
    """Return MAR 19 notices passing every pattern A filter, as dicts with isin, ticker, meldingid,
    transaction date, person, role, value, average price. `where` filters the items table (alias i).

    A notice with an empty role (most notices before 2020 have none in the AFM register) fails the role
    filter. The test on past data counts those separately with `role_missing_ok=True`: then an empty role
    passes when the notice is not filed for a closely associated person. Live watch items never use it."""
    return _pattern_a(con, where, params, role_missing_ok=False)


def pattern_a_role_missing(con):
    """Notices that pass every pattern A filter only because an empty role is accepted (test on past data)."""
    return [c for c in _pattern_a(con, "1=1", (), role_missing_ok=True) if not c["role"]]


def _pattern_a(con, where, params, role_missing_ok):
    listed = {r["isin"]: r["ticker"] for r in con.execute("SELECT isin, ticker FROM companies")}
    lei = {}
    for r in con.execute("""SELECT DISTINCT json_extract(i.raw_json,'$.lei') l, r.isin FROM items i
                            JOIN mar19_rows r ON r.meldingid=i.source_id WHERE i.source='afm_mar19'"""):
        if r["l"] and r["isin"] in listed:
            lei[r["l"]] = r["isin"]
    rows = con.execute(f"""SELECT i.source_id id, i.raw_json, i.first_seen, r.isin, r.kind, r.venue, r.price, r.quantity, r.unit
        FROM items i JOIN mar19_rows r ON r.meldingid=i.source_id AND r.table_kind='transaction'
        WHERE i.source='afm_mar19' AND {where}""", params).fetchall()
    notices = defaultdict(list)
    for r in rows:
        notices[r["id"]].append(r)
    cands = []
    for nid, rs in notices.items():
        raw = json.loads(rs[0]["raw_json"] or "{}")
        buy = []
        for r in rs:
            isin = r["isin"] if r["isin"] in listed else (
                lei.get(raw.get("lei")) if (r["isin"] or "")[:2] not in ("US", "XS") else None)
            if (r["kind"] == "Koop" and isin and (r["price"] or 0) > 0 and r["unit"] == "EUR"
                    and (r["venue"] or "OTC") != "OTC"):
                buy.append((isin, r["price"], r["quantity"] or 0))
        if not buy:
            continue
        value = sum(p * q for _, p, q in buy)
        role = raw.get("role") or raw.get("functie") or ""
        td = tdate(raw)
        role_ok = ROLE.search(role) or (role_missing_ok and not role.strip()
                                        and not (raw.get("closely_associated_with") or "").strip())
        if value < MIN_VALUE_EUR or not role_ok or not td:
            continue
        qty = sum(q for _, _, q in buy) or 1
        cands.append(dict(id=nid, isin=buy[0][0], ticker=listed[buy[0][0]], tdate=td, value=value,
                          price=round(value / qty, 2), person=raw.get("person") or raw.get("meldingsplichtige"),
                          role=role, first_seen=rs[0]["first_seen"]))
    # share plan groups are judged against all purchases of that issuer and day, not only this batch
    group = defaultdict(set)
    for c in cands:
        group[(c["isin"], c["tdate"], c["price"])].add(c["person"])
    out = []
    for c in cands:
        if len(group[(c["isin"], c["tdate"], c["price"])]) >= 3:
            continue
        bar = con.execute("SELECT low, high FROM prices WHERE code=? AND exchange='AS' AND date=?",
                          (c["ticker"], c["tdate"].isoformat())).fetchone()
        if bar and bar["low"] and bar["high"] and not (bar["low"] * 0.95 <= c["price"] <= bar["high"] * 1.05):
            continue
        c["price_check"] = "ok" if bar else "no price bar that day"
        out.append(c)
    return out
