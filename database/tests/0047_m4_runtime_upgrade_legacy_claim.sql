-- Disposable PG17 0030->0031 upgrade regression. Runs after the pre-0031
-- fixture, migration 0031 and provisioning; all roles/policies and writes
-- below roll back. Proves an upgraded legacy claim with null activation_id is
-- refused for D2/D3a writes while legacy GitHub writes remain unchanged.
\if :m4_disposable_ci
do $upgrade$
declare
  lock_key bigint := hashtextextended('ff:m4:window-cycle:executor:v1',0);
  legacy_claim uuid := '11111111-1111-4111-8111-111111111111';
  anchor uuid;
  refresh uuid;
  catalog uuid;
  digest text := encode(sha256(convert_to('synthetic-upgrade-model','UTF8')),'hex');
  day date;
  t text;
begin
  if not exists(select 1 from ff_private.ff_m4_window_execution_claims
      where request_id=legacy_claim and activation_id is null)
  then raise exception 'legacy claim not pre-0031 upgraded'; end if;
  select r.id,r.original_id,f.id into refresh,anchor,catalog
    from ff_private.ff_m4_round_refresh_checks r
    join ff_private.ff_m4_window_forecasts f on f.id=r.original_id
    where r.vercel_execution_id=legacy_claim;
  select id into catalog from ff_private.ff_current_rpl_catalog_observations
    where github_run_id=9947002;
  if anchor is null or refresh is null or catalog is null
  then raise exception 'upgrade fixture prerequisites missing'; end if;
  select window_start into day from ff_private.ff_m4_window_forecasts where id=anchor;
  if day is null then raise exception 'upgrade fixture window missing'; end if;
  perform pg_advisory_lock(lock_key);
  create role ff_m4_ci_upgrade_login login nosuperuser nocreatedb
    nocreaterole noreplication nobypassrls;
  grant ff_m4_window_runtime to ff_m4_ci_upgrade_login;

  -- Exact NULL bug regression: legacy upgraded claim must be refused by both
  -- D2 and D3a guards under the synthetic runtime LOGIN identity.
  set local role ff_m4_ci_upgrade_login;
  begin
    insert into ff_private.ff_m4_current_form_forecasts (
      original_id,refresh_id,catalog_id,fixture_key,revision,model_sha256,source_cut_at,
      input_sha256,home_win,draw,away_win,expected_home,expected_away,vercel_execution_id)
    values (anchor,refresh,catalog,'rpl-2026-27-spartak-dynamo_moscow',1,digest,
      clock_timestamp(),repeat('e',64),.6,.25,.15,1.4,.7,legacy_claim);
    raise exception 'legacy null-release D2 accepted';
  exception when raise_exception then
    if sqlerrm<>'M4 D2/D3a execution lineage refused' then raise; end if;
  end;
  begin
    insert into ff_private.ff_m4_rpl_rest_context (
      refresh_id,catalog_id,source_cut_at,input_sha256,window_start,window_end,
      vercel_execution_id)
    values (refresh,catalog,clock_timestamp(),repeat('e',64),day,day+3,legacy_claim);
    raise exception 'legacy null-release D3a accepted';
  exception when raise_exception then
    if sqlerrm<>'M4 D2/D3a execution lineage refused' then raise; end if;
  end;
  reset role;

  -- Legacy GitHub D2/D3a writes remain accepted for a non-superuser writer.
  create role ff_m4_ci_upgrade_legacy nologin noinherit nosuperuser nocreatedb
    nocreaterole noreplication nobypassrls;
  grant usage on schema ff_private to ff_m4_ci_upgrade_legacy;
  foreach t in array array[
    'ff_m4_candidate_models','ff_m4_window_forecasts',
    'ff_m4_window_schedule_revisions','ff_m4_window_result_revisions',
    'ff_m4_cold_start_forecasts','ff_m4_cold_start_result_revisions',
    'ff_m4_round_refresh_checks','ff_m4_current_form_forecasts',
    'ff_m4_rpl_rest_context','ff_current_rpl_catalog_observations'
  ] loop
    execute format('grant select, insert on ff_private.%I to ff_m4_ci_upgrade_legacy',t);
    execute format('create policy ff_m4_ci_upgrade_read on ff_private.%I '
      'for select to ff_m4_ci_upgrade_legacy using (true)',t);
    execute format('create policy ff_m4_ci_upgrade_insert on ff_private.%I '
      'for insert to ff_m4_ci_upgrade_legacy with check (true)',t);
  end loop;
  set local role ff_m4_ci_upgrade_legacy;
  insert into ff_private.ff_m4_current_form_forecasts (
    original_id,refresh_id,catalog_id,fixture_key,revision,model_sha256,source_cut_at,
    input_sha256,home_win,draw,away_win,expected_home,expected_away)
  values (anchor,refresh,catalog,'rpl-2026-27-spartak-dynamo_moscow',1,digest,
    clock_timestamp(),repeat('e',64),.6,.25,.15,1.4,.7);
  insert into ff_private.ff_m4_rpl_rest_context (
    refresh_id,catalog_id,source_cut_at,input_sha256,window_start,window_end)
  values (refresh,catalog,clock_timestamp(),repeat('e',64),day,day+3);
  reset role;
  if (select count(*) from ff_private.ff_m4_current_form_forecasts
      where refresh_id=refresh and vercel_execution_id is null)<>1
     or (select count(*) from ff_private.ff_m4_rpl_rest_context
      where refresh_id=refresh and vercel_execution_id is null)<>1
  then raise exception 'legacy GitHub upgrade write refused'; end if;
  perform pg_advisory_unlock(lock_key);
  raise notice 'M4_RUNTIME_UPGRADE_LEGACY_CLAIM_PG17_PASS';
end;
$upgrade$;
\else
do $skip$ begin raise exception 'M4 disposable CI marker required'; end; $skip$;
\endif
