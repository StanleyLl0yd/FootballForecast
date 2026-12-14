-- Paired prospective form evaluation, private SELECT-only.
-- Compare first and latest form versions separately with the original
-- frozen forecast on exactly the eligible scored fixtures in each group.
-- LATEST_VS_FIRST compares distinct first/latest form versions on one paired
-- cohort, with first form as baseline. No single-version fixture qualifies.
with stages(stage) as (values ('FIRST'),('LATEST')),
targets as (
  select stages.stage,f.round_number,f.id,f.home_win,f.draw,f.away_win,
         c.id as form_id,c.revision,c.home_win as form_h,c.draw as form_d,c.away_win as form_a,
         s.state,s.revision as result_revision,
         case when c.id is not null and s.state='AGREED'
           and c.committed_at+interval '15 minutes'<=(s.result_day::timestamp at time zone 'Europe/Moscow')
           and f.committed_at+interval '15 minutes'<=(s.result_day::timestamp at time zone 'Europe/Moscow')
           and s.reported_kickoff_at+interval '120 minutes'<=s.matchtv_observed_at
           and not (s.actual_kickoff_attested or s.played_final_attested
                    or s.publication_allowed or s.holdout_2025_26_read)
           then case when s.home_goals>s.away_goals then 0
                     when s.home_goals=s.away_goals then 1 else 2 end
         end outcome
  from ff_private.ff_m4_window_forecasts f
  join ff_private.ff_m4_candidate_models m on m.id=f.model_id
  cross join stages
  left join lateral (
    select c.* from ff_private.ff_m4_current_form_forecasts c
    where c.original_id=f.id and c.fixture_key=f.fixture_key
      and c.model_sha256=m.model_sha256 and c.method='m4-current-venue-form-shrink12-v1'
      and not (c.publication_allowed or c.production_approved or c.holdout_2025_26_read)
    order by case when stages.stage='FIRST' then c.revision else -c.revision end
    limit 1
  ) c on true
  left join lateral (
    select s.* from ff_private.ff_m4_window_result_revisions s
    where s.window_forecast_id=f.id and s.fixture_key=f.fixture_key
    order by s.revision desc limit 1
  ) s on true
  where f.season='2026/27' and f.revision=1 and f.entry_kind='FORECAST'
    and m.model_version='m4-team-poisson-shrink12-shadow-v1'
    and not (f.publication_allowed or f.production_approved or f.holdout_2025_26_read
      or m.public_release_allowed or m.production_approved or m.holdout_2025_26_read)
), scores as (
  select *,
    case when outcome is not null then
      -ln(greatest(case outcome when 0 then home_win when 1 then draw else away_win end,1e-15)) end base_ll,
    case when outcome is not null then
      -ln(greatest(case outcome when 0 then form_h when 1 then form_d else form_a end,1e-15)) end form_ll,
    case when outcome is not null then
      power(home_win-(outcome=0)::int,2)+power(draw-(outcome=1)::int,2)
      +power(away_win-(outcome=2)::int,2) end base_brier,
    case when outcome is not null then
      power(form_h-(outcome=0)::int,2)+power(form_d-(outcome=1)::int,2)
      +power(form_a-(outcome=2)::int,2) end form_brier,
    case when outcome is not null then
      power(home_win-(outcome=0)::int,2)+power(home_win+draw-(outcome<2)::int,2) end base_rps,
    case when outcome is not null then
      power(form_h-(outcome=0)::int,2)+power(form_h+form_d-(outcome<2)::int,2) end form_rps
  from targets
), paired as (
  -- Require genuinely distinct immutable revisions. Select versions before
  -- considering outcomes; a later correction affects both sides together.
  select 'LATEST_VS_FIRST'::text as stage,a.round_number,a.id,
    case when b.revision>a.revision and a.form_id is not null
      and b.form_id is not null then b.form_id end as form_id,
    b.state,b.result_revision,
    case when b.revision>a.revision and a.form_id is not null
      and b.form_id is not null and a.outcome=b.outcome then b.outcome end as outcome,
    case when b.revision>a.revision and a.outcome=b.outcome then a.form_ll end as base_ll,
    case when b.revision>a.revision and a.outcome=b.outcome then b.form_ll end as form_ll,
    case when b.revision>a.revision and a.outcome=b.outcome then a.form_brier end as base_brier,
    case when b.revision>a.revision and a.outcome=b.outcome then b.form_brier end as form_brier,
    case when b.revision>a.revision and a.outcome=b.outcome then a.form_rps end as base_rps,
    case when b.revision>a.revision and a.outcome=b.outcome then b.form_rps end as form_rps
  from scores a join scores b on a.id=b.id and b.stage='LATEST'
  where a.stage='FIRST'
), comparisons as (
  select stage,round_number,id,form_id,state,result_revision,outcome,
    base_ll,form_ll,base_brier,form_brier,base_rps,form_rps from scores
  union all
  select * from paired
)
select stage,case when grouping(round_number)=1 then 'ALL_CURRENT_FORM'
       else concat('RPL_2026_27_R',round_number) end as scope,
       count(*) as potential_targets,count(form_id) as captured,count(outcome) as scored,
       count(*)-count(form_id) as not_captured,
       count(*) filter(where form_id is not null and state is null) as pending,
       count(*) filter(where form_id is not null and state='ADVERSE') as adverse,
       count(*) filter(where form_id is not null and
         (state='UNRESOLVED' or (state='AGREED' and outcome is null))) as unresolved,
       count(*) filter(where form_id is not null and result_revision>1) as corrected,
       avg(base_ll) as baseline_ll,avg(form_ll) as challenger_ll,
       avg(base_ll-form_ll) as paired_ll_gain,
       1.96*stddev_samp(base_ll-form_ll)/sqrt(nullif(count(outcome),0)) as paired_gain_approx_95pct_halfwidth,
       avg(base_brier) as baseline_brier,avg(form_brier) as challenger_brier,
       avg(base_rps) as baseline_rps,avg(form_rps) as challenger_rps,
       false as publication_allowed,false as played_final_attested
from comparisons
group by grouping sets ((stage,round_number),(stage))
order by stage,grouping(round_number),round_number;
