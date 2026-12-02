# M4-A6 legacy club digest source-use pause (2026-12-02)

This is a candidate-only source-use safety change, not new ingestion
authority or historical evidence invalidation.

- The [PFC CSKA user agreement](https://pfc-cska.com/ru/documents/polzovatelskoe-soglashenie/)
  explicitly covers the pinned host and requires written consent for
  automated collection or interaction (§1.1–1.2, §3.4).
- The FC Rostov published agreement, revision 2022-02-09, §3.1.4–3.1.5,
  restricts usage and prohibits scripted collection. Applicability to
  the anonymous news route is unresolved; treat that route as blocked.
  See [terms review receipt](https://github.com/StanleyLl0yd/FootballForecast/issues/333#issuecomment-7344561464).
- Other exact club/news routes still lack confirmed automated-use permission.

The original owner-only batch requests all eight pinned URLs; it cannot
be safely run as-is. The workflow retains its path and historical owner
gate but its job is statically disabled. The script has an empty
code-reviewed automated-use allowlist and refuses the complete batch
before even GitHub key discovery or opener creation. Its fetch helper
independently rejects unapproved URLs before any request. A partial
allowlist cannot authorize the legacy eight-source batch. There is no
runtime environment override. Synthetic transport tests still exercise
the original bounds and receipt semantics with an isolated fake grant.

Keep the historical workflow identity and existing receipt verifiers;
no change to past observations, stored results or trust claims. A
future protected worker needs exact reviewed source rights and actual
source-specific parsing, not another raw-only digest batch. Reactivation
requires a separate reviewed change. Do not dispatch the historical
workflow or re-run old code to circumvent this pause.

No actual fetch, DB access, migration/write, settlement, scoring,
publication, model activation, multi-season download or holdout access.
M4 remains 5/8; #304 and #333 OPEN.
