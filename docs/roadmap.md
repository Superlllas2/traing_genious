# Roadmap: the whole project and where each slice fits

Last updated: 1 December 2026.

Read this before building anything. Every backlog step is one slice of a larger system. Build the slice small, but build it so it becomes part of that system without being rewritten.

## The end goal

A personal research assistant that does what a professional trader's head does, digitally, and shows all of its reasoning:

1. **What happened?** Reads every filing and news item for the covered markets, all day.
2. **Why does it matter?** Links events to companies and to each other: same story, customer and supplier links, mechanisms (costs, demand, financing, rules).
3. **What does history say?** Attaches the research: what usually followed similar events, how big, how long, how old and how strong the evidence is.
4. **Is it already priced in?** Checks the price and volume reaction and how many people already know.
5. **What could happen, and what would prove it wrong?** States an expectation with a window and an exit condition.
6. **What to watch next?** Keeps a thread open and adds new events to it.
7. **Did it work?** Logs every idea with time and price and checks it later, so the system learns which reasoning holds.
8. **What did I do, and why?** A trade notebook holds Ilia's own trades with his written reasoning, so his decisions are measured too, not only the app's ideas.
9. **What should I learn?** In the far future, the app compares a trader's reasoning with what happened and suggests lessons from the research library that fit his mistakes and strengths.

**The bar to beat:** a world index ETF (iShares Core MSCI World, `IWDA.AS`) after its costs, measured against Ilia's results after trading costs and taxes over the same period. The app aims at few, slow, well reasoned ideas: each with its evidence, a window, what would prove it wrong, and the costs.

Ilia reads, judges and decides. The app never trades. For Ilia's private use it may suggest trades in buy or sell wording; how this works for other users is decided later, with the legal check of phase 6. Full description: `docs/product_concept.md`. Evidence: `docs/playbook_v1.md`.

## The target system

```mermaid
flowchart TB
  subgraph Intake
    S1["Filings<br/>FinancialReports, AFM"]
    S2["News<br/>EODHD, Marketaux"]
    S3["Prices<br/>EODHD"]
  end
  subgraph Store["Store (one database)"]
    F["Fact store<br/>items with two timestamps"]
    M["Company map<br/>links between companies"]
    L["Log<br/>append only"]
  end
  subgraph Thinking
    T1["Light layer<br/>every item"]
    T2["Threads<br/>tracked chains"]
    T3["Full thinking<br/>layers as tests"]
    P["Pattern library<br/>playbook and research cards"]
  end
  subgraph Clients["Clients (thin, read the engine API)"]
    C1["Telegram, private"]
    C2["Web or mobile app"]
  end
  S1 --> F
  S2 --> F
  S3 --> F
  F --> T1 --> T2 --> T3
  P --> T1
  P --> T3
  M --> T3
  T1 --> L
  T3 --> L
  F --> C1
  T2 --> C1
  T3 --> C2
  L --> C2
```

Core parts:

* **Intake:** one small reader per source. Every item gets the source's published time and our first seen time.
* **Fact store:** every item and every extracted fact, with its source link.
* **Company map:** companies, identifiers (ticker, ISIN, LEI) and links between them.
* **Pattern library:** the signals and patterns, each with direction, window, paper and evidence strength. Starts as the watch pattern table in `docs/backlog.md` step 4.
* **Light layer (level 1):** cheap read of every item: event type, companies, does it change the business, is it new, pattern match, price reaction.
* **Threads (level 2):** chains of linked items aimed at one question, with "watch next" and a review date.
* **Full thinking (level 3):** on request or nightly; layers run like tests (Facts, Company map, Mechanism, Pattern, Awareness, Price and volume, Costs and guardrails, Conflict check) at Quick, Standard or Deep depth.
* **Log:** every tracked item, watch item, thinking run and outcome. Never edited. It is the only proof of whether the system works.
* **Clients:** Telegram first, an app later. They only read from the engine.

## Phases

| Phase | What it proves | Main output | State |
| --- | --- | --- | --- |
| 0. Research | Which signals have evidence | Research library v1, playbook | Done |
| 1. Sources | The data for Dutch companies is good enough | 7 day source test, report | Next |
| 2. Hand built feed | The material is interesting to read | Telegram alerts, morning and evening digests, watch items with follow up | After phase 1 |
| 3. Engine version zero | An AI light layer and threads add value over rules | Light layer model test, intake as a service, threads, Quick thinking (Facts, Pattern, Price and volume) | After about 2 weeks of phase 2 |
| 4. Full thinking | Deeper layers improve decisions | Company map, Mechanism, Awareness, Conflict check, Standard and Deep depth | Later |
| 5. More markets | The approach travels | Germany, France, UK; research round 3 on European evidence | Later |
| 6. App and sharing | Others find it useful | Web or mobile app; licences and a legal check before anyone else sees source data | Only after a track record |
| 7. Trade notebook | Ilia's own decisions add value over the app's ideas, or not | `/trade` logging in Telegram first (from phase 2), later a notebook screen and an import from the broker (statement file or API, depending on the broker) | Starts small in phase 2, grows with the app |
| 8. Learning | The app can teach | Lessons built from the playbook and research cards; the model reviews each logged trade's reasoning against the outcome, finds recurring mistakes and strengths, suggests topics, and can tune the feed to the trader's style | Far future; needs a year of notebook data and the legal check of phase 6 if others use it |

A phase starts only when the previous one has shown its point. The go or no go for phase 3 is Ilia's judgement of the digests plus the watch tally.

## How today's slices map to the target system

| Backlog step | Slice of | Built now as | Grows into |
| --- | --- | --- | --- |
| 1. Source test collector | Intake | Scheduled script, SQLite in `data/` | The intake service: same readers, same tables, run permanently |
| 1. Source test tables | Fact store | Tables per source with two timestamps | The fact store. Design the tables so they can stay |
| 1. `nl_companies.csv` | Company map | List of Amsterdam stocks with ISIN | The company table, later with links between companies |
| 2. Telegram alerts and `/status` | Clients, operations | Small sender and listener | The private Telegram client of the engine |
| 3. Morning and evening digests | Light layer and the Recommended tab | Rules: filters, movers, news or no news, playbook lines | The light layer. The rules become the baseline the AI version must beat |
| 4. Watch items | Log and pattern library | Append only table, fixed pattern table | The log and the pattern library. The tally per pattern is the first track record |
| 4. `/why` | Full thinking | One local model call on a window of facts | A Quick depth thinking run |
| 4b. Thread watcher | Threads (level 2) | `watch_next` table matched against every intake run, daily date reminders | The watch tree and its judge, run by a scheduler with priorities (`docs/design_watch_tree_and_scheduler.md`) |
| 1b. Wider news sources | Intake | RSS reader, GDELT test, capped Google News reader, Tavily test | News intake and the Awareness layer's counts |
| Later. `/trade` | Trade notebook | Append only table of Ilia's trades with reasoning | The notebook and the data the learning phase needs |

## Rules every slice follows

These keep a slice from becoming throwaway code:

* **One database, stable tables.** Name and shape tables as the engine will use them (`items`, `companies`, `prices`, `watch_items`, `digests`, `runs`). Add columns, don't rename later.
* **Two timestamps on everything:** published at the source, first seen by us.
* **Append only log.** Never update or delete a logged prediction or outcome.
* **Sources behind small readers.** One module per source with the same interface (fetch new items since the last one). Swapping or adding a source must not touch the rest.
* **Logic apart from delivery.** Digest and watch logic produce data; the Telegram part only formats and sends it. A web app later reads the same data.
* **A user id on user data,** even with one user (watchlists, clicks, `/why` requests).
* **Every claim labelled:** fact with source, research with paper, or model reasoning.
* **No invented numbers.** Directions and windows come from the pattern table or the playbook.
* **Personal use only** until a licence check per source says otherwise.
* **Small and working beats big and planned.** Ship the slice, run it, then improve it.

## What is out of scope for now

* Markets other than the Netherlands.
* Any trading, order placement or broker connection.
* Anything visible to people other than Ilia.
* Paid data beyond EODHD's $20 a month plan without asking Ilia.
* Intraday prices, options data, social media.
