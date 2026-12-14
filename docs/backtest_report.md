# Test on past data

**History, not a promise.** Generated 14 December 2026 by `python3 -m engine.backtest`. Numbers only.

## Rules (fixed before the results were looked at)

```
Rules are fixed here, before any result is looked at, and are copied into the report:

Pattern A, insider buying (AFM MAR 19 register, notices with detail pages):
  * a purchase ("Koop") of a share of a company on today's Amsterdam list (ISIN, or the issuer's LEI);
  * price above 0, in EUR, on a trading venue (not OTC), value of the notice at least EUR 10,000;
  * not a share plan group (3 or more persons, same issuer, same transaction date, same price);
  * role looks like a director, top manager or a related party;
  * entry: the register has no publication time, so the earliest possible first seen is the transaction
    date plus 3 business days (the legal reporting window); entry at the first close on or after that day;
  * window 6 months (182 days); expected direction: beats the AEX.
Pattern G, buyback completed (AFM inside information register, title matches "completed" and "buyback"):
  * entry at the first close after the AFM release time, the earliest moment the app could have seen it
    (same day if before 17:30, else next day). When the release time is more than 3 days after the company's
    publication time (older announcements were moved into a new register around 26 to 30 November 2024),
    the publication time plus one business day is used instead;
  * window 12 months (365 days); expected direction: beats the AEX.
Pattern H, new shares issued (inside information register, title matches placement, rights issue, capital
  increase and similar, but not sales of existing shares by shareholders): entry as G; window 12 months;
  expected direction: trails the AEX. H is a warning, so no "net after costs" is shown for it.
Pattern AW, insider buying in the Wft directors register (added 14 December 2026, rule written before any
  return was computed; reported on its own, not merged into A). The register has no transaction type, venue
  or role (it covers board members only), so a buy is inferred:
  * issuer matched to a company on today's Amsterdam list;
  * a change line in ordinary shares or depositary receipts ("Gewoon aandeel", "Certificaat van aandeel")
    with a quantity above 0, a value per share above 0, in EUR, not under discretionary management
    ("VrijeHandBeheer" Nee); value of the notice at least EUR 10,000;
  * not an option exercise or vesting: no other holding (options, awards, units) falls between the
    positions before and after, and no change line in another instrument is negative;
  * value per share within 5% of that day's trading range; a missing price bar fails (in this register it
    is the only sign of a market trade);
  * not a group: 3 or more persons buying shares of the same issuer on the same date;
  * entry: the obligation date ("DatumMeldingsplicht") plus 3 business days, as for A (live notices so far
    were first seen a median of 1 day after that date, 90% within 3 days, only 17 notices);
  * window 6 months (182 days); expected direction: beats the AEX.
  * Not split into routine and opportunistic buyers (needs 3 years of each person's trades, playbook A).
    Added before any return was seen, after counting matches: one controlling shareholder of Heineken
    Holding made 300 of the 866 raw buys (almost daily, mostly 2010 to 2014). So the report also shows a
    row without frequent buyers: persons with more than 20 raw buys in total (the app's choice).
Rule changes: on 2 December 2026, after the first run had been seen, the release time rule above and the
exclusion of sales by shareholders were added, based on reading a sample of matched titles.
For all: one event per company and pattern within 30 days (the first one counts). Only windows that have
ended are counted. Returns use EODHD adjusted closes (dividends and splits included); the AEX is a price
index without dividends, so the comparison favours the share by roughly the dividend yield. Second
comparison: the equal weighted average of all Amsterdam shares on today's list with prices on both dates.
Costs: the placeholder model of the live app (assumption, not measured).

Known limits: only companies that are on today's list and still have EODHD prices (survivorship bias);
events are counted as independent although windows of the same company overlap.
```

## Data

* Prices: EODHD daily, last date 2026-12-11. Only companies on today's Amsterdam list (survivorship bias: companies that were delisted, taken over or went bankrupt are missing, which usually flatters results).
* AFM MAR 19 notices: 9678; with detail pages (transaction type): 9678. Pattern A only uses notices with detail pages. Before 2020 most notices have no role, price or ISIN, so pattern A finds few buys in those years (see A2).
* **Read the "Vs all" column first.** Share returns include dividends but the AEX is a price index without dividends, so "Mean" (share minus AEX) is flattered by roughly the dividend yield, about 3% a year. "Vs all" compares with the average Amsterdam share, dividends on both sides.
* Columns: n = events, companies, hit = share of events in the expected direction, mean and median = share minus AEX in percentage points, vs all = share minus the equal weighted Amsterdam average, net = mean in the expected direction minus estimated round trip costs, t = mean divided by its standard error (overlapping windows make it look stronger than it is).

## A. Insider buying (P634, P6936, P5477), expected: beats the AEX

Raw matches before the 30 day rule and the ended window rule: 272.

| Group | n | Companies | Hit | Mean | Median | Vs all | Net after costs | t |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| All | 48 | 21 | 48% | +0.4 | -2.7 | +1.9 | -0.6 | 0.1 |
| Company and year pairs (rough count of independent cases) | 38 | | | | | | | |
| Size large | 21 | 7 | 57% | +4.7 | +1.8 | +9.3 | +4.4 | 1.4 |
| Size mid | 13 | 6 | 38% | +3.8 | -4.1 | +1.8 | +3.0 | 0.5 |
| Size small | 14 | 12 | 43% | -9.4 | -9.9 | -9.1 | -11.5 | -0.8 |
| Year 2020 | 4 | 3 | 50% | +19.2 | +19.7 | +5.9 | +18.2 | 0.9 |
| Year 2021 | 3 | 3 | 0% | -8.0 | -7.6 | -7.1 | -9.5 | -3.4 |
| Year 2022 | 6 | 5 | 17% | -20.2 | -14.4 | -16.4 | -20.9 | -1.9 |
| Year 2023 | 8 | 6 | 38% | -13.4 | -4.3 | -6.7 | -14.0 | -0.9 |
| Year 2024 | 6 | 6 | 50% | -0.9 | +0.6 | -0.7 | -2.7 | -0.1 |
| Year 2025 | 11 | 7 | 64% | +10.9 | +8.4 | +9.2 | +10.0 | 1.7 |
| Year 2026 | 10 | 8 | 70% | +7.8 | +15.2 | +14.2 | +7.2 | 1.1 |

## G. Buyback completed (P488), expected: beats the AEX

Raw matches before the 30 day rule and the ended window rule: 264.

| Group | n | Companies | Hit | Mean | Median | Vs all | Net after costs | t |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| All | 165 | 39 | 58% | +7.2 | +4.3 | +6.0 | +6.6 | 2.9 |
| Company and year pairs (rough count of independent cases) | 134 | | | | | | | |
| Size large | 99 | 21 | 62% | +8.3 | +5.4 | +6.4 | +7.9 | 2.9 |
| Size mid | 51 | 20 | 55% | +6.3 | +3.1 | +5.6 | +5.6 | 1.1 |
| Size small | 15 | 9 | 40% | +3.2 | -1.3 | +4.1 | +1.0 | 0.4 |
| Year 2006 | 2 | 2 | 50% | +2.8 | +2.8 | -7.9 | +2.5 | 0.4 |
| Year 2007 | 10 | 9 | 40% | -2.4 | -3.7 | -2.6 | -3.1 | -0.7 |
| Year 2008 | 5 | 3 | 80% | +5.6 | +8.5 | -1.0 | +5.3 | 1.8 |
| Year 2011 | 2 | 2 | 100% | +26.9 | +26.9 | +30.9 | +26.6 | 6.2 |
| Year 2012 | 2 | 2 | 100% | +20.1 | +20.1 | +9.7 | +19.7 | 2.2 |
| Year 2013 | 2 | 2 | 100% | +15.5 | +15.5 | +5.5 | +15.2 | 1.4 |
| Year 2014 | 4 | 4 | 25% | -20.6 | -17.1 | -25.0 | -21.1 | -1.7 |
| Year 2015 | 4 | 3 | 50% | -7.4 | -7.9 | -12.1 | -7.8 | -0.5 |
| Year 2016 | 7 | 5 | 57% | +24.8 | +16.8 | +13.2 | +24.3 | 1.5 |
| Year 2017 | 7 | 7 | 29% | -1.7 | -2.6 | -5.7 | -2.4 | -0.6 |
| Year 2018 | 11 | 9 | 27% | +0.1 | -7.0 | +3.9 | -0.7 | 0.0 |
| Year 2019 | 13 | 11 | 23% | -20.1 | -16.7 | -20.5 | -20.9 | -3.5 |
| Year 2020 | 7 | 7 | 71% | +38.0 | +46.7 | +9.8 | +37.5 | 1.6 |
| Year 2021 | 18 | 13 | 78% | +9.4 | +12.0 | +9.9 | +8.7 | 2.3 |
| Year 2022 | 19 | 13 | 53% | +3.0 | +1.0 | +11.2 | +2.3 | 0.4 |
| Year 2023 | 16 | 12 | 62% | +4.6 | +2.5 | +13.4 | +4.0 | 0.7 |
| Year 2024 | 20 | 17 | 60% | +12.6 | +12.7 | +4.1 | +12.0 | 2.0 |
| Year 2025 | 16 | 13 | 88% | +27.7 | +28.8 | +31.2 | +27.3 | 3.6 |

## H. New shares issued (warning) (P483, P5777), expected: trails the AEX

Raw matches before the 30 day rule and the ended window rule: 217.

| Group | n | Companies | Hit | Mean | Median | Vs all | Net after costs | t |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| All | 103 | 46 | 64% | -5.5 | -10.9 | -10.5 | n/a (warning) | -0.9 |
| Company and year pairs (rough count of independent cases) | 87 | | | | | | | |
| Size large | 12 | 6 | 33% | +23.7 | +21.3 | +12.6 | n/a (warning) | 2.1 |
| Size mid | 33 | 20 | 61% | -10.4 | -6.8 | -16.5 | n/a (warning) | -1.5 |
| Size small | 58 | 27 | 72% | -8.8 | -18.0 | -11.8 | n/a (warning) | -0.9 |
| Year 2006 | 3 | 2 | 67% | -10.5 | -14.8 | -18.7 | n/a (warning) | -0.5 |
| Year 2007 | 3 | 3 | 100% | -18.5 | -11.1 | -14.2 | n/a (warning) | -1.7 |
| Year 2008 | 2 | 2 | 100% | -15.3 | -15.3 | -53.3 | n/a (warning) | -1.8 |
| Year 2009 | 5 | 4 | 80% | -26.0 | -41.3 | -29.9 | n/a (warning) | -2.3 |
| Year 2010 | 5 | 5 | 20% | +11.2 | +7.0 | +1.6 | n/a (warning) | 1.7 |
| Year 2011 | 2 | 2 | 50% | -31.3 | -31.3 | -23.7 | n/a (warning) | -0.7 |
| Year 2012 | 1 | 1 | 0% | +29.9 | +29.9 | +22.9 | n/a (warning) | 0.0 |
| Year 2013 | 8 | 5 | 38% | +6.4 | +14.2 | -15.1 | n/a (warning) | 0.6 |
| Year 2014 | 4 | 3 | 50% | +6.9 | +7.6 | +0.2 | n/a (warning) | 0.5 |
| Year 2015 | 4 | 4 | 75% | -10.1 | -8.5 | -15.2 | n/a (warning) | -1.3 |
| Year 2016 | 5 | 4 | 20% | +126.2 | +74.5 | +119.6 | n/a (warning) | 1.4 |
| Year 2017 | 3 | 3 | 33% | +3.2 | +6.3 | -2.7 | n/a (warning) | 0.4 |
| Year 2018 | 2 | 2 | 100% | -34.3 | -34.3 | -30.7 | n/a (warning) | -2.2 |
| Year 2019 | 8 | 6 | 88% | -22.0 | -21.6 | -23.1 | n/a (warning) | -3.8 |
| Year 2020 | 9 | 7 | 56% | +9.9 | -10.2 | -12.6 | n/a (warning) | 0.5 |
| Year 2021 | 7 | 6 | 71% | -18.4 | -12.2 | -18.1 | n/a (warning) | -1.8 |
| Year 2022 | 6 | 5 | 50% | -4.5 | -4.4 | +3.9 | n/a (warning) | -0.3 |
| Year 2023 | 6 | 6 | 83% | -24.7 | -31.3 | -16.2 | n/a (warning) | -0.7 |
| Year 2024 | 8 | 6 | 88% | -35.1 | -37.5 | -39.1 | n/a (warning) | -3.5 |
| Year 2025 | 12 | 11 | 75% | -23.7 | -36.6 | -20.2 | n/a (warning) | -2.2 |

## A2. Insider buying, role not given (separate check, not the fixed rule)

Added on 14 December 2026, after the results above were seen. Before 2020 the AFM register leaves the role empty in almost every notice, so pattern A cannot find buys in those years. Old notices also often lack the price or the ISIN, or give OTC as the venue (2019: 258 of 384 purchase rows), and those still fail. This check accepts an empty role when the notice is not filed for a closely associated person (a relative or a holding company of the manager). Every other pattern A filter is unchanged. Without a role these may include large shareholders or lower managers, so treat it as a rough check, not as evidence for pattern A.

Raw matches: 31.

| Group | n | Companies | Hit | Mean | Median | Vs all | Net after costs | t |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| All | 25 | 15 | 32% | -2.5 | -5.2 | -4.2 | -3.9 | -0.4 |
| Company and year pairs (rough count of independent cases) | 19 | | | | | | | |
| Size large | 4 | 4 | 50% | +22.9 | +14.5 | +20.1 | +22.6 | 1.1 |
| Size mid | 7 | 6 | 43% | +3.2 | -0.2 | +1.9 | +2.5 | 0.2 |
| Size small | 14 | 6 | 21% | -12.6 | -5.2 | -14.2 | -14.7 | -2.1 |
| Year 2013 | 2 | 2 | 50% | +10.6 | +10.6 | -4.2 | +9.2 | 0.8 |
| Year 2014 | 2 | 2 | 100% | +69.9 | +69.9 | +67.9 | +69.4 | 14.4 |
| Year 2016 | 8 | 5 | 38% | +2.2 | -2.7 | +0.6 | +0.9 | 0.4 |
| Year 2017 | 2 | 2 | 50% | +2.3 | +2.3 | -4.6 | +1.0 | 0.2 |
| Year 2018 | 5 | 4 | 20% | -6.1 | -9.0 | -4.3 | -8.0 | -2.1 |
| Year 2019 | 6 | 4 | 0% | -35.7 | -27.4 | -34.4 | -37.3 | -3.2 |

## AW. Insider buying in the Wft directors register (P634, P6936, P5477), expected: beats the AEX

Rule in the box above (pattern AW). The register has no transaction type, venue or role, so a buy is inferred from a rise in the share position with a price per share. Reported apart from A.

* Funnel: notices 6191, listed 4105, share increase 2720, priced, EUR, own account, at least EUR 10,000 1228, no exercise or vesting 1080, not a group 944, price within the day's range 866.
* Also in the MAR 19 register (same issuer, surname, within 5 days, approximate): 15 of 866.
* Frequent buyers (more than 20 raw buys): 5 persons, 441 raw buys.

| Group | n | Companies | Hit | Mean | Median | Vs all | Net after costs | t |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| All | 302 | 53 | 53% | +1.3 | +1.2 | +0.3 | +0.2 | 0.9 |
| Company and year pairs (rough count of independent cases) | 211 | | | | | | | |
| Without frequent buyers | 247 | 53 | 53% | +1.0 | +1.2 | +0.3 | -0.2 | 0.6 |
| Size large | 56 | 18 | 66% | +3.1 | +5.6 | +4.0 | +2.8 | 1.2 |
| Size large, without frequent buyers | 51 | 17 | 67% | +3.3 | +7.0 | +4.0 | +2.9 | 1.2 |
| Size mid | 150 | 24 | 50% | +1.8 | -0.1 | +0.2 | +1.1 | 0.9 |
| Size mid, without frequent buyers | 104 | 24 | 49% | +1.8 | -1.3 | +1.1 | +1.1 | 0.7 |
| Size small | 96 | 28 | 49% | -0.4 | -1.2 | -1.8 | -2.6 | -0.1 |
| Size small, without frequent buyers | 92 | 28 | 49% | -1.3 | -1.2 | -2.7 | -3.4 | -0.4 |
| Year 2007 | 3 | 3 | 33% | -1.4 | -1.9 | +1.3 | -3.1 | -0.3 |
| Year 2008 | 6 | 5 | 67% | -3.4 | +1.7 | -16.2 | -4.5 | -0.4 |
| Year 2009 | 1 | 1 | 100% | +11.6 | +11.6 | -4.9 | +9.4 | 0.0 |
| Year 2010 | 11 | 5 | 73% | +11.6 | +4.3 | +4.7 | +10.2 | 1.4 |
| Year 2011 | 12 | 7 | 42% | -4.0 | -0.9 | -1.7 | -5.2 | -0.8 |
| Year 2012 | 6 | 4 | 17% | -21.1 | -14.8 | -13.4 | -22.8 | -1.7 |
| Year 2013 | 12 | 7 | 58% | +6.0 | +0.5 | -4.2 | +4.9 | 0.9 |
| Year 2014 | 9 | 4 | 78% | +6.4 | +7.2 | +8.4 | +5.5 | 2.5 |
| Year 2015 | 9 | 6 | 56% | +0.6 | +7.9 | -2.0 | -0.1 | 0.1 |
| Year 2016 | 11 | 9 | 64% | +11.3 | +3.4 | +9.2 | +10.4 | 1.1 |
| Year 2017 | 9 | 9 | 100% | +31.0 | +15.4 | +24.7 | +30.2 | 2.3 |
| Year 2018 | 12 | 11 | 42% | -3.8 | -4.3 | -1.0 | -4.8 | -0.7 |
| Year 2019 | 8 | 7 | 38% | -7.2 | -9.9 | -6.7 | -8.4 | -0.9 |
| Year 2020 | 22 | 16 | 50% | +3.6 | -0.1 | -8.0 | +2.6 | 0.5 |
| Year 2021 | 29 | 18 | 52% | +3.4 | +0.8 | +4.8 | +2.3 | 0.7 |
| Year 2022 | 14 | 14 | 43% | -4.7 | -5.4 | -0.9 | -5.9 | -0.8 |
| Year 2023 | 30 | 21 | 37% | -5.9 | -5.2 | -1.3 | -7.0 | -1.8 |
| Year 2024 | 34 | 19 | 62% | +2.8 | +2.8 | +1.0 | +1.7 | 0.7 |
| Year 2025 | 38 | 26 | 53% | +3.5 | +3.6 | -1.0 | +2.4 | 0.8 |
| Year 2026 | 26 | 19 | 46% | -5.2 | -3.9 | +2.2 | -6.1 | -0.9 |

