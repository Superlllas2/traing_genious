# Decisions

Last updated: 12 November 2026

## Decided

* **Product shape.** A feed with a light thinking layer on every item, two tabs (Recommended and All news), threads of linked news, and a Run thinking button that runs the layers as tests.
* **Depth in version zero.** Quick only (Facts, Pattern, Price and volume).
* **Markets.** Europe first, not the US. Start with the Netherlands plus three big markets (proposed: Germany, France, United Kingdom).
* **No watchlist limit.** Read all news. Track a company when its news looks important enough.
* **Company size is always stored.** Research shows signals are stronger in small stocks but trading them costs far more (round trip about 3.81% for the smallest against 0.57% for the largest, P5990). Every item carries a size label and small stocks get a cost warning.
* **First interface.** Telegram. Start with a private channel, open it to others later by hand.
* **Proof.** Nothing is concluded before it is tested. Ilia forward tests through the log. The log starts on day one and is never edited.
* **Success measure.** After three months, did Recommended items come before unusual price moves more often than All news items did?

* **One repository.** Everything needed for development lives in this repository, including the research text files under `research/`. The research database and the PDFs stay on the Spark.

* **Netherlands only first.** Version zero covers Dutch listed companies. Germany, France and the UK come after the Dutch test works. (1 December 2026)
* **Paid data is OK, kept small.** Ilia is ready to pay for general news and filings. Plan: EODHD EOD Historical Data ($19.99 a month, prices plus its news feed), FinancialReports free key for filings, AFM registers free. Marketaux Basic ($29 a month) only if EODHD's news misses Dutch companies. Replaces the earlier "no paid data" decision of 18 November. (1 December 2026)

* **Watch patterns.** Watch items use only the pattern table in `docs/backlog.md` step 4: A with a 6 month window, the no news drop from card P88 with a 1 month window, D only with a known report date, F skipped, AEX as benchmark. (1 December 2026)
* **Nothing built yet.** The Telegram, digest and watch prompts of 1 December were specs, not running code. They live in `docs/backlog.md` and are built on the Spark in order. (1 December 2026)

* **Keys in the project root.** `.env` lives in the repository folder, git ignored, mode 600. (1 December 2026)

## Open

* Data sources: proposed in [data_sources.md](data_sources.md). Waiting for the open checks run from the Spark.
* Which model runs the light layer, and its measured error rate on a labelled test set.
* Research round 3 themes and order (Europe evidence first).
