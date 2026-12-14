# Backlog

Build steps in order. Each step has a short spec. Read `CLAUDE.md` for the rules and `docs/roadmap.md` for where each step fits in the final system.

Updated 1 December 2026 after a plan review (Fable 5.2). Changes: hand test added as step 0, basic monitoring moved into step 1, more fields in step 1, collection continues after day 7, card P88 applied the way the paper did it, and labels, benchmark and sample size notes added to steps 3 and 4.

## 0. Hand test (done 1 December 2026)

From `docs/product_concept.md`, "First version and build order".

- [x] Take three real Dutch news events from this week. Write by hand the thread and the Quick thinking report for each (Facts, Pattern, Price and volume).
- [x] Note for each part: easy to automate, hard, or needs data we do not have. Save the notes in `data/hand_test.md` (titles and article text stay out of git). Put only the conclusions in `docs/status.md`.

## 1a. Director dealings coverage and history (before the collector)

Added 1 December 2026 after the Fable review of the hand test.

- [x] **Find the missing dealings.** Done 1 December 2026: the Wft 5:48 register "bestuurders en commissarissen" has its own XML export (see `docs/data_sources.md`). Original note: The AFM export (`mar19` register) holds 9,643 notices from only 131 issuers since 2005. ASML, Philips, Ahold, KPN, Randstad, Wolters Kluwer, Prosus and BE Semiconductor have none; Adyen has one. FinancialReports had six Adyen dealings on 30 November titled "Directors' dealing (Wft 5:48)", none of them in the export. Find where these are published (a second AFM register or another export) and add it as a source. Cause not verified yet.
- [x] **Coverage table** (first version, name matching approximate, `data/step1a/coverage.csv`): of 78 Amsterdam common stocks with an NL ISIN, 29 had MAR 19 dealings in 2026, 63 had Wft dealings, 66 had either. 73 had inside information releases. Still to do: compare with FinancialReports DIRS per company. Original spec: For every company on the Amsterdam list: dealings in the AFM export, in the second source if found, and FinancialReports DIRS items over the same months. Save the table in `data/`, the counts in the source test report.
- [x] **AFM terms check.** Done: reuse allowed with AFM source credit, robots.txt allows the registers. See `docs/data_sources.md`. Original spec: Read the AFM site terms for automated reading of the register and detail pages. Write the result into `docs/data_sources.md`. Ask Ilia before the backfill if the terms are unclear.
- [x] **Backfill detail pages, 2025 and 2026.** Done 1 December 2026 with `scripts/afm_backfill.py`: 2,845 notices, all fetched and parsed, in `data/afm.db`. Still open: 2017 to 2024 (about 6,200 pages, about 5 hours, run at night) for the test on past data.
- [x] **Count real purchases** (`scripts/mar19_purchase_funnel.py`, result in `data/pattern_a_candidates.csv`). MAR 19 register only, Amsterdam listed shares:

  | Filter, in order | 2025 | 2026 to 25 Nov |
  | --- | --- | --- |
  | All notices | 1,453 | 1,392 |
  | Purchase ("Koop") of an Amsterdam listed share (matched by ISIN, or by the issuer's LEI when the ISIN in the notice is mistyped or old) | 258 | 265 |
  | Price above 0, in EUR, on a trading venue | 131 | 114 |
  | Value at least EUR 10,000 | 103 | 85 |
  | Not a share plan group (3 or more persons, same day, same price) | 73 | 75 |
  | Director, top manager or a party related to one | 72 | 72 |
  | Price within 5% of that day's range | 70 | 68 |
  | Counting a company once a month | 12 | 22 |

  Limits of this count: a few buyers dominate (2025: 55 of 70 notices are Magnum managers, one TomTom board member and OCI's holding company; 2026: 40 of 68 are Magnum managers and OCI's holding company). Without the TomTom board member and the OCI holding company, 9 cases remain in 2025 and 18 in 2026. About half of the purchase notices drop at the EUR and venue step, mostly purchases in dollars or pounds on foreign exchanges (Coca-Cola Europacific Partners, Shell, Unilever, Magnum), which may be real insider buys. The role filter removes almost nothing and counts a director's holding company as a related party. The Wft register (large caps) is not in this count. No split yet between routine and opportunistic buyers.
- [ ] **Purchases on foreign exchanges.** Decide how to treat Amsterdam listed companies whose managers buy in USD or GBP in New York or London: convert the value, and check the price against that exchange's range (needs prices for the foreign line).

- [ ] **Add the Wft register to pattern A.** *(14 December 2026: in the test on past data as pattern AW, see `docs/backtest_report.md`: 866 raw buys, 302 after the 30 day rule with ended windows, 53% hit, plus 0.3 points against the average Amsterdam share, t 0.9. Not live yet; waits for Ilia.)* It has no role field and covers board members only; a buy is a rise in the ordinary share position with a value per share above 0. Check overlap with MAR 19 notices so a deal is not counted twice. First counts, Amsterdam listed issuers only (name matching approximate): position increases of at least EUR 10,000 that are not part of a same day group of 3 or more: 84 in 2024, 115 in 2025, 108 in 2026 to 30 November, from 24 to 33 issuers a year. Not yet filtered for option exercises (the value per share may be an exercise price) or routine buyers (for example one a.s.r. board member buys about EUR 11,700 every month, which P7238 would call routine). So the raw flow is about 2 a week; how many survive the filters is still to measure.
- [ ] **Use the inside information register** as the official list of Dutch issuer press releases with publication time, next to FinancialReports. Its `publicationdate` is the issuer's own time, so the document text check in step 1 is only needed for items the AFM lacks.
- [ ] **Overlap measure:** share of FinancialReports items also in the AFM registers, and what FinancialReports adds (dual listings, document links). Decides whether the credit limited source stays.
- [ ] **Wft entry time rule** *(14 December 2026: first measure on 17 live notices, first seen a median of 1 day after the obligation date, 90% within 3 days; the test uses plus 3 business days. Recheck with more notices.)* for the test on past data: the export has an obligation date, not a publication time. Use that date plus a fixed delay (to be set from the overlap with MAR 19 notices).
- [ ] **Match Wft with MAR 19** *(14 December 2026: rough match on issuer, surname and 5 days found only 15 of 866 Wft buys also in MAR 19; the two registers mostly cover different companies. Check by hand before relying on it.)* on issuer, surname and date within a few days, so one deal is not counted twice.

## 1b. Wider news sources (decided by Ilia on 1 December 2026, see `docs/decisions.md`)

Goal: local press coverage, an awareness count (how many outlets write about a company each day), and deep research for single threads. Research and terms notes: `docs/data_sources.md`.

- [x] **RSS reader.** Built 2 December 2026 (`engine/sources/rss.py`, feed list with on/off switch and terms note in `engine/feeds.csv`). On: NOS economie and NOS algemeen. Off after the terms check: FD (terms not readable, HTTP 402), NU.nl and Telegraaf (terms not readable), E24 (forbids input to AI models), Naftemporiki (reuse not addressed), IEX and Beurs.nl (forbid copying and data mining). Original spec: One reader module for news site feeds (start: NOS economie, FD, NU.nl economie, Telegraaf financieel, Naftemporiki, E24). Read the feed's headline, summary, link and time only; never fetch the article pages. Store with both timestamps. Check each outlet's terms before adding it and note the result in `docs/data_sources.md`.
- [x] **GDELT bulk files, one week test.** Running from 2 December 2026 until 9 December (`engine/sources/gdelt.py`); English and translated knowledge graph files, matched on hand made short names. Original spec: Download the 15 minute files for 7 days. Measure before deciding (written before the test): number of articles naming an Amsterdam listed company per day; share of the company list with at least one article in the week; for every stock that moved more than 5% against the AEX, was there an article in the 24 hours before the close that EODHD and the RSS feeds did not have. Proposal for the bar: keep GDELT if it adds such an article in at least 1 of 10 mover cases.
- [x] **Google News search feeds, human scale only.** Built 2 December 2026 (`engine/sources/gnews.py`). One search per collector run, at most 30 a day, only for big movers and (later) watched companies; stops for 24 hours and tells Ilia when refused. Original spec: Ilia accepted the terms risk on 1 December 2026, with a limit. Rules (the numbers are the app's choice): at most 30 searches a day in total and at least 2 minutes apart; only for companies with an open thread or watch entry, or a day move above 5% against the AEX; company name in Dutch, English and the language of the countries it works in; store headline, outlet, link, publisher time and our first seen time, nothing else; never fetch through Google to the article. The reader identifies itself honestly in the User Agent. On any 403, 429 or challenge page it stops for 24 hours and tells Ilia. It is never disguised as a browser and never works around a block.
- [x] **Tavily search, free tier test** (helper built: `python3 -m engine.research "<query>" --thread <id>`, budget checks included; used by threads once they exist) (1,000 searches a month). Key is in `.env` (1 December 2026). **Risk accepted by Ilia on 1 December 2026, test may start.** Known terms risk: the terms bar using "AI Functionality or Outputs" in "financial investment decisions" (section 6.4, scope unclear) and license only "internal business purposes"; see `docs/data_sources.md`. Budget: at most 30 searches a day, at most 10 per thread. Measure (written before the test): share of threads where a search added a sourced fact our own sources did not have and that changed a layer result or the trade view. Proposal for the bar: a paid plan is worth asking Ilia about if that happens in at least 1 of 4 threads over a month.
- [ ] **Event Registry** ($90 a month): only if the options above fall short. First rerun the mover test on its free tokens. Ask Ilia before paying.
- [ ] **Wikipedia page views** per company and day. Reader built (`engine/sources/wikipedia.py`) but **switched off**: Wikimedia answers HTTP 429 to apps without contact details in the User Agent (2 December 2026). Needs a contact Ilia chooses (not his private email).
- [ ] **Awareness count.** Per company and day: number of headlines and of distinct outlets, by source and language. Stored from the first day, so history builds up.

- [x] **Company short names for matching** (`engine/company_names.csv`, hand made): first word matching caught words like "basic", "holland" and "semiconductor" and missed ASML and KPN. Ambiguous names (Shell, Magnum, ING, OCI, AMG, CTP) only count in full form or in capitals.
- [x] **Price history since 2005** (`python3 -m engine.history`): 408,071 daily prices for 530 lines, the AEX and IWDA. Delisted companies are not in it (survivorship bias for the test on past data).

## 1. Seven day source test

Goal: know what each source delivers for Dutch companies before the intake is built on it. Collect, measure, report. No AI analysis yet.

### Company list

- [x] EODHD exchange symbol list for `AS`, common stocks only, saved to `data/nl_companies.csv`: ticker, name, ISIN, flag for ISIN starting with NL, LEI (the AFM register matches on LEI, not ISIN), index membership (AEX, AMX, AScX, or none) as the size label that `docs/decisions.md` requires. *(Built 1 December 2026 in `engine/companies.py`, table `companies` in `data/tg.db`: 101 common stocks with an ISIN. LEI is filled from FinancialReports and MAR 19. Index membership is still missing: EODHD company data is not in our plan (HTTP 403), so it needs a hand list.)*
- [x] **Company name aliases.** Done 1 December 2026: 15 hand checked aliases (for example "ABN AMRO Bank", "Van Lanschot Kempen", "PB Holding"), stored items rematched daily. Every company on the list now has AFM items except a few ETFs and foreign lines. Tools: `python3 -m engine.companies unmatched | rematch | set '<name>' <ISIN>`. Open: two Amsterdam lines are both named Value8 (PREVA and VALUE); which is the ordinary share is not checked.
- [ ] **EODHD company list is incomplete.** It has 109 common stocks; 8 have no ISIN (a placeholder key `EODHD:<code>` is used). Some Amsterdam names return no prices at all (InPost, JDE Peet's, Ferrovial, Galapagos, Air France KLM, Euronext, Unibail); whether they are delisted in Amsterdam or missing at EODHD is not checked. The app covers only companies with EODHD prices.
- [ ] Name variants per company for matching: legal name, short name, ticker, and common Dutch forms (for example with and without "N.V.", "Koninklijke").
- [ ] Main venue per company (for example Envipco trades mostly in Oslo, in NOK; the Amsterdam line is thin). Flag dual listings.
- [x] Save a dated copy of the list every day (`data/companies/YYYY-MM-DD.csv`) to catch listings, delistings and takeovers. *(Built.)*

### Collector `scripts/source_test.py`

Every 30 minutes from 07:00 to 22:00 Amsterdam time, every 2 hours at night, unless a source says otherwise below.

- [x] **Every item** stores: source, source id, published time (as given, plus converted to UTC), first seen time (UTC), the time of the previous successful poll of that source, and a `backfill` flag. The first run of every source sets `backfill` to true for everything it finds, so old items never get a false first seen time. *(Built: table `items`, insert once per source and id, raw record kept.)*
- [x] **FinancialReports:** `GET https://api.financialreports.eu/filings/?countries=NL`, newest first, page only until a stored id, at most 3 pages a run (first run: at most 5). Every 30 minutes by day, every 3 hours at night. Store id, title, filing type, company, ISIN, release time, document URL, first seen, credits charged (`X-Credits-Charged` header). The hand test found `release_datetime` 30 to 80 minutes (once 8 hours) after the time printed on the document, so it looks like the vendor's ingestion time: for a sample of filings each day, read the document's own stated publication time and report the lag. Budget check: about 25 to 35 calls a day uses about 245 credits in 7 days; the hard stop stays at 400 a month. *(Built. Changed: paced to the monthly budget, about every 90 minutes by day and 6 hours at night, because the planned pace would hit the 400 stop around day 12.)*
- [x] **AFM:** XML export of the managers' transactions register every 2 hours from 08:00 to 22:00 (a daily poll can only measure delay in whole days). Store new `meldingid` values with their fields and first seen. For each new notice, fetch its detail page once (read every transaction row, a page may hold several) (at most 20 a day, 1 request every 3 seconds) and store transaction type, price, volume and value. Pattern A in step 4 needs the transaction type. *(Built for three registers: MAR 19, Wft and inside information. Changed: every 30 minutes by day and 2 hours at night, using the `DateFrom` filter with a 60 day window, plus a full export every Sunday night; 20 detail pages per run.)*
- [x] **EODHD news:** per company, `GET https://eodhd.com/api/news?s=<TICKER>.AS&limit=20`, every 2 hours by day, once at night. Store URL, title, date, tagged symbols, language, first seen, and the match result: which name variant or ticker matched, and where (title, or first 500 characters). Do not store article text. *(Built. The match check stores which variant matched: full name, first distinctive word or ticker.)*
- [x] **Marketaux:** `GET https://api.marketaux.com/v1/news/all?countries=nl`, every 30 minutes by day only. Store uuid, title, URL, published time, source, entity symbols, language, first seen. Per call, store the number returned and the total found the API reports, to see if the free plan caps coverage. No article text. *(Built. First call: 3 returned of 30,794 found.)*
- [x] **EODHD prices:** daily for all `AS` stocks (bulk endpoint if the plan allows it) and the AEX: open, high, low, close, adjusted close, volume. Poll from 17:45 every 15 minutes until the day's bar appears, then once more at 23:00. Record when the bar first appeared. The evening digest at 18:15 depends on this time. *(Built with the bulk endpoint (525 lines incl. IWDA) plus AEX.INDX.)*

### Storage, safety and monitoring

- [x] SQLite `data/source_test.db`, with tables named and shaped as the engine will use them (`items`, `companies`, `prices`, see `docs/roadmap.md`, "Rules every slice follows"). One reader module per source with the same interface. Run log `data/source_test.log` (time, source, new items, HTTP status, credits). *(Built as `data/tg.db`, one database for the whole engine.)*
- [x] **Keys never in logs.** EODHD and Marketaux take the key in the URL. Strip the query string before logging any URL, error or traceback. *(Built and tested: no key in log or database.)*
- [x] 1 request a second per source, back off on 429 and 5xx, stop FinancialReports at 400 credits a month. *(Built in `engine/net.py`.)*
- [x] **Basic monitoring from day one** (needs `TELEGRAM_CHAT_ID`, see step 2): a message when a source fails twice in a row or a run crashes, and one heartbeat message each evening with items per source and credits used. Check that the sender reports a failed send; `research_pipeline/notify.py` only logs it and carries on. *(Built: alerts on change only (a source failing twice, recovery, crash, credits). Ilia dropped the daily heartbeat on 1 December 2026; a silent watchdog alerts when no run finished for 90 minutes.)*
- [x] Schedule with a systemd user timer. *(Done with cron instead: every 15 minutes, works without a login session. Watchdog at minutes 7 and 37.)*

### Daily report

- [ ] **Idea flow.** Each week, count matches per pattern in step 4 (also patterns not yet sent as ideas). The hand test showed that idea flow, not data, is the main risk.
- [ ] **Did any source see it first?** For every Amsterdam stock that moved more than 5% against the AEX in a day (the app's threshold, not from a paper), check whether any source had an item on that company in the 24 hours before the close. In the hand test, Envipco fell 26% in four days before any item about the Greek investigation reached our sources; the cause is not verified (placement selling is another possible reason).

- [x] **Report script built** (2 December 2026, `python3 -m engine.report`, cron daily at 23:40). Numbers to `docs/source_test_report.md`, examples to `data/source_test_examples.md`. Includes the mover check. The weekly idea flow count follows once the step 4 patterns exist.
- [ ] Numbers go to `docs/source_test_report.md` (committed): new items and companies covered, delay (median and 90th percentile of first seen minus published, shown next to the poll interval, since a measured delay can never be shorter than the poll gap), EODHD news relevance share, FinancialReports counts by filing type and share of routine or foreign forms, AFM new dealings by transaction type and days from transaction to first seen, time the price bar appeared, overlap between sources, share of Dutch language items, Marketaux returned against total found, credits and calls used, errors. Backfill items, and items whose release time is 00:00 (date only, for example the Adyen dealings), are left out of all delay numbers.
- [ ] Example titles (at most 5 per source per day) go to `data/source_test_examples.md` only, never into git.

### After 7 days

- [ ] Write keep, drop or unsure per source at the top of the report.
- [ ] Keep collecting prices, AFM and FinancialReports without a break; they become the intake for steps 3 and 4 and the log that starts on day one. Stop only what served the test alone (for example the comparison counters), and the losing news source if one is dropped.

## 2. Telegram monitoring

- [ ] Find the chat id (see `docs/status.md`), add `TELEGRAM_CHAT_ID` to `.env`. Needed before step 1 starts.
- [ ] Sender: reuse `research_pipeline/notify.py` or write `scripts/telegram_notify.py`. Send only to `TELEGRAM_CHAT_ID`.
- [ ] **Alerts, immediately:** a source failing with 429 or 5xx twice in a row, a crashed run, FinancialReports credits above 400, a source with zero items for 6 hours on a trading day. Use a hand kept list of Euronext Amsterdam holidays (not scraped from the Euronext site) so weekends and holidays do not trigger it.
- [ ] **On start:** company count and which sources answered.
- [ ] **`/status` command:** small listener (getUpdates long polling, systemd user service), answers only `TELEGRAM_CHAT_ID` with the latest numbers.
- [ ] Style: follow "Telegram message style" in `CLAUDE.md` (everyday words, terms explained, Telegram HTML formatting).

## 3. Daily digests (rule based, no AI)

General rules for every digest:

- [ ] Every line is labelled: fact (with source link), research backed (with paper id and data years), or reasoning. *(Source links added to digests and watch messages on 3 December 2026.)*
- [ ] Every digest ends with "Context, not advice."
- [ ] "No news" is always written as "no news found in our sources", because the sources miss items.

Digests:

- [x] **Built 2 December 2026** (`engine/digest.py`, sent by the collector on weekdays: morning after 08:30, evening after 18:15 once closing prices are in). Preview: `python3 -m engine.digest morning|evening`. Changes from the spec: the AEX close comes from EODHD's delayed live quote when the daily index bar is late; movers need at least EUR 250,000 traded (app's choice); the morning digest also uses the AFM inside information register and the Wft register. Attention spikes and late filings wait for 3 days of history.

- [ ] **Morning, 08:30, "Overnight in Dutch stocks":** new AFM director dealings with type, price, volume and value (from the detail pages fetched in step 1), and notable FinancialReports filings grouped as results, guidance or warnings, buybacks, major holdings, management changes, other. Filter out Form 8.x, NAV reports and companies not on the Amsterdam list. At most 8 filings.
- [ ] **Evening, 18:15, "Today in Dutch stocks":** top 5 risers and fallers (close to close, with a stated minimum volume), each with its move against the AEX, volume against its 20 day average, and whether news or a filing was found that day; attention spikes once 3 days of history exist; late filings and dealings; one playbook line when an item matches a signal. No research line from card P88 on a one day move: the paper measured moves over a whole month (see step 4).
- [ ] Log every digest and the items in it to the database.
- [ ] Buy or sell wording allowed (private use only), always with evidence, window, what would prove it wrong, and costs. No price targets, no full article text, links allowed.

## 4. Watch items with follow up

- [x] **Built 2 December 2026** (`engine/watch.py`, run by the collector every 15 minutes). Patterns A, G and H create watch items; repeats of the same company and pattern within 30 days are logged but not shown. The start price is the first close after first seen. Each morning ended windows are checked against the AEX and the equal weighted Amsterdam average, with estimated costs (placeholder model, labelled as assumption). Tested on a copy of the database with October and November 2026 data: 3 insider buys, 6 completed buybacks and 11 share issues matched, 10 shown after duplicates. Not built yet: the monthly no news drop (log only) and `/why`.

- [ ] When an item matches a pattern in the table below, create a watch item. Use only these patterns; direction, window and paper come from this table.

  | Pattern | Trigger | Direction against the AEX | Window | Source |
  | --- | --- | --- | --- | --- |
  | A. Insider buying | Open market purchase by a CEO, CFO or director: AFM detail page shows "Soort transactie" Koop, a price above 0, a trading venue, a value of at least EUR 10,000 (the app's choice, not from a paper), and a price within 5% of that day's range. Exclude same day groups of same size trades by several managers (likely an employee share plan) and any lending, pledge or transfer | Beats | 6 months | Playbook signal A (P634, P6936, P5477). The opportunistic versus routine split needs 3 years of each insider's trades from the AFM register; until then label the item "not yet split" |
  | G. Buyback completion | Filing says a share buyback programme is completed (text check on FinancialReports buyback notices, which are already the most common Amsterdam filing) | Beats | 12 months, from the month after completion | Research card P488 (US 1979 to 2010, full text, before costs): 0.67% a month abnormal return in the 12 months after completion, against 0.21% a month after the authorization. Not a playbook core signal; it is a playbook candidate. Untested in NL |
  | H. New share issue (warning) | Company issues new shares for cash (placement or rights issue; FinancialReports CAP and SHA filings) | Trails | 12 months (the app's choice; P483 reports 1 month to 3 years, P5777 5 years) | Research cards P483 (US 1970 to 2003, full text, before costs) and P5777 (US 1970 to 1990, full text: SEO firms averaged 7% a year raw over 5 years, median 5 year return minus 8%). Shown as a warning on the company, never alone as a sell idea. Untested in NL |
  | No news monthly drop (log only) | Checked once a month, after the last trading day: the Amsterdam stocks with the largest fall over the calendar month, with no news or filing found in our sources during that month. How many to take is the app's choice (start with the bottom 5); the card gives no threshold | Beats | 1 month, starting at the close of the week after the month ends (the paper skips the first week) | Research library card P88 (US 1980 to 2000: no news losers gained 0.56% the next month, adjusted for size and book to market, not against an index). Not in the playbook; label it "research card, not a playbook signal". **Logged for the tally only, never sent as an idea:** 0.56% is far below the round trip cost of small stocks (about 3.81%, P5990) |
  | B. Estimate backed upgrade | Upgrade plus raised estimates | Beats | 1 month | Playbook signal B (P354). Needs analyst data we do not have; skip for now |
  | C. Big wording change in an annual report | Large text change against last year's report | Trails | 6 months | Playbook signal C (P6261). Needs report text comparison; later |
  | D. Late earnings date | Report date later than usual | Trails | Until the report | Playbook signal D (P5951). Needs an earnings calendar source we do not have; skip until we find one |
  | E. Downgrade or first going concern opinion | Rating downgrade or auditor going concern | Trails | 12 months | Playbook signal E (P5978, P3780). Needs rating and auditor opinion data we do not have; skip until we find a source |
  | F. Bad news at a linked company | | | | Skip: the playbook gives no single window |

- [ ] **Benchmark.** The AEX, using its price index; say so in every follow up. The papers used a market or size and book to market adjusted benchmark, and the AEX is large cap while the signals are stronger in small stocks. Also log the return against the equal weighted average of all Amsterdam stocks in the company list, as a second comparison. Over 6 to 12 months dividends matter; note that both sides are price returns.
- [ ] **Net of costs.** For every watch item also log an estimated round trip cost (broker fee plus half the bid ask spread on each side, from the size label until real spreads are measured) and show the result after costs next to the result before costs.
- [ ] **Size focus.** Mark items for AMX and AScX companies; the tally is shown per size group so the small and mid cap case can be judged on its own.
- [ ] **No look ahead.** The start price is the first close after the item's first seen time, never an earlier close. Log both the start price and the AEX level at that close.
- [ ] Every pattern line shows the paper and its data years, and that the evidence is from US data and untested on Dutch stocks.
- [ ] Append only table: id, created time, company, ticker, size label, pattern, paper, expected direction against the AEX, start close date, window end, price and AEX level at the start close. Log every match, also the ones not shown.
- [ ] Message: `WATCH #id company`, what happened, pattern line with paper and data years, `Expect: beats / trails the AEX by <date>.`, `Context, not advice.`
- [ ] Each morning, check ended windows: stock return minus AEX return, and minus the all stocks average. Message: `CHECK #id company: HIT or MISSED`, the size of the difference in percentage points (not only hit or missed, so small noise wins are visible), up to 3 news or filings from the window, running tally overall and per pattern, `Reply /why <id>`.
- [ ] **Tally honesty line** (playbook guardrail "Track record"): show how many checked items each pattern has and how far it is from meaning anything. Model's own calculation, not from the playbook: telling a 60% hit rate from 50% needs about 200 independent items, and 55% from 50% about 800. Items of the same company with overlapping windows are not independent.
- [ ] `/why <id>`: local model (settings from `research_pipeline`) explains the result from the window's filings, news titles and price path. Pass all numbers in; the prompt forbids new numbers. Starts with "Model's reasoning, not verified:". Under 120 words. Logged.
- [ ] Keep the watcher running until every open item is checked.

## 4b. Thread watcher ("watch next" that actually runs)

- [x] **Built 2 December 2026** (`engine/watch.py`, `engine/commands.py`). Every shown watch item gets two entries: any new announcement or news on the company (routine buyback updates and voting rights filings are ignored) and a date reminder at the window end. Telegram commands are read every collector run (answers within 15 minutes): `/status`, `/threads`, `/watch TICKER keyword YYYY-MM-DD`, `/extend ID YYYY-MM-DD`, `/close ID`. The table has the tree columns (parent, depth, interval, worth, anchor); branching and the judge come later.

Added 1 December 2026. Today "watch next" is only text; nothing follows it up.

- [ ] **Watch entries are data, not text.** Table `watch_next` (append only, with a separate status log): thread id, company (ticker and LEI), what to watch (a filing type such as results or buyback, a keyword such as "EPPO", a price move, or just a date), due date, created time. Add the columns the watch tree needs from the start, even if unused: parent entry, depth, check interval, last check time, state, worth score, id of the sourced fact it is anchored to (see `docs/design_watch_tree_and_scheduler.md`).
- [ ] **Match on every intake run.** Each new item (filing, AFM notice, news title) is checked against open watch entries by company and filing type or keyword. A match sends a Telegram message "Something you were watching happened", with the item, its link and the thread, and adds the item to the thread.
- [ ] **Dates.** Every morning at 08:00: entries and threads whose date has come send a reminder. If nothing happened, the message says so and offers `/extend <id> <date>` or `/close <id>`.
- [ ] **Telegram commands:** `/threads` lists open threads with their next date; `/watch <ticker> <keyword or filing type> <date>` adds an entry by hand.
- [ ] Until the light layer exists (engine version zero), watch entries come from the digests, the watch items of step 4, and Ilia's `/watch` commands. Later the light layer writes them.

## 5. Test on past data (backtest)

- [x] **First version built 2 December 2026** (`python3 -m engine.backtest`, report in `docs/backtest_report.md`). Patterns A, G and H with the live rules. G and H use the AFM inside information register back to 2005 (publication time known). A uses MAR 19 notices with detail pages: only 2025 and 2026 so far; detail pages for 2005 to 2024 (6,798 pages) are downloading in the background since 1 December 23:10 (about 5.7 hours, `scripts/afm_backfill.py`, Telegram message when done); rerun the test afterwards. *(Rerun 14 December 2026 with all 9,678 detail pages: A has 48 events, 48% hit, t 0.1; before 2020 most notices lack role, price or ISIN. Separate check A2 for notices without a role: 25 more events, 32% hit.)* Limits: survivorship (only companies on today's list), overlapping windows, AEX without dividends.

Live logging alone is too slow to prove anything: the MAR 19 register gave 12 insider buying cases in 2025 and 22 in 2026, counting a company once a month (measured 1 December 2026, see step 1a; the Wft register and foreign exchange purchases would add to this). At that rate 200 independent items take many years. So the patterns are tested on history first, and the live log confirms.

- [ ] Data: AFM notices 2005 to 2026 with detail pages (from step 1a), the second dealings source if found, FinancialReports history for buyback and share issue filings (check the credit cost first), EODHD daily prices for all Amsterdam stocks including delisted ones (check that the plan has them; survivorship matters), the AEX.
- [ ] Entry time: the AFM export has no publication time. Use the transaction date plus 3 business days (the legal reporting window) as the earliest possible first seen. App's choice, conservative, stated in the report.
- [ ] Rules exactly as in the step 4 table, fixed before looking at results. Write them into the report first.
- [ ] Results per pattern and per size group: hit rate, average and median return against the AEX and against the equal weighted Amsterdam average, after estimated costs, by year. Count of independent items.
- [ ] One report in `docs/backtest_report.md` (numbers only). Label it "history, not a promise".

## Later

- [ ] **Local search index and page reader** (idea of 1 December 2026, kept for later). A local search database over everything the app collects, as the first place every thread looks (free, private). A local page reader (for example trafilatura) for sites whose terms allow it. Tavily and Google News then serve only to find things outside our own sources.

- [ ] **Watch tree and scheduler.** Design proposal in `docs/design_watch_tree_and_scheduler.md` (waits for Ilia's answers to its four choices). Built in slices: columns in step 4b, the job queue with the first model job, the judge and tree growth with engine version zero.
- [ ] **Fund benchmark.** Collect `IWDA.AS` daily (adjusted close) with the other prices. Add it as a third comparison line in the watch item checks and in the yearly result.
- [ ] **Trade notebook, first version.** A Telegram command `/trade` to log Ilia's own trades: date, company, side, size, price, costs, the watch item or thread it relates to (if any), and a required field for his reasoning, written before the result is known. Append only. Monthly report: his trades against the app's watch items and against the fund. Broker connection comes later (see `docs/roadmap.md`).
- [ ] Light layer model test: about 200 hand labelled Dutch items, measure error rate and speed of one or two local models.
- [ ] Technical spec of the engine: database tables, API, light layer prompt, log format.
- [ ] Engine version zero: intake, light layer, threads, Quick thinking (Facts, Pattern, Price and volume), log.
- [ ] Measure the success measure in `docs/decisions.md`: Recommended against All news, once the feed has both tabs.
- [ ] Terms check for EODHD news, Marketaux and the AFM register, written into `docs/data_sources.md`. FinancialReports terms forbid "systematic extraction" (`docs/data_sources_checks.md` section 6); confirm that polling for personal use is fine.
- [ ] Research round 3 (Europe evidence first) with `research_pipeline`, writing to `research/v2`.
