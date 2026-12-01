# Status

Last updated: 1 December 2026.

## Done

* Product concept, playbook, decisions log and data source plan in `docs/`.
* Research library v1 imported to `research/v1`, pipeline code in `research_pipeline/`.
* Data source checks run from the Spark (18 and 19 November 2026). Results in `docs/data_sources_checks.md`.
* Decided: Netherlands only first, small paid budget (EODHD about $20 a month).
* API keys for EODHD, FinancialReports and Marketaux are in `.env` on the Spark (move it from `~/.env` to the project root). All four test calls returned data on 1 December 2026.
* SSH from the Mac works through the NVIDIA Sync entry (`ssh SparkD13E`, Tailscale address).
* Plan review by Fable 5.2 (1 December 2026). Backlog, decisions and data sources updated: hand test added as step 0, monitoring and more fields moved into the source test, card P88 now used on monthly moves as in the paper, second benchmark, labels on digests. See `docs/decisions.md`.

## In progress

* Telegram bot: created; chat id not found yet (getUpdates returned nothing on 1 December). Check the raw getUpdates answer, then add `TELEGRAM_CHAT_ID` to `.env`.

## Running on the Spark

* Nothing from this repository yet.

## Open problems

* EODHD news for `ASML.AS` returned an unrelated article (Seagate). Relevance must be measured in the source test.
* FinancialReports `countries=NL` includes companies listed outside Amsterdam and routine forms.
* `docs/product_concept.md` still describes four markets and subscriptions in its build order and delivery sections. `docs/decisions.md` now overrides both (Netherlands only first, personal use only).
* Success measure timing is open: watch windows of 6 and 12 months against a three month check.

## Next

See `docs/backlog.md`: step 0 (hand test), then find the Telegram chat id, then step 1.
