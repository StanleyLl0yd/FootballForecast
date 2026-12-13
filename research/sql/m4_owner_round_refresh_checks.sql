-- Private SELECT-only recent baseline checks. Not forecast versions or new scores.
select c.fixture_key,c.round_number,c.check_day,c.checked_at,c.status,
       c.schedule_id is not null as corroborated_schedule,
       f.entry_kind as original_kind,c.classification
from ff_private.ff_m4_round_refresh_checks c
join ff_private.ff_m4_window_forecasts f on f.id=c.original_id
where f.season='2026/27' and f.revision=1
  and not (c.publication_allowed or c.production_approved or c.holdout_2025_26_read
           or f.publication_allowed or f.production_approved or f.holdout_2025_26_read)
order by c.checked_at desc,c.fixture_key;
