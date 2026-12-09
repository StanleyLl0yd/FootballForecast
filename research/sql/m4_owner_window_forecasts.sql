-- Owner-only read-only preliminary forecasts. Not strict A5 or final A6.
select f.fixture_key,f.round_number,f.home_club_key,f.away_club_key,
       ('zenit' in (f.home_club_key,f.away_club_key)) as zenit_match,
       f.window_start,f.window_end,f.kickoff_at,f.revision,f.entry_kind,f.abstention_reason,
       f.home_win,f.draw,f.away_win,f.expected_home,f.expected_away,
       f.expected_home+f.expected_away as expected_total,
       f.observed_at,f.committed_at,
       extract(epoch from (f.window_start::timestamp at time zone 'Europe/Moscow')-f.committed_at)/60
         as lead_to_earliest_window_minutes,
       m.model_version,m.model_sha256,f.github_run_id,f.code_sha,f.classification
from ff_private.ff_m4_window_forecasts f
join ff_private.ff_m4_candidate_models m on m.id=f.model_id
where f.season='2026/27' and f.kickoff_at is null
  and f.committed_at+interval '15 minutes'<=f.window_start::timestamp at time zone 'Europe/Moscow'
  and not (f.publication_allowed or f.production_approved or f.holdout_2025_26_read
           or m.public_release_allowed or m.production_approved or m.holdout_2025_26_read)
order by f.window_start,f.fixture_key,f.revision;
