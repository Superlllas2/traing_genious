# Trading Genious: context for Claude Code

Read this first in every session. Then read, in this order:

1. `docs/roadmap.md`: the whole project, its phases, and how each backlog step is one slice of the final system. Build every slice so it can stay.
2. `docs/status.md`: where things stand.
3. `docs/backlog.md`: what to build next.

## The project in five lines

* Trading Genious is Ilia's personal market insight app: a news feed that thinks.
* It reads filings and news all day, marks the items worth following, links them into threads, and on request runs layered "thinking" on an idea. Ilia makes every trading decision. The app never trades. For Ilia's private use it may suggest trades in buy or sell wording; nothing with that wording goes to anyone else.
* The evidence comes from a research library of 1,180 method cards from 378 papers (`research/v1`), condensed into `docs/playbook_v1.md`.
* It runs 24/7 on the Spark (NVIDIA DGX Spark, Ubuntu, user `double-il`, host `spark-d13e`), with local models for the AI parts.
* Version zero covers **Dutch listed companies only**. Germany, France and the UK come later.

## How to work with Ilia

* Plain, simple English. Short bulleted lists over long paragraphs.
* **No dashes in replies or documents**: no em dashes, no en dashes, no hyphens used as punctuation. Rephrase instead.
* Titles and headings must make sense on their own. No idioms or wordplay; readers include non native English speakers.
* Be honest about evidence. Say when something is untested, old, US only, or the model's own reasoning.
* Ask before anything that costs money, posts anywhere public, or can't be undone.
* Anything posted to external platforms is prepared as a draft only. Ilia sends it himself.

## Where things are

| Path | What it holds |
| --- | --- |
| `docs/roadmap.md` | The whole project: target system, phases, how each slice fits, rules every slice follows |
| `docs/product_concept.md` | What the app is: feed, tracking, threads, thinking layers, depths, memory, delivery |
| `docs/playbook_v1.md` | Signals, guardrails, rejected ideas and corrections, with paper ids (P numbers) |
| `docs/decisions.md` | Every decision with its date. Check here before changing direction |
| `docs/data_sources.md` | Planned data sources and their terms |
| `docs/data_sources_checks.md` | What actually worked when tested from the Spark (18 and 19 November 2026) |
| `docs/status.md` | Current state. Update it at the end of every session |
| `docs/devlog.md` | Development log: one entry per session with the reasoning, dead ends and mistakes. Newest first, never rewritten |
| `docs/backlog.md` | Next build steps, in order, with specs |
| `docs/design_watch_tree_and_scheduler.md` | Proposal: how watch items branch into a tree, the judge that stops it, and the priority order of all thinking work |
| `research/v1/` | Frozen research library (method cards, chapters, paper list). Read only |
| `research_pipeline/` | Code of the paper research pipeline. `llm.py` (local model client, Ollama) and `notify.py` (Telegram sender) can be reused |
| `scripts/` | Helper scripts for the app and its tests |
| `data/` | Runtime data and databases. Git ignored. Never commit it |

## Data sources in use (Netherlands)

| Source | Use | Key in `.env` | Limits |
| --- | --- | --- | --- |
| EODHD, EOD Historical Data plan | Daily prices (exchange code `AS`, index AEX) and its news API | `EODHD_API_KEY` | 100,000 calls a day; a news request costs 5 calls |
| FinancialReports (FinancialFilings) API | Filings for Dutch companies, with release time | `FR_API_KEY` | 500 free credits a month, then 1 cent per credit. Stop at 400 unless Ilia agrees to pay |
| AFM register of managers' transactions (MAR 19) | Dutch director dealings, official | none | About 131 issuers; misses most large caps. Price, volume and type only on each notice's detail page |
| AFM Wft directors register, inside information register | Large cap director dealings (with value per share); press release titles with publication time | none | Free XML exports, see `docs/data_sources.md`. Credit the AFM as source |
| Marketaux, free plan | Second news source, for comparison | `MARKETAUX_API_KEY` | 100 requests a day |
| Telegram bot | Messages to Ilia only | `TELEGRAM_BOT_TOKEN`, `TELEGRAM_CHAT_ID` | Answer only `TELEGRAM_CHAT_ID` |

Known quirks:
* EODHD news for a ticker can return unrelated articles. Always check that the article mentions the company.
* FinancialReports `countries=NL` means registered in NL, so it includes companies listed elsewhere and routine forms (for example Form 8.x takeover disclosures). Filter to the Euronext Amsterdam list.
* Rejected sources and why: GDELT (refuses requests), Stooq (browser check), Euronext site and EQS (terms forbid automated collection or AI use), NewsAPI free (development only, 24 hour delay), TradingView (no data API, automation forbidden).

## Telegram message style

Ilia is learning finance. Every message must be readable by a casual reader.

* **Bottom line first.** One or two sentences in everyday words: what happened and what it means for him.
* **Everyday words.** No jargon without an explanation. The first time a finance term appears, explain it in a few plain words in brackets, for example "placement (the company sold new shares to raise money)". Avoid abbreviations; write them out.
* **Numbers with meaning.** "Fell 31%, from EUR 3.62 to EUR 2.50", not just "minus 31%". Say what is normal when it helps ("about 3 times the usual trading").
* **Format for a phone.** Telegram HTML (`parse_mode=HTML`): bold section titles, short lines, a blank line between sections, at most about 15 visible lines. Longer detail goes in an expandable quote (`<blockquote expandable>`).
* **Labels as fixed icons**, one per statement: 📌 fact (pinned to a source, which is named), 📚 research (with paper and years), 💭 the app's own reasoning. No ✅, ❌ or other icons that suggest approval or a verdict. No other emojis.
* **One "Words used" line at the end** when a message needed new terms, so Ilia learns them over time.
* Still required: the label rules, no price targets, and "Context, not advice." at the end.

## Hard rules

* **Keys** live in `.env` in the project root, with file mode 600. It is git ignored. Never print, log, commit or paste them. Load from the environment.
* **Personal use only.** The source terms allow Ilia's own use. Nothing from them goes to anyone else (no public channel, no second user, no product) without a licence check per source. Store raw content in `data/` only, never in git.
* **Two timestamps** for every item: the source's published time and our first seen time. Results always use first seen.
* **The log is append only.** Watch items, alerts and thinking runs are never edited after the fact.
* **No invented numbers.** Expected effects, windows and directions come from `docs/playbook_v1.md` or the research cards, with the paper id. If the playbook has no number, say so.
* **Label every statement** in app output as fact (with source), research backed (with paper), or the model's reasoning.
* **Wording:** buy or sell wording is allowed in messages to Ilia only (private use, decided 1 December 2026). Every trade suggestion carries its evidence, window, what would prove it wrong, and estimated costs. No price targets. Compare with the AEX. End signal messages with "Context, not advice."
* **Be polite to sources:** at most 1 request a second per source, back off on 429 and 5xx, identify the app in the User Agent where allowed.
* `research/v1` is frozen. Never edit it. A new research round writes to `research/v2`.

## Git

* Commit and push to `main` when a step works. Small commits with plain titles.
* Commit messages end with a blank line and the co author line of the model you are running as, for example:
  `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`
* Never commit `.env`, `config.json`, databases, PDFs or anything under `data/`.

## At the end of every session

1. Update `docs/status.md`: what changed, what runs on the Spark now (timers, services), open problems.
2. Tick or update items in `docs/backlog.md`.
3. Add any new decision to `docs/decisions.md` with the date.
4. Add an entry to `docs/devlog.md`: goal, what was done, reasoning, what went wrong on the way, what is open.
5. Commit and push.
