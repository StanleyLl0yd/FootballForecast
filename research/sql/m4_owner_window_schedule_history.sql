-- Owner-only calendar-day and scheduled-time history, not actual kickoff or settlement.
select f.fixture_key,f.home_club_key,f.away_club_key,f.window_start,f.window_end,
       f.committed_at as original_forecast_committed_at,
       s.round_number,s.revision,s.scheduled_kickoff_at,s.committed_at,
       coalesce((to_jsonb(s)->>'agreed_local_day')::date,
         (s.scheduled_kickoff_at at time zone 'Europe/Moscow')::date) as agreed_local_day,
       s.matchtv_observed_at,s.openfoot_observed_at,s.github_run_id,s.code_sha,
       s.classification,s.actual_kickoff_attested
from ff_private.ff_m4_window_schedule_revisions s
join ff_private.ff_m4_window_forecasts f on f.id=s.window_forecast_id
where f.fixture_key=s.fixture_key and f.revision=1
  and not (s.publication_allowed or s.actual_kickoff_attested or s.holdout_2025_26_read
           or f.publication_allowed or f.production_approved or f.holdout_2025_26_read)
order by f.fixture_key,s.revision;
