# Five reviewed current-season catalog supplements

The initial protected snapshot (2026-12-10, run 48517103543) independently
confirmed 235/240 RPL 2026/27 matches, 135 with scores and 100 calendar
windows. Five missing directed pairs were confirmed by a separate private
database coverage check. Individual ordinary facts were then corroborated
from club reports/calendars and independent football publications.

| Round | Directed fixture | Reviewed factual evidence |
| --- | --- | --- |
| 3 | CSKA–Rostov | 2026-08-08, 0:0 ([club match](https://pfc-cska.com/ru/matchi/kalendar-matchej/32245/), [club report](https://pfc-cska.com/ru/novosti/vse-novosti/32444-pfk-cska-rostov-00/), [Championat](https://www.championat.com/football/_russiapl/tournament/7096/match/1318590/)) |
| 18 | Rostov–CSKA | Feb 26–Mar 1, 2027 ([CSKA calendar](https://pfc-cska.com/ru/matchi/kalendar-matchej/), [Championat](https://www.championat.com/football/_russiapl/tournament/7096/calendar/)) |
| 24 | Zenit–Krylya | Apr 16–19, 2027 ([Krylya announcement](https://pfcks.ru/news/novosti_4792.html?type=1), [Championat](https://www.championat.com/football/_russiapl/tournament/7096/calendar/)) |
| 24 | Akron–Krasnodar | Apr 16–19, 2027 ([Akron announcement](https://fcakron.ru/news/2448), [Championat](https://www.championat.com/football/_russiapl/tournament/7096/calendar/)) |
| 26 | Zenit–Krasnodar | Apr 30–May 3, 2027 ([Sport-Express calendar](https://www.sport-express.ru/football/rfpl/news/rpl-sezon-2026-2027-polnyy-kalendar-chempionata-rossii-2435415/), [Championat](https://www.championat.com/football/_russiapl/tournament/7096/calendar/)) |

All reviewed on 2026-12-10. Future windows reuse the existing conservative
round windows; no actual or exact scheduled kickoff is attested. These five
facts are dated independent references, not new RSSSF/MatchTV agreement,
official final settlement, or proof of a later schedule revision.

Migration 0025 stores the reviewed evidence separately and immutably, with
its own source links and date. It does not update or reclassify the 235
primary facts, source counts, hashes, forecasts or evaluation data. No
automated fetching of club pages, no public API or client access, no secrets.

The private invoker helper projects only currently applicable supplements
against a validated primary snapshot: no matching directed pair, no club
conflict within its round, not before evidence review, no elapsed unscored
window, no subsequent season. A primary fact always takes precedence,
including a conflicting score. The result is a separate array containing
fact and evidence, not a fabricated fresh source observation. The helper is
not exposed to any client or analytics reader by this migration.

Owner-console integration after #435 must explicitly distinguish the two
coverage counts, show the review date and source links, avoid counting
expired windows as future matches, and preserve the original source
observation timestamp. Never use these supplements to score old forecasts or
establish historical as-of availability. Production activation requires the
reviewed migration and protected release; no live changes yet.
