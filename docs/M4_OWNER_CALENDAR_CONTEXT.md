# Owner-only calendar context coverage (U4c)

Uses the D3a immutable observation ledger (0029), not a new model or source.
The same report as research/sql/m4_owner_rpl_rest_coverage.sql is restricted
to the existing owner-selected original round and team. All, first and latest
unchanged original D1 rechecks are counted before selecting by availability;
pre-activation checks remain in the denominator. Missing observation and
captured unknown are distinct. No individual private source digest, IDs,
probability change, forecast outcome read or public data is returned.

The Models and private Analytics screens render coverage through the existing
authenticated RPC and optional strict server-only parser. An old RPC response
remains compatible and shows unavailable, not fabricated zero. The existing
Zenit filter scopes the report. The narrow private helper receives only the
needed read columns; both roles remain NOLOGIN, no direct client access,
public endpoint expansion, write access or new credentials.

Release in order: activate reviewed 0029 separately after its own release;
merge and release the compatible frontend after exact-head/main gates; only
then apply database/provisioning/m4_owner_rpl_rest_coverage.sql once and
verify the existing owner identity and public surface. Synthetic PG17 and
web tests exercise scope, missing/captured-unknown, strict counts, ACL and
non-owner refusal. Actual calendar feature coverage and prediction value
remain unobserved until genuine prospective captures occur.
