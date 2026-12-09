import {readFileSync,writeFileSync} from 'node:fs';
import {resolve} from 'node:path';

function generate(reports) {
  function body(s) {return s.trim().replace(/;$/,"")}
  function one(s,a,b) {if(s.split(a).length!==2)throw new Error("Report contract changed: "+a);return s.replace(a,b)}
  const metricCols="cohort,model_sha256,classification,played_final_attested,kdk_clearance_attested,settlement_authorized,model_approved,publication_authorized,holdout_2025_26_read,tracked_fixtures,forecasts,abstentions,preliminary_scored,excluded_forecasts,mean_log_loss,mean_brier,mean_rps,prior_log_loss,prior_brier,prior_rps,github_run_id,github_run_attempt,code_sha,recorded_at";
  const resultCols="revision,state,reason,result_day,reported_kickoff_at,home_goals,away_goals,committed_at,matchtv_observed_at,actual_kickoff_attested,played_final_attested,publication_allowed,holdout_2025_26_read";
  const sources=[
    ["ff_m4_candidate_models","id,model_version,model_sha256,model_state,production_approved,public_release_allowed,holdout_2025_26_read","model_state='SHADOW_CANDIDATE_UNAPPROVED' and not (production_approved or public_release_allowed or holdout_2025_26_read)"],
    ["ff_m4_future_captures","id,fixture_key,home_club_key,away_club_key,kickoff_at,captured_at,competition,season,source_issuer,kickoff_issuer,publication_allowed,holdout_2025_26_read","competition='RPL' and season='2026/27' and not (publication_allowed or holdout_2025_26_read)"],
    ["ff_m4_time_proofs","capture_id,committed_at,github_run_id,code_sha,model_approved,publication_allowed,holdout_2025_26_read","not (model_approved or publication_allowed or holdout_2025_26_read)"],
    ["ff_m4_shadow_entries","capture_id,model_id,fixture_key,revision,entry_kind,abstention_reason,home_win,draw,away_win,expected_home,expected_away,committed_at,entry_state,publication_allowed,holdout_2025_26_read","fixture_key like 'rpl-2026-27-%' and entry_state='PRIVATE_SHADOW_UNAPPROVED' and not (publication_allowed or holdout_2025_26_read)"],
    ["ff_m4_window_forecasts","id,model_id,season,fixture_key,round_number,home_club_key,away_club_key,window_start,window_end,kickoff_at,revision,entry_kind,abstention_reason,home_win,draw,away_win,expected_home,expected_away,observed_at,committed_at,github_run_id,code_sha,classification,publication_allowed,production_approved,holdout_2025_26_read","season='2026/27' and not (publication_allowed or production_approved or holdout_2025_26_read)"],
    ["ff_m4_window_schedule_revisions","id,window_forecast_id,fixture_key,round_number,revision,agreed_local_day,scheduled_kickoff_at,committed_at,publication_allowed,actual_kickoff_attested,holdout_2025_26_read","fixture_key like 'rpl-2026-27-%' and not (publication_allowed or actual_kickoff_attested or holdout_2025_26_read)"],
    ["ff_m4_window_result_revisions","window_forecast_id,fixture_key,"+resultCols,"fixture_key like 'rpl-2026-27-%' and not (publication_allowed or actual_kickoff_attested or played_final_attested or holdout_2025_26_read)"],
    ["ff_m4_preliminary_metrics",metricCols,"cohort='RPL_2026_27_R15' and not (played_final_attested or kdk_clearance_attested or settlement_authorized or model_approved or publication_authorized or holdout_2025_26_read)"],
  ];
  const win=one(body(reports[0]),"(to_jsonb(s)->>'agreed_local_day')::date as agreed_local_day","s.agreed_local_day");
  const strict=body(reports[1]);
  const winEval=one(body(reports[2]),"select * from ff_private.ff_m4_window_result_revisions s","select "+resultCols+" from ff_private.ff_m4_window_result_revisions s");
  const strictEval=one(body(reports[3]),"SELECT * FROM ff_private.ff_m4_preliminary_metrics","SELECT "+metricCols+" FROM ff_private.ff_m4_preliminary_metrics");
  const probs="entry_kind,abstention_reason,home_win,draw,away_win,expected_home,expected_away,model_version,derived_top_scorelines,derived_score_grid_tail,derived_over_2_5,derived_under_2_5,derived_both_teams_score";
  const wf="fixture_key,round_number,home_club_key,away_club_key,zenit_match,window_start,window_end,revision,committed_at,"+probs+",agreed_scheduled_local_day,agreed_scheduled_kickoff_at,latest_schedule_revision,latest_result_revision,latest_result_state,latest_result_reason,latest_reported_result_day,agreed_home_goals,agreed_away_goals,lifecycle_status,eligible_original_for_preliminary_evaluation";
  const sf="fixture_key,round_number,home_club_key,away_club_key,zenit_match,kickoff_at,revision,forecast_committed_at,"+probs;
  const mf="scope,tracked_fixtures,forecasts,abstentions,preliminary_scored,forecast_coverage,evaluated_forecast_fraction,mean_log_loss,mean_brier,mean_rps,prior_log_loss,prior_brier,prior_rps,log_loss_delta,brier_delta,rps_delta";
  const array=(query)=>`coalesce((select jsonb_agg(to_jsonb(x)) from (${query}) x),'[]'::jsonb)`;
  const grants=sources.map(([table,cols,where])=>`grant select (${cols}) on ff_private.${table} to ff_owner_analytics_definer;\ncreate policy ff_owner_analytics_select on ff_private.${table}\n  for select to ff_owner_analytics_definer using (${where});`).join("\n\n");
  return `-- GENERATED by scripts/build-owner-analytics-sql.mjs from verified owner reports.
-- PROVISIONING ONLY: not an automatic migration. Separate owner authorization
-- required before live role/policy creation or credential activation.
-- Execute atomically on the intended database. Both roles initially NOLOGIN.
create role ff_owner_analytics_definer nologin noinherit nosuperuser nocreatedb nocreaterole noreplication nobypassrls;
create role ff_owner_analytics nologin noinherit nosuperuser nocreatedb nocreaterole noreplication nobypassrls;
grant usage on schema ff_private to ff_owner_analytics_definer,ff_owner_analytics;

${grants}

create function ff_private.ff_owner_analytics_snapshot(p_round integer, p_team text)
returns jsonb language sql stable security definer set search_path='' as $analytics$
with window_report as (
${win}
), strict_report as (
${strict}
), window_filtered as (
  select * from window_report
  where (p_round=0 or round_number=p_round)
    and (p_team='' or p_team in (home_club_key,away_club_key))
), strict_numbered as (
  select *,substring(fixture_key from '^rpl-2026-27-r([0-9]+)-')::integer as round_number
  from strict_report
), strict_filtered as (
  select * from strict_numbered
  where (p_round=0 or round_number=p_round)
    and (p_team='' or p_team in (home_club_key,away_club_key))
), window_evaluation as (
${winEval}
), strict_evaluation as (
${strictEval}
)
select jsonb_build_object(
  'version',1,'read_at',statement_timestamp(),
  'window_forecasts',${array(`select ${wf} from window_filtered order by window_start,fixture_key,revision limit 1001`)},
  'strict_forecasts',${array(`select ${sf} from strict_filtered order by kickoff_at,fixture_key,revision limit 1001`)},
  'window_metrics',${array(`select ${mf},not_scored,pending,adverse,unresolved,latest_result_observation from window_evaluation order by scope`)},
  'strict_metrics',${array(`select ${mf},excluded_forecasts,latest_recorded_at from strict_evaluation order by scope`)},
  'schedules',${array(`select s.fixture_key,s.revision,s.round_number,coalesce(s.agreed_local_day,(s.scheduled_kickoff_at at time zone 'Europe/Moscow')::date) as agreed_local_day,s.scheduled_kickoff_at,s.committed_at
    from ff_private.ff_m4_window_schedule_revisions s
    join ff_private.ff_m4_window_forecasts f on f.id=s.window_forecast_id and f.fixture_key=s.fixture_key
    where f.revision=1 and exists(select 1 from window_filtered w where w.fixture_key=f.fixture_key)
    order by s.fixture_key,s.revision limit 1001`)},
  'results',${array(`select s.fixture_key,s.revision,s.result_day,s.state,s.reason,s.reported_kickoff_at,
      case when s.state='AGREED' then s.home_goals end as home_goals,
      case when s.state='AGREED' then s.away_goals end as away_goals,s.committed_at
    from ff_private.ff_m4_window_result_revisions s
    join ff_private.ff_m4_window_forecasts f on f.id=s.window_forecast_id and f.fixture_key=s.fixture_key
    where f.revision=1 and exists(select 1 from window_filtered w where w.fixture_key=f.fixture_key)
    order by s.fixture_key,s.revision limit 1001`)}
)
where (p_round=0 or p_round between 15 and 30)
  and (p_team='' or p_team ~ '^[a-z][a-z0-9_]{0,63}$');
$analytics$;
revoke all on function ff_private.ff_owner_analytics_snapshot(integer,text) from public,anon,authenticated,service_role;
-- Grant the fixed read entry point while the provisioner still owns the function.
grant execute on function ff_private.ff_owner_analytics_snapshot(integer,text) to ff_owner_analytics;
-- PG16+ non-superuser CREATEROLE receives ADMIN but not SET on newly created roles.
-- Add only the provisioner's own temporary SET grant, then remove that grant.
grant ff_owner_analytics_definer to current_user with admin false, inherit false, set true granted by current_user;
grant create on schema ff_private to ff_owner_analytics_definer;
alter function ff_private.ff_owner_analytics_snapshot(integer,text) owner to ff_owner_analytics_definer;
revoke create on schema ff_private from ff_owner_analytics_definer;
revoke ff_owner_analytics_definer from current_user granted by current_user;
-- No login password, reader/definer role memberships, data change or RLS bypass.
-- The managed CREATEROLE provisioner's automatic ADMIN-only grant is unchanged.
`;
}

const reports=["research/sql/m4_owner_window_forecasts.sql","research/sql/m4_owner_forecast_history.sql","research/sql/m4_owner_window_evaluation.sql","research/sql/m4_owner_preliminary_report.sql"].map(path=>readFileSync(resolve(path),'utf8'));
const output=resolve('database/provisioning/m4_owner_analytics.sql');
const sql=generate(reports);
if(process.argv.includes('--check')){
  if(readFileSync(output,'utf8')!==sql)throw new Error('Owner analytics provisioning differs from canonical reports');
}else writeFileSync(output,sql);
