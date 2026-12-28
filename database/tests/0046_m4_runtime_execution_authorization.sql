-- Disposable PG17 only. All rows are synthetic and rolled back. Must run in the
-- same transaction after database/provisioning/m4_window_runtime.sql.
\if :m4_disposable_ci
do $test$
declare
  lock_key bigint := hashtextextended('ff:m4:window-cycle:executor:v1',0);
  digest text := encode(sha256(convert_to('synthetic-runtime-claim-model','UTF8')),'hex');
  day date := greatest(date '2027-02-26',(clock_timestamp() at time zone 'Europe/Moscow')::date+1);
  claim uuid := 'cced178a-a915-42b2-8979-97ad35f03824';
  model uuid;
  anchor1 uuid;
  refresh1 uuid;
  anchor2 uuid;
  refresh2 uuid;
  anchor3 uuid;
  refresh3 uuid;
  catalog uuid;
  t text;
  st text;
begin
  -- Provisioned identity and client isolation.
  if not exists(select 1 from pg_roles where rolname='ff_m4_window_runtime'
      and not rolcanlogin and not rolinherit and not rolsuper and not rolcreatedb
      and not rolcreaterole and not rolreplication and not rolbypassrls)
  then raise exception 'runtime role attributes unsafe'; end if;
  if exists(select 1 from pg_auth_members am join pg_roles r on r.oid=am.roleid
      where r.rolname='ff_m4_window_runtime')
  then raise exception 'unexpected runtime role member'; end if;
  if pg_has_role('anon','ff_m4_window_runtime','MEMBER')
     or pg_has_role('authenticated','ff_m4_window_runtime','MEMBER')
     or pg_has_role('service_role','ff_m4_window_runtime','MEMBER')
  then raise exception 'client runtime membership'; end if;
  if current_user <> 'postgres' then raise exception 'CI must restore admin role'; end if;
  if ff_private.ff_m4_window_runtime_writer()
  then raise exception 'marker leaked to non-runtime'; end if;
  foreach t in array array['anon','authenticated','service_role'] loop
    if has_function_privilege(t,'ff_private.ff_m4_window_runtime_writer()','EXECUTE')
       or has_column_privilege(t,'ff_private.ff_m4_current_form_forecasts',
         'vercel_execution_id','SELECT,INSERT,UPDATE,REFERENCES')
       or has_column_privilege(t,'ff_private.ff_m4_rpl_rest_context',
         'vercel_execution_id','SELECT,INSERT,UPDATE,REFERENCES')
    then raise exception 'client runtime authorization privilege'; end if;
  end loop;
  if has_schema_privilege('ff_m4_window_runtime','ff_private','CREATE')
     or has_table_privilege('ff_m4_window_runtime',
       'ff_private.ff_m4_window_runtime_authorizations','INSERT')
     or has_any_column_privilege('ff_m4_window_runtime',
       'ff_private.ff_m4_window_runtime_authorizations','INSERT')
     or has_any_column_privilege('ff_m4_window_runtime',
       'ff_private.ff_m4_candidate_models','INSERT,UPDATE')
  then raise exception 'runtime role excess write privilege'; end if;
  if has_column_privilege('ff_m4_window_runtime',
       'ff_private.ff_m4_window_forecasts','github_run_id','INSERT')
     or has_column_privilege('ff_m4_window_runtime',
       'ff_private.ff_m4_window_forecasts','github_run_attempt','INSERT')
     or has_table_privilege('ff_m4_window_runtime',
       'ff_private.ff_m4_window_forecasts','UPDATE,DELETE,TRUNCATE')
     or has_table_privilege('ff_m4_window_runtime',
       'ff_private.ff_m4_current_form_forecasts','UPDATE,DELETE,TRUNCATE')
     or has_table_privilege('ff_m4_window_runtime',
       'ff_private.ff_m4_rpl_rest_context','UPDATE,DELETE,TRUNCATE')
     or has_table_privilege('ff_m4_window_runtime',
       'ff_private.ff_m4_window_execution_claims','UPDATE,DELETE,TRUNCATE')
  then raise exception 'runtime role can fabricate or mutate history'; end if;
  if has_function_privilege('ff_m4_window_runtime',
       'ff_private.ff_m4_window_executor_lock_held()','EXECUTE') is not true
     or has_function_privilege('ff_m4_window_runtime',
       'ff_private.ff_m4_window_runtime_writer()','EXECUTE') is not true
  then raise exception 'runtime role missing executable guard'; end if;
  if (select count(*) from pg_constraint where conname in (
        'ff_m4_current_form_forecasts_vercel_ref',
        'ff_m4_rpl_rest_context_vercel_ref') and contype='f' and convalidated)<>2
  then raise exception 'D2/D3a claim foreign keys missing'; end if;
  if (select count(*) from pg_trigger where not tgisinternal and tgenabled='O'
      and tgname='aa_ff_m4_d2d3a_execution_claim')<>2
  then raise exception 'D2/D3a claim guard trigger missing'; end if;

  -- Runtime cannot write or self-authorize outside its column ACL.
  execute 'set local role ff_m4_window_runtime';
  if not ff_private.ff_m4_window_runtime_writer()
  then raise exception 'runtime marker missing'; end if;
  begin
    insert into ff_private.ff_m4_window_runtime_authorizations(enabled) values (false);
    raise exception 'runtime wrote authorization';
  exception when insufficient_privilege then null; end;
  begin
    insert into ff_private.ff_m4_window_forecasts (
      round_number,home_club_key,away_club_key,window_start,window_end,model_id,revision,
      source_sha256,observed_at,code_sha,github_run_id,github_run_attempt,entry_kind,
      abstention_reason)
    values (18,'zenit','akron',day,day,gen_random_uuid(),1,repeat('d',64),clock_timestamp(),
      repeat('c',40),1,1,'ABSTAIN','UNKNOWN_MODEL_CLUB_ID');
    raise exception 'runtime forged github lineage';
  exception when insufficient_privilege then null; end;
  begin
    update ff_private.ff_m4_window_forecasts set revision=revision;
    raise exception 'runtime update accepted';
  exception when insufficient_privilege then null; end;
  begin
    delete from ff_private.ff_m4_window_forecasts;
    raise exception 'runtime delete accepted';
  exception when insufficient_privilege then null; end;
  execute 'reset role';

  -- Under the shared cycle lock the owner authorizes one deployment. The
  -- runtime role may claim that exact deployment only.
  perform pg_advisory_lock(lock_key);
  insert into ff_private.ff_m4_window_runtime_authorizations
    (enabled,code_sha,project_id,deployment_id)
  values (true,repeat('c',40),'prj_Synthetic123','dpl_Synthetic123');
  insert into ff_private.ff_m4_candidate_models (
    model_version,training_scope,training_matches,distinct_clubs,source_manifest_sha256,
    eligible_rows_sha256,model_sha256,model_bytes,code_sha,github_run_id)
  values ('m4-team-poisson-shrink12-shadow-v1','2018/19-2024/25-development-only',
    1673,26,repeat('a',64),repeat('b',64),digest,
    convert_to('synthetic-runtime-claim-model','UTF8'),repeat('c',40),9946001)
  returning id into model;
  -- Runtime claims the authorized deployment only.
  execute 'set local role ff_m4_window_runtime';
  begin
    insert into ff_private.ff_m4_window_execution_claims
      (request_id,origin,code_sha,project_id,deployment_id,issued_at)
    values (claim,'OWNER',repeat('c',40),'prj_Synthetic123','dpl_Synthetic456',
      clock_timestamp());
    raise exception 'wrong deployment claimed';
  exception when raise_exception then
    if sqlerrm<>'M4 runtime deployment not authorized' then raise; end if;
  end;
  insert into ff_private.ff_m4_window_execution_claims
    (request_id,origin,code_sha,project_id,deployment_id,issued_at)
  values (claim,'OWNER',repeat('c',40),'prj_Synthetic123','dpl_Synthetic123',
    clock_timestamp());
  execute 'reset role';

  -- Claimed D1 fixtures: the round refresh check belongs to the same claim.
  insert into ff_private.ff_m4_window_forecasts (
    round_number,home_club_key,away_club_key,window_start,window_end,model_id,revision,
    source_sha256,observed_at,code_sha,vercel_execution_id,entry_kind,
    home_provider_id,away_provider_id,home_win,draw,away_win,expected_home,expected_away)
  values (18,'zenit','akron',day,day+3,model,1,repeat('d',64),clock_timestamp(),
    repeat('c',40),claim,'FORECAST','synthetic-home','synthetic-away',.5,.3,.2,1.2,.8)
  returning id into anchor1;
  insert into ff_private.ff_m4_round_refresh_checks (
    original_id,fixture_key,round_number,displayed_day,model_sha256,status,
    source_sha256,observed_at,code_sha,vercel_execution_id)
  values (anchor1,'rpl-2026-27-zenit-akron',18,day,digest,'UNCHANGED_FORECAST',
    repeat('d',64),clock_timestamp(),repeat('c',40),claim)
  returning id into refresh1;

  -- Second legacy GitHub fixture pair for unchanged protected writes.
  insert into ff_private.ff_m4_window_forecasts (
    round_number,home_club_key,away_club_key,window_start,window_end,model_id,revision,
    source_sha256,observed_at,code_sha,github_run_id,github_run_attempt,entry_kind,
    home_provider_id,away_provider_id,home_win,draw,away_win,expected_home,expected_away)
  values (19,'rubin','fakel',day,day+3,model,1,repeat('d',64),clock_timestamp(),
    repeat('c',40),9946004,1,'FORECAST','synthetic-home-2','synthetic-away-2',
    .45,.3,.25,1.1,.9)
  returning id into anchor2;
  insert into ff_private.ff_m4_round_refresh_checks (
    original_id,fixture_key,round_number,displayed_day,model_sha256,status,
    source_sha256,observed_at,code_sha,github_run_id,github_run_attempt)
  values (anchor2,'rpl-2026-27-rubin-fakel',19,day,digest,'UNCHANGED_FORECAST',
    repeat('d',64),clock_timestamp(),repeat('c',40),9946005,1)
  returning id into refresh2;

  -- Third fixture whose parent uses a different code revision for the D2/D3a
  -- same-code refusal.
  insert into ff_private.ff_m4_window_forecasts (
    round_number,home_club_key,away_club_key,window_start,window_end,model_id,revision,
    source_sha256,observed_at,code_sha,github_run_id,github_run_attempt,entry_kind,
    home_provider_id,away_provider_id,home_win,draw,away_win,expected_home,expected_away)
  values (20,'fakel','akron',day,day+3,model,1,repeat('d',64),clock_timestamp(),
    repeat('d',40),9946006,1,'FORECAST','wrong-code-home','wrong-code-away',
    .5,.3,.2,1.2,.8)
  returning id into anchor3;
  insert into ff_private.ff_m4_round_refresh_checks (
    original_id,fixture_key,round_number,displayed_day,model_sha256,status,
    source_sha256,observed_at,code_sha,github_run_id,github_run_attempt)
  values (anchor3,'rpl-2026-27-fakel-akron',20,day,digest,'UNCHANGED_FORECAST',
    repeat('d',64),clock_timestamp(),repeat('d',40),9946007,1)
  returning id into refresh3;

  insert into ff_private.ff_current_rpl_catalog_observations (
    observed_at,rsssf_sha256,matchtv_sha256,code_sha,github_run_id,github_run_attempt,
    rsssf_unique_candidates,matchtv_unique_candidates,agreed_finished,agreed_scheduled,
    excluded,facts)
  values (clock_timestamp(),repeat('a',64),repeat('b',64),repeat('c',40),
    9946008,1,3,3,0,3,237,jsonb_build_array(
      jsonb_build_object('round_number',18,'home','zenit','away','akron',
        'window_start',day::text,'window_end',(day+3)::text,
        'home_goals',null,'away_goals',null),
      jsonb_build_object('round_number',19,'home','rubin','away','fakel',
        'window_start',day::text,'window_end',(day+3)::text,
        'home_goals',null,'away_goals',null),
      jsonb_build_object('round_number',20,'home','fakel','away','akron',
        'window_start',day::text,'window_end',(day+3)::text,
        'home_goals',null,'away_goals',null)))
  returning id into catalog;

  -- D2/D3a runtime writes must carry the validated same-session claim.
  execute 'set local role ff_m4_window_runtime';
  begin
    insert into ff_private.ff_m4_current_form_forecasts (
      original_id,refresh_id,catalog_id,fixture_key,revision,model_sha256,source_cut_at,
      input_sha256,home_win,draw,away_win,expected_home,expected_away)
    values (anchor1,refresh1,catalog,'rpl-2026-27-zenit-akron',1,digest,clock_timestamp(),
      repeat('e',64),.6,.25,.15,1.4,.7);
    raise exception 'runtime D2 without claim accepted';
  exception when raise_exception then
    if sqlerrm<>'M4 D2/D3a execution lineage refused' then raise; end if;
  end;
  begin
    insert into ff_private.ff_m4_rpl_rest_context (
      refresh_id,catalog_id,source_cut_at,input_sha256,window_start,window_end)
    values (refresh1,catalog,clock_timestamp(),repeat('e',64),day,day+3);
    raise exception 'runtime D3a without claim accepted';
  exception when raise_exception then
    if sqlerrm<>'M4 D2/D3a execution lineage refused' then raise; end if;
  end;
  begin
    insert into ff_private.ff_m4_current_form_forecasts (
      original_id,refresh_id,catalog_id,fixture_key,revision,model_sha256,source_cut_at,
      input_sha256,home_win,draw,away_win,expected_home,expected_away,vercel_execution_id)
    values (anchor1,refresh1,catalog,'rpl-2026-27-zenit-akron',1,digest,clock_timestamp(),
      repeat('e',64),.6,.25,.15,1.4,.7,'ded178a0-a915-42b2-8979-97ad35f03824');
    raise exception 'runtime D2 with unknown claim accepted';
  exception when raise_exception then
    if sqlerrm<>'M4 D2/D3a execution lineage refused' then raise; end if;
  end;
  begin
    insert into ff_private.ff_m4_current_form_forecasts (
      original_id,refresh_id,catalog_id,fixture_key,revision,model_sha256,source_cut_at,
      input_sha256,home_win,draw,away_win,expected_home,expected_away,vercel_execution_id)
    values (anchor3,refresh3,catalog,'rpl-2026-27-fakel-akron',1,digest,clock_timestamp(),
      repeat('e',64),.6,.25,.15,1.4,.7,claim);
    raise exception 'runtime D2 wrong-code parent accepted';
  exception when raise_exception then
    if sqlerrm<>'M4 D2/D3a execution lineage refused' then raise; end if;
  end;
  begin
    insert into ff_private.ff_m4_rpl_rest_context (
      refresh_id,catalog_id,source_cut_at,input_sha256,window_start,window_end,
      vercel_execution_id)
    values (refresh3,catalog,clock_timestamp(),repeat('e',64),day,day+3,claim);
    raise exception 'runtime D3a wrong-code parent accepted';
  exception when raise_exception then
    if sqlerrm<>'M4 D2/D3a execution lineage refused' then raise; end if;
  end;
  insert into ff_private.ff_m4_current_form_forecasts (
    original_id,refresh_id,catalog_id,fixture_key,revision,model_sha256,source_cut_at,
    input_sha256,home_win,draw,away_win,expected_home,expected_away,vercel_execution_id)
  values (anchor1,refresh1,catalog,'rpl-2026-27-zenit-akron',1,digest,clock_timestamp(),
    repeat('e',64),.6,.25,.15,1.4,.7,claim);
  insert into ff_private.ff_m4_rpl_rest_context (
    refresh_id,catalog_id,source_cut_at,input_sha256,window_start,window_end,
    vercel_execution_id)
  values (refresh1,catalog,clock_timestamp(),repeat('e',64),day,day+3,claim);
  if (select count(*) from ff_private.ff_m4_current_form_forecasts
      where refresh_id=refresh1 and vercel_execution_id=claim)<>1
     or (select count(*) from ff_private.ff_m4_rpl_rest_context
      where refresh_id=refresh1 and vercel_execution_id=claim)<>1
  then raise exception 'runtime claim-bound D2/D3a write not stored'; end if;
  execute 'reset role';

  -- Legacy protected GitHub writers remain unchanged for D2/D3a.
  insert into ff_private.ff_m4_current_form_forecasts (
    original_id,refresh_id,catalog_id,fixture_key,revision,model_sha256,source_cut_at,
    input_sha256,home_win,draw,away_win,expected_home,expected_away)
  values (anchor2,refresh2,catalog,'rpl-2026-27-rubin-fakel',1,digest,clock_timestamp(),
    repeat('e',64),.6,.25,.15,1.4,.7);
  insert into ff_private.ff_m4_rpl_rest_context (
    refresh_id,catalog_id,source_cut_at,input_sha256,window_start,window_end)
  values (refresh2,catalog,clock_timestamp(),repeat('e',64),day,day+3);
  if (select count(*) from ff_private.ff_m4_current_form_forecasts
      where refresh_id=refresh2 and vercel_execution_id is null)<>1
     or (select count(*) from ff_private.ff_m4_rpl_rest_context
      where refresh_id=refresh2 and vercel_execution_id is null)<>1
  then raise exception 'legacy GitHub D2/D3a write refused'; end if;

  -- Runtime lineage refusals on the six window tables.
  execute 'set local role ff_m4_window_runtime';
  begin
    insert into ff_private.ff_m4_window_forecasts (
      round_number,home_club_key,away_club_key,window_start,window_end,model_id,revision,
      source_sha256,observed_at,code_sha,entry_kind,abstention_reason)
    values (21,'akhmat','orenburg',day,day+3,model,1,repeat('d',64),clock_timestamp(),
      repeat('c',40),'ABSTAIN','UNKNOWN_MODEL_CLUB_ID');
    raise exception 'runtime claimless lineage accepted';
  exception when raise_exception then
    if sqlerrm<>'M4 execution lineage refused' then raise; end if;
  end;
  begin
    insert into ff_private.ff_m4_window_forecasts (
      round_number,home_club_key,away_club_key,window_start,window_end,model_id,revision,
      source_sha256,observed_at,code_sha,vercel_execution_id,entry_kind,abstention_reason)
    values (21,'akhmat','orenburg',day,day+3,model,1,repeat('d',64),clock_timestamp(),
      repeat('c',40),'eeed178a-a915-42b2-8979-97ad35f03824','ABSTAIN','UNKNOWN_MODEL_CLUB_ID');
    raise exception 'runtime unknown claim accepted';
  exception when raise_exception then
    if sqlerrm<>'M4 execution lineage refused' then raise; end if;
  end;
  begin
    insert into ff_private.ff_m4_window_forecasts (
      round_number,home_club_key,away_club_key,window_start,window_end,model_id,revision,
      source_sha256,observed_at,code_sha,vercel_execution_id,entry_kind,abstention_reason)
    values (21,'akhmat','orenburg',day,day+3,model,1,repeat('d',64),clock_timestamp(),
      repeat('d',40),claim,'ABSTAIN','UNKNOWN_MODEL_CLUB_ID');
    raise exception 'runtime wrong-code claim accepted';
  exception when raise_exception then
    if sqlerrm<>'M4 execution lineage refused' then raise; end if;
  end;
  execute 'reset role';

  -- Forge wrong-session and expired claims through the test-only clock trigger
  -- disable; the lineage guard must still refuse them for runtime.
  alter table ff_private.ff_m4_window_execution_claims
    disable trigger ff_m4_window_execution_claim_clock;
  insert into ff_private.ff_m4_window_execution_claims
    (request_id,origin,code_sha,project_id,deployment_id,issued_at,claimed_at,backend_pid)
  values ('abed178a-a915-42b2-8979-97ad35f03824','OWNER',repeat('c',40),
    'prj_Synthetic123','dpl_Synthetic123',clock_timestamp(),clock_timestamp(),424242);
  insert into ff_private.ff_m4_window_execution_claims
    (request_id,origin,code_sha,project_id,deployment_id,issued_at,claimed_at,backend_pid)
  values ('aced178a-a915-42b2-8979-97ad35f03824','OWNER',repeat('c',40),
    'prj_Synthetic123','dpl_Synthetic123',clock_timestamp()-interval '301 seconds',
    clock_timestamp()-interval '301 seconds',pg_backend_pid());
  alter table ff_private.ff_m4_window_execution_claims
    enable trigger ff_m4_window_execution_claim_clock;
  execute 'set local role ff_m4_window_runtime';
  begin
    insert into ff_private.ff_m4_window_forecasts (
      round_number,home_club_key,away_club_key,window_start,window_end,model_id,revision,
      source_sha256,observed_at,code_sha,vercel_execution_id,entry_kind,abstention_reason)
    values (21,'akhmat','orenburg',day,day+3,model,1,repeat('d',64),clock_timestamp(),
      repeat('c',40),'abed178a-a915-42b2-8979-97ad35f03824','ABSTAIN','UNKNOWN_MODEL_CLUB_ID');
    raise exception 'runtime wrong-session claim accepted';
  exception when raise_exception then
    if sqlerrm<>'M4 execution lineage refused' then raise; end if;
  end;
  begin
    insert into ff_private.ff_m4_window_forecasts (
      round_number,home_club_key,away_club_key,window_start,window_end,model_id,revision,
      source_sha256,observed_at,code_sha,vercel_execution_id,entry_kind,abstention_reason)
    values (21,'akhmat','orenburg',day,day+3,model,1,repeat('d',64),clock_timestamp(),
      repeat('c',40),'aced178a-a915-42b2-8979-97ad35f03824','ABSTAIN','UNKNOWN_MODEL_CLUB_ID');
    raise exception 'runtime expired claim accepted';
  exception when raise_exception then
    if sqlerrm<>'M4 execution lineage refused' then raise; end if;
  end;
  execute 'reset role';

  -- Lock/serialization: a runtime claim needs the held exclusive cycle lock;
  -- without it even a bound claim cannot write.
  if not pg_advisory_unlock(lock_key) then raise exception 'cycle unlock failed'; end if;
  execute 'set local role ff_m4_window_runtime';
  begin
    insert into ff_private.ff_m4_window_execution_claims
      (request_id,origin,code_sha,project_id,deployment_id,issued_at)
    values ('bfed178a-a915-42b2-8979-97ad35f03824','OWNER',repeat('c',40),
      'prj_Synthetic123','dpl_Synthetic123',clock_timestamp());
    raise exception 'runtime unlocked claim accepted';
  exception when raise_exception then
    if sqlerrm<>'M4 execution requires cycle lock' then raise; end if;
  end;
  begin
    insert into ff_private.ff_m4_window_forecasts (
      round_number,home_club_key,away_club_key,window_start,window_end,model_id,revision,
      source_sha256,observed_at,code_sha,vercel_execution_id,entry_kind,abstention_reason)
    values (21,'akhmat','orenburg',day,day+3,model,1,repeat('d',64),clock_timestamp(),
      repeat('c',40),claim,'ABSTAIN','UNKNOWN_MODEL_CLUB_ID');
    raise exception 'runtime unlocked lineage write accepted';
  exception when raise_exception then
    if sqlerrm<>'M4 execution lineage refused' then raise; end if;
  end;
  begin
    insert into ff_private.ff_m4_current_form_forecasts (
      original_id,refresh_id,catalog_id,fixture_key,revision,model_sha256,source_cut_at,
      input_sha256,home_win,draw,away_win,expected_home,expected_away,vercel_execution_id)
    values (anchor1,refresh1,catalog,'rpl-2026-27-zenit-akron',1,digest,clock_timestamp(),
      repeat('e',64),.6,.25,.15,1.4,.7,claim);
    raise exception 'runtime unlocked D2 write accepted';
  exception when raise_exception then
    if sqlerrm<>'M4 D2/D3a execution lineage refused' then raise; end if;
  end;
  execute 'reset role';

  -- Owner-revoked authorization refuses runtime claims (latest row wins).
  perform pg_advisory_lock(lock_key);
  insert into ff_private.ff_m4_window_runtime_authorizations(enabled) values (false);
  execute 'set local role ff_m4_window_runtime';
  begin
    insert into ff_private.ff_m4_window_execution_claims
      (request_id,origin,code_sha,project_id,deployment_id,issued_at)
    values ('cfed178a-a915-42b2-8979-97ad35f03824','OWNER',repeat('c',40),
      'prj_Synthetic123','dpl_Synthetic123',clock_timestamp());
    raise exception 'runtime revoked deployment claimed';
  exception when raise_exception then
    if sqlerrm<>'M4 runtime deployment not authorized' then raise; end if;
  end;
  execute 'reset role';

  -- Legacy GitHub window lineage is unchanged for a non-runtime writer.
  insert into ff_private.ff_m4_window_forecasts (
    round_number,home_club_key,away_club_key,window_start,window_end,model_id,revision,
    source_sha256,observed_at,code_sha,github_run_id,github_run_attempt,entry_kind,
    abstention_reason)
  values (21,'akhmat','orenburg',day,day+3,model,1,repeat('d',64),clock_timestamp(),
    repeat('c',40),9946099,1,'ABSTAIN','UNKNOWN_MODEL_CLUB_ID');
  if not exists(select 1 from ff_private.ff_m4_window_forecasts
      where github_run_id=9946099 and vercel_execution_id is null)
  then raise exception 'legacy GitHub window write refused'; end if;
  if not pg_advisory_unlock(lock_key) then raise exception 'cycle unlock failed'; end if;
end;
$test$;
\echo M4_RUNTIME_EXECUTION_AUTH_PG17_PASS
\else
select 1/0;
\endif
