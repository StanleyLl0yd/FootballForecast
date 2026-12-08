-- Preserve the first immutable R15 aggregate; no new grants or public surfaces.
-- Future ordinary aggregate storage is gated by the reviewed protected worker.
alter table ff_private.ff_m4_preliminary_metrics
  drop constraint ff_m4_preliminary_metrics_cohort_check,
  drop constraint ff_m4_preliminary_metrics_forecasts_check,
  drop constraint ff_m4_preliminary_metrics_abstentions_check,
  drop constraint ff_m4_preliminary_metrics_preliminary_scored_check,
  drop constraint ff_m4_preliminary_metrics_excluded_forecasts_check,
  add constraint ff_m4_preliminary_round_counts check (
    (cohort='RPL_2026_27_R15' and forecasts=6 and abstentions=2
      and preliminary_scored between 1 and 4)
    or (cohort ~ '^RPL_2026_27_R(1[89]|2[0-9]|30)$'
      and forecasts between 1 and 8 and abstentions between 0 and 7
      and preliminary_scored between 1 and forecasts)
  ),
  add constraint ff_m4_preliminary_round_partition check (
    forecasts+abstentions=tracked_fixtures
    and excluded_forecasts=forecasts-preliminary_scored
  ),
  add constraint ff_m4_preliminary_one_ordinary_cohort unique (cohort);
