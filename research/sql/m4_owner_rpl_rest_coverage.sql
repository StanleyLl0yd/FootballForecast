-- Owner-only feature availability, not forecast accuracy.
-- All unchanged original rechecks, including those before D3a activation.
-- FIRST/LATEST select by the actual D1 clock, not feature availability.
with stages(stage) as (values ('ALL_RECHECKS'),('FIRST_RECHECK'),('LATEST_RECHECK')),
checks as (
  select r.id,r.original_id,r.round_number,r.checked_at,
    c.refresh_id as captured,c.home_previous_day,c.away_previous_day,
    row_number() over(partition by r.original_id order by r.checked_at,r.id) as first_rank,
    row_number() over(partition by r.original_id order by r.checked_at desc,r.id desc) as latest_rank
  from ff_private.ff_m4_round_refresh_checks r
  join ff_private.ff_m4_window_forecasts f on f.id=r.original_id
  join ff_private.ff_m4_candidate_models m on m.id=f.model_id
  left join ff_private.ff_m4_rpl_rest_context c on c.refresh_id=r.id
    and c.method='m4-rpl-calendar-separation-v1'
    and not (c.publication_allowed or c.production_approved or c.holdout_2025_26_read)
  where f.season='2026/27' and f.revision=1 and f.entry_kind='FORECAST'
    and r.status='UNCHANGED_FORECAST' and r.fixture_key=f.fixture_key
    and r.model_sha256=m.model_sha256
    and m.model_version='m4-team-poisson-shrink12-shadow-v1'
    and m.model_state='SHADOW_CANDIDATE_UNAPPROVED'
    and not (f.publication_allowed or f.production_approved or f.holdout_2025_26_read
      or r.publication_allowed or r.production_approved or r.holdout_2025_26_read
      or m.public_release_allowed or m.production_approved or m.holdout_2025_26_read)
)
select stages.stage,count(c.id) as rechecks,count(distinct c.original_id) as distinct_fixtures,
  count(c.captured) as captured,count(c.id)-count(c.captured) as not_captured,
  count(*) filter(where c.captured is not null and c.home_previous_day is not null) as known_home,
  count(*) filter(where c.captured is not null and c.away_previous_day is not null) as known_away,
  count(*) filter(where c.captured is not null and c.home_previous_day is not null
    and c.away_previous_day is not null) as both_known,
  count(*) filter(where c.captured is not null and
    (c.home_previous_day is null)<>(c.away_previous_day is null)) as one_known,
  count(*) filter(where c.captured is not null and c.home_previous_day is null
    and c.away_previous_day is null) as neither_known,
  false as publication_allowed
from stages
left join checks c on stages.stage='ALL_RECHECKS'
  or (stages.stage='FIRST_RECHECK' and c.first_rank=1)
  or (stages.stage='LATEST_RECHECK' and c.latest_rank=1)
group by stages.stage
order by stages.stage;
