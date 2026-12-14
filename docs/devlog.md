# Development log

One entry per work session, newest first. The log keeps the reasoning and the path taken, including dead ends and mistakes. Other files keep other things:

* `docs/status.md`: where things stand now.
* `docs/decisions.md`: the decisions themselves, with dates.
* Git history: what changed in the code.

Entries are added, never rewritten. If an entry turns out to be wrong, a later entry says so.

## How to write an entry

```
## <date>: <what the session was about>

**Goal:** what Ilia asked for, in his words where possible.
**What was done:** short list, with commit ids.
**Reasoning:** why this approach and not another.
**What went wrong or changed on the way:** wrong guesses, failed tests, corrections.
**Open:** what is left, and what to check next time.
```

## 14 December 2026: Rerun of the test on past data, and Wft insider buys

**Goal:** Ilia: "move on in the backlog and test".
**What was done:**
* Reran `python3 -m engine.backtest` with all MAR 19 detail pages (download finished). Pattern A: 48 events, all from 2020 on (b363b64).
* Found why nothing before 2020: the AFM export leaves the role empty in 987 of 1,033 notices of 2017 to 2019, and old detail pages often lack ISIN and price or say OTC. Added a separate check A2 (empty role accepted unless filed for a closely associated person): 25 more events, 32% hit. Live rule unchanged (272 candidates before and after) (b363b64, 0c6af83).
* Added pattern AW, insider buys inferred from the Wft directors register, in the test only (rule written into the docstring before returns were computed). 866 raw buys, 302 counted, 53% hit, t 0.9.
**Reasoning:** the advisor review warned that cron runs this working tree every 15 minutes, so the Wft rule was kept out of `engine/watch.py`; wiring it in would also send a burst of late items. Rules fixed before results, so A2 and AW are reported apart and labelled.
**What went wrong or changed on the way:** after counting (not returns) one Heineken Holding controlling shareholder made 300 of the 866 raw buys, almost daily; a "without frequent buyers" row (more than 20 raw buys) was added before returns were seen. Commit 0c6af83 also carried the daily source test report, which cron had rewritten; it holds numbers only and is meant to be in git.
**Open:** keep, drop or unsure per source is still not written. Whether AW or A go live is Ilia's decision. The MAR 19 and Wft overlap (15 of 866) is a rough surname match, not checked by hand.

## 14 December 2026: Sending the hidden Vivoryon watch item late

**Goal:** Ilia said yes to sending watch #120 (Vivoryon share placement) now.
**What was done:** `engine/watch.py` got `show_late()`: a `shown_late` event plus the two follow up entries a shown item gets. The message drops the wrong "Duplicate of #47" text and says it was sent late. Result checks, the duplicate check and /status treat such items as shown. Sent to both accounts; Telegram confirmed.
**Reasoning:** `shown` cannot be edited (append only), and without follow up entries the 12 month result would never be sent.
**What went wrong or changed on the way:** the first preview still showed "Duplicate of #47"; fixed before sending.
**Open:** whether to flag the 16,160 re-registered AFM rows as backfill (left as they are for now).

## 14 December 2026: About 90 watch messages on 13 December

**Goal:** Ilia: "I got around 90 watch messages on 13th of September. What's up?" (He meant 13 December; the app started on 1 December.)
**What was done:**
* Found the cause: the first weekly full AFM inside information export (Sunday 13 December, 00:30 UTC) held 16,160 press releases from 2021 to 2024 that the AFM had re-registered on 3 December 2026 under new ids (`C2411-...` instead of `2024052000...`). The 60 day window runs filter on publication date, so only the full export saw them. 15,122 match a stored release exactly on company, title and publication time; the other 1,038 are also old (mostly November and December 2024).
* They were stored as new items, so the run made 117 watch items (46 shown and sent), opened 92 follow up entries, and Monday's morning digest reported 4,639 overnight announcements.
* `engine/db.py`: an `afm_inside` item published more than 7 days before first seen is stored as backfill.
* `engine/watch.py`: `void()` adds a `void` event and closes the item's entries; voided items are skipped by start prices, checks, tally, the duplicate check; /status too.
* `scripts/void_afm_reissue.py`: voided the 117 items in the live database after a run on a copy. Replay on the copy: an old release under a new id makes no watch item; a fresh share issue does.
**Reasoning:** guard on age, not on ids, because the AFM can re-key again. Voiding with events keeps the append only rule. The 16,160 item rows were left as they are: changing them needs Ilia's yes, and going forward nothing reads them as new.
**What went wrong or changed on the way:** the false items also did harm beyond noise: the real Vivoryon share placement on 14 December (watch #120) was hidden as a "duplicate" of false item #47, and the 5 follow up messages on 14 December were real news filed under false watch items. The log shows 46 watch messages and 6 follow ups, not 90; the rest of Ilia's count is not explained by the log.
**Open:** whether to send watch #120 now; whether to flag the 16,160 rows as backfill. Google News also stored 2,041 articles with old publication dates since 13 December; it is not used for watch items, but worth a look.

## 14 December 2026: A second Telegram account for Ilia

**Goal:** "Can we add a new account into the telegram bot? The person did /start." The account is Ilia's own second account.
**What was done:**
* `engine/config.py`: `chat_ids()` reads `TELEGRAM_CHAT_ID` and the new optional `TELEGRAM_EXTRA_CHAT_IDS`.
* `engine/notify.py`: every message goes to all of Ilia's chats. Success means the main chat got it, so the digest retry never sends the main chat a copy twice. A failed extra chat is reported in the error text.
* `engine/commands.py`: commands are answered from any of Ilia's chats, in the chat that asked. Unknown senders get no answer, but their chat id and name are kept in the state.
* `scripts/telegram_send.py`: sends to all chats too.
**Reasoning:** the hard rule allows Ilia's own use only, so the list is for his accounts; other people still need the licence check per source first.
**What went wrong or changed on the way:** the /start from the second account had already been read and dropped by the 15 minute collector run, so its chat id was lost. That is why unknown senders are now remembered.
**Open:** `research_pipeline/notify.py` still sends to the main chat only (research progress messages; left as is).

## 3 December 2026: Links to the news in Telegram messages

**Goal:** "Can we add news links for the news that matter?"

**What was done:**
* Every item that a Telegram message names now ends with a "link" to its source: evening movers, the insider purchase line, morning filings and director deals, and all watch messages (commit b147a51).
* AFM press releases link to their page in the AFM register. New releases get the address when collected; the 82,467 stored ones got it filled in once (commit 4906645).
* Message length now counts the text Ilia sees, not the raw HTML.

**Reasoning:**
* One shared helper (`link()` in `engine/notify.py`) builds every link. It accepts only http and https addresses and escapes quotes, because one bad character would make Telegram reject the HTML and the whole message would arrive as plain text.
* For each mover only one headline is shown, so the code picks it on purpose: official sources first, then one that has a web address. Before, it took whichever row came first.
* Telegram limits the visible text to 4,096 characters; the addresses inside links do not count. Google News addresses are about 200 characters each, so counting raw HTML would have pushed real items out of the digests.
* The app only links to articles. It never fetches them, as the source terms require.

**What went wrong or changed on the way:**
* First conclusion was that AFM press releases have no web page, because the AFM data download holds only the title. A review asked for proof. One look at the AFM register website showed a page per release, keyed by the release number already stored. Lesson: check the website, not only the data download, before saying something does not exist.
* Older releases use a different number format. Tested one old page by hand before filling those in too.
* Two test messages went to Ilia's Telegram (marked TEST): the 2 December evening digest, and 25 long links in one message. Both were accepted with formatting intact. The test went through `notify.send` directly, because `engine.digest --send` writes to the digest log and would move the start point of the next morning digest.
* A copy of the database was saved in the session's temporary folder before the one time fill.

**Open:**
* Watch check messages were only tested with made up numbers; no real check has happened yet.
* Only the first headline per mover is linked.
