-- Owner-only read-only preliminary forecasts. Not strict A5 or final A6.
select f.fixture_key,f.round_number,f.home_club_key,f.away_club_key,
       ('zenit' in (f.home_club_key,f.away_club_key)) as zenit_match,
       f.window_start,f.window_end,f.kickoff_at,f.revision,f.entry_kind,f.abstention_reason,
       f.home_win,f.draw,f.away_win,f.expected_home,f.expected_away,
       f.expected_home+f.expected_away as expected_total,
       f.observed_at,f.committed_at,
       extract(epoch from (f.window_start::timestamp at time zone 'Europe/Moscow')-f.committed_at)/60
         as lead_to_earliest_window_minutes,
       m.model_version,m.model_sha256,f.github_run_id,f.code_sha,f.classification,
       markets.top_scorelines as derived_top_scorelines,
       markets.tail_mass as derived_score_grid_tail,
       markets.over_2_5 as derived_over_2_5,
       case when markets.over_2_5 is not null then 1.0-markets.over_2_5 end as derived_under_2_5,
       markets.btts as derived_both_teams_score,
       original.committed_at as original_forecast_committed_at,
       schedule.revision as latest_schedule_revision,
       schedule.scheduled_kickoff_at as agreed_scheduled_kickoff_at,
       coalesce((to_jsonb(schedule)->>'agreed_local_day')::date,
         (schedule.scheduled_kickoff_at at time zone 'Europe/Moscow')::date)
         as agreed_scheduled_local_day,
       schedule.committed_at as schedule_observation_committed_at,
       outcome.revision as latest_result_revision,
       outcome.state as latest_result_state,
       outcome.reason as latest_result_reason,
       outcome.result_day as latest_reported_result_day,
       outcome.committed_at as result_observation_committed_at,
       case when outcome.state='AGREED' then outcome.home_goals end as agreed_home_goals,
       case when outcome.state='AGREED' then outcome.away_goals end as agreed_away_goals,
       case when f.entry_kind='ABSTAIN' then 'ABSTAIN'
            when outcome.state='ADVERSE' then 'ADVERSE'
            when outcome.state='UNRESOLVED' then 'UNRESOLVED'
            when outcome.state='AGREED' then 'PRELIMINARY_RESULT_AGREEMENT'
            when schedule.scheduled_kickoff_at is not null then 'SCHEDULE_AGREEMENT'
            when schedule.id is not null then 'DATE_AGREEMENT'
            else 'WINDOW_ONLY' end as lifecycle_status,
       coalesce(f.revision=1 and f.entry_kind='FORECAST' and outcome.state='AGREED'
         and f.committed_at+interval '15 minutes'<=
             (outcome.result_day::timestamp at time zone 'Europe/Moscow')
         and outcome.reported_kickoff_at+interval '120 minutes'<=outcome.matchtv_observed_at,
         false) as eligible_original_for_preliminary_evaluation,
       false as actual_kickoff_attested,false as played_final_attested
from ff_private.ff_m4_window_forecasts f
join ff_private.ff_m4_candidate_models m on m.id=f.model_id
join ff_private.ff_m4_window_forecasts original on original.fixture_key=f.fixture_key
  and original.model_id=f.model_id and original.revision=1
left join lateral (
  select s.id,s.revision,s.scheduled_kickoff_at,s.committed_at,
         (to_jsonb(s)->>'agreed_local_day')::date as agreed_local_day
  from ff_private.ff_m4_window_schedule_revisions s
  where s.window_forecast_id=original.id and s.fixture_key=original.fixture_key
    and not (s.publication_allowed or s.actual_kickoff_attested or s.holdout_2025_26_read)
  order by s.revision desc limit 1
) schedule on true
left join lateral (
  select s.revision,s.state,s.reason,s.result_day,s.committed_at,s.home_goals,s.away_goals,
         s.reported_kickoff_at,s.matchtv_observed_at
  from ff_private.ff_m4_window_result_revisions s
  where s.window_forecast_id=original.id and s.fixture_key=original.fixture_key
    and not (s.publication_allowed or s.actual_kickoff_attested or s.played_final_attested
             or s.holdout_2025_26_read)
  order by s.revision desc limit 1
) outcome on true
-- Read-only analytical derivation for the stored independent-Poisson rates.
-- Same unnormalized 0..8 score grid as the frozen Python model, with the
-- residual mass explicit. Totals and BTTS integrate the unbounded model.
LEFT JOIN LATERAL (
  SELECT jsonb_agg(jsonb_build_object('home',h,'away',a,'probability',probability)
                   ORDER BY probability DESC,h,a) FILTER (WHERE rank<=3) AS top_scorelines,
         CASE WHEN count(*)>0 THEN greatest(0.0,1.0-sum(probability)) END AS tail_mass,
         CASE WHEN count(*)>0 THEN 1.0-exp(-total)*(1.0+total+total*total/2.0) END AS over_2_5,
         CASE WHEN count(*)>0 THEN (1.0-exp(-f.expected_home))*(1.0-exp(-f.expected_away)) END AS btts
  FROM (
    SELECT h,a,probability,row_number() OVER (ORDER BY probability DESC,h,a) AS rank
    FROM (
      SELECT h,a,exp(-f.expected_home)*power(f.expected_home,h::double precision)/factorial(h)::double precision
                 *exp(-f.expected_away)*power(f.expected_away,a::double precision)/factorial(a)::double precision AS probability
      FROM generate_series(0,8) AS home(h) CROSS JOIN generate_series(0,8) AS away(a)
      WHERE f.entry_kind='FORECAST'
        AND m.model_version='m4-team-poisson-shrink12-shadow-v1'
        AND f.expected_home BETWEEN 0.05 AND 6.0 AND f.expected_away BETWEEN 0.05 AND 6.0
    ) grid
  ) ranked
  CROSS JOIN LATERAL (SELECT f.expected_home+f.expected_away AS total) rates
  GROUP BY total
) markets ON true
where f.season='2026/27' and f.kickoff_at is null
  and f.committed_at+interval '15 minutes'<=f.window_start::timestamp at time zone 'Europe/Moscow'
  and not (f.publication_allowed or f.production_approved or f.holdout_2025_26_read
           or original.publication_allowed or original.production_approved or original.holdout_2025_26_read
           or m.public_release_allowed or m.production_approved or m.holdout_2025_26_read)
order by f.window_start,f.fixture_key,f.revision;
