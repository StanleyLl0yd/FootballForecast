# D2 fixed exploratory current-season venue form

Pre-registered in [#304 comment 7678562530](https://github.com/StanleyLl0yd/FootballForecast/issues/304#issuecomment-7678562530).
A separate prospective challenger, not production-model approval or a rerun of
the four fixed historical studies. The current frozen Poisson is the comparator.

For each of the target club's home/away attack and defence rates, use the
unchanged historical venue mean as the prior with the existing 12 pseudo-match
regularization. With n eligible current-season venue results and sum g, the
updated mean is (12 * historical_mean + g)/(12 + n). With no eligible current
venue results the mean is unchanged. Reuse frozen league means, rate clamps
and score distribution. Known frozen-model clubs only. Do not mix the separate
cold-start research cohort or re-admit an original abstention.

Current 2026/27 facts must be available from a latest, immutable, independently
corroborated snapshot before the actual issue time, and only from completed
calendar days. Preserve observation and commit times, exact identities,
explicit exclusions and source digest. Agreement is preliminary, not final
played-score certification. Never read or refit on 2025/26; no R15 evaluation
access or outcome tuning. No guessed future or same-day results. A known score
for the target pair or ambiguous identity refuses the forecast. Only AGREED
observations with both identities mapped to the frozen model contribute.

The pure calculation and synthetic tests are the first slice. No real data
read, forecast write or accuracy claim in this slice. Operational persistence
requires review of source admission and correction handling, separate immutable
model/source/time lineage and actual pre-kickoff commitment. Evaluate the same
prospectively scored cohort against the unchanged comparator, with coverage,
LL/Brier/RPS and uncertainty, not against abstentions. No automatic promotion.
