# Decisions

Last updated: 1 December 2026

Entries without a date were made on or before 12 November 2026. When a later decision replaces an earlier one, the earlier one stays here, marked as replaced.

## Decided

* **Product shape.** A feed with a light thinking layer on every item, two tabs (Recommended and All news), threads of linked news, and a Run thinking button that runs the layers as tests.
* **Depth in version zero.** Quick only (Facts, Pattern, Price and volume).
* **Markets.** Europe first, not the US. Start with the Netherlands plus three big markets (proposed: Germany, France, United Kingdom). *Replaced on 1 December 2026 by "Netherlands only first".*
* **No watchlist limit.** Read all news. Track a company when its news looks important enough.
* **Company size is always stored.** Research shows signals are stronger in small stocks but trading them costs far more (round trip about 3.81% for the smallest against 0.57% for the largest, P5990). Every item carries a size label and small stocks get a cost warning.
* **First interface.** Telegram. Start with a private channel, open it to others later by hand. *Limited on 1 December 2026: see "Personal use only".*
* **Proof.** Nothing is concluded before it is tested. Ilia forward tests through the log. The log starts on day one and is never edited.
* **Success measure.** After three months, did Recommended items come before unusual price moves more often than All news items did?

* **One repository.** Everything needed for development lives in this repository, including the research text files under `research/`. The research database and the PDFs stay on the Spark.

* **No paid data.** Version zero uses free sources only. (18 November 2026) *Replaced on 1 December 2026 by "Paid data is OK, kept small".*

* **Netherlands only first.** Version zero covers Dutch listed companies. Germany, France and the UK come after the Dutch test works. (1 December 2026)
* **Paid data is OK, kept small.** Ilia is ready to pay for general news and filings. Plan: EODHD EOD Historical Data ($19.99 a month, prices plus its news feed), FinancialReports free key for filings, AFM registers free. Marketaux Basic ($29 a month) only if EODHD's news misses Dutch companies. Replaces the earlier "no paid data" decision of 18 November. (1 December 2026)

* **Watch patterns.** Watch items use only the pattern table in `docs/backlog.md` step 4: A with a 6 month window, the no news drop from card P88 with a 1 month window, D only with a known report date, F skipped, AEX as benchmark. (1 December 2026)
* **Nothing built yet.** The Telegram, digest and watch prompts of 1 December were specs, not running code. They live in `docs/backlog.md` and are built on the Spark in order. (1 December 2026)

* **Keys in the project root.** `.env` lives in the repository folder, git ignored, mode 600. (1 December 2026)
* **Personal use only.** Everything the app sends goes to Ilia alone. Opening the Telegram channel to others, or the subscription ideas in `docs/product_concept.md`, needs a licence check per source first, as `CLAUDE.md` requires. (1 December 2026)
* **Card P88 used as in the paper.** The no news drop pattern uses a fall over a whole calendar month with no news found that month, and starts one week after the month ends. It is not applied to one day moves, and the evening digest carries no P88 research line. The paper's 0.56% is adjusted for size and book to market, not measured against the AEX. (1 December 2026, after the plan review)
* **Source test changes.** Basic Telegram alerts and a daily heartbeat run from the first day of the source test. First runs are marked as backfill. AFM is polled every 2 hours with detail pages for new notices. Prices, AFM and FinancialReports keep running after day 7. Example titles stay in `data/`, never in git. Details in `docs/backlog.md` step 1. (1 December 2026, after the plan review)
* **Second benchmark.** Watch items are compared with the AEX and, as a second line, with the equal weighted average of all Amsterdam stocks in the company list. The start price is the first close after first seen. (1 December 2026, after the plan review)
* **Patterns D and E wait for data.** Neither has a data source yet (earnings calendar; ratings and auditor opinions). Both are skipped until one is found. (1 December 2026)

* **The bar to beat.** *(Benchmark replaced the same day, see "The bar to beat is a world index ETF".)* The 1895 Wereld Aandelen Enhanced Index Fonds (Class D Inc), after its fees. Ilia's results count after trading costs and taxes, over the same period. One year is not enough to judge; compare over the same windows the log covers. Ilia reported a return of about 12% this year; not checked by the app yet. (1 December 2026)
* **Few, slow, well reasoned ideas.** The app aims at a small number of ideas with months long windows, each with its evidence, expected direction, window, what would prove it wrong, and costs. Measured net of costs. Small and mid caps (AMX, AScX) are tracked as their own group. (1 December 2026)
* **Trade notebook.** Ilia's own trades are logged with his reasoning, append only, first through a `/trade` Telegram command, later in the app with a broker import. (1 December 2026)
* **Learning is a far future goal.** Lessons that adapt to a trader's reasoning and mistakes, built on the research library. Only after the notebook has data, and only after the legal check if others use it. (1 December 2026)

* **Trade wording for private use.** The app may suggest trades in buy or sell wording in messages to Ilia only. Each suggestion carries its evidence, window, what would prove it wrong, and estimated costs. Still no price targets, and the app never trades. How this works for other users is decided later, with a legal check. Replaces the earlier "never says buy or sell" rule for private use. (1 December 2026)

* **Pattern A filters (app's choices, not from a paper).** An insider buy counts only when the AFM detail page shows Koop, a price above 0, a trading venue, a value of at least EUR 10,000, and a price within 5% of that day's range. Same day groups of same size trades by several managers (likely a share plan) and any lending, pledge or transfer are excluded. Reason: the hand test found false buys at Envipco (lending) and a.s.r. (likely share plan). (1 December 2026)
* **Mover coverage check.** The source test checks, for every stock that moves more than 5% against the AEX in a day (the app's threshold), whether any source had an item on it in the 24 hours before. (1 December 2026)

* **Patterns G and H added.** Buyback completion (entry, 12 months, P488) and new share issue (warning only, 12 months, P483 and P5777) join the pattern table. Both use filings we already collect. All evidence is US data, before costs, untested in NL. (1 December 2026, after the Fable review of the hand test)
* **No news monthly drop is log only.** Its 0.56% a month (P88) is far below small stock trading costs (about 3.81%, P5990), so it is counted in the tally but never sent as an idea. (1 December 2026)
* **Proof comes from history first.** A test on past data (backlog step 5) checks each pattern on Amsterdam stocks before live ideas count for much; the live log confirms. Reason: 200 independent live items would take years. (1 December 2026)
* **Director dealings coverage is checked before the collector.** The AFM export misses most large caps; backlog step 1a finds the second source, checks the AFM terms and backfills detail pages. (1 December 2026)

* **Success measure timing.** The feed (Recommended against All news) is judged at three months. The patterns are judged on the test on past data (step 5) plus 12 months of live log. (1 December 2026)
* **Keep "Context, not advice."** at the end of every signal and trade message. (1 December 2026)
* **Paid data asked case by case.** Ilia agrees that extra FinancialReports credits or EODHD Fundamentals may be needed; each purchase is still asked first. (1 December 2026)
* **The bar to beat is a world index ETF.** The 1895 fund was only an example. The app uses iShares Core MSCI World UCITS ETF, accumulating, traded in Amsterdam (`IWDA.AS` on EODHD, adjusted close), because dividends are reinvested and the price is in our data. It returned 15.5% from 28 Nov 2025 to 30 Nov 2026 (EODHD adjusted close). Replaces the 1895 fund in "The bar to beat"; the AEX stays the comparison for single ideas. (1 December 2026, the ETF choice is Claude's proposal, Ilia said any fund is fine)
* **No broker yet.** Costs use a placeholder model until Ilia picks a broker: a fixed fee per trade plus half the spread per side, both stored as settings and labelled "assumption". Choosing a broker is Ilia's task, not the app's. (1 December 2026)

* **Three more AFM registers in use** (proposed by Claude, accepted by Ilia on 1 December 2026). The Wft directors register (dealings of large caps), the inside information register (press release titles with publication time) and, later, net short positions. All free; AFM terms allow reuse with source credit. (1 December 2026)
* **Speed is not the edge** (proposed by Claude, accepted by Ilia on 1 December 2026). The AFM releases filings a median of about 3 hours after the issuer, and FinancialReports follows the AFM. The app's patterns run for months, so this delay is accepted; no money is spent on faster feeds for now. (1 December 2026)

* **Telegram messages for a casual reader.** Everyday words, terms explained, bottom line first, Telegram HTML with fixed label icons (📌 fact, 📚 research, 💭 reasoning; ✅ was dropped because it reads as approval) and a short glossary. Rules in `CLAUDE.md`, "Telegram message style". Replaces the earlier "plain text, no emojis" style. (1 December 2026, Ilia's request)

* **Wider news sources.** RSS feeds of news sites: yes, headlines and summaries only. Google News search feeds: yes, at human scale with a daily cap; Ilia accepts the terms risk (Google's robots file disallows the feeds and its old terms forbid robots). Ilia's words were "a limit" and "humanistic to not be blocked". Claude's reading, confirmed by Ilia on 1 December 2026: a small human sized volume, an honest reader identity, stop when blocked, never disguised as a browser and no workaround. Facts Ilia did not have when deciding: the Envipco timing check (same afternoon explanation, no early warning), and that the feed is untested with the app's own User Agent. GDELT bulk files: one week test. Tavily: test the free 1,000 searches a month, a paid plan only if it proves useful. Event Registry: only if proven useful. Details and caps in `docs/backlog.md` step 1b. (1 December 2026, Ilia)
* **Watch next becomes a watch tree with a scheduler.** Watch items are checked as a routine, can branch into sub topics and related news, and a judging mechanism stops the branching. Deep research only for worthy items; each thread ends in act or forget. All thinking work gets a priority order so watch items never crowd out the primary goals. (1 December 2026, Ilia's direction. The detailed design in `docs/design_watch_tree_and_scheduler.md` is Claude's proposal and waits for Ilia.)

* **Wikipedia page views** are used as a free attention gauge, knowing it mostly helps for large companies. (1 December 2026, Ilia)
* **Watch tree depth cap: 20.** Ilia wants a very high ceiling, not 3. The other judge rules (can it change the decision, is anything new arriving, budget, end date) still stop a branch much earlier; 20 is only the last safety stop. (1 December 2026, Ilia; reading to confirm)

* **Tavily: terms risk accepted.** Ilia starts the free tier test knowing that the terms license "internal business purposes" only and bar "AI Functionality or Outputs" in "financial investment decisions" (section 6.4, scope unclear), and that Tavily keeps queries. The practical risk is a closed account. Search results feed a thread's reasoning; Ilia decides himself. (1 December 2026, Ilia)

* **No daily heartbeat.** Ilia will notice when messages stop. The collector alerts only on a change (a source failing twice, recovery, a crash, the credit limit); a silent watchdog alerts when no run finished for 90 minutes. (1 December 2026, Ilia)
* **Cron instead of a systemd timer.** Cron runs without a login session (linger is off on the Spark). One line every 15 minutes; each source decides if it is due. (1 December 2026)
* **AFM polled every 30 minutes by day.** The `DateFrom` filter makes each download small (about 40 to 300 KB), so polling more often than the planned 2 hours is still polite, and the delay measure is finer. (1 December 2026)
* **FinancialReports paced to its budget.** The free AFM registers carry the 30 minute timing; FinancialReports polls about every 90 minutes by day within the monthly 400 credit stop. (1 December 2026)

* **App choices made while building steps 1b to 5** (2 December 2026, Claude's choices, open to change by Ilia):
  * Watch items: one shown item per company and pattern within 30 days; repeats and second sources are logged but not shown.
  * Costs: placeholder model until Ilia picks a broker: EUR 3 fee per trade on a EUR 5,000 position, plus a half spread per side of 0.1% (large, over EUR 20m traded a day), 0.3% (mid, over EUR 2m) or 1.0% (small). Not measured; always labelled as an assumption.
  * Evening movers list: only stocks with at least EUR 250,000 traded that day.
  * AEX close: taken from EODHD's delayed live quote after 17:45 when the daily index bar is late; the official bar replaces it.
  * Watch entries made automatically look at AFM and FinancialReports items only, and send at most one message per entry per day.
  * Test on past data: pattern A entry at the transaction date plus 3 business days (the register has no publication time); G and H at the AFM release time, or the company's publication time plus one business day for older announcements.
  * News feeds: only NOS is switched on; other outlets stay off until their terms are checked. Wikipedia page views are off until Ilia chooses a contact for the User Agent.
  * Prices are refreshed in full every Sunday morning, so all closes stay on one dividend and split adjusted basis.

* **Links to sources in messages.** Every item a Telegram message cites carries a link to its source page when we have one. The app only links; it never fetches the article. Only addresses that were checked to open: AFM press releases use their page in the AFM register. (3 December 2026, Ilia's request)
* **Ilia's second Telegram account.** The bot sends to Ilia's own accounts only: `TELEGRAM_CHAT_ID` (main) plus `TELEGRAM_EXTRA_CHAT_IDS` (comma separated). This is still private use. Accounts of other people stay closed until the licence check per source. Commands are answered in the chat that asked. Unknown senders get no answer; their chat id is kept in the database state so Ilia can add his own new account. (14 December 2026, Ilia)
* **Old AFM press releases never count as news.** An AFM press release published more than 7 days before we first see it is stored as backfill, so detection, digests and follow ups skip it. Reason: on 13 December 2026 the weekly full export brought in 16,160 releases from 2021 to 2024 that the AFM had re-registered under new ids, and they made 117 false watch items. The 7 days are the app's choice. (14 December 2026)
* **False watch items are voided, never edited.** A `void` event in `watch_events` marks a watch item as made in error; its follow up entries get `closed` rows. Voided items are left out of start prices, result checks, the hit tally, the duplicate check and /status. A watch item hidden by mistake gets a `shown_late` event, its follow up entries, and is then treated as shown. (14 December 2026)

* **Wft directors register in the test on past data as pattern AW, not yet live.** A buy is inferred from a rise in ordinary shares or depositary receipts with a value per share above 0, in EUR, not under discretionary management, at least EUR 10,000, no option exercise or vesting in the same notice, value per share within 5% of the day's range (a missing price bar fails), no group of 3 or more persons on the same day. Entry: obligation date plus 3 business days. Reported apart from A, with a row without persons who have more than 20 raw buys. All thresholds are the app's choices. Rule written before returns were computed. Not wired into live watch items: the result shows no clear edge, and live use is Ilia's call. (14 December 2026)
* **Pattern A notices without a role** are counted only in a separate check (A2) of the test on past data, never live. Added after the A results were seen, so it is not evidence for the pattern. (14 December 2026)

## Open

* Wikipedia page views: Wikimedia wants contact details in the User Agent. Which contact (a project email or URL, never Ilia's private email)?
* News sites with unreadable or restrictive terms (FD, NU.nl, Telegraaf, Naftemporiki, E24, IEX, Beurs.nl): check by hand or leave off.

* Watch tree and scheduler: Ilia set "a limit of 20, something very big" (recorded as the depth cap; to confirm whether he meant depth or the number of threads with deep research). Still open: number of threads with deep research, whether the judge asks Ilia, deep research at night.
* The bars for "proven useful" in backlog step 1b (GDELT 1 of 10 mover cases, Tavily 1 of 4 threads) are Claude's proposals.


* Which model runs the light layer, and its measured error rate on a labelled test set.
* Research round 3 themes and order (Europe evidence first).
