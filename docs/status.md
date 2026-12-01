# Status

Last updated: 1 December 2026.

## Done

* Product concept, playbook, decisions log and data source plan in `docs/`.
* Research library v1 imported to `research/v1`, pipeline code in `research_pipeline/`.
* Data source checks run from the Spark (18 and 19 November 2026). Results in `docs/data_sources_checks.md`.
* Decided: Netherlands only first, small paid budget (EODHD about $20 a month).
* API keys for EODHD, FinancialReports and Marketaux are in `.env` on the Spark (move it from `~/.env` to the project root). All four test calls returned data on 1 December 2026.
* SSH from the Mac works through the NVIDIA Sync entry (`ssh SparkD13E`, Tailscale address).

## In progress

* Telegram bot: created; chat id not found yet (getUpdates returned nothing on 1 December). Check the raw getUpdates answer, then add `TELEGRAM_CHAT_ID` to `.env`.

## Running on the Spark

* Nothing from this repository yet.

## Open problems

* EODHD news for `ASML.AS` returned an unrelated article (Seagate). Relevance must be measured in the source test.
* FinancialReports `countries=NL` includes companies listed outside Amsterdam and routine forms.

## Next

See `docs/backlog.md`, step 1.
