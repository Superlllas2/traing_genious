# Source test report

Generated 13 December 2026 23:40 Amsterdam time by `python3 -m engine.report`. Numbers only; example titles are in `data/source_test_examples.md`, not in git.

Delay = our first seen time minus the source's published time. It can never be shorter than the poll gap. Backfill items and date only items are left out.

## 2026-12-13

| Source | New items | Companies | Delay median | Delay 90% | Poll gap median |
| --- | --- | --- | --- | --- | --- |
| afm_inside | 16160 | 95 | 34252.5 h | 48440.5 h | 2.0 h |
| afm_mar19 | 3 | 0 | n/a | n/a | 2.0 h |
| eodhd_news | 4 | 4 | 7.5 h | 14.8 h | 8.0 h |
| gnews | 2189 | 15 | 2570.5 h | 7613.0 h | 15 min |
| marketaux | 2 | 1 | 13.0 h | 13.0 h | 12.0 h |
| rss | 32 | 0 | 15 min | 32 min | 30 min |

* EODHD news relevance: 1 of 4 articles mention the company (25%).
* AFM inside information: 16160 announcements; AFM release after the company's own publication: median 34083.8 h, 90% 48194.6 h.
* AFM MAR 19: 3 new notices; types: Omwisseling i.v.m. uitoefening 3, Overdracht 2, Uitoefening ((personeels-)opties) 1, Verkoop 1; days from transaction to first seen: median 120.
* Languages (feeds and GDELT): nl 32.
* Runs (UTC day): afm_inside 34 runs, 34 calls; afm_mar19 34 runs, 37 calls; afm_wft 34 runs, 34 calls; eodhd_news 9 runs, 981 calls; financialreports 11 runs, 11 calls, 11 credits; gnews 30 runs, 30 calls; marketaux 30 runs, 25 calls, 5 failed; price_history 1 runs, 112 calls; rss 33 runs, 66 calls.
* Marketaux: returned 3 of found 30872 (last run).

## 2026-12-12

| Source | New items | Companies | Delay median | Delay 90% | Poll gap median |
| --- | --- | --- | --- | --- | --- |
| afm_mar19 | 4 | 0 | n/a | n/a | 2.0 h |
| eodhd_news | 48 | 9 | 11.7 h | 18.8 h | 8.0 h |
| financialreports | 6 | 0 | 4.7 h | 4.7 h | 6.0 h |
| gnews | 36 | 5 | 20.0 h | 2879.3 h | 15 min |
| marketaux | 3 | 0 | 8.9 h | 10.9 h | 12.0 h |
| rss | 35 | 0 | 21 min | 48 min | 30 min |

* EODHD news relevance: 8 of 48 articles mention the company (17%).
* FinancialReports: 0 of 6 filings from Amsterdam listed companies; 1 routine forms (takeover dealing forms, voting rights). Types: DIRS 4, DVA 1, TAR 1.
* AFM MAR 19: 4 new notices; types: Koop 1, Omwisseling i.v.m. uitoefening 2, Overdracht 2, Verkoop 1; days from transaction to first seen: median 15.0.
* Languages (feeds and GDELT): nl 35.
* Runs (UTC day): afm_inside 34 runs, 34 calls; afm_mar19 34 runs, 38 calls; afm_wft 34 runs, 34 calls; companies 1 runs, 1 calls; eodhd_news 9 runs, 981 calls; financialreports 11 runs, 11 calls, 11 credits; gnews 12 runs, 12 calls; marketaux 30 runs, 25 calls, 5 failed; rss 34 runs, 68 calls.
* Marketaux: returned 3 of found 30870 (last run).

## 2026-12-11

| Source | New items | Companies | Delay median | Delay 90% | Poll gap median |
| --- | --- | --- | --- | --- | --- |
| afm_inside | 11 | 6 | 2.4 h | 15.8 h | 30 min |
| afm_wft | 4 | 0 | n/a | n/a | 2.0 h |
| eodhd_news | 62 | 13 | 6.3 h | 15.8 h | 2.0 h |
| financialreports | 45 | 2 | 68 min | 2.4 h | 90 min |
| gnews | 53 | 6 | 4475.5 h | 33469.0 h | 15 min |
| marketaux | 5 | 0 | 6.8 h | 13.7 h | 12.0 h |
| rss | 56 | 1 | 15 min | 30 min | 30 min |

* EODHD news relevance: 25 of 62 articles mention the company (40%).
* FinancialReports: 8 of 45 filings from Amsterdam listed companies; 17 routine forms (takeover dealing forms, voting rights). Types: MRQ 17, DIRS 16, SHA 5, RNS 3, CAP 3, ER 1.
* AFM inside information: 11 announcements; AFM release after the company's own publication: median 97 min, 90% 14.5 h.
* Price bar for 2026-12-11 first seen at 19:00 Amsterdam time.
* Languages (feeds and GDELT): nl 56.
* Runs (UTC day): afm_inside 34 runs, 34 calls; afm_mar19 34 runs, 34 calls; afm_wft 34 runs, 34 calls; companies 1 runs, 1 calls; eodhd_news 9 runs, 981 calls; eodhd_prices 7 runs, 21 calls; financialreports 11 runs, 11 calls, 11 credits; gnews 12 runs, 12 calls; marketaux 30 runs, 25 calls, 5 failed; rss 34 runs, 68 calls.
* Marketaux: returned 3 of found 30866 (last run).

Stocks that moved more than 5% against the AEX, and which sources had an item on them in the 24 hours before the close:

| Stock | Move against AEX | Sources |
| --- | --- | --- |
| NSE | -13.7% | none |
| PBH | -8.7% | none |
| SIFG | -7.7% | none |
| VVY | +24.5% | none |
| CANTN | -8.7% | none |

## 2026-12-10

| Source | New items | Companies | Delay median | Delay 90% | Poll gap median |
| --- | --- | --- | --- | --- | --- |
| afm_inside | 8 | 4 | 16.4 h | 208.9 h | 30 min |
| afm_mar19 | 2 | 1 | n/a | n/a | 120 min |
| afm_wft | 8 | 2 | n/a | n/a | 2.0 h |
| eodhd_news | 44 | 9 | 7.8 h | 16.0 h | 2.0 h |
| financialreports | 35 | 2 | 52 min | 118 min | 90 min |
| gnews | 10 | 1 | 18.4 h | 7702.1 h | 12 min |
| marketaux | 8 | 1 | 2.9 h | 10.0 h | 60 min |
| rss | 62 | 1 | 21 min | 88 min | 30 min |

* EODHD news relevance: 16 of 44 articles mention the company (36%).
* FinancialReports: 3 of 35 filings from Amsterdam listed companies; 13 routine forms (takeover dealing forms, voting rights). Types: DIRS 13, MRQ 13, RNS 6, TAR 2, IP 1.
* AFM inside information: 8 announcements; AFM release after the company's own publication: median 15.5 h, 90% 208.0 h.
* AFM MAR 19: 2 new notices; types: Omwisseling i.v.m. uitoefening 2, Uitoefening ((personeels-)opties) 2, Verkoop 1; days from transaction to first seen: median 2.0.
* Price bar for 2026-12-10 first seen at 19:00 Amsterdam time.
* Languages (feeds and GDELT): nl 62.
* Runs (UTC day): afm_inside 34 runs, 34 calls; afm_mar19 34 runs, 36 calls; afm_wft 34 runs, 34 calls; companies 1 runs, 1 calls; eodhd_news 9 runs, 981 calls; eodhd_prices 7 runs, 21 calls; financialreports 11 runs, 11 calls, 11 credits; gnews 4 runs, 3 calls, 1 failed; marketaux 30 runs, 24 calls, 6 failed; rss 34 runs, 68 calls.
* Marketaux: returned 3 of found 30861 (last run).

Stocks that moved more than 5% against the AEX, and which sources had an item on them in the 24 hours before the close:

| Stock | Move against AEX | Sources |
| --- | --- | --- |
| NSE | +17.8% | none |
| PBH | +10.7% | none |
| SIFG | -5.2% | none |

## 2026-12-09

| Source | New items | Companies | Delay median | Delay 90% | Poll gap median |
| --- | --- | --- | --- | --- | --- |
| afm_inside | 10 | 5 | 5.4 h | 15.0 h | 30 min |
| afm_mar19 | 3 | 2 | n/a | n/a | 2.0 h |
| afm_wft | 1 | 0 | n/a | n/a | 2.0 h |
| eodhd_news | 76 | 14 | 7.8 h | 14.5 h | 120 min |
| financialreports | 49 | 3 | 67 min | 4.5 h | 90 min |
| gnews | 74 | 7 | 607.4 h | 9124.5 h | 15 min |
| marketaux | 6 | 1 | 4.2 h | 8.9 h | 6.2 h |
| rss | 60 | 2 | 16 min | 62 min | 30 min |

* EODHD news relevance: 23 of 76 articles mention the company (30%).
* FinancialReports: 6 of 49 filings from Amsterdam listed companies; 17 routine forms (takeover dealing forms, voting rights). Types: MRQ 17, RNS 11, POS 5, DIRS 4, MANG 4, ER 3, SHA 3, CAP 2.
* AFM inside information: 10 announcements; AFM release after the company's own publication: median 3.2 h, 90% 14.2 h.
* AFM MAR 19: 3 new notices; types: Omwisseling i.v.m. uitoefening 1, Uitoefening ((personeels-)opties) 1, Verkoop 3; days from transaction to first seen: median 2.
* Price bar for 2026-12-09 first seen at 19:00 Amsterdam time.
* Languages (feeds and GDELT): nl 60.
* Runs (UTC day): afm_inside 34 runs, 34 calls; afm_mar19 34 runs, 37 calls; afm_wft 34 runs, 34 calls; companies 1 runs, 1 calls; eodhd_news 9 runs, 981 calls; eodhd_prices 7 runs, 21 calls; financialreports 11 runs, 11 calls, 11 credits; gnews 14 runs, 14 calls; marketaux 30 runs, 25 calls, 5 failed; rss 34 runs, 68 calls.
* Marketaux: returned 3 of found 30850 (last run).

Stocks that moved more than 5% against the AEX, and which sources had an item on them in the 24 hours before the close:

| Stock | Move against AEX | Sources |
| --- | --- | --- |
| EBUS | -12.8% | none |
| SIFG | +6.8% | none |

## 2026-12-08

| Source | New items | Companies | Delay median | Delay 90% | Poll gap median |
| --- | --- | --- | --- | --- | --- |
| afm_inside | 10 | 9 | 4.1 h | 14.8 h | 30 min |
| afm_mar19 | 3 | 1 | n/a | n/a | 2.0 h |
| afm_wft | 1 | 0 | n/a | n/a | 2.0 h |
| eodhd_news | 63 | 12 | 7.5 h | 13.8 h | 120 min |
| financialreports | 37 | 6 | 66 min | 3.4 h | 90 min |
| gdelt | 215 | 10 | 60 min | 63 min | 15 min |
| gnews | 50 | 7 | 2509.0 h | 24287.0 h | 18 min |
| marketaux | 7 | 3 | 3.9 h | 10.3 h | 30 min |
| rss | 58 | 1 | 16 min | 66 min | 30 min |

* EODHD news relevance: 15 of 63 articles mention the company (24%).
* FinancialReports: 10 of 37 filings from Amsterdam listed companies; 21 routine forms (takeover dealing forms, voting rights). Types: MRQ 19, POS 8, RNS 5, DIRS 3, DVA 2.
* AFM inside information: 10 announcements; AFM release after the company's own publication: median 3.0 h, 90% 13.9 h.
* AFM MAR 19: 3 new notices; types: Verkoop 3; days from transaction to first seen: median 6.
* Price bar for 2026-12-08 first seen at 19:00 Amsterdam time.
* Languages (feeds and GDELT): eng 126, nl 58, nld 36, zho 8, fra 8, por 7.
* Runs (UTC day): afm_inside 34 runs, 34 calls; afm_mar19 34 runs, 37 calls; afm_wft 34 runs, 34 calls; companies 1 runs, 1 calls; eodhd_news 9 runs, 981 calls; eodhd_prices 7 runs, 21 calls; financialreports 11 runs, 11 calls, 11 credits; gdelt 92 runs, 370 calls; gnews 18 runs, 17 calls, 1 failed; marketaux 30 runs, 25 calls, 5 failed; rss 34 runs, 68 calls.
* Marketaux: returned 3 of found 30843 (last run).

Stocks that moved more than 5% against the AEX, and which sources had an item on them in the 24 hours before the close:

| Stock | Move against AEX | Sources |
| --- | --- | --- |
| NEDSE | +6.0% | none |
| VVY | -6.1% | none |

## 2026-12-07

| Source | New items | Companies | Delay median | Delay 90% | Poll gap median |
| --- | --- | --- | --- | --- | --- |
| afm_inside | 14 | 9 | 3.3 h | 321.0 h | 30 min |
| afm_wft | 1 | 0 | n/a | n/a | 2.0 h |
| eodhd_news | 25 | 11 | 3.8 h | 8.9 h | 120 min |
| financialreports | 40 | 4 | 52 min | 89 min | 90 min |
| gdelt | 147 | 9 | 60 min | 75 min | 15 min |
| gnews | 457 | 13 | 2652.0 h | 48927.1 h | 15 min |
| marketaux | 5 | 0 | 2.4 h | 4.0 h | 30 min |
| rss | 50 | 1 | 16 min | 38 min | 30 min |

* EODHD news relevance: 14 of 25 articles mention the company (56%).
* FinancialReports: 4 of 40 filings from Amsterdam listed companies; 18 routine forms (takeover dealing forms, voting rights). Types: MRQ 18, DIRS 7, POS 6, RNS 3, MANG 2, SHA 2, CAP 1, PSI 1.
* AFM inside information: 14 announcements; AFM release after the company's own publication: median 2.2 h, 90% 319.9 h.
* Price bar for 2026-12-07 first seen at 19:00 Amsterdam time.
* Languages (feeds and GDELT): eng 80, nl 50, nld 23, zho 20, fra 4, spa 4.
* Runs (UTC day): afm_inside 34 runs, 34 calls; afm_mar19 34 runs, 34 calls; afm_wft 34 runs, 34 calls; companies 1 runs, 1 calls; eodhd_news 9 runs, 981 calls; eodhd_prices 7 runs, 21 calls; financialreports 11 runs, 11 calls, 11 credits; gdelt 96 runs, 383 calls; gnews 26 runs, 26 calls; marketaux 30 runs, 25 calls, 5 failed; rss 34 runs, 68 calls.
* Marketaux: returned 3 of found 30835 (last run).

Stocks that moved more than 5% against the AEX, and which sources had an item on them in the 24 hours before the close:

| Stock | Move against AEX | Sources |
| --- | --- | --- |
| CSG | -5.4% | none |
| EBUS | -7.3% | none |
| ENVI | -7.5% | none |
| LVIDE | -5.5% | none |
| MTRK | -6.5% | none |
| NEDSE | -6.0% | none |
| NSE | -7.1% | none |
| VVY | +14.1% | none |

## 2026-12-06

| Source | New items | Companies | Delay median | Delay 90% | Poll gap median |
| --- | --- | --- | --- | --- | --- |
| eodhd_news | 31 | 5 | 10.9 h | 15.8 h | 2.0 h |
| gdelt | 76 | 9 | 60 min | 75 min | 15 min |
| gnews | 58 | 4 | 101.6 h | 7102.0 h | 15 min |
| rss | 28 | 0 | 15 min | 80 min | 30 min |

* EODHD news relevance: 2 of 31 articles mention the company (6%).
* Languages (feeds and GDELT): eng 32, nl 28, nld 19, zho 8, fra 6, hun 3.
* Runs (UTC day): afm_inside 34 runs, 34 calls; afm_mar19 34 runs, 34 calls; afm_wft 34 runs, 34 calls; companies 1 runs, 1 calls; eodhd_news 9 runs, 981 calls; financialreports 11 runs, 11 calls, 11 credits; gdelt 96 runs, 384 calls; gnews 9 runs, 8 calls, 1 failed; marketaux 30 runs, 25 calls, 5 failed; price_history 1 runs, 112 calls; rss 34 runs, 68 calls.
* Marketaux: returned 3 of found 30830 (last run).

## 2026-12-05

| Source | New items | Companies | Delay median | Delay 90% | Poll gap median |
| --- | --- | --- | --- | --- | --- |
| eodhd_news | 30 | 11 | 6.8 h | 13.7 h | 5.0 h |
| financialreports | 1 | 0 | 3.6 h | 3.6 h | 6.0 h |
| gdelt | 144 | 8 | 45 min | 62 min | 15 min |
| gnews | 246 | 5 | 3803.3 h | 81336.5 h | 15 min |
| marketaux | 3 | 2 | 6.5 h | 7.7 h | 12.0 h |
| rss | 35 | 0 | 24 min | 103 min | 30 min |

* EODHD news relevance: 9 of 30 articles mention the company (30%).
* FinancialReports: 0 of 1 filings from Amsterdam listed companies; 0 routine forms (takeover dealing forms, voting rights). Types: RNS 1.
* Languages (feeds and GDELT): eng 107, nl 35, fra 11, nld 7, zho 6, spa 4.
* Runs (UTC day): afm_inside 34 runs, 34 calls; afm_mar19 34 runs, 34 calls; afm_wft 34 runs, 34 calls; companies 1 runs, 1 calls; eodhd_news 9 runs, 981 calls; financialreports 11 runs, 11 calls, 11 credits; gdelt 96 runs, 386 calls; gnews 10 runs, 10 calls; marketaux 30 runs, 25 calls, 5 failed; rss 34 runs, 68 calls.
* Marketaux: returned 3 of found 30830 (last run).

## 2026-12-04

| Source | New items | Companies | Delay median | Delay 90% | Poll gap median |
| --- | --- | --- | --- | --- | --- |
| afm_inside | 4 | 2 | 4.3 h | 5.5 h | 30 min |
| eodhd_news | 73 | 13 | 6.8 h | 14.2 h | 2.0 h |
| financialreports | 33 | 1 | 63 min | 3.7 h | 90 min |
| gdelt | 195 | 10 | 60 min | 75 min | 15 min |
| gnews | 654 | 11 | 5449.8 h | 40281.9 h | 15 min |
| marketaux | 9 | 1 | 2.6 h | 10.9 h | 30 min |
| rss | 63 | 1 | 20 min | 31 min | 30 min |

* EODHD news relevance: 21 of 73 articles mention the company (29%).
* FinancialReports: 1 of 33 filings from Amsterdam listed companies; 18 routine forms (takeover dealing forms, voting rights). Types: MRQ 18, DIRS 11, RNS 2, DIV 1, RPA 1.
* AFM inside information: 4 announcements; AFM release after the company's own publication: median 3.3 h, 90% 4.3 h.
* Price bar for 2026-12-04 first seen at 19:00 Amsterdam time.
* Languages (feeds and GDELT): nld 65, nl 63, eng 53, hun 46, zho 10, fra 5.
* Runs (UTC day): afm_inside 34 runs, 34 calls; afm_mar19 34 runs, 34 calls; afm_wft 34 runs, 34 calls; companies 1 runs, 1 calls; eodhd_news 9 runs, 981 calls; eodhd_prices 7 runs, 21 calls; financialreports 11 runs, 11 calls, 11 credits; gdelt 96 runs, 383 calls; gnews 22 runs, 22 calls; marketaux 30 runs, 25 calls, 5 failed; rss 34 runs, 68 calls.
* Marketaux: returned 3 of found 30824 (last run).

Stocks that moved more than 5% against the AEX, and which sources had an item on them in the 24 hours before the close:

| Stock | Move against AEX | Sources |
| --- | --- | --- |
| HYDRA | -5.2% | none |
| PREVA | -5.4% | none |
| SIFG | +20.2% | none |

## 2026-12-03

| Source | New items | Companies | Delay median | Delay 90% | Poll gap median |
| --- | --- | --- | --- | --- | --- |
| afm_inside | 15 | 8 | 6.5 h | 20.6 h | 30 min |
| afm_mar19 | 20 | 6 | n/a | n/a | 2.0 h |
| afm_wft | 1 | 0 | n/a | n/a | 2.0 h |
| eodhd_news | 56 | 13 | 5.4 h | 15.3 h | 2.0 h |
| financialreports | 38 | 1 | 70 min | 4.2 h | 90 min |
| gdelt | 194 | 11 | 60 min | 75 min | 15 min |
| gnews | 100 | 1 | 4811.0 h | 8278.0 h | 10.8 h |
| marketaux | 6 | 1 | 4.3 h | 8.9 h | 6.2 h |
| rss | 59 | 1 | 19 min | 57 min | 30 min |

* EODHD news relevance: 22 of 56 articles mention the company (39%).
* FinancialReports: 1 of 38 filings from Amsterdam listed companies; 19 routine forms (takeover dealing forms, voting rights). Types: MRQ 19, DIRS 4, TAR 4, SHA 4, MANG 2, DIV 2, RNS 1, IRAT 1.
* AFM inside information: 15 announcements; AFM release after the company's own publication: median 5.4 h, 90% 19.6 h.
* AFM MAR 19: 20 new notices; types: Dividend 10, Koop 4, Omwisseling i.v.m. uitoefening 2, Overdracht 1, Uitoefening ((personeels-)opties) 2, Verkoop 5; days from transaction to first seen: median 7.5.
* Price bar for 2026-12-03 first seen at 19:00 Amsterdam time.
* Languages (feeds and GDELT): eng 100, nl 59, nld 42, zho 10, fra 8, hun 6.
* Runs (UTC day): afm_inside 34 runs, 34 calls; afm_mar19 34 runs, 54 calls; afm_wft 34 runs, 34 calls; companies 1 runs, 1 calls; eodhd_news 9 runs, 981 calls; eodhd_prices 7 runs, 21 calls; financialreports 11 runs, 11 calls, 11 credits; gdelt 96 runs, 384 calls; gnews 2 runs, 1 calls, 1 failed; marketaux 30 runs, 25 calls, 5 failed; rss 34 runs, 68 calls.
* Marketaux: returned 3 of found 30812 (last run).

Stocks that moved more than 5% against the AEX, and which sources had an item on them in the 24 hours before the close:

| Stock | Move against AEX | Sources |
| --- | --- | --- |
| AVTX | +8.9% | afm_inside |
| AZRN | -7.8% | none |
| NSE | +9.4% | none |
| THEON | +5.1% | gnews, gdelt, eodhd_news, afm_inside |
| VVY | +12.4% | none |
| CABKA | -6.9% | none |

## 2026-12-02

| Source | New items | Companies | Delay median | Delay 90% | Poll gap median |
| --- | --- | --- | --- | --- | --- |
| afm_inside | 11 | 6 | 12.0 h | 23.0 h | 30 min |
| afm_wft | 1 | 0 | n/a | n/a | 30 min |
| eodhd_news | 65 | 14 | 6.8 h | 15.9 h | 2.0 h |
| financialreports | 34 | 3 | 59 min | 116 min | 90 min |
| gdelt | 151 | 11 | 60 min | 75 min | 15 min |
| gnews | 944 | 11 | 4015.0 h | 47918.1 h | 15 min |
| marketaux | 8 | 4 | 3.1 h | 8.9 h | 30 min |
| rss | 53 | 0 | 20 min | 64 min | 30 min |

* EODHD news relevance: 19 of 65 articles mention the company (29%).
* FinancialReports: 4 of 34 filings from Amsterdam listed companies; 20 routine forms (takeover dealing forms, voting rights). Types: MRQ 19, RNS 4, PSI 2, POS 2, ER 2, SHA 1, DVA 1, TAR 1.
* AFM inside information: 11 announcements; AFM release after the company's own publication: median 11.2 h, 90% 21.8 h.
* Price bar for 2026-12-02 first seen at 18:45 Amsterdam time.
* Languages (feeds and GDELT): eng 76, nl 53, nld 27, zho 19, fra 7, pol 6.
* Runs (UTC day): afm_inside 34 runs, 33 calls, 1 failed; afm_mar19 34 runs, 33 calls, 1 failed; afm_wft 34 runs, 33 calls, 1 failed; companies 1 runs, 1 calls; eodhd_news 8 runs, 872 calls; eodhd_prices 7 runs, 21 calls; financialreports 11 runs, 11 calls, 11 credits; gdelt 96 runs, 383 calls; gnews 22 runs, 22 calls; marketaux 30 runs, 25 calls, 5 failed; rss 34 runs, 68 calls.
* Marketaux: returned 3 of found 30802 (last run).

Stocks that moved more than 5% against the AEX, and which sources had an item on them in the 24 hours before the close:

| Stock | Move against AEX | Sources |
| --- | --- | --- |
| BEVER | -8.6% | none |
| COLT | -10.0% | gnews |
| ENVI | +9.2% | afm_wft |
| NSE | -11.6% | afm_wft |
| PREVA | +5.9% | afm_wft |
| THEON | +42.7% | afm_inside, eodhd_news, gdelt |
| CANTN | -19.2% | gnews |

