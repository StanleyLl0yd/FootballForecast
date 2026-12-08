# RPL data-source decision register (M0)

Updated 2026-11-09. **M0, M1 and M2 ACCEPTED (M2 8/8 on 2026-11-09); M3 and public model publication not authorized.** The owner has authorized use of all 20 catalogued free sources for their documented permissible purposes, without per-provider letters, repeated owner approvals or speculative upstream-license-chain investigations. Since the 2026-11-03 owner decision, **OpenFootball CC0 is the first independent new train-only source**, with a [separate frozen calendar-only protocol](M2_OPENFOOTBALL_PROTOCOL.md); Footbolno is legacy source material and is not a required future dependency; SportScore's free attributed API supplies permitted current-match data/analytics. This decision does not waive explicit extraction bans, attribution, API quotas or the need for real model-data quality and temporal checks. [Final owner decision](M0_EXIT_AUDIT_AND_SOURCE_DECISION.md).


### Explicit owner-only OpenFoot free Starter coverage audit (2026-11-03)

The existing manual `m2-public-sources-observe.yml` now accepts the optional exact
`openfoot_starter=AUDIT_OPENFOOT_FREE` confirmation. This adds **one** owner-only
authenticated RPL 2026/27 request on protected `main`. The free Starter
API key must be stored as the GitHub repository Actions secret
`OPENFOOT_API_KEY` (never a workflow input, issue comment, commit or browser
setting). Without it the job emits `INCONCLUSIVE_NO_FREE_KEY` and does not
contact OpenFoot. No paid plan, trial, credit card or automatic upgrade is used.

The audit enforces authenticated `starter` plan metadata, a single bounded
response, unique match identities and directed club pairs, 240 fixtures / 16
clubs / 30 per club for structural completeness, UTC kickoff instants,
non-windowed scope and a provider source-license-metadata presence flag.
Only aggregate counters and the provider-response SHA-256 are printed; no
source rows, club IDs, credentials, historical holdout or forecasts are
retained. Even a structurally complete observation stays
`STRUCTURALLY_COMPLETE_UNAPPROVED`: source-level terms, real quality checks,
freshness and historical pre-match provenance must be reviewed separately.
It does not unlock 2025/26 evaluation or production ingestion. The provider's
[free pricing](https://openfootapi.com/pricing) advertises 5000 monthly requests;
its [terms](https://openfootapi.com/terms) permit internal research on lawfully
received data but do not license redistribution of upstream feeds.

### Observed source scope and rights triage — 2026-11-03

Protected [M2 source job #41613346756](https://github.com/StanleyLl0yd/FootballForecast/actions/runs/41613346756), SHA `5d99fa3bbda4b79384c54f847ab5e610da42e7df`: independent pinned OpenFootball historical `2024/25` text verified **240 fixtures/16 clubs**, still calendar-only; public OpenFoot demo RPL `2026/27` response contained **5 finished records/10 clubs**, response SHA-256 `e04de45affbc43aa00528780a9f47d284924198f09f0964c6314ac6e9ccbd9a1`, **PARTIAL_UNAPPROVED**; SportScore for **2026-11-03 UTC** returned **zero** RPL day records, response SHA-256 `672483e2478d1a0ff41c4c76169066c7848c1a809bc13fa1fc33cbe66bdf9a3e`, which does NOT establish no football matches or full-season coverage. Only safe aggregates are pinned in [M2_PUBLIC_SOURCE_OBSERVATION_EVIDENCE.json](M2_PUBLIC_SOURCE_OBSERVATION_EVIDENCE.json). HTTP 200 and successful Actions jobs do not certify provider completeness, rights or pre-match history.

Provider published [OpenFoot demo](https://openfootapi.com/demo) caps public preview to five results; [free Starter](https://openfootapi.com/pricing) advertises 5000 requests/month but requires a separately registered key and has **not** been empirically verified for full free RPL season delivery. [FootyStats CSV](https://footystats.org/terms-and-conditions) requires subscription CSV credits and therefore is excluded from the $0 data-feed plan; [Football-Data.co.uk](https://www.football-data.co.uk/data) provides personal-use historical Russia CSV only, expressly disallows AI/commercial data product use, and [stopped Russia after 2025/26](https://www.football-data.co.uk/russia.php). None becomes a substitute for lawful fully observed current fixtures or the sealed 2025/26 evaluation without separate policy and empirical checks. No source has been automatically added to the accepted M0 registry.

### OpenFoot API current-season public-demo research — 2026-11-03

[OpenFoot API documentation](https://openfootapi.com/docs) and [coverage](https://openfootapi.com/coverage) list RPL 2026/27 under fixed competition `comp_premier_league_rus`. The publicly documented `of_demo_openfootapi_docs` key is **for a single one-off trial, not for production**; the provider's [terms](https://openfootapi.com/terms) permit caching/internal research but defer redistributable match-feed rights to the identified upstream sources. Its published coverage is **not empirical proof** that 240 complete/authoritative RPL fixtures, pre-kickoff timestamps, rights or historical availability have been verified. The third job in `.github/workflows/m2-public-sources-observe.yml` is owner/manual-only, single request with explicit season 2026/27 and competition, no secrets, zero-cost, short timeouts and byte limits. It prints only aggregate counts, source SHA and non-authorizing status; invalid/HTTP failure is **INCONCLUSIVE, not zero fixtures**. The provider is an exploratory supplemental candidate, **not** automatically added to the 20-source accepted M0 registry or production ingest.

### New OpenFootball-first training boundary — 2026-11-03

Owner authorized independent progress without Footbolno availability. [A distinct frozen research protocol](M2_OPENFOOTBALL_PROTOCOL.md) now permits only the exact 2024/25 CC0 file as the input for an **ephemeral, owner-triggered train-only Poisson candidate**. The older v1 Footbolno proof, data source identities and original 2025/26 sealed holdout are not modified or read. The main automatic Footbolno schedules and push imports are disabled; existing historical licensed snapshots and explicit manual legacy recovery remain. OpenFootball lacks exact authenticated kickoff instants, and a validated free full-season current RPL provider and non-Footbolno 2025/26 sealed evaluation source remain unapproved. A trained candidate is not a locked or published model.

### M2 source-outage independent reference path (2026-11-03)

The new `scripts/m2-openfootball-reference.mjs` reads **only a caller-supplied
local file** from the existing pin
`openfootball/europe@63df627f3c87ce71708f016522ea236cf74332c3`,
`russia/2024-25_ru1.txt`, Git blob
`6d8b62e4345df9ccd00e98c3bf6a91757b7dc8bc`.
The immutable Git blob is verified **on the original bytes before parsing**.
The reusable existing fixture/season auditors reject missing, duplicate,
awarded, unanchored, implausible or incompletely mapped fixtures and repeated
teams within a round; the 240/16/30 contract is enforced. Research callers
may examine rows **only in private memory**. The CLI emits *aggregate-only*
counts, file SHA-256, score totals, provenance, and explicit negative
authorization flags; it never prints fixture identities, clubs or source rows.

This is a genuine **independent published reference** available during the
Footbolno outage, **not** independent original-upstream proof, verified official
match protocols, a pre-match publication archive, an authorized replacement for
the pre-registered Footbolno training snapshot, or a model approval.
OpenFootball's match *calendar dates* are not proof of UTC kickoff instants;
the adapter represents these as `kickoffAtUtc: null`. Existing training,
private Supabase migrations and sealed 2025/26 holdout remain untouched.
SportScore remains bounded free current-season corroboration only: no automatic
bulk ETL, model training or provider-majority-score fallback is enabled.

A separate **manual-only**, owner-gated public-source research workflow,
`.github/workflows/m2-public-sources-observe.yml`, may be started from
Actions on protected `main` or with the exact owner-authored M2 issue #182
comment `/m2-public-sources`. It runs two independent, five-minute,
no-secret jobs: one fetches the exact pinned OpenFootball 2024/25 reference
and validates its Git blob/aggregate; the other requests **at most one**
anonymous, competition-filtered SportScore REST v1 current UTC day after a
single exact RPL competition discovery. Both process provider bytes in a
temporary directory and publish **only aggregate diagnostics**. SportScore
is attributed with its required source link. If SportScore cannot be read,
the result is **INCONCLUSIVE, not zero fixtures**; this job does not replace,
update or create production matches or models. The archived historical
six-day study and its older Footbolno-dependent workflow are not rewritten.

The source-selection policy remains fail-closed: a provider outage must
never cause silent replacement of a frozen historical study's source,
identity map, labels, timing or rights. A separate pre-registered study would
be required for any genuinely different training dataset **before** reading
sealed results, rather than calling a reference-only adapter trainable.

The strictly local, fail-closed [multi-source empirical accuracy protocol](M0_SOURCE_ACCURACY_PROTOCOL.md) implements field-specific matched official-reference comparisons, Wilson uncertainty and independent-upstream warnings. It was a historical M0 research-only protocol; it did not activate ingestion, whereas the protected M1 source pipeline is now operational.

### Current public catalog limitation (verified 2026-12-08)

A live SELECT-only check restricted to current-season public matches found 136
2026/27 records: 103 finished, 33 overdue scheduled, zero future scheduled.
Latest saved match modification: 2026-11-01 20:56:53 UTC. This is a stale
catalog, not evidence that subsequent RPL matches did not take place.
The dashboard now reports the latest available row modification (not a
source synchronization receipt) and overdue scheduled count; the match list
labels its stored results and bounded diagnostic. The public catalog is
separate from protected M4 captures and preliminary aggregates. No new
source route, redistribution grant, public forecast or holdout use is implied.

### Accepted M1 operations (last source snapshot verified 2026-11-01)

M0 and [M1 #124](https://github.com/StanleyLl0yd/FootballForecast/issues/124) are **ACCEPTED** (M1 owner signoff 2026-11-02); **M2 was opened for bounded research under [#182](https://github.com/StanleyLl0yd/FootballForecast/issues/182) and is now accepted with a first fixed Poisson private research evaluation; no authorized production model, calibration deployment or public forecast publication exists.** Protected Footbolno data ingestion has published **616 canonical RPL matches (583 finished, 33 scheduled)**, with **4 immutable full source snapshots / 2880 private match records**, 2 compact source-byte observations, and 7 audited current-match transitions as of 2026-11-01 20:56 UTC. Four results from 2026-11-01 were safely imported from one complete licensed snapshot with 720 quality-gated records; sealed 2025/26 holdout did not change. There are still **zero published forecasts and zero trained models**. The fail-closed gate remains active for any future source drift; do not substitute editorial scores manually. See [M1 #124](https://github.com/StanleyLl0yd/FootballForecast/issues/124) and [resolved freshness #168](https://github.com/StanleyLl0yd/FootballForecast/issues/168).

The **dated M0 source-research notes below are retained as historical evidence**. Their pre-acceptance language about no imported data, unapproved providers or an open M0 source gate must not be interpreted as the present M1 operational state.

## Reproducible 2026/27 source evidence (2026-10-22)

The read-only, one-shot [SportScore filtered competition workflow](https://github.com/StanleyLl0yd/FootballForecast/actions/runs/39816513768) independently inspected a six-day 2026/27 cohort with **one verified league search result**, six HTTP-200 filtered responses and **16/16 same-directed-pair matches** against Footbolno's published CC BY 4.0 CSV: Oct 17 (3), Oct 18 (4), Oct 19 (1), Oct 23 (1), Oct 24 (4), Oct 25 (3). There were **0 observed completed-score discrepancies** among the eight fixtures already played by Oct 22, and no page limit or unknown schema on these six responses. The match-level source records were used only in temporary research memory/files and discarded; no raw source rows or identifiers were retained. The precise no-provider-rows machine-readable evidence and checkable limitations are [pinned here](M0_SPORTSCORE_FILTERED_RPL_EVIDENCE.json).

This is an **empirical small-interval corroboration**, not full 240-game 2026/27 current coverage or official protocol accuracy; the score agreement may still derive from a shared upstream provider. Timing, source-publication cutoffs and SportScore REST-v1 versus general-site terms precedence are not independently resolved. **Source issue #2 was closed by the owner on 2026-10-22**; publisher research and bounded attributed source use are now owner-approved, but this is not official accuracy, bulk-ingestion permission or training proof. At the historical 2026-10-22 point no production M1 import was yet allowed; M0 was accepted on 2026-10-29 and protected M1 ingestion is now operational, while model training is disabled. The owner's 2026-10-29 decision supersedes the former research-only approval: M1 may implement permitted licensed-source ingestion, local/private storage and model training where the publisher terms cover the operation. Do not invent upstream permissions where a concrete prohibition exists or claim historical prematch publication snapshots from current downloads.

## Owner's $0-only source strategy (binding, 2026-10-19)

**No purchases, paid subscriptions, paid historical files, API overages, paid account upgrades, credit-card billing, paid-hosting fallback, or trial-to-paid conversion.** A future provider's premium-only RPL dataset is **unavailable**, not a reason to change tiers. Retain the current Free/Hobby hosting limits. API registration is eligible only if the exact intended operation is permanently priced at $0 within permitted quotas, with no required payment details or unexpected charges. If nothing lawfully usable covers a feature, show an honest "data unavailable" state; never fabricate it.

Every currently identified free, openly published or manual corroboration candidate is in the machine-readable **[20-source ranking registry](M0_FREE_SOURCE_REGISTRY.json)**. The catalog has `priority` **1-4**, `zeroCost` classification, role(s), source terms and known quality warnings. All `active=false` at M0, meaning **no provider integrations or model training** have been enabled. This is separate from owner acceptance of the existing licensed, attributed browser research tier. Adding a source requires documenting its exact free access and legal scope; the CI policy tests reject paid/unknown tiers and invented measured error rates. An article readable without charge may be **manual citation only**, not a free bulk API.

**RPL official-domain extraction restriction (reviewed 2026-10-20):** [the RPL's own website](https://premierliga.ru/) explicitly states that *automated extraction of information from the site by any services is prohibited without the RPL's official permission*. Its original match reports are valuable **for manually reviewing/citing individual formal decisions**, not a licensed bot/CSV feed. Never infer crawler permission from public access, an official URL, a browser's ability to display a protocol, or a hypothetical public API. Do not deploy automated `premierliga.ru` crawlers or renderers unless the league grants explicit relevant permission. This restriction does not establish the terms of the separate RFU website; assess each domain on its own.

### Preliminary reliability and accuracy priorities (specific to data fields)

| Authority rank | When it is useful | Providers | Known evidence and limitations |
| --- | --- | --- | --- |
| **1: primary match fact** | Official scores, kickoffs, completed/postponed/awarded status, venue switches, formal line-ups | Dated RFU/RPL match protocols and specific official club reports | Best **evidentiary authority**, *not* a measured 100% accuracy or ingestion license. Two websites repeating one RPL protocol count as **one underlying primary source**. |
| **2: historical structured candidate** | Source-specific league seasons, home/away goals, fixture completeness | **OpenFootball Europe**, **Footbolno** | OpenFootball 2024/25: 240 fixtures and matching published aggregates, but a confirmed 2023/24 venue error. Footbolno: real 2026/27 publisher CSV structurally has 240 fixture pairs (88 finished/152 scheduled on the pinned 2026-10-20 snapshot), but third-party rights chain, official match-by-match truth and publication-history availability remain unverified. **Both are approved for their documented research uses; neither has an enabled M0 production data adapter or authenticated historical as-of history.** |
| **3: free complementary/corroboration** | Current fixture discovery, independent score comparison, season totals | **SportScore** (attribution required), **API-Football Free** (strict quota), RSSSF, Чемпионат, Sportbox, Wikidata (personnel facts only) | Coverage varies; API providers aggregate upstream sources and may share the same feed. API free-tier availability is not proof of RPL field/season access or a license to redistribute records. |
| **4: secondary or restricted reference** | Detecting anomalies and collecting leads, not authoritative selection | Wikipedia revisions, Rusfootball, Football-Data.co.uk (restricted personal/academic), TheSportsDB free development API, FootyStats public catalog | Known Rusfootball Zenit–Akhmat discrepancy; some terms prohibit production data training or site scraping. Never activate restricted/reference-only providers for the forecasting pipeline. |

A numeric accuracy leaderboard is **not yet justified**. For each eligible source and relevant time window, compare matches against date-versioned primary evidence, recording `n_compared`, `n_missing`, `n_wrong_score`, `n_reversed_home_away`, `n_wrong_status`, `n_wrong_kickoff`, `n_late_corrections`, source revision and observed update latency. Report denominators and uncertainty, not an unsupported percentage. Accuracy must be **field-specific**: a source can be correct on final scores but unusable for as-of pre-kickoff injuries or historical line-ups.

**Multi-source resolution algorithm (not activated at M0):**
1. Only access permitted free endpoints/files within documented quotas; preserve unmodified revision/hash, retrieval and original publication timestamps (if available).
2. Normalize source match identities, competition/season, exact team and home/away roles, kickoff, status and match events. Quarantine ambiguous ID links, canceled/postponed games and incompatible scoring rules.
3. Establish a **provenance graph**: publisher → upstream provider → official primary document. Three mirrors copying the same feed do **not** count as three independent confirmations. Track unresolved upstream dependency as `UNKNOWN`.
4. For official formal match facts, prefer the relevant **dated RFU/RPL protocol or corrected official decision** over editorial aggregates. If official sources themselves conflict, quarantine and record competing timestamps rather than majority vote or silently picking the newest source.
5. For non-official observations, select a provider **per field** based on *measured* error rates, available match count, independent corroboration, coverage, freshness and permissions. Missing is not zero, and discrepancies stay visible with original provenance.
6. Enforce strict pre-match temporal cutoff for backtests. Present-day snapshots cannot be labeled as evidence of what was known before an old kickoff. Retroactive corrections may resolve **evaluation labels**, never leak backward into original forecasting features.
7. Keep a visible source/attribution ledger wherever required (especially SportScore's "Powered by SportScore" dofollow link on any page using its API). Never republish unapproved raw data or train on unapproved provider records.

**Practical priority:** inspect and rights-review Footbolno and OpenFootball as historical candidates, pursue both legitimate $0 current-fixture APIs for complementary observations, and retain the official/manual references for independent checking. All are useful within their legal scope; "all available" does **not** authorize prohibited crawling, bot evasion, premium upgrades or rights assumptions.

## Minimum viable RPL season scope (owner decision, 2026-10-20)

**Replace the old mandatory full historical horizon** with the machine-checked [three-season pilot](M0_MINIMUM_RPL_SCOPE.json): 2024/25 for a fixed/simple baseline, 2025/26 as one untouched retrospective evaluation season, and 2026/27 as the current live fixture season. The frozen 2026-10-20 Footbolno coverage snapshot reports respectively 240 completed, 240 completed and 88 completed + 152 scheduled. These are **not** independent accuracy, legal ownership, current freshness or as-of facts. The original 2015/16–2023/24 horizon is **optional future enrichment**, never an M0 licensing/coverage prerequisite.

**The source ranking and approval conditions do not relax.** Eligible providers can differ by season or field only with legally justified provenance, match-ID reconciliation and independent official cross-checks. A single Footbolno CSV claiming CC BY 4.0 while sourcing ESPN/Wikipedia does not automatically resolve sublicensing of the upstream feed. OpenFootball's CC0 license does not make its dated results strictly pre-match or error-free. At this 2026-10-20 M0 research point, 18 candidates were catalogued; the current registry contains 20. The historical decision did not itself start scraping, paid access, account registration or production ingestion.

For the minimum M0 source gate, first obtain evidence of legal rights to acquire, privately retain/back up, train on, and display **derived** predictions for the three-season scope. Then check all 240 unique home/away fixtures per completed season (played versus awarded, dates, goals, corrections) and current-season fixture freshness and kickoff timezones, referencing independent authorized original records. If required source rights or exact results fail, keep the season quarantined. Do not silently replace missing fixtures, copy restricted rows into Git/Supabase, or call a structurally complete CSV verified truth.

This limited pilot allows *at most* a fixed independent Poisson benchmark with small-sample uncertainty: **2024/25 train, 2025/26 sealed test**. There is **no third completed calibration/validation cohort**. The previous full 2015/16–2026/27 backtest plan is superseded; separate validated calibration and advanced models need later independently cleared history or pre-registered prospective data. Historical strict as-of still requires contemporaneously observed records; recent downloads of old scores do not qualify. See [Backtesting](BACKTESTING.md).

### Targeted 2025/26 retrospective aggregate disagreement (2026-10-20)

The minimal pilot's 2025/26 season is structurally represented in Footbolno's hash-pinned CSV evidence as **240 finished matches, 348 home goals + 261 away goals = 609**. Independently published **[RSSSF](https://www.rsssf.org/tablesr/rus2026.html)** and **[Championat](https://www.championat.ru/football/_russiapl/tournament/6594/)** summaries also show **240 matches / 609 goals**; Championat separately lists the same 348/261 home-away split. In contrast, **[Rusfootball](https://www.rusfootball.info/matchcenter/tournaments/rpl/season_2025_2026/)** lists **240 matches / 610 goals**. The one-goal difference is **localized** to Rusfootball's **Zenit 3:0 Akhmat** fixture for **26 April 2026**, while the [Akhmat official match card](https://fc-akhmat.ru/matches/main-team/256337/) and [RPL round-28 bulletin, PDF page 3](https://cdn.premierliga.ru/resources/sb_pdf/preview/RPL_2025-2026_MD28_AKH-PNN_PREVIEW.pdf) both record **Zenit 2:0 Akhmat**, Sobolev 8' and Luis Enrique 11'. The mistaken extra goal explains 610 vs 609; it does **not** independently validate all 240 matches, source ownership, historical pre-match timestamps or ML rights. The raw match records are not stored. See the [machine-checked aggregate-only comparison](M0_RPL_2025_26_AGGREGATE_CROSSCHECK.json).

This is a *documented discrepancy requiring source-by-source resolution*, not three independently proven votes. Publisher upstreams may overlap and original season corrections differ. Use legitimate manual primary protocols and dated revision evidence for any specific match, never scrape the official RPL website, never silently change training labels, and never infer machine-learning or public republication rights from matching totals. At this 2026-10-20 review point, Footbolno/other source use had not been approved for ingestion; #2 was subsequently closed at M0 acceptance on 2026-10-29. M1 now permits bounded attributed Footbolno ingestion under CC BY 4.0 while score, status and historical-as-of checks remain mandatory.

## Additional free API candidate and vendor permission outreach (2026-10-20)

**[SStats.net](https://sstats.net/api)** advertises a free football API and [public OpenAPI documentation](https://api.sstats.net/docs/) reports anonymous limits of **30 requests/minute per IP**, **300 requests/minute shared**. However the service [explicitly describes Flashscore-origin records and identifiers](https://sstats.net/posts/api-flashscore). Free network access is not authorization to store, train on, or redistribute third-party results; actual RPL coverage for the minimum seasons, original upstream rights, dates of historical publication, derivative predictions and commercial display are **not verified**. It is registered as a **priority 4 restricted-reference candidate only**, without endpoint calls, account registration, imports or an enabled adapter. The similarly named `statsnet.co` business-company data service is *not* this football provider; do not confuse their terms.

**Footbolno permission request:** an owner-sendable, precisely scoped **unsent** inquiry is prepared in [M0_FOOTBOLNO_RIGHTS_INQUIRY.md](M0_FOOTBOLNO_RIGHTS_INQUIRY.md), using the publisher's publicly listed `info@footbolno.ru`. It asks about three seasons' rights, upstream ESPN/Wikipedia/other sources, storage and offsite backups, ML, public derived forecasts, advertising, attribution, official fixture corrections and *per-match* historical revision availability. No email was sent; no legal response or provider approval can be inferred. Even an affirmative general publisher email does **not** cure absent third-party rights unless those are substantiated. Preserve any reply privately and track the evidence, not personal contact information, in issue #2.

## 2024/25 verified aggregate cross-check and 2025/26 coverage gap (2026-10-21)

The minimum baseline training season now has a [pinned, aggregate-only comparison](M0_RPL_2024_25_MINIMUM_AGGREGATE_CROSSCHECK.json). The Git-blob-pinned [OpenFootball Europe RPL 2024/25 Football.TXT](https://github.com/openfootball/europe/blob/63df627f3c87ce71708f016522ea236cf74332c3/russia/2024-25_ru1.txt) has **240 fixtures, 364 home goals, 284 away goals, 103 home wins, 65 draws, 72 away wins and 20 scoreless draws**. The separately hash-pinned Footbolno 2024/25 export agrees on **240 finished fixtures / 364+284 goals**. Published [Championat](https://www.championat.ru/football/_russiapl/tournament/5980/) and [Sportbox](https://static.sportbox.ru/Vidy_sporta/Futbol/Russia/premier_league/stats/turnir_22151) season summary aggregates agree on the **648-goal total, home/away split and W/D/L counts**; [RSSSF](https://www.rsssf.org/tablesr/rus2025.html) also lists **240 matches / 648 goals**. No fixture-level copyrighted rows were copied. No proof of upstream independence, match-specific accuracy or original data rights results from these aggregate agreements: two offsetting mistakes can preserve every listed total, and publishers may share an upstream feed. Thus **2024/25 is stronger structurally, but remains quarantined for training**.

**Critical 2025/26 holdout and 2026/27 live data gap:** the pinned [OpenFootball Europe Russia directory](https://github.com/openfootball/europe/tree/63df627f3c87ce71708f016522ea236cf74332c3/russia) has Russian Premier League season files only through **2024/25**. Its derived [football.json 2025/26 directory](https://github.com/openfootball/football.json/tree/e6744429ee395bc86f247348c6184bb08d4eb361/2025-26) has **no Russian top-division JSON** (and neither does 2026/27). Consequently, **OpenFootball cannot currently supply the mandatory sealed 2025/26 evaluation or current 2026/27 fixtures**. This is a pinned repository inventory result, not a claim that new files can never be added.

[Football-Data.co.uk Russia](https://football-data.co.uk/russia.php) states that **2025/26 was its final Russian league season**. Its [fair-usage terms](https://football-data.co.uk/contact.php) restrict free datasets to private personal/academic use and explicitly exclude commercial or training-oriented repeated automated demands. A downloadable CSV is not a grant to train the FootballForecast public model; Football-Data is **not** an authorized replacement for the missing holdout. FootyStats' publicly visible season-row counts likewise do not demonstrate a free downloadable reuse license. Any legally cleared 2025/26/2026/27 provider must still satisfy upstream ownership, individual match correctness, strict no-future-leakage, and zero-cost operation.

## Wikimedia as a possible 2025/26 holdout-label source (2026-10-21; UNAPPROVED)

The published [Russian Wikipedia season article for 2025/26](https://ru.wikipedia.org/wiki/Чемпионат_России_по_футболу_2025/2026) presents an all-results **16 × 15** home/away score matrix (240 filled match cells) and reports **240 completed matches / 609 goals**. A [permanent wiki revision identifier](https://ru.wikipedia.org/w/index.php?oldid=154250193) was recorded for reproducibility, but archived revision *bytes and exact-match corrections were not downloaded, rehashed or separately certified*. Those aggregate totals agree with Footbolno, RSSSF and Championat's earlier frozen 2025/26 summaries. Crucially, the article lists **RPL itself** as its original source, so Wikipedia is **not independent original match evidence**. The matrix does not include a per-fixture kickoff timestamp or verified pre-match publication history; on its own it **cannot** support chronological out-of-sample backtesting.

Unlike many free-to-view commercial portals, Wikimedia's [ordinary article content licenses](https://www.mediawiki.org/wiki/Wikimedia_APIs/Content_reuse) often permit reuse, including commercial adaptations, under **CC BY-SA 4.0** with appropriate **attribution and ShareAlike**. This is a potential improvement for finding free **2025/26 outcome labels**, **not** confirmation that upstream RPL-derived tables can be copied wholesale or used for ML without the necessary original-rights and adaptation-license review. The model code is not thereby relicensed; a legal review must first determine the license obligations for any distributed adapted data. Source ranking remains priority 4, manual-reference / research only, `authorizedAutomatedTraining=false`, `active=false` and no copied match rows.

A separate Wikipedia [2026/27 page](https://ru.wikipedia.org/wiki/Чемпионат_России_по_футболу_2026/2027), at its [observed revision](https://ru.wikipedia.org/w/index.php?oldid=154356849), still labels its statistics **as of 9 August 2026** (23 matches/65 goals) and therefore **fails** the current-fixture freshness requirement as of 21 October 2026. It cannot replace a live RPL calendar. Wikipedia content history is also not authenticated pre-match feature data just because the site has revision IDs. Detailed fail-closed findings: [Wikimedia holdout research](M0_WIKIMEDIA_RPL_HOLDOUT_RESEARCH.json).

Wikimedia introduced [API request-rate controls in 2026](https://www.mediawiki.org/wiki/Wikimedia_APIs/Rate_limits). Current documented identification-dependent guidance includes **10 requests/min** for unidentified clients, **200/min** for a compliant contact User-Agent client, a recommended maximum of three concurrent requests, and mandatory `Retry-After`/429 and [User-Agent/access-policy compliance](https://www.mediawiki.org/wiki/Wikimedia_APIs/Access_policy). These figures may change. No Wikipedia API calls, provider integration or downloads were made by FootballForecast. No account, credit card, Enterprise tier or paid fallback is authorized.

## Two current-season reference leads with incompatible data rights (2026-10-21)

**SportScore API: a potentially useful genuinely free, attributed product, but permissions conflict.** The [specific API conditions updated 23 April 2026](https://sportscore.com/developers/terms/) permit free keyless `/api/widget/` endpoints (approximately **10,000 requests per 24 hours per IP**), one prominent **Powered by SportScore** dofollow link on every data-bearing page, local caching, derived dashboards/alerts/analytics and attributed commercial products. Those same conditions prohibit bulk rehosting or reselling raw feed data. However, [general SportScore site terms updated 12 April 2026](https://sportscore.com/terms/) §2.2 say the Site is for personal, noncommercial use and §§2.8–2.10 restrict database extraction and automated access. **The priority/scope of these two sets of terms is not confirmed**, nor is the right to train a forecasting model on upstream-derived football data, store historical private backup rows, publish public derived probabilities, or access the three RPL seasons within the anonymous free tier. It is not sound to silently adopt whichever clause is more favorable. **No API request was completed during this research and no actual RPL coverage confirmed.** See the [machine-readable rights conflict](M0_CURRENT_RPL_TERMS_REVIEW.json) and [unsent owner inquiry](M0_SPORTSCORE_RIGHTS_INQUIRY.md). Keep SportScore registered at research priority 3, **inactive** and unapproved pending written responses; zero paid fallbacks. Attribution is a necessary but not sufficient condition for this pipeline.

**Additional chronological integrity gate (2026-10-22):** the same read-only browser audit flags malformed UTC dates, calendar dates outside their season's July-to-June range, unknown `time_confirmed` values, a claimed confirmed kickoff when only a date is known, and 2026/27 entries still marked `scheduled` after their listed time/day. Invalid, off-season and past-dated fixtures are excluded from the eight-match preview. These are **observed structural/temporal inconsistencies** in the current provider snapshot; they must not be silently treated as a chronologically valid ML training sample. No new provider requests, retained match rows or server-side writes.

**Publisher-snapshot drift warning for completed pilot seasons (2026-10-22):** The same manual Footbolno RPL CSV check compares only **2024/25** (240 matches, 364 home / 284 away goals) and **2025/26** (240 matches, 348 home / 261 away goals) with the SHA-256 pinned source snapshot captured on 20 October 2026. A later score correction can preserve all 240 fixture IDs and pass structure checks, yet change total goals; a separately labeled **publisher aggregate drift** indicator now reports home, away and completed-match deltas. No match rows are retained for diffing and no claim of official match-level correctness is inferred from parity. **2026/27 is deliberately excluded** from static outcome anchors because it is ongoing. Pinned research evidence remains immutable and independently auditable.

**Limited upcoming-match display from the same Footbolno CSV (2026-10-22):** the user-triggered CSV parser also computes **at most eight next RPL 2026/27 scheduled fixtures** by the CSV's UTC date, with team names capped to 80 characters and explicit `time_confirmed` handling. Confirmed kickoff times are displayed in Moscow time; unconfirmed dates explicitly say that the hour is not verified. Fixtures are shown transiently under the same Footbolno attribution, with no additional request, hidden polling, raw-CSV download button, database storage or predictive model. This is a practical read-only **provider-reported fixture preview**, not an official RPL calendar guarantee. To avoid showing stale matches as upcoming, historical `scheduled` rows with earlier dates are excluded.

**New opt-in three-season RPL structural audit (2026-10-22):** A manual button in [the Data Center](https://footballforecast.vercel.app/data) downloads **one** [Footbolno CC BY 4.0 published `235-matches.csv`](https://footbolno.ru/data/league/235-matches.csv) directly to the visitor's browser (publisher explicitly permits CORS and provides this CSV). A strict 2 MB streaming byte limit, 5,000-row CSV budget, 48-column budget and per-provider 60-second click cooldown prevent unbounded acquisition. The browser counts the user's **2024/25, 2025/26 and 2026/27** finished/scheduled/live/cancelled records, goals, duplicate directed pairs and IDs, missing team identities and malformed results. Only aggregate counts are retained in transient React state; source rows are discarded and never sent to FootballForecast servers, Supabase, browser storage, CI or model training. The output says **structural candidate**, not original truth, legal title, publisher revision chronology or proof of complete RPL 2026/27 fixture freshness. Re-running the button retrieves a new live snapshot; the already hashed 2026-10-20 source snapshot remains distinct immutable research evidence and is never overwritten. The test suite uses **synthetic fabricated CSV** and web/HTTPS security checks; it does not claim real-origin HTTP runtime success. Raw match ingestion and M1 remain separate gates.

**Approved limited public research use (owner, 2026-10-22):** [Footbolno open data](https://footbolno.ru/otkrytye-dannye) expressly licenses published datasets under **CC BY 4.0** with attribution and a link, and the [SportScore-specific free API terms](https://sportscore.com/developers/terms/) expressly allow attributed, keyless API use and public derived dashboards. Instead of holding all work for optional permission emails, the [public data center](https://footballforecast.vercel.app/data) now includes two *opt-in* buttons to fetch bounded publisher-documented resources directly from the visitor's browser. Footbolno: single `/data/league/235.json` GET; SportScore: single 10-game world-football `/api/widget/matches/?sport=football&limit=10` GET. There is a one-minute per-browser click cooldown, ten-second timeout, finite response size, immediate visible provider credit and **no** scheduled requests, server-side proxy, database ingestion, background storage or model training. This is real publisher data exploration, not an approved bulk RPL dataset or validated live forecast. A requested email remains optional investigation, not a precondition for this small publicly licensed/attributed use. Upstream original competition rights and score accuracy still gate larger reuse and M1.

**Separate historical-coverage limitation (2026-10-22):** SportScore's published [eight widget GET endpoints](https://sportscore.com/developers/) offer live/recent matches (limit 50) and per-team recent/upcoming fixtures (limit 30), but **no public documented season selector or past-season pagination**. The [API terms §4](https://sportscore.com/developers/terms/) name historical access beyond the public API as a **paid-tier use case**. Thus this *cannot be treated as a verified free source for all 240 2024/25 training and 240 2025/26 holdout scores*. Do not try to reconstruct them by bulk recent-requests, scraping or paid access. A separately licensed free current-fixture API could remain useful, but its RPL 2026/27 coverage/accuracy remains unverified. This narrows the permission inquiry; it does not resolve the general TOS conflict. See `sportscore.freeHistoricalAccessReview` in [the pinned evidence](M0_CURRENT_RPL_TERMS_REVIEW.json).

**SportScore REST v1 clarification:** The [public OpenAPI reference](https://sportscore.com/developers/api/) also documents anonymous `GET /api/v1/fixtures/` scoped to one UTC day (optional competition/team/status), plus `GET /api/v1/search/` for team/competition discovery. The previously counted **eight routes** were widget routes **only**, not the entire free API. These additional daily endpoints could support a future *bounded* authorized current-RPL inspection, subject to confirmed competition identifier and measured coverage. They do **not** establish a free right to reconstruct 480 historical RPL matches by systematic bulk querying, and FootballForecast has not activated them. See `sportscore.publicV1Discovery` in [terms evidence](M0_CURRENT_RPL_TERMS_REVIEW.json).

**UEFA's [2026/27 RPL domestic matchday calendar](https://www.uefa.com/nationalassociations/rus/domestic/league/1050/matches/) is a useful secondary official editorial check, not an original domestic match protocol or an ingestible live feed.** UEFA [General Terms §6.2](https://www.uefa.com/termsconditions/) limit website content use to private viewing and explicitly forbid systematic collection into a database. For this reason the new registry entry `uefa-rpl-domestic` is **priority 3/manual-reference only**, with no automated requests, copying of fixtures, model training or assumption that UEFA is independent of the original RPL/RFU match information. Manual citations and verification of limited claims require no purchase but do not establish legal bulk access. No match-level accuracy or dated pre-kickoff revision has been measured.

## Candidate decision table

| Provider | Public coverage evidence | Permissions established from published terms | Current decision |
| --- | --- | --- | --- |
| [SStats.net free football API](https://sstats.net/api) | Public OpenAPI describes free no-key GET access within per-IP/shared rate limits; RPL 2024/25–2026/27 field/season coverage not checked | Provider [documents integration of Flashscore-origin data](https://sstats.net/posts/api-flashscore); no verified right to relicense upstream fixture rows, retain historical versions, train models or display derived predictions publicly | **RESTRICTED REFERENCE ONLY**: no registration, endpoint calls, ML or production integration; request explicit permission and underlying rights first |
| [Footbolno.ru open data](https://footbolno.ru/otkrytye-dannye) | Publisher advertises no-key/no-fee Russian-football files from 2016, [RPL league 235 CSV](https://footbolno.ru/data/league/235-matches.csv), [manifest](https://footbolno.ru/data/index.json), goals/cards and event bundle; **actual current-season 2026/27 structural counts observed, but individual scores, timing and rights unverified** | Publisher declares **CC BY 4.0** (commercial reuse with attribution). Its [editorial policy](https://footbolno.ru/redakcionnaya-politika) says results are collected from ESPN/Wikipedia and other public sources: publisher declaration alone does **not** prove sublicensing, third-party rights or historical as-of timestamps | **High-priority $0 source candidate, NOT APPROVED**: retain current-season structural evidence only; verify original publisher rights, revision stability, training/retention/publication permission, prematch as-of history and official match-by-match accuracy before any import |
| [OpenFootball Europe / Russia](https://github.com/openfootball/europe/tree/master/russia) | Checked repo tree lists RPL top division files **2018/19, 2019/20, 2020/21, 2023/24, 2024/25**; 2023/24 and 2024/25 file headers claim **16 teams / 240 matches** | Project repo [CC0-1.0](https://github.com/openfootball/europe/blob/master/LICENSE.md) for its published data; the contribution chain, original facts, fixture corrections and third-party competition/trademark rights have not been independently reviewed | **Highest-priority FREE historical candidate (NOT APPROVED)**. No 2021/22, 2022/23, 2025/26 or current 2026/27 top-tier files in verified tree; no trusted as-of history, xG or live refresh guarantee |
| [Football-Data.co.uk](https://football-data.co.uk/russia.php) | Russian CSV history ends at **2025/26**; provider explicitly discontinued Russia for subsequent seasons | [Fair data usage policy](https://football-data.co.uk/contact.php) states free files are for private personal betting/academic interest, permits at most light automated access (twice/week), and **does not intend** heavy commercial or model-training downloads | **Manual/private research only unless owner obtains explicit authorization**; not a 2026/27 feed, not approved as training or public redistribution source |
| [FootyStats website](https://footystats.org/russia/russian-premier-league/datasets) | Catalog lists RPL seasons **2013/14–2026/27**, with 240 fixture rows for many seasons; this establishes displayed catalog coverage, **not paid API entitlements or field quality** | [Website terms](https://footystats.org/terms-and-conditions) prohibit automated site crawling/extraction; explicitly except their distinct API service | **No automated site access, ever without written exception** |
| [FootyStats API](https://footystats.org/api) | [API match endpoint](https://footystats.org/api/documentations/match-schedule-and-stats) supports league season IDs and a `max_time` query parameter; API's public free tier advertises Premier League (England) only, not RPL | [Separate API terms](https://footystats.org/api/documentations/terms-of-use-and-legal) allow building websites/apps and models, but prohibit resale/redistribution of the raw API or data. Images/logos remain rights-controlled | **Not eligible for RPL under its documented free tier** (England only): no subscription, account upgrade or importing. Retain as manual terms/coverage reference unless the provider independently adds RPL to the permanently $0 tier |
| [API-Football](https://www.api-football.com/coverage) | Lists competition coverage; no authorized field-by-field or season-range check made | [Provider terms](https://www.api-football.com/terms) allow projects such as apps, but explicitly state they **do not grant competition-data publication licenses** and leave third-party rights clearance to users | **Current fixture candidate**, not approved: confirm plan coverage, private storage and league intellectual-property restrictions with provider/rights holders |
| [TheSportsDB](https://www.thesportsdb.com/documentation) | Public [RPL 2026/27 catalog](https://www.thesportsdb.com/season/4355-russian-football-premier-league/2026-2027) identifies league **4355** and advertises **240 fixtures**, but this is website catalog evidence, **not a free-API dataset extraction or accuracy check** | [Terms (page marked 01/07/2025)](https://www.thesportsdb.com/docs_terms_of_use.php) allow copying/modifying API-returned data subject to third-party rights; free API is described for *development projects*, with app-store publication restricted to paid subscribers. Website scraping forbidden | **Not confirmed viable for a free production website; NOT APPROVED**: free-key documentation describes development use, a paid subscription unlocks a dedicated production key; complete 240-fixture access is unproven, and storage/model/publication rights need explicit clearance |
| [SportScore](https://sportscore.com/developers/) | Public [RPL competition page](https://sportscore.com/tr/football/competition/russia/russian-premier-league/8y39mp1hwxmojxg/) advertises 2026/27 and earlier seasons, but the public API has only recent/live match and team-schedule widgets; full fixture history/accuracy **not tested** | [Free API terms (23 Apr 2026)](https://sportscore.com/developers/terms/) explicitly permit open-source/non-commercial and attributed early commercial websites, caching and derived analytics; require a visible **dofollow** attribution on every data page; forbid bulk data redistribution | **Candidate for free public live dashboard/independent cross-check only (UNAPPROVED)**. Prove actual RPL API coverage, availability, historical limits, ML retention permissions, competition rights and provider independence; not a full authorized multi-season training feed |
| [Sportmonks](https://www.sportmonks.com/blogs/football-api-coverage-finder/) | Provider's RPL season/field coverage unconfirmed without account access | Subscription and distribution rights not verified | **Excluded as an RPL integration** unless a genuinely $0 RFPL entitlement is independently documented; paid access is prohibited |
| Understat | RPL 2026/27 coverage/rights not verified | No permission for automated acquisition or redistribution established | No adapter or scraping |
| Official RPL / club sites | Public fixtures/results may be visible | Public visibility is **not** permission for bulk scraping or reuse of photographs, badges or protected databases | Reference only until a permitted feed/license is established |


## Additional $0 source discovery and direct-data verification boundary (2026-10-19)

The 18-entry [free/source research register](M0_FREE_SOURCE_REGISTRY.json) now includes two additional **restricted-reference-only** candidates, pinned to the inspected GitHub state:

- [`vibedatascience/understat_players_aggregated`](https://github.com/vibedatascience/understat_players_aggregated/tree/768b7ca0b977a5e6b4b429c7b0cf750e8269f2fc) says its public CSV/Parquet includes **RFPL player-season** goals, shots, xG, xA and minutes, for historical 2014/15–2024/25. This is a potential lead for data-field *existence*, **not** a licensed dataset: GitHub reports no repository license; the README credits Understat as the upstream owner and includes scrape timestamps, not verified pre-match revisions. Do not fetch, train on, ship or promote its player rows under M0.
- [`oladeeayo/open-matchday`](https://github.com/oladeeayo/open-matchday/tree/282de2bf3564611ed7062d295f4a8d1fa0654d7f) includes a **2026/27 RPL directory** in its league index. Its own source table marks the RPL fixture spine as **Soccerway schedule-page only** rather than a full-season independent official record. The [disclaimer](https://github.com/oladeeayo/open-matchday/blob/master/DISCLAIMER.md) restricts use to informational noncommercial research and preserves upstream publisher rights. It cannot be counted as a separate independent feed or assumed to allow automated Soccerway scraping, raw publication or training.

The [Footbolno open-data page](https://footbolno.ru/otkrytye-dannye) explicitly documents source `updated` values, separate UTC/Moscow times, a `time_confirmed` flag, season derived from the match date, and the `scheduled/live/finished/cancelled` status vocabulary. Their published CSV advertises scores, events and attendance but **not match-level xG, lineups or referee records**. Verify the concrete RPL 2026/27 sample/schema and upstream rights before deriving our own status/season adapter. A manifest `updated` timestamp is a **file refresh time**, not proof that each historical row existed before kickoff.

The website's advertised direct `/data/index.json` and `/data/league/235-matches.csv` were not retrievable through the available research HTTP environment on 2026-10-19; this is **not proof of a provider outage, CSV absence or RPL season coverage**. No raw bytes, actual CSV SHA-256 or real provider match-error counts have been obtained in FootballForecast. Keep source coverage/accuracy `UNKNOWN` rather than inferring it from the landing-page catalog.

The [RSSSF current European domestic results index](https://rsssf.org/results-eur.html) also lists Russia 2026/27. It is a free-to-read historical/editorial source for manual cross-checks, **not** a licensed bulk or independent primary match feed. Similarly, [football-data.org free plan](https://www.football-data.org/coverage) does **not** list RFPL among its 12 no-cost competitions, so it is not a permitted RPL integration under the owner's strictly $0 policy.

## Footbolno public endpoint diagnostic: no ingestion (2026-10-20)

The publisher [offers a no-cost metadata index](https://footbolno.ru/data/index.json) and [RPL match CSV](https://footbolno.ru/data/league/235-matches.csv). The research web environment could not retrieve the manifest or source CSV, so **neither current 2026/27 row coverage nor the actual file schema has been verified**. Inability to retrieve those links from one network is **not** proof of publisher downtime or nationwide inaccessibility.

A bounded [GitHub Actions publisher metadata probe](../.github/workflows/m0-footbolno-metadata.yml) is now available for a one-time post-merge observation and manual rechecks. It is deliberately less invasive than FootClubSim's manual CSV research flow:

- Exactly one **GET** to the documented `data/index.json` manifest, maximum **64 KiB** of locally buffered **decoded JSON bytes**, strict valid UTF-8/JSON, exact SHA-256 computed solely in runner memory and only metadata counts/hash exposed. For standard HTTP gzip/br/deflate, Content-Length describes **compressed on-wire bytes** while Node fetch returns a **decoded body**; lengths cannot be equated. The probe reports both lengths separately and compares them only for identity/undeclared transfers.
- Exactly one **HEAD** to the published `235-matches.csv`, reporting HTTP status, declared media type and declared content length when available. It **never downloads CSV match records**, does not follow redirects, does not allow caller-controlled URLs, retries, provider credentials or billed API calls.
- A status of `HEAD_NOT_SUPPORTED`, `HEAD_UNREACHABLE_FROM_RUNNER`, `HTTP_NON_SUCCESS` or `UNREACHABLE_FROM_RUNNER` means only that this particular probe could not establish the endpoint from its network; **do not infer lack of RPL coverage**. A healthy manifest hash or CSV HEAD response is **not** proof of actual CSV rows, match accuracy, a historical published-at timeline or upstream rights.
- The GitHub job runs only when the tool/workflow first enters `main`, when its probe implementation changes, or after an explicit manual workflow dispatch. It does not persist third-party content or silently schedule continual downloads. All local unit tests run on every PR.

**First live GitHub-runner observation (2026-10-20, [run 39389032804](https://github.com/StanleyLl0yd/FootballForecast/actions/runs/39389032804)):** the publisher's RPL CSV answered **HEAD HTTP 200**, declared a CSV media type and **59,267-byte Content-Length**. This verifies only an advertised resource on that runner at that moment, NOT even a single actual match row. The manifest GET answered **HTTP 200** and yielded **2,615 decoded bytes**, but the first probe falsely treated a differing wire Content-Length as truncated content; compression-aware validation has since been added and needs a subsequent live check. No CSV GET or record import occurred. These values are a point-in-time observation, not permanent availability guarantees.\n\n**Decision unchanged:** Footbolno stays `active=false`, `authorizedAutomatedTraining=false`, `verifiedCurrentRPLCoverage=false`. Publisher-side CC BY declarations are not independently sufficient to clear its ESPN/Wikipedia-derived upstream rights. Live fixture ingestion, ML training, retaining raw matches and public republication remain prohibited in M0 until individually authorized.

## Bounded research-only CSV coverage measurement (2026-10-20)

The publisher advertises the **entire** RPL results CSV at a free, directly documented download endpoint. After confirming a **HTTP 200 CSV HEAD with a 59,267-byte declared size**, we implemented a **separate, one-time public publisher CSV coverage study**, strictly isolated from operational data/ML code.

- [`M0 Free RPL CSV Ephemeral Coverage Research`](../.github/workflows/m0-footbolno-csv-research.yml) uses one HTTPS download from the *publisher-documented* URL, capped to **2 MiB**, into a private temporary directory on a disposable free GitHub runner. It automatically executes only on its own initial/modified main-path merge or can be explicitly dispatched later. **It is not a scheduled scraping or data-import pipeline.**
- [`m0-footbolno-csv-aggregate.mjs`](../scripts/m0-footbolno-csv-aggregate.mjs) requires the **exact downloaded byte SHA-256** and applies bounded, quote-aware UTF-8 CSV parsing, unique match/team identity checks, validated season notation and source statuses. It emits **only**: number of source rows, status counts per season, number of distinct club and directed fixture IDs, duplicate/invalid counts, and aggregate **source-reported score totals**. No record, player, identifier, league CSV raw content, raw fixture, goal event or raw date is committed, logged or shipped to Supabase.
- If `2026/2027` exists, its counts can assess **publisher-declared season coverage**, *not* completeness against independent RPL official fixture counts. Status `finished` is not proof of a genuinely played match: **technical awards cannot be distinguished from on-field goals unless the provider supplies verified administrative result type**. The reported goal sums must **never** feed offensive-strength/Poisson training on their own.
- License from original upstream parties (publisher mentions ESPN/Wikipedia), ability to persist/train/redistribute, historical prematch publication snapshots and per-match official truth **remain unapproved**. Even a complete 240-record season proves only a shaped publisher CSV, not legal use or measured accuracy.

The live research outcome, if any, is retained only as a sanitized GitHub Actions summary with the source-byte fingerprint and provenance warnings. A failed/blocked request makes the diagnostic job FAIL without publishing third-party records and must be interpreted as **inconclusive**, not as proof that the dataset does not exist. **All production source integrations remain off.**

## Independent-page aggregate check of current RPL 2026/27 (2026-10-20)

An **additional public editorial site**, [Sports.ru RPL table](https://www.sports.ru/football/tournament/rfpl/table/), was manually reviewed at the 11-round 2026/27 point, alongside the [dated Championat round 11 recap](https://www.championat.ru/football/news-6664236-rezultaty-matchej-11-go-tura-chempionata-rossii-po-futbolu-sezona-2026-2027.html). The 16-team table lists 11 games/team, i.e. **176 team match appearances / 2 = 88 games**, with **58 team wins, 60 team draws (30 drawn games), 58 team defeats**, and **246 scored / 246 conceded** at the league-wide standings level. These are **manually derived global facts**, not copied individual scores or a new automated ingestion feed.

The already pinned Footbolno 2026/27 [one-time source snapshot](M0_FOOTBOLNO_RPL_AGGREGATE_EVIDENCE.json) reports **88 marked finished** of 240 fixture records, plus **127 reported home + 119 away result goals = 246**. Both global totals therefore **coincide** with the public editorial standings.

[Machine-checked limited-scope reconciliation](M0_RPL_2026_27_EDITORIAL_AGGREGATE_CROSSCHECK.json) records both source URLs, exact earlier CSV fingerprint and the arithmetic. This is a **weak aggregate corroboration only**, not measured match-level correctness: opposite score errors, incorrectly oriented games and administrative awards can hide in identical league totals. Neither editorial **upstream independence** nor historical as-of/club result rights are verified. No Sports.ru or RPL website scraper, no new match rows, no DB import and no ML training were introduced; **all source approval flags remain false**.

## Open Matchday: current free but restricted RPL coverage (2026-10-20)

Direct immutable GitHub-source inspection: [`oladeeayo/open-matchday` revision `0e39da91fb05`](https://github.com/oladeeayo/open-matchday/tree/0e39da91fb053a2ed355d9b69cef5aec6d7ae3f1), its Russian Premier Liga files `data/RUS_1_premier-liga/results_2627.csv`, `fixtures_2627.csv`, `build_summary.json`, `leagues.py`, and `DISCLAIMER.md`. The publisher's build timestamp is **2026-10-20T03:10:46Z**. The Russian top-flight results are sourced from **Soccerway** (single listed upstream, not independently verified): **87 result rows, 242 source-scored goals** in the 25-column results CSV, and **109 fixture rows** in the 5-column fixtures CSV. The original Git blobs are pinned by SHA-1; no original match rows or club identifiers were copied into FootballForecast.

Compared with the separately captured Footbolno RPL snapshot (**88 finished, 246 result goals, 152 scheduled**), Open Matchday has **one fewer reported finished match, 4 fewer goal totals and 43 fewer future fixtures** at these fixed observation versions. Its **196 combined rows** are **44 short of a complete 240-match grid**. These shortfalls are *structural source-version differences*, not empirically authenticated score mistakes. The 4-goal shortfall **does not identify the missing match**; the same upstream or publication timing may explain disagreements, so do not claim independent corroboration.

Crucially the publisher's [DISCLAIMER](https://github.com/oladeeayo/open-matchday/blob/0e39da91fb053a2ed355d9b69cef5aec6d7ae3f1/DISCLAIMER.md) explicitly describes **informational, non-commercial** use, prohibits selling/sublicensing dataset access, and says **Soccerway and other upstream publisher rights continue to apply**. This is *not* a lawful automated training or redistribution feed merely because GitHub CSV is public and free. Keep `open-matchday-rpl` at tier **4**, `restricted-reference`, with zero source activations. Do not run automated Soccerway harvesting. [Aggregate-only machine-checked review](M0_OPEN_MATCHDAY_RPL_2026_27_EVIDENCE.json) documents the evidence and false approval flags.

## Footbolno: observed structural RPL coverage and mandatory quarantine (2026-10-20)

The first [one-time, ephemeral GitHub Actions CSV research run](https://github.com/StanleyLl0yd/FootballForecast/actions/runs/39391254693) successfully downloaded the publisher-advertised free RPL id-235 CSV **in a disposable runner only**, never persisted the raw third-party match rows and emitted just statistics. The exact decoded file contains **542,363 bytes, 2,571 rows and 22 columns**, SHA-256 `dab9b30d69d2c2f7fe2fcadde2aff636552362c08ed7eaa9fe1191d19513c214`. The source snapshot was read at **2026-10-20 08:08 UTC**. For all 2,571 parsed rows, the documented league, season and result-status fields matched the parser's accepted formats. [Immutable aggregate-only observation](M0_FOOTBOLNO_RPL_AGGREGATE_EVIDENCE.json) is checked by CI, without copying any source rows.

| Season | Source rows | Club IDs | Distinct ordered fixtures | Structural decision |
| --- | ---: | ---: | ---: | --- |
| 2016/17 | 163 | 18 | 163 | **Quarantine:** incomplete/extra clubs |
| 2017/18 | 244 | 18 | 244 | **Quarantine:** more than 240 rows/16 clubs |
| 2018/19 | 244 | 18 | 244 | **Quarantine:** more than 240 rows/16 clubs |
| 2019/20 | 193 (192 finished, 1 cancelled) | 16 | 193 | **Quarantine:** incomplete |
| 2020/21 | 287 (284 finished, 3 cancelled) | 18 | 251 | **Quarantine:** **36 duplicate ordered pairs** |
| 2021/22 through 2025/26 | 240 per season | 16 | 240 per season | Source **structure-only candidates**, not verified scores |
| **2026/27** | **240 (88 finished, 152 scheduled)** | **16** | **240** | Current source grid **structurally complete only** |

One concrete, useful source comparison (not a true match-level accuracy study): for 2024/25 Footbolno reports **364 home + 284 away** source result goals, exactly matching the version-pinned OpenFootball aggregate; for 2023/24 Footbolno reports **359 + 278**, while the uncorrected OpenFootball file shows **358 + 279** and FootClubSim has documented the Sochi–Spartak reversed venue against official references. For 2018/19 Footbolno's historical source scores are **318 + 232** versus OpenFootball **314 + 228**, consistently with Footbolno's four extra fixture rows. Matching season totals do **not** establish independent underlying providers, official truth for every match or permission to use either source for model training.

**Critical temporal and semantic blocker:** no recognized `published_at` or `updated_at` field appears in the observed match-row CSV schema, and a generated manifest timestamp only proves file refresh, not old pre-kickoff availability. `finished` is not proof that an administrative 3:0 award was played on the pitch. The observed current-season grid can support **future research planning only** until rights, official match-level accuracy, status/award semantics, individual timestamp history and source independence are established. The immutable record is for public aggregated research, **not a stored/approved prediction dataset**.

## Additional direct source-structure verification: OpenFootball (2026-10-20)

I inspected the **public publisher's source files** in [`openfootball/europe` at immutable commit `63df627f`](https://github.com/openfootball/europe/tree/63df627f3c87ce71708f016522ea236cf74332c3/russia), rather than treating a mirrored table or a GitHub folder listing as proof of coverage. [Machine-readable version-pinned evidence](M0_OPENFOOTBALL_RPL_STRUCTURAL_EVIDENCE.json) records the exact five original Git blob SHA-1 IDs, derived totals and research-only qualification; it **does not redistribute fixture rows**.

| Free source season | Declared / parsed | Unique directed home-away pairs | Played results | Administrative `[awarded]` results | Goals on played scorelines H+A | Administrative goal tallies H+A |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 2018/19 | 240 / 240 | 240 | 240 | 0 | 314+228 | 0+0 |
| 2019/20 | 240 / 240 | 240 | **236** | **4** | 302+269 | **6+6** |
| 2020/21 | 240 / 240 | 240 | **238** | **2** | 371+260 | **3+3** |
| 2023/24 | 240 / 240 | **239** | 240 | 0 | 358+279 | 0+0 |
| 2024/25 | 240 / 240 | 240 | 240 | 0 | 364+284 | 0+0 |

**Interpretation:**

- **2019/20:** four `[awarded]` fixtures carry source-reported 3:0 / 0:3 administrative decisions; **2020/21:** two additional awarded results. These rows are real *source file entries*, not six missing games or evidence that 18 goals happened on the field. Table/record scores and observed on-field goals **must not share an estimator**. The M0 offline [source-quality auditor](../scripts/m0-source-quality.mjs) now returns `playedScoreTotals`, `awardedScoreTotals` and `totalsAreMechanicallyValid` separately; negative/synthetic regression tests guard this behavior.
- **2023/24:** one duplicated ordered home-away pairing and one missing inverse, due to the known **Sochi–Spartak** venue reversal documented by FootClubSim against dated [RFU official calendar](https://www.rfs.ru/tournament/1434/calendar?round_id=18568) and [PFC Sochi statement](https://pfcsochi.ru/news/2023-2024/rfs-i-rpl-soglasovali-perenos-matchey-mezhdu-sochi-i-spartakom/). A 240-row count is **not** sufficient proof of correct identities. The source version stays quarantined rather than silently repaired.
- Other files pass these narrow source-level tests (240 rows/16 distinct clubs/240 unique ordered pairs), **not** match-by-match independent official reference testing. 2018/19, 2019/20, 2020/21 and 2024/25 are not therefore approved to train models.
- The repository publishes an apparent **CC0 declaration**, but ultimate upstream reuse rights, RPL accuracy, lineup/xG completeness, published-at snapshots and future feed availability remain separate, unverified questions. No source file was committed into FootballForecast, no Vercel/Supabase ingestion or paid request occurred.

## Reused source investigations from FootClubSim (2026-10-19)

These are **research findings from a separate repository**, not an approved FootballForecast importer, legal determination or model-training reference. Evidence is linked to FootClubSim's exact reviewed `main` `82fdb2dc31f38365b4ec0abe69a39c416166dcd2`. Do not copy any third-party raw football data, player tables or protected artwork between projects.

### Footbolno.ru: strongest untested free structured-feed candidate

- [Publisher's open-data page](https://footbolno.ru/otkrytye-dannye) advertises open Russian football fixtures/results (including RPL, league id `235`), league CSV `https://footbolno.ru/data/league/235-matches.csv`, index `https://footbolno.ru/data/index.json` and `https://footbolno.ru/data/bundles/all-events.csv.gz`, without registration/API keys or paid plans. The **publisher** declares CC BY 4.0 with source link/attribution and commercial reuse. Verify exact current terms, file availability/size and rights for each field before relying on this claim.
- [FootClubSim's source-screening record](https://github.com/StanleyLl0yd/FootClubSim/blob/82fdb2dc31f38365b4ec0abe69a39c416166dcd2/docs/M1_P5_REFERENCE_SOURCE_CANDIDATES.md) identifies published CSV fields for match IDs, competition, season, round, status, teams and normal-time scores; events may include minute-level goals, own goals, penalties and yellow/red cards. **No xG, shots, injuries or referee dataset is claimed**. A published list of fields is **not** a verified complete per-season extraction.
- [FootClubSim's offline inspector](https://github.com/StanleyLl0yd/FootClubSim/blob/82fdb2dc31f38365b4ec0abe69a39c416166dcd2/docs/M1_P5_REFERENCE_CANDIDATE_CLI.md) uses byte-exact SHA-256, bounded CSV parsing, season/league/status gates, duplicate directed fixtures, 16-club/240-match checks, outcome distribution and uncertainty. A manual-only private GitHub research workflow exists there, but the **raw CSV has not been independently obtained/verified as an accepted benchmark**. This avoids falsely treating a publisher manifest or nine matching aggregates as complete legal or factual verification.
- [Footbolno editorial policy](https://footbolno.ru/redakcionnaya-politika) identifies aggregation from ESPN and Wikipedia. CC BY on its own site does not prove those upstream feeds permit derived database publication, retention, training or commercial redistribution. Investigate this *first*, including a written permission/rights explanation if needed. Actual published-at and pre-match `as_of` history are not demonstrated by a current CSV export.
- **Next permitted task**: manually inspect a small metadata/sample response through the publisher's documented direct data URLs, validate current schema and 2026/27 rows, compare match IDs/dates/statuses/score discrepancies to official RFU/RPL records, and document relevant terms. Freeze raw content hash only for a lawfully acquired, privately retained snapshot. Do **not** import, schedule fetching, fit models, republish rows or mark `ff_sources.license_status` approved pending rights and temporal integrity checks.

### Independent fixture evidence to reuse without changing imported data

- [FootClubSim's 2024/25 fixed OpenFootball reference](https://github.com/StanleyLl0yd/FootClubSim/blob/82fdb2dc31f38365b4ec0abe69a39c416166dcd2/docs/M1_P5_OPENFOOTBALL_2024_25.md) pins exact **UTF-8 SHA-256** `f315f67d49e5f2ed26bb5b2504244f36d37be958b5ccadd1755fb6b71b015dcb`, 19,307 bytes, `openfootball/europe@63df627f3c87ce71708f016522ea236cf74332c3`, `russia/2024-25_ru1.txt`. Its 240 results agree with published nine aggregates (103/65/72 W/D/L, 20 scoreless draws, 364/284 home/away goals, 648 total). This cross-check is **aggregate only**, not independent legal provenance, record-by-record accuracy or as-of history.
- [FootClubSim's 2023/24 documented source error](https://github.com/StanleyLl0yd/FootClubSim/blob/82fdb2dc31f38365b4ec0abe69a39c416166dcd2/docs/M1_P5_OPENFOOTBALL_2023_24_REPAIR.md) pins raw SHA-256 `18512df8829a945f2b543a8ed5e8c3259e216263bc3e2a35c5545421d27b59cc`, 19,265 bytes. The original source wrongly lists Sochi as home vs Spartak on **2023-09-16**. The [RFU's official round 8 calendar](https://www.rfs.ru/tournament/1434/calendar?round_id=18568) confirms **Spartak 1:0 Sochi** and the [contemporaneous Sochi notice](https://pfcsochi.ru/news/2023-2024/rfs-i-rpl-soglasovali-perenos-matchey-mezhdu-sochi-i-spartakom/) describes an authorized venue swap. FootClubSim has a **hash-gated transient one-row corrected research view**; do not silently modify upstream bytes or clear FootballForecast's quarantine without independent acceptance. If later approved, preserve original hash, separately versioned correction and authoritative evidence, not a retroactively modified source.
- [FootClubSim's 2025/26 609-vs-610 goals investigation](https://github.com/StanleyLl0yd/FootClubSim/blob/82fdb2dc31f38365b4ec0abe69a39c416166dcd2/docs/M1_P5_2025_26_GOAL_DISCREPANCY.md) localizes one discrepancy: Rusfootball reportedly lists **Zenit 3:0 Akhmat** on **2026-04-26**, while [Akhmat's official match record](https://fc-akhmat.ru/matches/main-team/256337/) and [an RPL-hosted round-28 bulletin](https://cdn.premierliga.ru/resources/sb_pdf/preview/RPL_2025-2026_MD28_AKH-PNN_PREVIEW.pdf) corroborate **2:0**. The 609 season-goal summary is a research observation, **not** an independently reconciled full 240-fixture season or reusable license. Independently check other RPL records; never infer source independence from different publisher branding.
- Wikipedia-first rosters/Wikidata verification and [dated RFU club participation documents](https://github.com/StanleyLl0yd/FootClubSim/blob/82fdb2dc31f38365b4ec0abe69a39c416166dcd2/docs/DATA_SOURCES.md) are a **different personnel/use-case track**. Wikipedia is usually CC BY-SA for text; Wikidata statements may be CC0 but incomplete. They do not provide a complete licensed historical predictive feed. Do not transfer FootClubSim's game-specific M2 roadmap, synthetic ratings or parody roster into this forecasting application.

**Decision:** research Footbolno's permitted structured RPL data **in parallel with** OpenFootball quality review and the existing current-season alternative candidates. None is approved for ML training, public raw data display or production ingestion yet. The separate FootClubSim #31 calibration gate does not satisfy FootballForecast M0 #2 by itself.

## TheSportsDB free current-season investigation (2026-10-19)

- The public [RPL season catalog](https://www.thesportsdb.com/season/4355-russian-football-premier-league/2026-2027) advertises league ID `4355`, 16 teams and 240 events for 2026/27. **This is not an official RPL source or a verified API response.** A page snapshot viewed on 2026-10-19 still labeled **2026-08-14** fixtures as upcoming, evidence that website event state can lag real time. Neither the fixture count, scores, nor freshness has been independently reconciled.
- The [current official API documentation](https://www.thesportsdb.com/documentation) documents a public v1 development key and `eventsseason.php`, whose **Free Limit is 15 events** against 3,000 on Premium. The `eventsday.php` Free Limit is **3 events** (versus 1,500 Premium), too small for an ordinary eight-match RPL round in a single day; no suitable **per-round/pagination** path was established from the v1 reference. Free users are limited to **30 API calls/minute**. The 240-event website catalog does **not** establish a complete, accurate or refreshable free API dataset.
- [Official terms, displaying last-updated 01/07/2025](https://www.thesportsdb.com/docs_terms_of_use.php), distinguish API from forbidden website scraping. They allow copying/modifying returned API content *subject to third-party rights*, describe free access for development and prohibit app-store publication by free subscribers. The [Free Sports API page](https://www.thesportsdb.com/free_sports_api) says **$9/month supporters receive a dedicated production API key**; this is not evidence that a production web project is covered by the free key. For this public browser app, request explicit written confirmation of **$0 production web use**, fixture/result retention, backup, ML outputs, attribution and third-party competition rights before proceeding.
- Neither observed catalog nor API documentation establishes source-published `as_of` timestamps, historical snapshot guarantees, or data accuracy. Verify independent result references and access before writing any adapter or storing any records.

**State: blocked for the intended free production website pending explicit provider permission and usable full-season access.** No account, paid subscription, website scraping, free-API bulk retrieval, import or training. No primary feed chosen; #2 and M0 remain open.

## SportScore attributed free API candidate (2026-10-19)

- The [official developer portal](https://sportscore.com/developers/) offers a **$0 no-key public API** for open-source/community projects, with an estimated **10,000 requests/24 h/IP**, 60-second edge caching and no SLA. The [terms updated 2026-04-23](https://sportscore.com/developers/terms/) expressly permit caching API responses, combining data in dashboards/analytics, and some commercial use with a **visible crawlable dofollow "Powered by SportScore" link on every page displaying their data**. They prohibit selling/bulk redistributing data, and warn that scores/fixtures can be revised.
- [Public competition pages](https://sportscore.com/tr/football/competition/russia/russian-premier-league/8y39mp1hwxmojxg/) advertise RPL 2026/27 and older seasons, but this is **not proof of equivalent API access**. Published [widget API methods](https://sportscore.com/developers/) primarily expose latest/recent matches, a team's up-to-30 recent/upcoming fixtures and competition standings. No permitted, complete 2015/16-2026/27 bulk or time-stamped historic schedule/feature export was demonstrated; terms indicate historical-data access beyond the public API may require an agreement.
- Before approval: verify a live documented API response covering the RPL (not just a website page), completeness/latency, independent reference fixtures, revision timestamps and source rights, and ask whether local long-term storage, encrypted backups, **ML training on past responses** and reproducible prediction archives fit the free license. Do not add the required attribution or activate a source until it actually powers publicly displayed data, the owner accepts the attribution condition, and rights/accuracy tests pass.
- **Status: documentation/terms review only**. No API bulk extraction, production ingestion, source approval, dashboard change or paid features. Potential free *supplementary display/cross-check* provider, **not an approved history/training feed**.

## Public-domain RPL candidate, observed 2026-10-19

`openfootball/europe` declares the repository's datasets CC0-1.0 and has an actual `russia/` directory; this was verified directly from the repository tree, not inferred from a generic football.json catalog. The top-division file names found were:

| Season | Repository file | Status |
| --- | --- | --- |
| 2018/19 | `russia/2018-19_ru1.txt` | 240 scored matches, 16 teams, 240 distinct ordered home/away pairs in preliminary scan |
| 2019/20 | `russia/2019-20_ru1.txt` | 240 scored matches, 16 teams, 240 distinct ordered home/away pairs in preliminary scan |
| 2020/21 | `russia/2020-21_ru1.txt` | 240 scored matches, 16 teams, 240 distinct ordered home/away pairs in preliminary scan |
| 2023/24 | `russia/2023-24_ru1.txt` | 240 score rows, 16 teams but **239 distinct ordered home/away pairs**: one duplicate, one missing reverse fixture; FAIL independent structural check |
| 2024/25 | `russia/2024-25_ru1.txt` | 240 scored matches, 16 teams, 240 distinct ordered home/away pairs in preliminary scan |

**Important source integrity failure (found by direct inspection, 2026-10-19).** An offline read-only scan of the five original Football.TXT sources matched each of the 240 stated fixture lines, parsed score and teams, and counted home/away pair uniqueness. All five have 16 team names and 240 score rows. Four seasons have 240 unique ordered fixtures; **2023/24 has only 239**. The September 16, 2023 line in the upstream file says `FK Sochi v Spartak Moskva 0-1`; the same pairing reappears April 13, 2024 as `FK Sochi v Spartak Moskva 1-0`. It thereby lacks `Spartak Moskva v FK Sochi`. An [independent match log](https://fbref.com/en/squads/8c635914/2023-2024/matchlogs/c30/schedule/Spartak-Moscow-Scores-and-Fixtures-Russian-Premier-League) lists September 16 as **Spartak's home match**, 1-0 vs Sochi. This likely reflects a copied home/away reversal plus inverted score on the September line. That repair is **not applied** to the external source or our production data. Quarantine 2023/24 pending independent fixture-by-fixture reconciliation and explicit source correction; do not silently patch the result in the model pipeline. The other four seasons pass only *structural row uniqueness*, not validated external factual accuracy or true point-in-time provenance.

**Not continuous.** The checked upstream tree contains no listed top-division files for 2021/22, 2022/23, 2025/26 or 2026/27. No validated feed for this season emerges from CC0 alone. The sampled Football.TXT 2024/25 file records match dates, clubs, scores and some half-time scores; it does not demonstrate trustworthy pre-match source-publication timestamps, injury/lineup histories or xG for chronological forecasts. The 240-row and 240-ordered-fixture properties above are independently counted from the repository text, but that does **not** prove factual correctness, rights of upstream contributors or temporal provenance.

Before approving for any import: freeze an exact upstream commit and raw SHA-256, audit any original-source attribution/third-party database rights, parse all candidates independently, check 240 unique fixtures per applicable season, team identities, schedule/score contradictions, historical corrections and independent match reconciliation. Training must be marked *retrospective without point-in-time guarantee* unless timestamp provenance is demonstrated. Never conflate public-domain repo licensing with rights to club logos or league-owned media.

Unlike free-claim APIs with ambiguous retention and competition publication rights, this CC0 dataset is worth prioritizing for **offline research first**, but is not an authorized current RPL fixture source and cannot on its own close M0 issue #2. No Git clone, scraping, automatic download, production database seed, model training or license-status change was made by this review.

## Reusable offline structural gate

`scripts/m0-fixture-structure.mjs` exports a pure `auditFootballTxt()` function that inspects match rows, header team/match counts, malformed or negative scores, 16 distinct clubs, all 240 directed home/away pairs and any duplicate/missing inverse. Required web CI runs synthetic positive/negative unit fixtures; **it never fetches vendor data**. This is a safety gate for evaluating a manual candidate **before** any M1 approval, not an importer, validator of legal provenance or authorization to use live/paid data. A passing structural audit is necessary but not sufficient to approve any provider.

## Reproducible OpenFootball M0 read-only quality snapshot (2026-10-19)

The inspected upstream revision is [`openfootball/europe@63df627f3c87ce71708f016522ea236cf74332c3`](https://github.com/openfootball/europe/commit/63df627f3c87ce71708f016522ea236cf74332c3). The following Git **blob SHA-1** values identify individual source files at that revision (they are not SHA-256 file checksums and not source-authenticity certifications).

| RPL season | `russia/*_ru1.txt` Git blob SHA-1 | Scheduled fixture rows | Technical `[awarded]` results | Mechanical observations |
| --- | --- | ---: | ---: | --- |
| 2018/19 | `e5efe22ce8ac11b76d0b8aa31527533a44d5a325` | 240 | 0 | 30 rounds of 8; 240 directed pairs |
| 2019/20 | `233597390aeb5b4cf4cd2a0a3279ae4fc6e02c68` | 240 | **4** | 30 rounds of 8; 240 directed pairs; only **236** ordinary score rows |
| 2020/21 | `272185a808d69ce90574e9eff40ff6d53bf7f322` | 240 | **2** | 30 rounds of 8; 240 directed pairs; only **238** ordinary score rows |
| 2023/24 | `3ea6829a971d1cbdf56552be0519cc125707bd99` | 240 | 0 | **FAIL**: 239 directed pairs, duplicate Sochi/Spartak and missing inverse |
| 2024/25 | `6d8b62e4345df9ccd00e98c3bf6a91757b7dc8bc` | 240 | 0 | 30 rounds of 8; 240 directed pairs |

The sum of recorded scores across each 240-row season is respectively **542, 583, 637, 637 and 648 goals** (2018/19 through 2024/25, in the order above). These totals agree with published independent season aggregates ([2018/19](https://en.wikipedia.org/wiki/2018%E2%80%9319_Russian_Premier_League), [2019/20](https://en.wikipedia.org/wiki/2019%E2%80%9320_Russian_Premier_League), [2020/21](https://en.wikipedia.org/wiki/2020%E2%80%9321_Russian_Premier_League), [2023/24](https://en.wikipedia.org/wiki/2023%E2%80%9324_Russian_Premier_League), [2024/25](https://en.wikipedia.org/wiki/2024%E2%80%9325_Russian_Premier_League)). This is **aggregate agreement only**: reversing a fixture and swapping its score can preserve a season total, as in the still-invalid 2023/24 dataset.

The six **administratively awarded** scores are explicitly marked in the original Football.TXT files: 2019/20 Orenburg–Krasnodar, Orenburg–Ural, Tambov–Sochi and Krylia Sovetov–Sochi; 2020/21 Rotor–Krasnodar and Rostov–Rotor. They count in *official competition results*, but they are **not observed played goal totals**. The [2019/20 results table](https://fbref.com/en/comps/30/2019-2020/schedule/) and [Rotor 2020/21 log](https://fbref.com/en/squads/257195fa/2020-2021/Rotor-Volgograd-Stats) independently describe some of these as awarded. This is a targeted check of classifications, **not** a full external reconciliation of 1,200 results.

**Policy:** preserve the official score/status for league tables, and separately exclude or explicitly model non-played awards in any future empirical goal-rate/Poisson fitting. Never silently turn an administrative 3-0 into three observed goals. The existing 2023/24 quarantine still applies independently. No model, data ingestion or production behavior changes here.

`scripts/m0-source-quality.mjs` adds a dependency-free, local-file-only diagnostics command:

```sh
node scripts/m0-source-quality.mjs /path/to/2019-20_ru1.txt
```

It checks 30 matchdays with 8 fixtures each, detects `[awarded]` outcomes, rejects unknown score annotations and impossible half-time/final-score combinations, and delegates duplicate/missing fixtures to the existing `auditFootballTxt()`. Output is JSON; it reports `mechanicalChecksPassed`, **never** `approved`. The CLI returns exit code 1 for mechanical failures and 2 for usage/read errors. CI uses **synthetic fixtures only** and never downloads upstream data. To reproduce historical observations, a maintainer must intentionally obtain the five CC0 files at the pinned upstream revision, validate their immutable blob identities independently, then inspect each local file. No provider records are committed.

**Git history is not historical data availability.** GitHub per-path history at the pinned upstream revision starts no earlier than **2025-03-27** for the three 2018/19–2020/21 files, **2025-03-22** for the 2023/24 file and **2025-03-22** for 2024/25; subsequent changes include a **2026-05-28** format update. The wrong 2023/24 Sochi/Spartak orientation is already present in the **2025-03-23** upstream snapshot. Therefore these repository histories cannot prove what was known before matches in their respective seasons, and a file commit date must **never** be substituted for a source-published pre-match timestamp. This also leaves underlying original-source and contribution provenance unverified.

The checked source includes match-day dates and scheduled kickoff text, **not independently validated actual kickoff timezones or pre-match publication timestamps**. For example, [FBref's 2023/24 fixture list](https://fbref.com/en/comps/30/2023-2024/schedule/) and [Russian 2023/24 schedule](https://www.rusfootball.info/matchcenter/tournaments/rpl/season_2023_2024/matches/113985) independently place **Spartak at home** against Sochi on 2023-09-16. These observations do not establish comprehensive source correctness, rights, a strict historical as-of dataset or permission to publish a public RPL fixture feed.

## Local match-by-match independent reference gate (M0)

`scripts/m0-fixture-reconcile.mjs` compares **each** Football.TXT fixture against a second, independently and lawfully obtained **local JSON Lines** reference file. It accepts exactly two local filenames and never retrieves external data or writes to Supabase:

```sh
node scripts/m0-fixture-reconcile.mjs /path/to/pinned-season_ru1.txt /path/to/independent-season.jsonl
```

Reference records must provide the *full* season's unique directed fixtures, one JSON object per line, with exact team names mapped **manually and transparently** to the Football.TXT spelling (no hidden fuzzy matching or auto-corrections). Minimal synthetic shape, **not an actual match**:

```json
{"date":"2027-01-01","home":"A Club","away":"B Club","homeGoals":1,"awayGoals":0,"resultType":"played"}
```

`resultType` is `played` or `awarded`; `date` is an ISO calendar date, **not** publication time or a timezone-aware kickoff. The comparator rejects missing/duplicate directed pairs, malformed references, conflicting scores, award flags, calendar dates and invalid/unanchored/weekday-contradictory Football.TXT dates. It includes the earlier round and fixture-structure quality gate and reports both file **SHA-256 hashes**, exact mismatch locations and a machine-readable `comparisonPassed` indicator. Exit codes: 0 for mechanically matched, 1 for mismatch, 2 for invocation/read failure. Unit tests are **synthetic only**.

**Independent provenance is not something code can infer from agreement:** record the actual second provider, license, extraction authorization, retrieved timestamp, original provider record IDs, the raw-reference SHA-256 and every explicit club-name mapping *outside this repository* before relying on a comparison. `comparisonPassed=true` expressly implies **neither** verified independence, legal clearance, strict pre-match `as_of` snapshots nor permission to import the files. For the quarantined 2023/24 season, do not silently reverse/repair the two Sochi/Spartak entries; the raw-source error must remain visible until independently resolved and an authorized correction is versioned.

## Two important distinctions

1. **Website != API.** FootyStats explicitly directs programmatic use to its API, and the API has different conditions from the website. API model/app permission does **not** authorize publishing a copy of the vendor's dataset or third-party team assets.
2. **Historical API parameter != historical evidence.** FootyStats `max_time` limits returned statistics to a specified time according to API documentation. Before treating it as an as-of snapshot, independently test whether historical corrections, match publication times, lineups, injuries and xG were actually available at that cutoff. Otherwise label experiments retrospective/non-strict.

## Archived M0 source-gate criteria (2026-10-20; superseded at M0 acceptance)

A provider may enter `approved` in `ff_sources` **only** after documenting all of:

- Allowed authenticated automated collection, API plan/cost/quota, minimum pilot RPL seasons (2024/25, 2025/26, current 2026/27), fixture identities, required fields and accurate source IDs.
- Allowed private retention, backups, model training, derived forecast displays, and future public/commercial distribution if intended; clarify competition/club/image rights separately.
- Actual samples collected through an authorized API, reconciled with independently verified fixtures, checked for duplicates, invalid postponed/awarded cases and historic corrections.
- **Provenance**: event time, provider-published time (if genuinely available), ingestion time and revision hashes. No backdated access inferred merely because data were downloaded later.
- Paid accounts and source plans are prohibited by the 2026-10-19 owner decision, regardless of cost-benefit analysis. Free credentials, if ever separately authorized, must not appear in public Git, chats or issue comments.

**Historical state at the 2026-10-20 research gate:** zero provider adapters, zero imported matches, zero trained models and zero real predictions. This statement is superseded by the current M1 operational status above; new changes continue to require source provenance and auditable review.

## Free-tier fact check (2026-10-17)

- [API-Football pricing](https://www.api-football.com/pricing/) advertises a $0 plan with **100 API requests/day** and all competition/endpoint categories, **but with available-season limitations**. Actual RPL 2026/27 fixture data, historical depth and field completeness have not been probed through an authorized account.
- [API-Football terms](https://www.api-football.com/terms) permit creating apps/websites and prohibit data resale. They explicitly say the API subscription **does not grant competition-data publication rights**; league/club and third-party permissions remain the developer's responsibility. Free API access cannot automatically authorize public raw-data republishing or ML redistribution.
- [football-data.org coverage](https://www.football-data.org/coverage) includes Russia / RFPL among **all competitions**, but RFPL is **not** in the provider's listed Free tier. [Pricing](https://www.football-data.org/pricing) separately restricts historical season/model fields to paid tiers. Do not assume the Russian league can be obtained under its €0 plan.

At the **2026-10-17 terms review**, no provider registration, data import or payments were performed; all sources were **unapproved at that time**. The current M1 Footbolno acceptance and protected imports are separately documented above.

## Archived M0 next decision (superseded by M1)

For the public read-only RPL/Zenit prototype, **first evaluate Footbolno's no-cost structured RPL feed and independently verify its upstream rights, exact free data coverage and pre-match publication history**. Continue the offline CC0 OpenFootball provenance/error checks in parallel; separately assess SportScore's attribution-required live widgets and API-Football's current-season free access/rights. TheSportsDB remains blocked on complete $0 production feed evidence. All providers remain candidates only until their rights and season availability are demonstrated. Do not treat Football-Data.co.uk free research files as training rights, select any paid plan or import data on assumptions.

### Real $0 Starter observation and exact round audit (2026-11-03)

[Owner-run #41628766870](https://github.com/StanleyLl0yd/FootballForecast/actions/runs/41628766870)
confirmed free authenticated OpenFoot Starter access, but returned only 50 finished
RPL 2026/27 fixtures, 16 clubs, 50/50 reported UTC kickoffs, 0 future fixtures
in a **single default-page query** (`PARTIAL_UNAPPROVED`).
Public demo returned five; the run neither proves only 50 games exist nor
approves completeness. Provider OpenAPI 3.1 specifies `limit=50` by default
and restricts cursor continuation to **paid Developer**. No cursor can be
followed by FootballForecast, even when a response offers one.

The separately gated `openfoot_rounds=AUDIT_OPENFOOT_ROUNDS` input in the
*existing* owner-only manual `m2-public-sources-observe.yml` (or exact owner-only issue #182 comment `/m2-openfoot-rounds`) can issue **at
most 30** authenticated Starter requests, one per **documented** `round=1..30`
filter within the free quota. It refuses non-Starter access after request 1,
does not paginate, and stops on HTTP/schema/rights-metadata ambiguity. It
requires the private GitHub Actions secret `OPENFOOT_API_KEY` and emits only
aggregate coverage/status counts and a combined 30-response fingerprint;
provider match identities/rows and credentials are never logged or uploaded.
No key means zero requests. Tests are synthetic-only; this is not a verified
live observation until an owner dispatch actually succeeds.

Even 240 structurally valid directed fixtures across 30 rounds remain
`STRUCTURALLY_COMPLETE_UNAPPROVED`, pending independent score, kickoff,
current freshness, original upstream source licence/attribution and rights
checks. The 2025/26 sealed holdout is untouched; no train/predict writes;
M2 remains 4/8 OPEN; M3 remains unauthorized.

### OpenFoot free team-filter fallback (2026-11-03)

[Owner round-scope run #41631229550](https://github.com/StanleyLl0yd/FootballForecast/actions/runs/41631229550)
was explicitly triggered on protected main, but stopped after the first query.
The legacy preflight reported `INCONCLUSIVE_NOT_FREE_STARTER` for a **combined**
condition (tier, number of rows, default window or unavailable metadata);
this is **not evidence that the key became invalid**, because the previous
authenticated one-page test proved Starter. The updated workflow prints safe
numeric first-round scope flags and uses the less misleading
`INCONCLUSIVE_ROUND_ONE_SCOPE_OR_TIER` code.

To distinguish provider coverage from paging, a separate owner-only
`openfoot_teams=AUDIT_OPENFOOT_TEAMS` dispatch or exact owner-authored
issue #182 comment `/m2-openfoot-teams` can perform at most **17**
free Starter requests: one explicit season page, then one documented
`team` filter per **16** source-derived club IDs. IDs remain inside a
private temporary runner directory. The validator refuses non-Starter
tiers, arbitrary club IDs, incorrect team membership, duplicates,
changed identities between the two club views, non-UTC kickoffs,
unexpected pagination and ambiguous scope. A full 240-match union
requires each of 16 clubs to have 30 matches and each match to appear
in both club views. Output is only numerical status counters and a
SHA-256 aggregate of response hashes. There is no paid cursor, model
fit, database write, raw row artifact or holdout access.

This is **pending real execution**, not confirmation of 240 accessible
matches. Source and upstream licence, attribution, temporal provenance,
and independently checked current fixture quality still require
review. M2 stays OPEN 4/8; M3 not authorized.

### Confirmed 2026/27 free feed coverage — source-rights follow-up (2026-11-03)

Owner-protected [run #41632612945](https://github.com/StanleyLl0yd/FootballForecast/actions/runs/41632612945)
at `main=9dbdfb5b30936e24af7cb65b064e1e18350d64c4` succeeded:
16 free authenticated Starter club-filter GETs retrieved 480 club views with
240 uniquely cross-confirmed directed Russian Premier League fixtures,
16 teams, 104 finished and 136 scheduled at 12:04:50 UTC, no missing
UTC kickoff fields or limited response windows. License-source metadata
was **present** in all 16 responses but neither its values nor original
upstream redistribution rights were independently reviewed. The only
qualified state is `STRUCTURALLY_COMPLETE_UNAPPROVED`; the source is
**not** an approved production importer and does not unblock a model or
the sealed 2025/26 holdout.

The existing source-observation workflow now offers an independent bounded,
owner-only **authenticated free Starter** `GET /v1/competitions` probe, triggered by
`openfoot_catalog=AUDIT_OPENFOOT_CATALOG` or exact owner-authored issue
#182 comment `/m2-openfoot-catalog`. It logs only the Russian league's
closed-schema source name, claimed licence, HTTPS attribution URL, current
season, source mode and catalog-availability flag; no match rows, club IDs,
API keys or source contents are committed. Unavailable or ambiguous
metadata returns `INCONCLUSIVE`. A catalog attribution/rights claim
must still be checked against upstream terms before any public reuse,
and the independent actual-score/kickoff/freshness audit remains pending.
M2 **4/8 OPEN**, M3 not authorized.

Observed first catalog research [#41634009571](https://github.com/StanleyLl0yd/FootballForecast/actions/runs/41634009571) returned `INCONCLUSIVE_HTTP` without a key, **not** an upstream-rights decision. The manual owner-only catalog probe now uses the existing protected free Starter credential, no paid plan and no raw match retention; the authenticated result is not asserted until a real run succeeds.

### FotMob upstream rights and private train-only model escrow — 2026-11-03

Authenticated OpenFoot [catalog research #41635173009](https://github.com/StanleyLl0yd/FootballForecast/actions/runs/41635173009),
performed on exact protected main, identified the source of RPL 2026/27
as **FotMob**, claimed licence `Unlicensed-Beta (owner-approved factual data)`,
source `https://www.fotmob.com/`, catalog SHA-256
`5005b1690452aee8538b8a77e530b877368381f164c6b1ceb425a01ae342b42d`.
The provider's declaration of source access is **not** written authorization
from FotMob. [FotMob's own site](https://www.fotmob.com/) disallows systematic
automated use; its [reported explicit removal request](https://github.com/probberechts/soccerdata/issues/918)
also describes unauthorized API retrieval as prohibited. [OpenFoot's terms](https://openfootapi.com/terms)
permit internal research on lawfully obtained records but expressly defer
third-party source reuse obligations. Consequently the app must **not**
automatically ingest, redistribute or promote this OpenFoot/FotMob feed to
production without actual upstream authorization. The verified 240/240
structural RPL result remains useful as *research coverage evidence only*.
This determination does not imply that the observed scores/kickoff times
have been checked against independent authoritative results.

Separately, a new owner-only `OPENFOOTBALL_ESCROW_TRAIN_ONLY` / exact issue
#182 `/m2-openfootball-escrow` research job uses **only** the exact pinned
CC0 OpenFootball 2024/25 240/16 train cohort. It independently refits the
existing fixed independent-Poisson protocol, verifies the canonical 8-KiB
private model format and the prior two protected-run training/model digests,
then inserts at most one immutable copy of private coefficients into
`ff_private.ff_m2_training_model_escrow` on Frankfurt Supabase. PostgreSQL
verifies the byte SHA-256 itself; non-privileged roles and service_role
cannot read or insert, and UPDATE/DELETE/TRUNCATE are rejected. The job uses
the existing protected private research environment, pinned server CA,
no public artifact, no provider rows or model coefficients in logs.

This is **not a holdout-unsealing study lock**. Even successful private
storage and a protected hash receipt leave the 2025/26 sealed labels
untouched and the study `TRAIN_ONLY_UNAPPROVED` until independent source
qualification, approval of an immutable Git-anchored pre-holdout identity,
one-time permitted retrospective evaluation, owner UI acceptance, and
two repository-wide exit audits. M2 remains **4/8 OPEN**, M3 unauthorized.

### Verified real private training-only model escrow (2026-11-03)

Protected [PR #220](https://github.com/StanleyLl0yd/FootballForecast/pull/220)
was merged by guarded squash at main
`a89c82ed02b1157ca935c573f25c93544ba299f1` (exact-head 10/10 PASS,
post-merge exact-main 10/10 PASS, production Frankfurt READY).

Supabase Frankfurt migration `20261103125026_m2_private_openfootball_model_escrow`
is applied. Protected owner [training/escrow run #41639171388](https://github.com/StanleyLl0yd/FootballForecast/actions/runs/41639171388)
job `125927962778` **successfully saved one real canonical private model**:
240 scored OpenFootball CC0 2024/25 fixtures/16 clubs,
source SHA-256 `f315f67d49e5f2ed26bb5b2504244f36d37be958b5ccadd1755fb6b71b015dcb`,
fitted-model SHA-256
`987caad53cf77e4977482b4e9750b2c779912b47d0bc884cfb3807e8151ad95d`,
1447 private bytes with byte-artifact SHA-256
`5d1893ac2d3e632f979b1ec67ed751edfa38733b9faf6371fc3f5e24b97fa28d`.
The fitted/source/team/rows digests exactly match two earlier independent
train-only runs #41601074078 and #41601164752. Aggregate receipt SHA-256 is
`2d5a9a9f1d6f682f8bfc7b7c388eb184887b944288beac33080aeb8097d69bc9`.

A separate privileged **read-only** live PostgreSQL query verified 1 private
model, correct SHA-256 of stored bytes, `TRAIN_ONLY_UNAPPROVED`, no holdout
read or model approval. Table has FORCE RLS, denies
`anon/authenticated/service_role` reads/writes and has both immutable
mutation triggers. Only the aggregate/digest evidence, **not coefficients or
match rows**, is anchored in Git by the protected review of
`M2_OPENFOOTBALL_PRIVATE_ESCROW_EVIDENCE.json`. This is a provenance record,
**not** independently approved pre-holdout study lock. Sealed 2025/26
evaluation and forecast publication remain forbidden. M2 stays **4/8 OPEN**;
M3 unauthorized.
