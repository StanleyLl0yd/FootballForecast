-- Private SELECT-only paired evaluation of prospective cold-start records.
-- Potential targets are original model-coverage abstentions, not attempts.
-- Latest result revision governs scoring; no strict/champion metrics changed.
with targets as (
  select f.round_number,f.fixture_key,c.id,c.committed_at,c.home_win,c.draw,c.away_win,
         c.league_home_win,c.league_draw,c.league_away_win,
         s.state,s.revision,
         case when s.state='AGREED' and c.committed_at+interval '15 minutes'<=
                (s.result_day::timestamp at time zone 'Europe/Moscow')
              and s.reported_kickoff_at+interval '120 minutes'<=s.matchtv_observed_at
              and not (s.actual_kickoff_attested or s.played_final_attested
                       or s.publication_allowed or s.holdout_2025_26_read)
              and not exists(select 1 from ff_private.ff_m4_window_result_revisions o
                where o.source_match_id is not null and
                  ((o.fixture_key<>c.fixture_key and o.source_match_id=s.source_match_id)
                   or (o.fixture_key=c.fixture_key and o.source_match_id<>s.source_match_id)))
              then case when s.home_goals>s.away_goals then 0
                        when s.home_goals=s.away_goals then 1 else 2 end
         end outcome
  from ff_private.ff_m4_window_forecasts f
  join ff_private.ff_m4_candidate_models m on m.id=f.model_id
  left join ff_private.ff_m4_cold_start_forecasts c on c.original_id=f.id
    and not(c.publication_allowed or c.production_approved or c.holdout_2025_26_read)
  left join lateral (
    select * from ff_private.ff_m4_cold_start_result_revisions s
    where s.cold_start_id=c.id and s.fixture_key=c.fixture_key
    order by s.revision desc limit 1
  ) s on true
  where f.season='2026/27' and f.revision=1 and f.entry_kind='ABSTAIN'
    and f.abstention_reason='UNKNOWN_MODEL_CLUB_ID'
    and m.model_version='m4-team-poisson-shrink12-shadow-v1'
    and not(f.publication_allowed or f.production_approved or f.holdout_2025_26_read
            or m.public_release_allowed or m.production_approved or m.holdout_2025_26_read)
), scores as (
  select *,
    case when outcome is not null then
      -ln(case outcome when 0 then home_win when 1 then draw else away_win end) end cold_ll,
    case when outcome is not null then
      -ln(case outcome when 0 then league_home_win when 1 then league_draw else league_away_win end) end league_ll,
    case when outcome is not null then ln(3.0::float8) end uniform_ll,
    case when outcome is not null then
      power(home_win-(outcome=0)::int,2)+power(draw-(outcome=1)::int,2)
      +power(away_win-(outcome=2)::int,2) end cold_brier,
    case when outcome is not null then
      power(league_home_win-(outcome=0)::int,2)+power(league_draw-(outcome=1)::int,2)
      +power(league_away_win-(outcome=2)::int,2) end league_brier,
    case when outcome is not null then 2.0::float8/3 end uniform_brier,
    case when outcome is not null then
      power(home_win-(outcome=0)::int,2)+power(home_win+draw-(outcome<2)::int,2) end cold_rps,
    case when outcome is not null then
      power(league_home_win-(outcome=0)::int,2)
      +power(league_home_win+league_draw-(outcome<2)::int,2) end league_rps,
    case when outcome is not null then
      case when outcome=1 then 2.0::float8/9 else 5.0::float8/9 end end uniform_rps
  from targets
)
select case when grouping(round_number)=1 then 'ALL_COLD_START'
            else concat('RPL_2026_27_R',round_number) end scope,
       'PRIVATE_PROSPECTIVE_COLD_START' classification,
       count(*) potential_targets,count(id) captured,count(*)-count(id) not_captured,
       count(outcome) scored,count(id)-count(outcome) not_scored,
       count(id) filter(where state is null) pending,
       count(*) filter(where state='ADVERSE') adverse,
       count(*) filter(where state='UNRESOLVED' or (state='AGREED' and outcome is null)) unresolved,
       count(*) filter(where revision>1) corrected,
       count(id)::float8/nullif(count(*),0) capture_fraction,
       avg(cold_ll) cold_ll,avg(league_ll) league_ll,avg(uniform_ll) uniform_ll,
       avg(cold_brier) cold_brier,avg(league_brier) league_brier,avg(uniform_brier) uniform_brier,
       avg(cold_rps) cold_rps,avg(league_rps) league_rps,avg(uniform_rps) uniform_rps,
       avg(league_ll-cold_ll) league_ll_gain,
       1.96*stddev_samp(league_ll-cold_ll)/nullif(sqrt(count(outcome)::float8),0)
         league_gain_approx_halfwidth,
       avg(uniform_ll-cold_ll) uniform_ll_gain,
       1.96*stddev_samp(uniform_ll-cold_ll)/nullif(sqrt(count(outcome)::float8),0)
         uniform_gain_approx_halfwidth,
       false publication_allowed,false actual_kickoff_attested,false played_final_attested
from scores
group by grouping sets ((round_number),())
order by grouping(round_number),round_number;
