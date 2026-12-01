# Backlog

Build steps in order. Each step has a short spec. Read `CLAUDE.md` for the rules and `docs/roadmap.md` for where each step fits in the final system.

## 1. Seven day source test

Goal: know what each source delivers for Dutch companies before the intake is built on it. Collect, measure, report. No AI analysis yet.

- [ ] **Company list.** EODHD exchange symbol list for `AS`, common stocks only, saved to `data/nl_companies.csv` (ticker, name, ISIN, flag for ISIN starting with NL).
- [ ] **Collector** `scripts/source_test.py`, every 30 minutes from 07:00 to 22:00 Amsterdam time, every 2 hours at night:
  * FinancialReports: `GET https://api.financialreports.eu/filings/?countries=NL`, newest first, page only until a stored id. Store id, title, filing type, company, ISIN, release time, document URL, first seen time, credits charged (`X-Credits-Charged` header).
  * AFM: daily at 08:00, XML export of the managers' transactions register. Store new `meldingid` values with their fields and first seen time.
  * EODHD news: per company, `GET https://eodhd.com/api/news?s=<TICKER>.AS&limit=20`, every 2 hours by day, once at night. Store URL, title, date, tagged symbols, first seen, and one boolean: does the title or first 500 characters mention the company name or ticker. Do not store article text.
  * Marketaux: `GET https://api.marketaux.com/v1/news/all?countries=nl`, every 30 minutes by day only. Store uuid, title, URL, published time, source, entity symbols, first seen. No article text.
  * EODHD prices: daily at 23:00, last day prices for all `AS` stocks (bulk endpoint if the plan allows it) and the AEX.
- [ ] **Storage** SQLite `data/source_test.db`. Run log `data/source_test.log` (time, source, new items, HTTP status, credits). Never log keys.
- [ ] **Schedule** with a systemd user timer or cron.
- [ ] **Safety:** 1 request a second per source, back off on 429 and 5xx, stop FinancialReports at 400 credits a month.
- [ ] **Daily report** `docs/source_test_report.md`, numbers only plus at most 5 example titles per source per day: new items and companies covered, delay (median and 90th percentile of first seen minus published), EODHD news relevance share, FinancialReports counts by filing type and share of routine or foreign forms, AFM new dealings and days from transaction to first seen, overlap between sources, credits and calls used, errors.
- [ ] **After 7 days:** stop the collector part that only serves the test, and write keep, drop or unsure per source at the top of the report.

## 2. Telegram monitoring

- [ ] Find the chat id (see `docs/status.md`), add `TELEGRAM_CHAT_ID` to `.env`.
- [ ] Sender: reuse `research_pipeline/notify.py` or write `scripts/telegram_notify.py`. Send only to `TELEGRAM_CHAT_ID`.
- [ ] **Alerts, immediately:** a source failing with 429 or 5xx twice in a row, a crashed run, FinancialReports credits above 400, a source with zero items for 6 hours during the day.
- [ ] **On start:** company count and which sources answered.
- [ ] **`/status` command:** small listener (getUpdates long polling, systemd user service), answers only `TELEGRAM_CHAT_ID` with the latest numbers.
- [ ] Style: plain text, short lines, numbers first, no emojis.

## 3. Daily digests (rule based, no AI)

- [ ] **Morning, 08:30, "Overnight in Dutch stocks":** new AFM director dealings (fetch the detail page only for new notices, at most 20 a day, 1 request every 3 seconds, to add type, price, volume, value), and notable FinancialReports filings grouped as results, guidance or warnings, buybacks, major holdings, management changes, other. Filter out Form 8.x, NAV reports and companies not on the Amsterdam list. At most 8 filings.
- [ ] **Evening, 18:15, "Today in Dutch stocks":** top 5 risers and fallers (close to close, with a stated minimum volume), each with volume against its 20 day average and whether there was news or a filing that day; one research note line when relevant (no news drops tend to reverse, drops on bad news tend to drift, P88, US data 1980 to 2000); attention spikes once 3 days of history exist; late filings and dealings; one playbook line when an item matches a signal.
- [ ] Log every digest and the items in it to the database.
- [ ] No buy or sell wording, no full article text, links allowed.

## 4. Watch items with follow up

- [ ] When a digest item matches a pattern in the table below, create a watch item. Use only these patterns; direction, window and paper come from this table.

  | Pattern | Trigger | Direction against the AEX | Window | Source |
  | --- | --- | --- | --- | --- |
  | A. Insider buying | Open market purchase by a CEO, CFO or director (AFM register) | Beats | 6 months | Playbook signal A (P634, P6936, P5477). The opportunistic versus routine split needs 3 years of each insider's trades from the AFM register; until then label the item "not yet split" |
  | No news drop | Fall in the evening digest's bottom 5 with no news or filing found that day | Beats | 1 month | Research library card P88 (US 1980 to 2000: no news losers gained 0.56% the next month). Not in the playbook; label it "research card, not a playbook signal" |
  | B. Estimate backed upgrade | Upgrade plus raised estimates | Beats | 1 month | Playbook signal B (P354). Needs analyst data we do not have yet; skip for now |
  | C. Big wording change in an annual report | Large text change against last year's report | Trails | 6 months | Playbook signal C (P6261). Needs report text comparison; later |
  | D. Late earnings date | Report date later than usual | Trails | Until the report | Playbook signal D (P5951). Only when the report date is known |
  | E. Downgrade or first going concern opinion | Rating downgrade or auditor going concern | Trails | 12 months | Playbook signal E (P5978, P3780) |
  | F. Bad news at a linked company | | | | Skip: the playbook gives no single window |

- [ ] The benchmark is the AEX. That is the app's choice; the papers used a market or sector benchmark. Say so in the follow up message.
- [ ] Every pattern line shows the paper and its data years, and that the evidence is from US data and untested on Dutch stocks.
- [ ] Append only table: id, created time, company, ticker, pattern, paper, expected direction against the AEX, window end, price and AEX level at creation. Log every match, also the ones not shown.
- [ ] Message: `WATCH #id company`, what happened, pattern line with paper and data years, `Expect: beats / trails the AEX by <date>.`, `Context, not advice.`
- [ ] Each morning, check ended windows: stock return minus AEX return. Message: `CHECK #id company: HIT or MISSED`, the numbers, up to 3 news or filings from the window, running tally overall and per pattern, `Reply /why <id>`.
- [ ] `/why <id>`: local model (settings from `research_pipeline`) explains the result from the window's filings, news titles and price path. Starts with "Model's reasoning, not verified:". Under 120 words. Logged.
- [ ] Keep the watcher running until every open item is checked.

## Later

- [ ] Light layer model test: about 200 hand labelled Dutch items, measure error rate and speed of one or two local models.
- [ ] Technical spec of the engine: database tables, API, light layer prompt, log format.
- [ ] Engine version zero: intake, light layer, threads, Quick thinking (Facts, Pattern, Price and volume), log.
- [ ] Research round 3 (Europe evidence first) with `research_pipeline`, writing to `research/v2`.
