# Data sources for version zero

Updated 1 December 2026. Market: Netherlands only (see `docs/decisions.md`). Test results from the Spark are in `docs/data_sources_checks.md`.

## Current plan (Netherlands)

| Item | Source | Cost | Status |
| --- | --- | --- | --- |
| Daily prices, AEX | EODHD EOD Historical Data, exchange code `AS` | $19.99 a month | Key set, test call worked on 1 December 2026 |
| General news | EODHD news API | Included in the plan above (5 calls a request) | Works, but can return unrelated articles; relevance is measured in the source test |
| Second news source | Marketaux, free plan | Free, 100 requests a day | Key set, for comparison. Basic plan ($29 a month) only if EODHD news misses Dutch companies |
| Filings with release time | FinancialReports (FinancialFilings) API | 500 free credits a month, then 1 cent a credit; stop at 400 unless Ilia agrees to pay | Key set. `countries=NL` includes companies listed elsewhere and routine forms; filter to the Amsterdam list |
| Director dealings | AFM register of managers' transactions, XML export | Free | Works, but holds only about 131 issuers since 2005 and misses most large caps (checked 1 December 2026). A second source is being searched (backlog step 1a). Price and volume only on each notice's detail page |
| Director dealings, Wft 5:48 | AFM "Register meldingen bestuurders en commissarissen", XML export (`export.aspx?type=1b934036-12ad-4950-9773-31361d5adbd9&format=xml`) | Free | Found 1 December 2026. 6,173 notices from 2006, 102 issuers, includes ASML, Philips, Adyen, KPN. Board members only, every change regardless of size, with positions before and after and value per share in the export itself. No role field |
| Inside information press releases | AFM "Openbaarmaking voorwetenschap", XML export (`type=fb94a1d1-ee14-4103-b6ca-02ad6ec9d8b6`) | Free | Found 1 December 2026. 82,446 releases since 2005, 2,950 in 2026 from 176 issuers. Title only, with the issuer's publication time and the AFM release time. Not every release is here (the Envipco Greece statements were not) |
| Net short positions | AFM "Netto shortposities actueel" and "historie" exports (`type=8a46a4ef-f196-4467-a7ab-1ae1cb58f0e7`) | Free | Found 1 December 2026. Holder, issuer, ISIN, position, date. Not yet used; no pattern defined |
| Major holdings | AFM "Substantiële deelnemingen" export (`type=1331d46f-3fb6-4a36-b903-9584972675af`) | Free | Found 1 December 2026. 400 MB XML; not yet used |
| Company size | Index membership (AEX, AMX, AScX) | Free | Planned in the source test company list |
| Alerts to Ilia | Telegram bot | Free | Bot created, chat id still missing |

Rejected, with the reason (details in `docs/data_sources_checks.md` and `CLAUDE.md`): GDELT (refuses requests), Stooq (browser check), Euronext site and EQS (terms forbid automated collection or AI use), NewsAPI free (development only, 24 hour delay), TradingView (no data API, automation forbidden).

Open: a terms check for EODHD news, Marketaux and the AFM register, and confirmation that polling FinancialReports for personal use fits its terms (they forbid "systematic extraction"). See `docs/backlog.md`, Later.

## AFM terms and timing (checked 1 December 2026)

* **Terms:** "De AFM behoudt zich het auteursrecht op deze website voor. Uitsluitend met uitdrukkelijke bronvermelding van de AFM is het toegestaan de informatie op deze website geheel of gedeeltelijk op enigerlei wijze over te nemen en/of te verspreiden." Reuse is allowed with an explicit AFM source credit. `robots.txt` allows everything except `/sitecore`. So: personal automated reading at a polite rate is fine; every output that shows AFM data names the AFM as source.
* **Timing:** in the inside information register the AFM release time is a median of about 3 hours after the issuer's publication time in 2026 (90th percentile about 20 hours). Of 147 FinancialReports items from 2026 on disk, 43 matched an AFM register item by title, and 31 of those had the same release time to the second. So for most Dutch filings FinancialReports appears to take them from the AFM and is not faster (model's reading of the match, not confirmed by the vendor). It does add items the AFM lacks (for example Envipco's Oslo releases).
* **What this means:** for fast news neither source is early; the issuer's own publication comes first. For the app's slow patterns (windows of months) a delay of hours does not matter.

## Wider news sources: research of 1 December 2026 (Fable 5.2) and Ilia's decisions

Goal: local press coverage (Dutch, Greek, Norwegian and so on), an awareness measure, and deep research for one thread. Ranked shortlist:

| Rank | Option | Cost | What it gives | Terms risk |
| --- | --- | --- | --- | --- |
| 1 | Own reader for news site RSS feeds (feedparser; trafilatura for text) | $0 | Coverage; own counts for awareness | Low if only feed headlines and summaries are read. NOS terms allow private non commercial use but forbid AI bots on the website without permission. Other outlets' terms unchecked |
| 2 | Google News search feeds per company and language | $0 | Best coverage and awareness found: "Envipco" in Greek gave 54 items from Greek finance sites, Norwegian 100 (cap), Dutch 26 | Medium to high: robots.txt disallows it, the only terms found (2006) forbid robots. Needs Ilia's decision |
| 3 | GDELT bulk files (not the refused API) | $0 | Awareness history, 65 languages | Low: "unlimited and unrestricted use" with citation. Finance press looked thin in one sample; test one week |
| 4 | Search API for deep research: Tavily (1,000 free credits a month) or Brave ($5 per 1,000, card needed) | $0 to $5 | On demand research for one thread | Brave forbids storing results; keep links and own notes only |
| 5 | Event Registry (newsapi.ai) | $90 a month | 150,000 outlets, 50+ languages, archive to 2014 | Unchecked; only if 1 to 3 fall short, after a free test |
| 6 | Wikipedia page views | $0 | Attention gauge, large caps only | Low |

Avoid: Telegram user clients (Telegram terms forbid aggregating platform data and AI use), Reddit (API approval and AI permission needed), X API ($0.005 per post), StockTwits, SearXNG (scrapes engines), Google Custom Search API (closed to new customers), Bing Search API (retired 2025).

**Ilia's decisions (1 December 2026):** option 1 yes, headlines and summaries only. Option 2 yes, at human scale with a daily cap, terms risk accepted (rules in `docs/backlog.md` step 1b). Option 3: run the one week test. Option 4: test Tavily's free 1,000 searches; a paid plan only if it proves useful. Option 5: only if proven useful. Option 6 (Wikipedia page views): yes, as a rough gauge.

**Envipco timing check (1 December 2026, from the research sample, no new requests):** searching the company name gave no article on 24 or 25 November in Greek, Norwegian or Dutch. The arrest of the Greek partner's owners was in the Norwegian press (Finansavisen, citing CNN Greece) on 26 November at 14:17 GMT, the day the share fell 8.8%, and about 7 hours before Envipco's own statement. Greek outlets named Envipco from 27 November. So this source would have explained the move the same afternoon; it gave no early warning, and the fall of 24 and 25 November is still unexplained. Limits: one query per language on the company name only, publisher times (we have no first seen time), and the Norwegian feed hit its cap of 100 items.

**Tavily terms check (1 December 2026, terms last updated 4 May 2026, privacy policy 24 November 2025; sections 7 to 17 were read through a summary only).** No search has been run yet.

* Licence "solely for Customer's internal business purposes" (sections 2 and 3.2). Personal use is not named.
* Section 6.4 bars the use of "AI Functionality or Outputs" in "financial investment decisions". It is unclear whether "AI Functionality" covers the plain Search API. If it does, it covers exactly our use.
* Storing search results: not addressed. Section 1.7 says the Services do not include Output.
* Tavily may "use, process, analyze, and retain Customer Input ... and Outputs ... for purposes of training" (section 6.5), and the privacy policy says query data may be used to improve future responses. So Tavily sees and keeps which companies we search for.
* Free tier limits are at Tavily's discretion (section 5).
* Status: Ilia accepted the risk on 1 December 2026. Free tier test may run (budget and measure in `docs/backlog.md` step 1b).

**News site terms check (2 December 2026, by a helper agent reading the sites).** E24: feed "provided solely to enable personal use and indexing", forbids "providing input to large language models (LLMs), generative AI systems" and "any other automated processing": off. IEX.nl and Beurs.nl (IEX Media): personal non commercial use only, no copying, no data mining: off. Naftemporiki: terms page is a privacy policy only: off until decided. FD (HTTP 402), NU.nl, Telegraaf, Kathimerini, Finansavisen: terms could not be read from the Spark: off until checked by hand. NOS: on (see above).

**Wikimedia (2 December 2026):** the Wikidata query service and API answer HTTP 429 to our User Agent; Wikimedia asks for contact details in the User Agent. Off until Ilia chooses a contact.

## Monthly cost now

| Item | Cost |
| --- | --- |
| EODHD EOD Historical Data | $19.99 |
| FinancialReports | $0 while under 400 credits a month |
| Marketaux, AFM, Telegram | $0 |

---

## Earlier plan for four markets (18 November 2026, replaced)

Kept for reference, for when Germany, France and the UK are added. Several picks below were rejected after testing: Euronext, EQS, GDELT and Stooq. The "version zero costs nothing" plan was replaced by the paid data decision of 1 December 2026.

Director dealings and company announcements can be read for free from official or near official sources in all four markets. The one exception is fast UK news: the London Stock Exchange's news service (RNS) is licensed.

### Pick per item (earlier plan)


| Item | Version zero pick | Cost | Why | Later |
| --- | --- | --- | --- | --- |
| Director dealings, NL | AFM register, CSV or XML export | Free | Official, complete, machine readable, history from 2005 | Same |
| Director dealings, DE | EQS news, "EQS-DD" items | Free to read | Most German issuers publish through EQS, within minutes, with ISIN, price, volume and venue | FinancialReports API |
| Director dealings, FR | AMF BDIF, "Déclarations des dirigeants" RSS feed | Free | Official, in French and English since August 2026 | Same |
| Director dealings, UK | Ticker API, free tier | Free | Licensed RNS redistributor; free tier has a 15 minute delay and 7 days of history | Ticker paid plan, or FinancialReports API |
| Announcements, NL and FR | Euronext company press releases page | Free to read | One list for Amsterdam and Paris, all distributors, minute timestamps, topic tags | Same |
| Announcements, FR (regulated documents) | info-financière API | Free, 10,000 calls a day | Official French storage of regulated information | Same |
| Announcements, DE | EQS news | Free to read | The main channel for German ad hoc and corporate news | Same |
| Announcements, UK | Ticker API (RNS) | Free tier | See UK director dealings | Same |
| General news | GDELT DOC 2.0 API | Free, no key | Updated every 15 minutes, 65 languages, news volume over time | Marketaux or EODHD news, if GDELT misses too much |
| Daily prices | Stooq, free downloads | Free | Daily prices with bulk ZIP files; a daily request limit applies | EODHD EOD Historical Data, $19.99 a month: 60+ exchanges, delisted stocks, splits, dividends |
| Company size | Index membership (AEX, AMX, AScX, DAX, MDAX, SDAX, CAC 40, SBF 120, FTSE 100, FTSE 250) | Free | Good enough for large, mid and small labels | Market value from EODHD Fundamentals, $59.99 a month |
| Instrument reference (ISIN, exchange, LEI) | ESMA FIRDS files, FCA FIRDS for the UK | Free | Official, full weekly files and daily changes | Same |

Stooq may not cover every exchange or keep delisted stocks. Both matter for honest backtests, so they are on the open checks list. If Stooq falls short, EODHD is the paid fix.

### Notes per market

**Netherlands.** The AFM register of managers' transactions has a date filter, a search box, and a CSV and XML export of the results ([AFM register](https://afm.nl/en/sector/registers/meldingenregisters/transacties-leidinggevenden-mar19-)). It listed 9,607 notifications on 18 November 2026. Third party trackers report history from October 2005.

**Germany.** Do not use BaFin's own database as the live source. BaFin says entries can take several days or weeks, they stay listed for 12 months only, and the primary storage is the company register ([BaFin](https://www.bafin.de/ref/19590874)). Issuers publish through distribution services, and EQS is the main one: its "EQS-DD" notices carry the person, role, ISIN, price, volume, date and venue (example: [DEUTZ AG](https://www.investegate.co.uk/announcement/eqs/deutz-ag--0e4k/eqs-dd-deutz-ag-oliver-neu-buy/9216927)). Since 1 January 2026, German managers only report once their yearly total passes €50,000, up from €20,000 ([Heuking](https://www.heuking.de/en/news-events/newsletter-articles/detail/listing-act-simplification-of-directors-dealings-bafin-raises-threshold-for-notifications-of-transactions.html)). Small purchases no longer show up in Germany.

**France.** BDIF offers free subscriptions and RSS feeds per topic, one of them for "Déclarations des dirigeants" ([AMF](https://www.amf-france.org/fr/actualites-publications/actualites/bdif-fait-peau-neuve-pour-mieux-repondre-vos-attentes)). Since August 2026 the AMF publishes these notices in French and English ([AMF](https://www.amf-france.org/fr/actualites-publications/actualites/lamf-publie-desormais-les-declarations-des-dirigeants-en-francais-et-en-anglais)). The info-financière API gives regulated documents such as annual reports, buyback reports and voting rights, but not director dealings ([data.gouv.fr](https://www.data.gouv.fr/dataservices/api-info-financiere)). One third party scraper says BDIF blocks requests from outside France; this needs a test from the Spark.

**United Kingdom.** RNS carries over 75% of regulatory UK announcements ([LSEG](https://www.lseg.com/en/capital-markets/regulatory-news-service)). Real time RNS is not available on the London Stock Exchange website for professional users. Redistributing it costs £26,000 a year for real time and £17,000 for delayed information, while historical information is free ([RNS pricing 2026](https://www.lseg.com/content/dam/lseg/en_us/documents/rns/rns-pricing-and-policy-guidelines-2026.pdf)). The Ticker API is an authorised RNS redistributor with a free tier: 15 minute delay, 7 days of history, personal licence ([Ticker FAQ](https://developers.ticker.app/docs/reference/faqs)). The FCA's National Storage Mechanism is free and exports search results as CSV, but it is not real time and has no API yet ([FCA](https://www.fca.org.uk/markets/primary-markets/regulatory-disclosures/national-storage-mechanism)). Investegate is convenient but its terms allow private, non commercial use only and forbid passing anything on ([Investegate](https://www.investegate.co.uk/help)).

**Euronext.** The company press releases page lists every release for Amsterdam and Paris issuers with the time to the minute, the distributor (EQS, GlobeNewswire, Business Wire, Les Echos and others) and a topic, including "Mandatory notification of trade primary insiders" and "Major shareholding notifications" ([Euronext](https://live.euronext.com/en/listview/company-press-releases/404/Persberichten)).

### One paid option that covers everything

FinancialReports (now also called FinancialFilings) collects filings from regulators across Europe into one API, including MAR Article 19 director dealings. It claims processing within about 5 minutes and coverage of about 97% of the STOXX Europe 600 ([FinancialFilings](https://financialfilings.com/for/hedge-funds/)). There is a free API allowance; larger plans are priced on request. These are the vendor's own claims. It is worth a trial before building four separate readers, and it is the obvious upgrade if one of the free sources breaks.

### Coming later: one EU access point

ESMA's European Single Access Point opens to the public by July 2027. Market abuse disclosures, which include director dealings, join in phase 2 from January 2028 ([Regnology](https://www.regnology.net/en/resources/regulatory-topics/european-single-access-point-esap/)). From then on one source could replace the national ones for the EU markets. The UK is outside it.

## Rules the intake must follow (still valid)

* **Two timestamps per item.** The time the source says it was published, and the time we first saw it. The log uses the second one, so results never use information before we had it.
* **Keep the source link.** Every fact in the app points to its original notice.
* **Read, do not republish.** The free sources allow reading. A public Telegram channel or a paid product that reposts announcement text needs a licence check per source first. For the UK this is certain: RNS redistribution is licensed.
* **Respect limits.** Poll each source at a polite interval, identify the app in the request, and stop on errors.

### Open checks, run from the Spark on 18 and 19 November 2026 (results in `docs/data_sources_checks.md`)

- [ ] AFM export: which fields the CSV holds (time, type, price, volume) and how fast new notices appear
- [ ] BDIF: does the RSS feed and search work from a Dutch IP address
- [ ] EQS: is there an RSS feed or a stable list page for EQS-DD items, and what do its terms allow
- [ ] Euronext: terms of use for automated reading of the press release list
- [ ] Ticker API: confirm the free tier terms fit a personal app
- [ ] FinancialReports: ask for a trial key and the price for four markets
- [ ] GDELT: how many items a day mention companies from the four markets
- [ ] Stooq: which of Euronext Amsterdam, Euronext Paris, Xetra and London it covers, and whether delisted stocks stay in

### Monthly cost (earlier plan)

| Phase | Items | Cost |
| --- | --- | --- |
| Version zero | Free sources only | $0 |
| If free prices fall short | EODHD EOD Historical Data | $19.99 |
| With market values | EODHD Fundamentals instead | $59.99 |
| Possible upgrades | FinancialReports API, Ticker paid plan, a paid news feed | On request or plan based |

## Sources

* [AFM register of managers' transactions](https://afm.nl/en/sector/registers/meldingenregisters/transacties-leidinggevenden-mar19-)
* [BaFin notes on the managers' transactions database](https://www.bafin.de/ref/19590874)
* [Heuking: BaFin raises the threshold to €50,000](https://www.heuking.de/en/news-events/newsletter-articles/detail/listing-act-simplification-of-directors-dealings-bafin-raises-threshold-for-notifications-of-transactions.html)
* [AMF: BDIF subscriptions and RSS feeds](https://www.amf-france.org/fr/actualites-publications/actualites/bdif-fait-peau-neuve-pour-mieux-repondre-vos-attentes)
* [AMF: director dealings in French and English](https://www.amf-france.org/fr/actualites-publications/actualites/lamf-publie-desormais-les-declarations-des-dirigeants-en-francais-et-en-anglais)
* [data.gouv.fr: API info-financière](https://www.data.gouv.fr/dataservices/api-info-financiere)
* [FCA: National Storage Mechanism](https://www.fca.org.uk/markets/primary-markets/regulatory-disclosures/national-storage-mechanism)
* [LSEG: RNS](https://www.lseg.com/en/capital-markets/regulatory-news-service)
* [LSEG: RNS pricing and policy 2026](https://www.lseg.com/content/dam/lseg/en_us/documents/rns/rns-pricing-and-policy-guidelines-2026.pdf)
* [Ticker API FAQ](https://developers.ticker.app/docs/reference/faqs)
* [Investegate help and terms](https://www.investegate.co.uk/help)
* [Euronext company press releases](https://live.euronext.com/en/listview/company-press-releases/404/Persberichten)
* [FinancialFilings for hedge funds](https://financialfilings.com/for/hedge-funds/)
* [GDELT DOC 2.0 API announcement](https://blog.gdeltproject.org/gdelt-doc-2-0-api-debuts/)
* [EODHD pricing](https://eodhd.com/pricing)
* [ESMA FIRDS, Wikipedia overview](https://en.wikipedia.org/wiki/Financial_Instruments_Reference_Database_System)
* [Regnology: ESAP timeline](https://www.regnology.net/en/resources/regulatory-topics/european-single-access-point-esap/)
