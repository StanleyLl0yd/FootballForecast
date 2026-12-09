-- Private read-only aggregate evaluation of ORIGINAL preliminary forecasts.
-- No final/actual kickoff assertion. Latest adverse/unresolved evidence
-- supersedes a formerly scored result without mutating its history.
with cohort as (
  select f.round_number,f.fixture_key,f.entry_kind,f.home_win,f.draw,f.away_win,
         s.state,s.committed_at as result_observed_at,
         case when s.state='AGREED' and f.entry_kind='FORECAST'
           and f.committed_at+interval '15 minutes'<=
               (s.result_day::timestamp at time zone 'Europe/Moscow')
           and s.reported_kickoff_at+interval '120 minutes'<=s.matchtv_observed_at
           and not (s.actual_kickoff_attested or s.played_final_attested
                    or s.publication_allowed or s.holdout_2025_26_read)
           then case when s.home_goals>s.away_goals then 0
                     when s.home_goals=s.away_goals then 1 else 2 end
         end as outcome
  from ff_private.ff_m4_window_forecasts f
  join ff_private.ff_m4_candidate_models m on m.id=f.model_id
  left join lateral (
    select * from ff_private.ff_m4_window_result_revisions s
    where s.fixture_key=f.fixture_key and s.window_forecast_id=f.id
    order by s.revision desc limit 1
  ) s on true
  where f.season='2026/27' and f.revision=1
    and m.model_version='m4-team-poisson-shrink12-shadow-v1'
    and not (f.publication_allowed or f.production_approved or f.holdout_2025_26_read
             or m.public_release_allowed or m.production_approved or m.holdout_2025_26_read)
), scores as (
  select *,
    case when outcome is not null then
      -ln(greatest(case outcome when 0 then home_win when 1 then draw else away_win end,1e-15))
    end as loss,
    case when outcome is not null then
      power(home_win-(outcome=0)::int,2)+power(draw-(outcome=1)::int,2)
      +power(away_win-(outcome=2)::int,2) end as brier,
    case when outcome is not null then
      power(home_win-(outcome=0)::int,2)
      +power(home_win+draw-(outcome<2)::int,2) end as rps,
    case when outcome is not null then ln(3.0::double precision) end as prior_loss,
    case when outcome is not null then 2.0::double precision/3 end as prior_brier,
    case when outcome is not null then
      case when outcome=1 then 2.0::double precision/9 else 5.0::double precision/9 end
    end as prior_rps
  from cohort
)
select case when grouping(round_number)=1 then 'ALL_WINDOW_FIXTURES'
            else concat('RPL_2026_27_R',round_number) end as scope,
       'PRIVATE_PRELIMINARY_WINDOW_RESULT_AGREEMENT' as classification,
       count(*) as tracked_fixtures,
       count(*) filter(where entry_kind='FORECAST') as forecasts,
       count(*) filter(where entry_kind='ABSTAIN') as abstentions,
       count(outcome) as preliminary_scored,
       count(*) filter(where entry_kind='FORECAST')-count(outcome) as not_scored,
       count(*) filter(where entry_kind='FORECAST' and state is null) as pending,
       count(*) filter(where state='ADVERSE') as adverse,
       count(*) filter(where state='UNRESOLVED' or (state='AGREED' and outcome is null))
         as unresolved,
       count(*) filter(where entry_kind='FORECAST')::double precision/nullif(count(*),0)
         as forecast_coverage,
       count(outcome)::double precision/nullif(count(*) filter(where entry_kind='FORECAST'),0)
         as evaluated_forecast_fraction,
       avg(loss) as mean_log_loss,avg(brier) as mean_brier,avg(rps) as mean_rps,
       avg(prior_loss) as prior_log_loss,avg(prior_brier) as prior_brier,avg(prior_rps) as prior_rps,
       avg(loss-prior_loss) as log_loss_delta,avg(brier-prior_brier) as brier_delta,
       avg(rps-prior_rps) as rps_delta,
       max(result_observed_at) as latest_result_observation,
       false as actual_kickoff_attested,false as played_final_attested,
       false as publication_allowed
from scores
group by grouping sets ((round_number),())
order by grouping(round_number),round_number;
