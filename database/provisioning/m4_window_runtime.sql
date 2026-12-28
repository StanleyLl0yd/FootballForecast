-- PROVISIONING ONLY: separate owner authorization is required before live
-- role/policy creation or credential activation. Not an automatic migration.
-- Run atomically as the schema/table owner (the migration role) after
-- 0031_m4_runtime_execution_authorization.sql. No login, password, secret or
-- activation is created here; the dedicated Vercel identity stays NOLOGIN until
-- separately provisioned, and legacy GitHub writers are unchanged.
--
-- ff_m4_window_runtime is strictly least privilege. Column-level SELECT grants
-- cover only the fields the admitted runner and the invariant triggers read;
-- no table-wide SELECT. It can insert new M4 rows, cannot insert or change
-- GitHub run lineage columns, runtime authorization history or credentials,
-- and has no UPDATE/DELETE/TRUNCATE.
do $provision$
begin
  if to_regprocedure('ff_private.ff_m4_window_runtime_writer()') is null
     or to_regprocedure('ff_private.ff_m4_d2d3a_execution_claim_guard()') is null
     or not exists (select 1 from pg_catalog.pg_attribute
       where attrelid='ff_private.ff_m4_current_form_forecasts'::regclass
         and attname='vercel_execution_id' and not attisdropped)
     or not exists (select 1 from pg_catalog.pg_attribute
       where attrelid='ff_private.ff_m4_rpl_rest_context'::regclass
         and attname='vercel_execution_id' and not attisdropped)
     or not exists (select 1 from pg_catalog.pg_attribute
       where attrelid='ff_private.ff_m4_window_execution_claims'::regclass
         and attname='activation_id' and not attisdropped)
  then raise exception 'M4 runtime authorization migration 0031 not installed'; end if;
end;
$provision$;

create role ff_m4_window_runtime nologin noinherit nosuperuser nocreatedb
  nocreaterole noreplication nobypassrls;
grant usage on schema ff_private to ff_m4_window_runtime;

-- Existing executable guards are SECURITY INVOKER; the runtime identity calls
-- the cycle lock check and the runtime marker directly, so it needs EXECUTE.
grant execute on function ff_private.ff_m4_window_executor_lock_held()
  to ff_m4_window_runtime;
grant execute on function ff_private.ff_m4_window_runtime_writer()
  to ff_m4_window_runtime;

-- Column-minimal read access for the runner queries, the runtime cycle and the
-- existing invariant triggers. The OIDC JWTs and keys in ff_m4_time_proofs,
-- the catalog's source hashes and the metrics ledgers are not granted.
do $read$
begin
  grant select (
    id,model_version,training_scope,training_matches,distinct_clubs,
    source_manifest_sha256,eligible_rows_sha256,model_sha256,model_bytes,model_state,
    production_approved,public_release_allowed,holdout_2025_26_read,github_run_id
  ) on ff_private.ff_m4_candidate_models to ff_m4_window_runtime;

  grant select (
    id,fixture_key,competition,season,home_club_key,away_club_key,
    source_issuer,kickoff_issuer,publication_allowed,holdout_2025_26_read
  ) on ff_private.ff_m4_future_captures to ff_m4_window_runtime;

  grant select (
    id,capture_id,source_match_id,home_provider_team_id,away_provider_team_id,
    source_issued_at,kickoff_issued_at,committed_at,model_approved,
    publication_allowed,holdout_2025_26_read
  ) on ff_private.ff_m4_time_proofs to ff_m4_window_runtime;

  -- The 0020/0026/0027/0028 guards perform select f.* on this table, so the
  -- exact full column set is granted.
  grant select (
    id,season,round_number,home_club_key,away_club_key,fixture_key,window_start,
    window_end,kickoff_at,model_id,revision,previous_entry_id,source_issuer,
    source_sha256,observed_at,code_sha,github_run_id,github_run_attempt,entry_kind,
    abstention_reason,home_provider_id,away_provider_id,home_win,draw,away_win,
    expected_home,expected_away,committed_at,classification,publication_allowed,
    production_approved,holdout_2025_26_read,vercel_execution_id
  ) on ff_private.ff_m4_window_forecasts to ff_m4_window_runtime;

  grant select (
    id,window_forecast_id,fixture_key,revision,previous_id,round_number,
    scheduled_kickoff_at,source_match_id,matchtv_sha256,openfoot_sha256,
    matchtv_observed_at,openfoot_observed_at,code_sha,github_run_id,github_run_attempt,
    committed_at,classification,publication_allowed,actual_kickoff_attested,
    holdout_2025_26_read,agreed_local_day,vercel_execution_id
  ) on ff_private.ff_m4_window_schedule_revisions to ff_m4_window_runtime;

  grant select (
    id,window_forecast_id,fixture_key,revision,previous_id,result_day,state,reason,
    source_match_id,reported_kickoff_at,home_goals,away_goals,matchtv_sha256,
    openfoot_sha256,matchtv_observed_at,openfoot_observed_at,code_sha,github_run_id,
    github_run_attempt,committed_at,classification,publication_allowed,
    actual_kickoff_attested,played_final_attested,holdout_2025_26_read,
    vercel_execution_id
  ) on ff_private.ff_m4_window_result_revisions to ff_m4_window_runtime;

  grant select (
    id,original_id,fixture_key,round_number,window_start,window_end,displayed_day,
    model_sha256,home_model_key,away_model_key,home_unseen,away_unseen,home_win,draw,
    away_win,league_home_win,league_draw,league_away_win,source_sha256,observed_at,
    code_sha,github_run_id,github_run_attempt,committed_at,classification,
    publication_allowed,production_approved,holdout_2025_26_read
  ) on ff_private.ff_m4_cold_start_forecasts to ff_m4_window_runtime;

  grant select (
    id,cold_start_id,fixture_key,revision,previous_id,result_day,state,reason,
    source_match_id,reported_kickoff_at,home_goals,away_goals,matchtv_sha256,
    openfoot_sha256,matchtv_observed_at,openfoot_observed_at,code_sha,github_run_id,
    github_run_attempt,committed_at,classification,publication_allowed,
    actual_kickoff_attested,played_final_attested,holdout_2025_26_read,
    vercel_execution_id
  ) on ff_private.ff_m4_cold_start_result_revisions to ff_m4_window_runtime;

  grant select (
    id,original_id,fixture_key,round_number,schedule_id,displayed_day,
    candidate_kickoff_at,model_sha256,status,source_sha256,observed_at,code_sha,
    github_run_id,github_run_attempt,vercel_execution_id,checked_at,check_day,
    classification,publication_allowed,production_approved,holdout_2025_26_read
  ) on ff_private.ff_m4_round_refresh_checks to ff_m4_window_runtime;

  grant select (
    id,original_id,refresh_id,catalog_id,fixture_key,revision,previous_id,model_sha256,
    method,source_cut_at,input_sha256,home_win,draw,away_win,expected_home,expected_away,
    committed_at,classification,publication_allowed,production_approved,
    holdout_2025_26_read,vercel_execution_id
  ) on ff_private.ff_m4_current_form_forecasts to ff_m4_window_runtime;

  grant select (
    refresh_id,catalog_id,source_cut_at,input_sha256,method,window_start,window_end,
    home_previous_day,away_previous_day,committed_at,publication_allowed,
    production_approved,holdout_2025_26_read,vercel_execution_id
  ) on ff_private.ff_m4_rpl_rest_context to ff_m4_window_runtime;

  grant select (
    request_id,origin,code_sha,project_id,deployment_id,issued_at,claimed_at,
    backend_pid,activation_id
  ) on ff_private.ff_m4_window_execution_claims to ff_m4_window_runtime;

  grant select (
    activation_id,enabled,code_sha,project_id,deployment_id,authorized_at
  ) on ff_private.ff_m4_window_runtime_authorizations to ff_m4_window_runtime;

  grant select (
    id,season,observed_at,committed_at,code_sha,github_run_id,github_run_attempt,
    rsssf_unique_candidates,matchtv_unique_candidates,agreed_finished,
    agreed_scheduled,excluded,facts,publication_allowed,holdout_2025_26_read
  ) on ff_private.ff_current_rpl_catalog_observations to ff_m4_window_runtime;
end;
$read$;

-- FORCE RLS otherwise hides all rows; the column grants above still decide
-- which fields are readable. One explicit read policy per table.
do $policy$
declare t text;
begin
  foreach t in array array[
    'ff_m4_candidate_models','ff_m4_future_captures','ff_m4_time_proofs',
    'ff_m4_window_forecasts','ff_m4_window_schedule_revisions',
    'ff_m4_window_result_revisions','ff_m4_cold_start_forecasts',
    'ff_m4_cold_start_result_revisions','ff_m4_round_refresh_checks',
    'ff_m4_current_form_forecasts','ff_m4_rpl_rest_context',
    'ff_m4_window_execution_claims','ff_m4_window_runtime_authorizations',
    'ff_current_rpl_catalog_observations'
  ] loop
    execute format('create policy ff_m4_window_runtime_read on ff_private.%I '
      'for select to ff_m4_window_runtime using (true)',t);
  end loop;
end;
$policy$;

-- New M4 rows only. The six lineage tables exclude the legacy GitHub run
-- columns at the column ACL itself, so the runtime identity cannot fabricate
-- GitHub lineage even before the queued trigger refusal.
do $insert$
declare
  spec record;
begin
  for spec in select * from (values
    ('ff_m4_window_forecasts',
     'round_number,home_club_key,away_club_key,window_start,window_end,model_id,revision,'
     ||'previous_entry_id,source_sha256,observed_at,code_sha,vercel_execution_id,'
     ||'entry_kind,abstention_reason,home_provider_id,away_provider_id,home_win,draw,'
     ||'away_win,expected_home,expected_away'),
    ('ff_m4_window_schedule_revisions',
     'window_forecast_id,fixture_key,revision,previous_id,round_number,'
     ||'scheduled_kickoff_at,source_match_id,matchtv_sha256,openfoot_sha256,'
     ||'matchtv_observed_at,openfoot_observed_at,code_sha,vercel_execution_id,'
     ||'agreed_local_day'),
    ('ff_m4_window_result_revisions',
     'window_forecast_id,fixture_key,revision,previous_id,result_day,state,reason,'
     ||'source_match_id,reported_kickoff_at,home_goals,away_goals,matchtv_sha256,'
     ||'openfoot_sha256,matchtv_observed_at,openfoot_observed_at,code_sha,'
     ||'vercel_execution_id'),
    ('ff_m4_cold_start_forecasts',
     'original_id,fixture_key,round_number,window_start,window_end,displayed_day,'
     ||'model_sha256,home_model_key,away_model_key,home_unseen,away_unseen,home_win,'
     ||'draw,away_win,league_home_win,league_draw,league_away_win,source_sha256,'
     ||'observed_at,code_sha,vercel_execution_id'),
    ('ff_m4_cold_start_result_revisions',
     'cold_start_id,fixture_key,revision,previous_id,result_day,state,reason,'
     ||'source_match_id,reported_kickoff_at,home_goals,away_goals,matchtv_sha256,'
     ||'openfoot_sha256,matchtv_observed_at,openfoot_observed_at,code_sha,'
     ||'vercel_execution_id'),
    ('ff_m4_round_refresh_checks',
     'original_id,fixture_key,round_number,schedule_id,displayed_day,'
     ||'candidate_kickoff_at,model_sha256,status,source_sha256,observed_at,code_sha,'
     ||'vercel_execution_id')
  ) as v(table_name, columns) loop
    execute format('grant insert (%s) on ff_private.%I to ff_m4_window_runtime',
      spec.columns, spec.table_name);
    execute format('create policy ff_m4_window_runtime_insert on ff_private.%I '
      'for insert to ff_m4_window_runtime with check (true)', spec.table_name);
  end loop;
end;
$insert$;

-- D2/D3a carry the same claim reference and must be bound to the validated
-- same-session execution claim by their own insert guard.
grant insert (original_id,refresh_id,catalog_id,fixture_key,revision,previous_id,
  model_sha256,source_cut_at,input_sha256,home_win,draw,away_win,expected_home,
  expected_away,vercel_execution_id)
  on ff_private.ff_m4_current_form_forecasts to ff_m4_window_runtime;
create policy ff_m4_window_runtime_insert
  on ff_private.ff_m4_current_form_forecasts
  for insert to ff_m4_window_runtime with check (true);
grant insert (refresh_id,catalog_id,source_cut_at,input_sha256,window_start,
  window_end,home_previous_day,away_previous_day,vercel_execution_id)
  on ff_private.ff_m4_rpl_rest_context to ff_m4_window_runtime;
create policy ff_m4_window_runtime_insert
  on ff_private.ff_m4_rpl_rest_context
  for insert to ff_m4_window_runtime with check (true);

-- Claims are created only through the existing authorized claim guard; the
-- identity cannot write runtime authorizations or alter/delete anything.
grant insert (request_id,origin,code_sha,project_id,deployment_id,issued_at)
  on ff_private.ff_m4_window_execution_claims to ff_m4_window_runtime;
create policy ff_m4_window_runtime_insert
  on ff_private.ff_m4_window_execution_claims
  for insert to ff_m4_window_runtime with check (true);
