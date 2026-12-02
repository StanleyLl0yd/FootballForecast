# M4-A6 bounded source-use and issued KDK notice review (2026-12-02)

Candidate-only offline work under the [owner-approved practical policy](M4_A6_PRACTICAL_RETENTION_POLICY.md). No actual source-body request, protected runner observation, source-use approval, raw-source retention, migration, scoring or clearance is granted.

## Source-use screening

Individual factual sports observations are distinct from protected expression and bulk database extraction: [Civil Code art. 1259(5), (6)(4)](https://www.consultant.ru/document/cons_doc_LAW_64629/be05678dc42ddc67aae5be9ba9beebd367fb9a3f/) and [art. 1334](https://www.consultant.ru/document/cons_doc_LAW_64629/c8b26358cbae2a98f328bd8cb495a08f7e11caff/). This does not settle contractual, technical or other applicable access restrictions. Follow LICENSING.md: no routine demand for publisher letters when genuinely permitted free access is documented; a concrete prohibition controls the affected route. No scraping approval from mere public accessibility or a copyright notice.

The exact current-season candidate locators remain the existing CLUB_REPORTS, SECOND_CLUB_REPORTS, MATCH_PROTOCOL_REFERENCES and RFS_KDK_ARCHIVE / RFS_ROUND15_KDK_AGENDA in m4_club_report_review.py. No dynamic discovery or generalized crawler.

| Source | Screening result | Current automation decision |
| --- | --- | --- |
| Baltika | [Official site's attribution notice](https://fc-baltika.ru/academy/media/) | Unconfirmed; attribution alone is not automation permission |
| Krylya | [Club cookie policy](https://pfcks.ru/cookierules/); old club archive publishes attribution requirement | Unconfirmed; privacy policy and old-domain attribution do not establish current news access terms |
| Krasnodar, Lokomotiv | Indexed official-domain attribution notices | Unconfirmed; must verify applicable terms and exact origin, not infer permission from shop/other subdomains |
| Dynamo Moscow | [Agreement on w.fcdynamo.ru](https://w.fcdynamo.ru/club/agreement/) contains broad content-use restrictions; exact news-domain applicability unresolved | Unconfirmed/restricted; no automatic use |
| Orenburg, Fakel | Shop/ticket agreements are not evidence of permission for club news or match pages | Unconfirmed |
| Rostov, Akron, Rubin, CSKA, Akhmat, Dynamo Makhachkala | Applicable news/protocol automation terms not established in this screening | Unconfirmed |
| RFS | [Published information-use policy](https://www.rfs.ru/mobile/site/license?mobile=no), indexed text restricts use of copyright-protected materials | Unconfirmed for automated extraction; limited manual factual reference only |
| RPL | Existing LICENSING.md documents explicit site extraction prohibition absent permission | Manual references only; no automated RPL site request |
| Club-hosted protocol 114 | League issuance and host-specific permission not established | Reference only |

Direct robots.txt retrieval was unavailable through the review interface; no positive or negative robots finding is claimed. No source was newly approved for automated access. Keep the existing protected provider scope unchanged. This screening does not require resolving every source to make progress: use only an independently adequate permitted route, exclude the remainder.

## Issued decision follow-up (manual public index, not authenticated ingestion)

The earlier [30 November reference review](https://github.com/StanleyLl0yd/FootballForecast/issues/333#issuecomment-7276800621) already identified the notice and reviewed the 2019 RFS agreement, sections 2.7 and 6.1 (applicability to this limited use unresolved). The current review confirms that reference and uses its visible section shape for offline parser design; it is not a new discovery.

The published RFS notice [225665, 26 November 2026](https://www.rfs.ru/news/225665) is a concrete issued-decision reference for all four known cases in [agenda 225644](https://www.rfs.ru/news/225644). Indexed visible text shows monetary penalties in each of the four match-specific sections, and separate disciplinary dispositions. No match-result change was identified in those sections. This is a bounded factual reference, not the original bytes, full archive coverage, an authenticated observation or final legal effect. Do not copy article prose, personal details or actual fine amounts into evidence fixtures. Publication date is not an inferred UTC issuance timestamp. Later decisions and unresolved matters remain open.

The source-specific pure parser `m4_kdk_issued_notice.py` recognizes only the RPL visible-text section of notice 225665: exact locator/date/competition boundaries, four directed fixture headings, expected clause count and sanctioned recipients, separate general and disciplinary sections. Unknown or modified operative clauses, unexpected groups, missing/repeated boundaries and apparent result-change language refuse. It returns a small sanctions-only **claim** summary; all authority and completeness flags false. It does not interpret other competitions, authenticate the publisher, extract original HTML, bind a body digest, issue a receipt, or replace the incomplete KDK v1 contract.

Synthetic test text is not copied from the original document. Before integration, review applicable access rules, implement and validate the actual HTML article extraction against permitted exact bytes, bind contemporaneous receipt metadata, link each case to the known agenda and examine the complete dated archive scope/revisions. Any ambiguity or adverse decision blocks the affected fixture; never clear from an empty search or this one notice alone.

M4 remains 5/8; #304 and #333 OPEN. No live mutation, settlement, scoring, publication, multi-season collection or sealed holdout access.

## Legal-ground guard follow-up

The recognizer must also match each reviewed legal reference and reason category, not just the sanction recipient and operative action. A free-text prefix can conceal a conflicting action before an otherwise recognized fine. Per-clause pinned statutory references and reason shapes now refuse unexpected changes or injected text. Fixtures retain synthetic money and names. This is still an offline visible-section recognizer, not authenticated HTML extraction, source-use permission, date/time attestation, KDK scope completion or clearance.
