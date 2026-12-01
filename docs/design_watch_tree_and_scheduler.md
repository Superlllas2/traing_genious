# Design: watch tree and scheduler

1 December 2026. Status: **proposal**. The direction is Ilia's (see `docs/decisions.md`). The details below are Claude's proposal and wait for Ilia. Nothing here is built or tested.

It extends `docs/product_concept.md` and uses its words: level 1 (light layer on every item), level 2 (thread update), level 3 (full thinking), the depths Quick, Standard and Deep, the tags Suggested, Optional and Not worth it, the run cache and the nightly budget.

## What Ilia asked for

* "Watch next" must keep running: every watch item is checked again and again, as a routine.
* A watched topic can branch into a tree: sub topics, related news and things that affect the root cause.
* A judging mechanism stops the tree from going deeper when it is not worth it.
* Deep research only for worthy items. The goal of every thread is a decision: act on it or forget it.
* Thinking needs a hierarchy and a schedule, because the Spark is not infinitely fast and watch items must never crowd out the primary goals.

## The watch tree

* **Root:** one thread and its question, for example "Is the Envipco fall overdone?". A thread has three exits: **act** (a trade idea with its full reasoning), **forget** (closed, with the reason), or **keep watching**.
* **Node:** one thing that could change the answer, for example "Does the EU prosecutor name Envipco?". Each node stores: its parent, its depth, what would confirm it and what would break it, what to look for (company, filing type, keyword, search query, date), how often to check, when it was last checked, what was found, and its state.
* **Every node is anchored to a sourced fact** that links it to its parent. The model may propose a node, but without a fact and a source link the node is not created. No invented links.
* **Checks climb a ladder, cheapest first:**
  1. **Free match.** New stored items (filings, AFM notices, news headlines, prices) are matched against open nodes by company, type and keyword. No new input means no model call. This is what "endless" means here: the tree wakes when something arrives, it does not think in circles.
  2. **Thread update (level 2).** When an item matches, the local model reads it, updates the node and the thread's current idea, and sets the tag: Suggested, Optional or Not worth it.
  3. **Deep research (level 3).** Only for nodes tagged Suggested, and only inside the budget: a Standard or Deep run, plus on demand search for that node (search credits are limited, see the scheduler).
* **Growing the tree.** A check may find a new factor, for example a second company in the same investigation. It becomes a child node only if the judge agrees.

## The judge: when to stop going deeper

Mostly fixed rules, so it is cheap and can be tested later. In order:

1. **Can it change the decision?** If no outcome of the node would move the thread to act or to forget, the node is not created, or is closed.
2. **Is anything new arriving?** After several checks with no new fact, the check interval doubles. After more, the node sleeps: it costs nothing and wakes only on a free match.
3. **Depth cap.** Each extra link makes the chain weaker (product concept, honesty rule 3: five links at 80% each hold about one time in three). Cap: 20 levels below the root (Ilia, 1 December 2026: a very high ceiling). It is a last safety stop; rules 1, 2, 4 and 5 will normally stop a branch much earlier, and the report shows the number of links and the weakest one.
4. **Budget per thread.** A maximum number of open nodes and of deep runs per week, larger for threads with a higher worth score.
5. **End date.** Every thread ends at the latest when its pattern window ends. No thread lives forever.
6. **Unsure?** The judge asks Ilia in Telegram ("Keep watching this? yes or no"). A human answer is cheaper than a week of model time.

Every decision of the judge (created, refused, slowed, put to sleep, closed) is logged with its reason, append only. That log is how the judge itself gets tested.

## Worth score

A ranking, not a probability. It is the app's own reasoning and is labelled so. Inputs: strength of the pattern match (playbook or research card), whether Ilia holds or marked the company, how tradable the stock is (size, costs), time left in the window, a known date ahead (results, court date), and disagreement between layers. It decides the order of work and the size of each thread's budget.

## The scheduler

One queue of small jobs. One heavy model job runs at a time. A job is small (one node check, one digest, one run), so nothing blocks the queue for long.

| Priority | Work | Why this place |
| --- | --- | --- |
| 1 | Intake, alerts, heartbeat | Missed data is lost for good. No model needed |
| 2 | Timed deliveries: digests, date reminders | They have a deadline |
| 3 | Ilia's own requests: `/why`, Run thinking, `/watch` | He is waiting |
| 4 | Light layer on new items (level 1) | The primary goal: every item gets read |
| 5 | Thread updates after a match (level 2) | Something actually happened |
| 6 | Routine checks of watch nodes, highest worth first | Useful, can wait |
| 7 | Deep research and tree growth (level 3), mostly at night | Heaviest, least urgent |
| 8 | Tests on past data, maintenance | When idle |

* **Limited outside resources are scheduled too:** search credits (Tavily: 1,000 a month), the Google News daily cap, FinancialReports credits. They are spent by worth score, like model time.
* **When there is too much work:** the lowest worth checks are skipped and their interval doubles. Only the top threads by worth get deep research (proposed: 10). The daily heartbeat says how many checks were skipped, so overload is visible and never silent.
* **All limits are settings.** Every job logs how long it took, so the limits are set from measured times, not guesses.

## Build order

* **Now (backlog step 4b):** the `watch_next` table gets the columns the tree needs (parent, depth, check interval, last check, state, worth, anchoring fact). Free matching and date reminders only.
* **With the first model job (`/why`, step 4):** the job queue with priorities.
* **Engine version zero and later:** thread updates by the model, the judge, tree growth, deep research with search.

## Evidence and risks

* **Untested.** The playbook lists as an open question that no paper tests whether waiting for a confirming next event improves returns. This design is the model's reasoning, not research backed.
* **A language model always finds something to say.** That is why checks need new input, nodes need a sourced fact, and the judge is rules first.
* **Load is small at first.** The MAR 19 register gave 12 (2025) and 22 (2026) insider buying cases a year, counting a company once a month, before the Wft register is added. The scheduler matters later, when news threads are added.

## Choices for Ilia

1. Depth cap: set to 20 by Ilia (to confirm that the 20 meant depth).
2. Deep research for the top 10 threads only: fine, or different?
3. Should the judge ask you in Telegram when it is unsure?
4. Deep research mostly at night, so the day stays free for your own requests?
