"""The Amsterdam company list and name matching.

* The list comes from EODHD (exchange AS, common stocks), keyed on ISIN, refreshed daily,
  with a dated copy in data/companies/ to catch listings and delistings.
* LEIs come free from FinancialReports company records and MAR 19 notices.
* Sources that give a name only (AFM Wft, AFM inside information) are matched through the
  company_aliases table: exact normalised names first, then hand checked aliases. Names that
  do not match are stored with an empty ISIN so a person can check them
  (`python3 -m engine.companies unmatched`). No first word guessing.
"""
import csv
import json
import re
import sys
import urllib.parse
from pathlib import Path

from .config import COMPANY_SNAPSHOTS, iso, load_env, now_utc, AMS
from .net import fetch

LEGAL = {"nv", "n", "v", "plc", "se", "sa", "s", "a", "ag", "bv", "b", "limited", "ltd", "inc", "corp",
         "corporation", "the", "sca", "c", "spa", "p", "co", "company", "kgaa", "asa", "ab", "publ"}


def norm(name):
    s = (name or "").lower().replace("&", " and ").replace("a.s.r.", "asr")
    s = re.sub(r"[^a-z0-9 ]", " ", s)
    words = [w for w in s.split() if w not in LEGAL]
    return " ".join(words)


def light(text):
    """Lower case and punctuation removed, but legal words kept (so "Shell plc" stays two words)."""
    s = (text or "").lower().replace("&", " and ").replace("a.s.r.", "asr")
    return " ".join(re.sub(r"[^a-z0-9 ]", " ", s).split())


def refresh(con):
    """Fetch the EODHD symbol list (one call) and upsert companies. Returns number of companies."""
    key = load_env()["EODHD_API_KEY"]
    q = urllib.parse.urlencode({"api_token": key, "fmt": "json"})
    _, _, body = fetch("eodhd", f"https://eodhd.com/api/exchange-symbol-list/AS?{q}")
    rows = [x for x in json.loads(body) if x.get("Type") == "Common Stock"]
    for x in rows:
        # EODHD has no ISIN for a few Amsterdam lines (for example Cabka): use a stable placeholder key
        x["Isin"] = x.get("Isin") or f"EODHD:{x['Code']}"
    seen = iso(now_utc())
    for x in rows:
        con.execute("""INSERT INTO companies (isin, ticker, name, exchange, currency, nl_isin, first_seen, last_seen)
                       VALUES (?,?,?,?,?,?,?,?)
                       ON CONFLICT(isin) DO UPDATE SET ticker=excluded.ticker, name=excluded.name,
                           currency=excluded.currency, last_seen=excluded.last_seen""",
                    (x["Isin"], x["Code"], x["Name"], x.get("Exchange"), x.get("Currency"),
                     1 if x["Isin"].startswith("NL") else 0, seen, seen))
    COMPANY_SNAPSHOTS.mkdir(parents=True, exist_ok=True)
    day = now_utc().astimezone(AMS).date().isoformat()
    with (COMPANY_SNAPSHOTS / f"{day}.csv").open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["ticker", "name", "isin", "currency"])
        for x in sorted(rows, key=lambda r: r["Code"]):
            w.writerow([x["Code"], x["Name"], x["Isin"], x.get("Currency")])
    return len(rows)


def set_lei(con, isin, lei):
    if isin and lei:
        con.execute("UPDATE companies SET lei=? WHERE isin=? AND (lei IS NULL OR lei='')", (lei, isin))


def isin_known(con, isin):
    return bool(isin) and con.execute("SELECT 1 FROM companies WHERE isin=?", (isin,)).fetchone() is not None


def by_lei(con, lei):
    if not lei:
        return None
    r = con.execute("SELECT isin FROM companies WHERE lei=?", (lei,)).fetchone()
    return r["isin"] if r else None


def by_ticker(con, ticker):
    r = con.execute("SELECT isin FROM companies WHERE ticker=?", (ticker,)).fetchone()
    return r["isin"] if r else None


_name_cache = {}


def by_name(con, name):
    """Match a name: alias table first, then an exact normalised company name. Unknown names are
    recorded in company_aliases with an empty ISIN for a person to check."""
    n = norm(name)
    if not n:
        return None
    if n in _name_cache:
        return _name_cache[n]
    r = con.execute("SELECT isin FROM company_aliases WHERE alias=?", (n,)).fetchone()
    if r is not None:
        _name_cache[n] = r["isin"] or None
        return _name_cache[n]
    hit = None
    for c in con.execute("SELECT isin, name FROM companies"):
        if norm(c["name"]) == n:
            hit = c["isin"]
            break
    con.execute("INSERT OR IGNORE INTO company_aliases (alias, isin, checked, note) VALUES (?,?,0,?)",
                (n, hit, "exact name match" if hit else "no match yet: " + (name or "")[:80]))
    _name_cache[n] = hit
    return hit


def rematch(con):
    """Fill company_isin on stored items whose issuer name now has an alias. Returns rows updated."""
    _name_cache.clear()
    n = 0
    names = con.execute("""SELECT DISTINCT issuer_raw FROM items WHERE company_isin IS NULL
                           AND issuer_raw IS NOT NULL AND source LIKE 'afm_%'""").fetchall()
    for (name,) in names:
        isin = by_name(con, name)
        if isin:
            n += con.execute("UPDATE items SET company_isin=? WHERE company_isin IS NULL AND issuer_raw=? AND source LIKE 'afm_%'",
                             (isin, name)).rowcount
    return n


NAMES_FILE = Path(__file__).resolve().parent / "company_names.csv"
_mention_index = None


def mention_index(con):
    """Hand made short names per company (engine/company_names.csv) plus hand checked aliases.
    Returns {"phrases": [(isin, normalised phrase, variant)], "upper": [(isin, token)]}.
    Words that are also ordinary words (Shell, Magnum, ING, OCI) only count in their full form or,
    for the uppercase_only column, when written in capitals."""
    global _mention_index
    if _mention_index is None:
        tick = {r["ticker"]: r["isin"] for r in con.execute("SELECT ticker, isin FROM companies")}
        phrases, upper = [], []
        with NAMES_FILE.open() as f:
            for r in csv.DictReader(f):
                isin = tick.get(r["ticker"])
                if not isin:
                    continue
                for name in filter(None, (r["short_names"] or "").split("|")):
                    phrases.append((isin, light(name), "short_name"))
                for tok in filter(None, (r["uppercase_only"] or "").split("|")):
                    upper.append((isin, tok))
        for a in con.execute("SELECT alias, isin FROM company_aliases WHERE checked=1 AND isin IS NOT NULL"):
            phrases.append((a["isin"], a["alias"], "alias"))
        _mention_index = {"phrases": [p for p in phrases if p[1]], "upper": upper}
    return _mention_index


def mentions(con, text):
    """Companies mentioned in a headline or summary: list of {isin, phrase, variant}."""
    idx = mention_index(con)
    texts = {"short_name": f" {light(text)} ", "alias": f" {norm(text)} "}
    found = {}
    for isin, phrase, variant in idx["phrases"]:
        if f" {phrase} " in texts[variant] and isin not in found:
            found[isin] = {"isin": isin, "phrase": phrase, "variant": variant}
    for isin, tok in idx["upper"]:
        if isin not in found and re.search(rf"(?<![A-Za-z]){re.escape(tok)}(?![A-Za-z])", text or ""):
            found[isin] = {"isin": isin, "phrase": tok, "variant": "uppercase"}
    return list(found.values())


def main():
    from .db import connect
    con = connect()
    if sys.argv[1:] == ["unmatched"]:
        for r in con.execute("""SELECT a.alias, a.note, COUNT(i.id) n FROM company_aliases a
                                LEFT JOIN items i ON i.issuer_raw IS NOT NULL AND a.alias = i.issuer_raw
                                WHERE a.isin IS NULL AND a.checked = 0 GROUP BY a.alias ORDER BY a.alias"""):
            print(r["alias"], "|", r["note"])
    elif sys.argv[1:2] == ["set"] and len(sys.argv) == 4:
        alias, isin = norm(sys.argv[2]), sys.argv[3]
        con.execute("INSERT OR REPLACE INTO company_aliases (alias, isin, checked, note) VALUES (?,?,1,'hand checked')",
                    (alias, isin if isin != "none" else None))
        con.commit()
        print("set", alias, "->", isin)
    elif sys.argv[1:] == ["rematch"]:
        print("items updated:", rematch(con))
        con.commit()
    else:
        print("usage: python3 -m engine.companies unmatched | rematch | set '<issuer name>' <ISIN or none>")


if __name__ == "__main__":
    main()
