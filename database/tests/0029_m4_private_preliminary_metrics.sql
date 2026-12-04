-- Disposable PG17 synthetic rollback-only storage contract.
begin;
do $m4$
declare
  role_name text;
  privilege_name text;
  inserted_at timestamptz;
begin
  if not exists (
    select 1 from pg_class c join pg_namespace n on n.oid=c.relnamespace
    where n.nspname='ff_private' and c.relname='ff_m4_preliminary_metrics'
      and c.relrowsecurity and c.relforcerowsecurity
  ) then raise exception 'preliminary RLS missing'; end if;
  foreach role_name in array array['anon','authenticated','service_role'] loop
    foreach privilege_name in array array[
      'SELECT','INSERT','UPDATE','DELETE','TRUNCATE','REFERENCES','TRIGGER'
    ] loop
      if has_table_privilege(role_name,'ff_private.ff_m4_preliminary_metrics',privilege_name)
      then raise exception 'preliminary client privilege'; end if;
    end loop;
  end loop;
  insert into ff_private.ff_m4_preliminary_metrics (
    github_run_id,github_run_attempt,code_sha,preliminary_scored,excluded_forecasts,
    mean_log_loss,mean_brier,mean_rps,prior_log_loss,prior_brier,prior_rps,recorded_at
  ) values (900001,1,repeat('a',40),2,4,0.5,0.3,0.2,ln(3.0),2.0/3.0,5.0/9.0,
    '2000-01-01T00:00:00Z') returning recorded_at into inserted_at;
  if inserted_at < transaction_timestamp() then raise exception 'clock not server assigned'; end if;
  begin
    insert into ff_private.ff_m4_preliminary_metrics
      select * from ff_private.ff_m4_preliminary_metrics where github_run_id=900001;
    raise exception 'duplicate accepted';
  exception when unique_violation then null; end;
  begin
    insert into ff_private.ff_m4_preliminary_metrics (
      github_run_id,github_run_attempt,code_sha,preliminary_scored,excluded_forecasts,
      mean_log_loss,mean_brier,mean_rps,prior_log_loss,prior_brier,prior_rps
    ) values (900002,1,repeat('a',40),5,1,0.5,0.3,0.2,ln(3.0),2.0/3.0,5.0/9.0);
    raise exception 'known exclusions ignored';
  exception when check_violation then null; end;
  begin
    insert into ff_private.ff_m4_preliminary_metrics (
      github_run_id,github_run_attempt,code_sha,preliminary_scored,excluded_forecasts,
      mean_log_loss,mean_brier,mean_rps,prior_log_loss,prior_brier,prior_rps
    ) values (900003,1,repeat('a',40),2,4,'NaN',0.3,0.2,ln(3.0),2.0/3.0,5.0/9.0);
    raise exception 'nonfinite accepted';
  exception when check_violation then null; end;
  begin
    update ff_private.ff_m4_preliminary_metrics set mean_log_loss=0.1 where github_run_id=900001;
    raise exception 'mutation accepted';
  exception when raise_exception then
    if sqlerrm <> 'Source snapshot history is append-only' then raise; end if;
  end;
  begin
    delete from ff_private.ff_m4_preliminary_metrics where github_run_id=900001;
    raise exception 'delete accepted';
  exception when raise_exception then
    if sqlerrm <> 'Source snapshot history is append-only' then raise; end if;
  end;
  begin
    truncate ff_private.ff_m4_preliminary_metrics;
    raise exception 'truncate accepted';
  exception when raise_exception then
    if sqlerrm <> 'Source snapshot history is append-only' then raise; end if;
  end;
end;
$m4$;
rollback;
