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

The owner-console integration in #436 distinguishes the two coverage
counts, review dates and source links, expires elapsed unscored windows,
and preserves the original source observation timestamp. Never use these
supplements to score old forecasts or establish historical as-of availability.

## Private owner overlay

Apply the separately reviewed `database/provisioning/m4_owner_current_catalog_supplements.sql`
only after 0025 and the preceding owner catalog upgrade. It extends the existing
private helper, not the public RPC or identity/session check. The existing
NOLOGIN definer receives column-scoped SELECT under a current-season FORCE-RLS
policy and EXECUTE on the private invoker projection; the reader and all client
roles retain no direct access. The temporary SET/CREATE rights are removed.
The primary snapshot and its counts and timestamps remain unchanged.

The optional separate `supplements` array is backward compatible in the owner
web parser. It validates review date, current-season window, evidence URLs,
combined directed-pair/round-club uniqueness, expiry and coverage limits.
The interface displays both coverage counts, evidence links and review dates;
team form includes corroborated scored supplements without treating them as
fresh primary observations or official standings. The read-day used by SQL is
the same Moscow day as the snapshot read timestamp. Deploy the compatible
web parser before activating the reviewed helper upgrade.

## Production activation — 2026-12-11

#436 protected signed main `b3e6c61474fadfab6f93655c3d62a064e8de2513`,
independent 11/11 checks, exact production promotion and release integrity
48835045107 succeeded. The reviewed 0025 migration and helper upgrade were
applied once. Independent read-only owner RPC verification confirmed 235
unchanged primary facts plus five separate applicable supplements: 240 unique
directed fixtures, 136 scores, 104 date windows, 30 rounds of eight fixtures,
16 clubs with 30 fixtures each and no round/club duplicates. Non-owner,
missing-session and direct projection access were denied. Exact public
surface test passed (nine relations, five routines, zero mismatches). These
are observed coverage counts, not a guarantee of future coverage, exact kickoff,
final settlement, actual browser OAuth retrieval or forecast completeness.
