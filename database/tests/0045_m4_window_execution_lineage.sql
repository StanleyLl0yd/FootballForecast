-- Disposable PG17 only. All rows are synthetic and rolled back.
\if :m4_disposable_ci
begin;
do $test$
declare
  claim uuid := 'cced178a-a915-42b2-8979-97ad35f03824';
  lock_key bigint := hashtextextended('ff:m4:window-cycle:executor:v1',0);
  digest text := encode(sha256(convert_to('synthetic-execution-model','UTF8')),'hex');
  model uuid;
  day date := greatest(date '2027-02-26',(clock_timestamp() at time zone 'Europe/Moscow')::date+1);
  role_name text;
  privilege_name text;
  t text;
  bad record;
begin
  if not exists (select 1 from pg_class
      where oid='ff_private.ff_m4_window_execution_claims'::regclass
        and relrowsecurity and relforcerowsecurity)
  then raise exception 'execution claim RLS missing'; end if;
  if not exists (select 1 from pg_class
      where oid='ff_private.ff_m4_window_runtime_authorizations'::regclass
        and relrowsecurity and relforcerowsecurity)
  then raise exception 'runtime authorization RLS missing'; end if;
  foreach role_name in array array['anon','authenticated','service_role'] loop
    foreach privilege_name in array array['SELECT','INSERT','UPDATE','DELETE','TRUNCATE','REFERENCES','TRIGGER'] loop
      if has_table_privilege(role_name,'ff_private.ff_m4_window_execution_claims',privilege_name)
      then raise exception 'execution claim client privilege'; end if;
      if has_table_privilege(role_name,'ff_private.ff_m4_window_runtime_authorizations',privilege_name)
      then raise exception 'runtime authorization client privilege'; end if;
    end loop;
    if has_sequence_privilege(role_name,
      'ff_private.ff_m4_window_runtime_authorizations_activation_id_seq','USAGE,SELECT,UPDATE')
    then raise exception 'runtime authorization sequence client privilege'; end if;
    if has_function_privilege(role_name,'ff_private.ff_m4_window_executor_lock_held()','EXECUTE')
    then raise exception 'execution lock client privilege'; end if;
  end loop;
  foreach t in array array[
    'ff_m4_window_forecasts','ff_m4_window_schedule_revisions','ff_m4_window_result_revisions',
    'ff_m4_cold_start_forecasts','ff_m4_cold_start_result_revisions','ff_m4_round_refresh_checks'
  ] loop
    if (select count(*) from pg_constraint where conrelid=('ff_private.'||t)::regclass
          and conname in ('ff_m4_exclusive_execution_lineage','ff_m4_vercel_execution_ref') and convalidated)<>2
    then raise exception 'execution lineage constraints missing'; end if;
  end loop;
  begin
    insert into ff_private.ff_m4_window_execution_claims
      (request_id,origin,code_sha,project_id,deployment_id,issued_at)
    values (claim,'OWNER',repeat('c',40),'prj_Synthetic123','dpl_Synthetic123',clock_timestamp());
    raise exception 'claim without lock accepted';
  exception when raise_exception then
    if sqlerrm<>'M4 execution requires cycle lock' then raise; end if;
  end;
  begin
    insert into ff_private.ff_m4_window_runtime_authorizations(enabled) values (false);
    raise exception 'unlocked authorization accepted';
  exception when raise_exception then
    if sqlerrm<>'M4 authorization requires cycle lock' then raise; end if;
  end;
  perform pg_advisory_lock(lock_key);
  if not ff_private.ff_m4_window_executor_lock_held() then raise exception 'cycle lock not visible'; end if;
  begin
    insert into ff_private.ff_m4_window_execution_claims
      (request_id,origin,code_sha,project_id,deployment_id,issued_at)
    values (claim,'OWNER',repeat('c',40),'prj_Synthetic123','dpl_Synthetic123',clock_timestamp());
    raise exception 'unauthorized deployment admitted';
  exception when raise_exception then
    if sqlerrm<>'M4 runtime deployment not authorized' then raise; end if;
  end;
  insert into ff_private.ff_m4_window_runtime_authorizations
    (enabled,code_sha,project_id,deployment_id)
  values (true,repeat('c',40),'prj_Synthetic123','dpl_Synthetic123');
  begin
    insert into ff_private.ff_m4_window_execution_claims
      (request_id,origin,code_sha,project_id,deployment_id,issued_at)
    values (claim,'OWNER',repeat('c',40),'prj_Synthetic123','dpl_Synthetic456',clock_timestamp());
    raise exception 'wrong deployment admitted';
  exception when raise_exception then
    if sqlerrm<>'M4 runtime deployment not authorized' then raise; end if;
  end;

  begin
    insert into ff_private.ff_m4_window_execution_claims
      (request_id,origin,code_sha,project_id,deployment_id,issued_at)
    values (claim,'OWNER',repeat('c',40),'prj_Synthetic123','dpl_Synthetic123',clock_timestamp()-interval '61 seconds');
    raise exception 'stale claim accepted';
  exception when check_violation then null;
  end;
  insert into ff_private.ff_m4_window_execution_claims
    (request_id,origin,code_sha,project_id,deployment_id,issued_at,claimed_at,backend_pid)
  values (claim,'OWNER',repeat('c',40),'prj_Synthetic123','dpl_Synthetic123',clock_timestamp(),'2000-01-01',0);
  if not exists(select 1 from ff_private.ff_m4_window_execution_claims
    where request_id=claim and claimed_at>=issued_at and backend_pid=pg_backend_pid())
  then raise exception 'execution server identity/time not forced'; end if;
  begin
    insert into ff_private.ff_m4_window_execution_claims
      (request_id,origin,code_sha,project_id,deployment_id,issued_at)
    values (claim,'OWNER',repeat('c',40),'prj_Synthetic123','dpl_Synthetic123',clock_timestamp());
    raise exception 'replayed claim accepted';
  exception when unique_violation then null;
  end;
  insert into ff_private.ff_m4_window_execution_claims
    (request_id,origin,code_sha,project_id,deployment_id,issued_at)
  values (claim,'OWNER',repeat('c',40),'prj_Synthetic123','dpl_Synthetic123',clock_timestamp())
  on conflict (request_id) do nothing;
  if found then raise exception 'idempotent claim retry admitted'; end if;
  begin
    update ff_private.ff_m4_window_execution_claims set origin='SCHEDULE' where request_id=claim;
    raise exception 'execution claim changed';
  exception when raise_exception then
    if sqlerrm='execution claim changed' then raise; end if;
  end;
  if day+3<date '2027-07-01' then
    insert into ff_private.ff_m4_candidate_models (
      model_version,training_scope,training_matches,distinct_clubs,source_manifest_sha256,
      eligible_rows_sha256,model_sha256,model_bytes,code_sha,github_run_id)
    values ('m4-team-poisson-shrink12-shadow-v1','2018/19-2024/25-development-only',
      1673,26,repeat('a',64),repeat('b',64),digest,
      convert_to('synthetic-execution-model','UTF8'),repeat('c',40),9930001)
    returning id into model;
    for bad in select * from (values
      (null::bigint,null::integer,null::uuid,repeat('c',40)),
      (9930002::bigint,1,claim,repeat('c',40)),
      (9930002::bigint,null::integer,null::uuid,repeat('c',40)),
      (null::bigint,null::integer,claim,repeat('d',40))
    ) as cases(run_id,attempt,execution_id,sha) loop
      begin
        insert into ff_private.ff_m4_window_forecasts (
          round_number,home_club_key,away_club_key,window_start,window_end,model_id,revision,
          source_sha256,observed_at,code_sha,github_run_id,github_run_attempt,vercel_execution_id,
          entry_kind,abstention_reason)
        values (18,'zenit','akron',day,day+3,model,1,repeat('d',64),clock_timestamp(),
          bad.sha,bad.run_id,bad.attempt,bad.execution_id,'ABSTAIN','UNKNOWN_MODEL_CLUB_ID');
        raise exception 'invalid execution lineage accepted';
      exception when check_violation or foreign_key_violation then null;
      when raise_exception then
        if sqlerrm<>'M4 execution lineage refused' then raise; end if;
      end;
    end loop;
    insert into ff_private.ff_m4_window_forecasts (
      round_number,home_club_key,away_club_key,window_start,window_end,model_id,revision,
      source_sha256,observed_at,code_sha,vercel_execution_id,entry_kind,abstention_reason)
    values (18,'zenit','akron',day,day+3,model,1,repeat('d',64),clock_timestamp(),
      repeat('c',40),claim,'ABSTAIN','UNKNOWN_MODEL_CLUB_ID');
    insert into ff_private.ff_m4_window_forecasts (
      round_number,home_club_key,away_club_key,window_start,window_end,model_id,revision,
      source_sha256,observed_at,code_sha,github_run_id,github_run_attempt,entry_kind,abstention_reason)
    values (18,'akron','zenit',day,day+3,model,1,repeat('d',64),clock_timestamp(),
      repeat('c',40),9930003,1,'ABSTAIN','UNKNOWN_MODEL_CLUB_ID');
  end if;
  begin
    update ff_private.ff_m4_window_runtime_authorizations set enabled=false
      where enabled;
    raise exception 'authorization changed';
  exception when raise_exception then
    if sqlerrm='authorization changed' then raise; end if;
  end;
  insert into ff_private.ff_m4_window_runtime_authorizations(enabled) values (false);
  begin
    insert into ff_private.ff_m4_window_execution_claims
      (request_id,origin,code_sha,project_id,deployment_id,issued_at)
    values ('1ced178a-a915-42b2-8979-97ad35f03824','OWNER',repeat('c',40),
      'prj_Synthetic123','dpl_Synthetic123',clock_timestamp());
    raise exception 'revoked deployment admitted';
  exception when raise_exception then
    if sqlerrm<>'M4 runtime deployment not authorized' then raise; end if;
  end;
  if not pg_advisory_unlock(lock_key) then raise exception 'cycle unlock failed'; end if;
  if ff_private.ff_m4_window_executor_lock_held() then raise exception 'cycle lock not released'; end if;
  if day+3<date '2027-07-01' then
    begin
      insert into ff_private.ff_m4_window_forecasts (
        round_number,home_club_key,away_club_key,window_start,window_end,model_id,revision,
        source_sha256,observed_at,code_sha,vercel_execution_id,entry_kind,abstention_reason)
      values (18,'zenit','rubin',day,day+3,model,1,repeat('d',64),clock_timestamp(),
        repeat('c',40),claim,'ABSTAIN','UNKNOWN_MODEL_CLUB_ID');
      raise exception 'unlocked service write accepted';
    exception when raise_exception then
      if sqlerrm<>'M4 execution lineage refused' then raise; end if;
    end;
  end if;
end;
$test$;
rollback;
\echo M4_EXECUTION_LINEAGE_PG17_PASS
\else
select 1/0;
\endif
