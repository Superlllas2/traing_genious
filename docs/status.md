# Status

Last updated: 14 December 2026.

## Done

* Product concept, playbook, decisions log and data source plan in `docs/`.
* Research library v1 imported to `research/v1`, pipeline code in `research_pipeline/`.
* Data source checks run from the Spark (18 and 19 November 2026). Results in `docs/data_sources_checks.md`.
* Decided: Netherlands only first, small paid budget (EODHD about $20 a month).
* API keys for EODHD, FinancialReports and Marketaux are in `.env` on the Spark (move it from `~/.env` to the project root). All four test calls returned data on 1 December 2026.
* SSH from the Mac works through the NVIDIA Sync entry (`ssh SparkD13E`, Tailscale address).
* Plan review by Fable 5.2 (1 December 2026). Backlog, decisions and data sources updated: hand test added as step 0, monitoring and more fields moved into the source test, card P88 now used on monthly moves as in the paper, second benchmark, labels on digests. See `docs/decisions.md`.
* Step 0 hand test done (1 December 2026). Three threads written by hand: Envipco, a.s.r., Alfen. Notes in `data/hand_test.md` (not in git). Conclusions:
  * Finding events and grouping them by company works well with FinancialReports and AFM.
  * Insider dealings need the AFM detail page: the Envipco "acquisitions" were share lending for a placement, and the a.s.r. "purchases" looked like an employee share plan (model's reasoning, not checked) (17% below market, about EUR 2,400 each). Pattern A rules tightened in the backlog.
  * News coverage is the weak spot: EODHD had 0 Envipco articles, and nothing about the Greek investigation reached our sources before the stock fell 26% in four days (cause not verified; placement selling is another possible reason). Marketaux free returns only 3 articles per call.
  * FinancialReports `release_datetime` is 30 to 80 minutes after the time printed on the document (once 8 hours). Delay measured against it is too small; step 1 now checks the document's own time.
  * Only one of three events touched a researched pattern, and weakly. Most items belong in All news.
  * Some filings are in Dutch, and one company trades mainly in Oslo.
* Fable review of the hand test (1 December 2026). Main finding, checked: the AFM export misses most large caps (131 issuers since 2005; ASML, Philips, Ahold, KPN have none). Rough idea flow for pattern A: 14 to 56 a year, depending on the unknown share of real purchases. Changes: new backlog step 1a (dealings coverage, AFM terms, detail page backfill), patterns G (buyback completion) and H (share issue warning), no news drop made log only, new step 5 (test on past data), weekly idea flow count.
* Step 1a mostly done (1 December 2026, while Ilia drove home): the missing dealings are in the AFM Wft directors register; the inside information, short positions and major holdings registers also have free exports. AFM terms allow reuse with source credit. FinancialReports appears to take most Dutch filings from the AFM (31 of 43 matched items had the same release time to the second), and the AFM releases them a median of about 3 hours after the issuer publishes. Coverage: 66 of 78 Dutch ISIN companies had dealings in 2026 across both registers, against 29 in MAR 19 alone. Raw insider buy candidates from the Wft register: at most about 84 to 115 a year. This is an upper bound from a proxy (approximate name matching, unchecked meaning of the value per share field, no removal of deals also in MAR 19, includes major shareholders and routine monthly buyers). The real number is lower; to be measured.
* Insider buying measured on the MAR 19 register (1 December 2026, `scripts/mar19_purchase_funnel.py`): after all pattern A filters 70 notices in 2025 and 68 in 2026, which is 12 and 22 cases counting a company once a month (9 and 18 without the two largest repeat buyers). A few buyers dominate, purchases in USD or GBP on foreign exchanges are not counted, and the Wft register is not included yet. Table in `docs/backlog.md` step 1a.
* Ilia decided on wider news sources (RSS, capped Google News, GDELT test, Tavily free test) and asked for a watch tree with a scheduler. New backlog step 1b and a design proposal in `docs/design_watch_tree_and_scheduler.md`.
* Envipco timing check: local press explained the fall on the afternoon of 26 November but gave no early warning. Details in `docs/data_sources.md`.
* Step 1 collector built and running (1 December 2026, `engine/`): first run stored 82,448 inside information announcements, 6,174 Wft notices, 9,643 MAR 19 notices (moved from the download), 531 price lines, 113 news articles and 500 filings. Tests passed: repeat run adds nothing and keeps first seen times, killed run recovers, failure alerts fire once with one recovery message, no key in log or database.
* Step 1b readers built (2 December 2026): NOS feeds, capped Google News, GDELT one week test, Tavily helper. Wikipedia switched off (Wikimedia wants contact details). Most other news sites are off after the terms check. Company matching now uses a hand made short name list. Price history since 2005 downloaded.
* Steps 3, 4, 4b and a first step 5 built (2 December 2026): digests, watch items with window checks, the thread watcher with Telegram commands, and the test on past data (`docs/backtest_report.md`).
* News links (3 December 2026): every item cited in a Telegram message now carries a "link" to its source page: evening movers ("news found", first headline only), the pattern line, morning filings and director deals, watch alerts, watch checks and new watch items. AFM press releases link to their page in the AFM inside information register (`details?id=` plus the formid; checked by hand for a new and an old id). The 82,467 stored press releases got this address filled in once. Message length now counts visible text; Telegram accepted a test with 8,378 raw characters of long links.

* Test on past data rerun (14 December 2026) with all 9,678 MAR 19 detail pages. Insider buying (A): 48 events since 2020, 48% hit, t 0.1, small caps negative. Before 2020 the register mostly lacks role, price or ISIN; a separate check without role (A2) adds 25 events, 32% hit. New: insider buying in the Wft register (AW), 302 events from 2007, 53% hit, plus 0.3 points against the average Amsterdam share, t 0.9; large caps 66% hit on 56 events. Buyback completion (G): 165 events, 58% hit, t 2.9. Share issue warning (H): 103 events, 64% trailed. All history, not a promise: survivorship bias, overlapping windows, rules partly the app's choices.

## In progress

* Telegram bot: created, chat id found on 1 December 2026 and added to `.env` as `TELEGRAM_CHAT_ID`. Test message sent and delivered on 1 December 2026 (private chat).
* False watch messages (14 December 2026): on Sunday 13 December the weekly full AFM export brought in 16,160 old press releases (2021 to 2024) under new AFM ids. That made 117 watch items (46 sent), 6 follow up messages and a Monday morning digest of 4,639 "overnight" announcements. Fixed: old AFM releases are now stored as backfill, the 117 items are voided (`scripts/void_afm_reissue.py`). The 16,160 rows stay in `items` with backfill 0 (unchanged; they no longer trigger anything). The real Vivoryon share placement of 14 December (watch #120), first hidden as a duplicate of a false item, was sent late the same day with Ilia's yes.
* Second Telegram account (14 December 2026): Ilia's own second account can get every message. Its chat id goes in `.env` as `TELEGRAM_EXTRA_CHAT_IDS`. Chat ids of unknown senders are kept in `source_state` (`telegram_commands`, `unknown_chats`).

## Running on the Spark

* **Collector** (`python3 -m engine.collect`), cron every 15 minutes since 1 December 2026, 23:15. Sources: AFM inside information, MAR 19 and Wft registers, EODHD prices and news, Marketaux, FinancialReports. Database `data/tg.db`, log `data/source_test.log`, cron output `data/cron.out`.
* **Digests**: sent by the collector on weekdays, morning after 08:30 and evening after 18:15 (`engine/digest.py`). First morning digest: Wednesday 2 December.
* **Watch items and Telegram commands**: run by the collector every 15 minutes (`engine/watch.py`, `engine/commands.py`). Commands: /status, /threads, /watch, /extend, /close.
* **Report** (`python3 -m engine.report`), cron daily at 23:40: writes `docs/source_test_report.md`.
* **Watchdog** (`python3 -m engine.watchdog`), cron at minutes 7 and 37: alerts when no collector run finished for 90 minutes.
* The cron table also holds an older `@reboot` line for `trading_researcher`; keep it.
* To stop: `crontab -e` and remove the two Trading Genious lines.

## Open problems

* EODHD's company list is incomplete: 8 lines without ISIN, and InPost, JDE Peet's, Ferrovial, Galapagos, Air France KLM, Euronext and Unibail return no prices. The app only covers companies with EODHD prices.
* Only the NOS feeds are on; most news sites' terms are restrictive or unreadable. Wikipedia is off.
* The history test (`docs/backtest_report.md`) is a first look: insider buying has only 20 events until the old detail pages are in; survivorship bias; overlapping windows.

* EODHD news for `ASML.AS` returned an unrelated article (Seagate). Relevance must be measured in the source test.
* FinancialReports `countries=NL` includes companies listed outside Amsterdam and routine forms.
* `docs/product_concept.md` still describes four markets and subscriptions in its build order and delivery sections. `docs/decisions.md` now overrides both (Netherlands only first, personal use only).
* Success measure timing is open: watch windows of 6 and 12 months against a three month check.

## Next

* The 7 day source test ended around 8 December. Still to write: keep, drop or unsure per source (and the GDELT verdict), leaving out 13 December (old AFM releases distort its delays).
* Ilia to decide: should Wft insider buys (AW) become live watch items, given no clear edge in the test? Same question for pattern A itself.
* Backlog step 1a leftovers: purchases on foreign exchanges, overlap of FinancialReports with the AFM registers.
