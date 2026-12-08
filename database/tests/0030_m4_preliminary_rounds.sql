-- Disposable PG17 synthetic rollback-only recurring storage contract.
begin;
do $m4$
declare
  item record;
  role_name text;
  privilege_name text;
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
    github_run_id,github_run_attempt,code_sha,cohort,forecasts,abstentions,
    preliminary_scored,excluded_forecasts,
    mean_log_loss,mean_brier,mean_rps,prior_log_loss,prior_brier,prior_rps
  ) values
    (910001,1,repeat('a',40),'RPL_2026_27_R15',6,2,4,2,0.5,0.3,0.2,ln(3.0),2.0/3.0,5.0/9.0),
    (910002,1,repeat('a',40),'RPL_2026_27_R18',8,0,8,0,0.5,0.3,0.2,ln(3.0),2.0/3.0,5.0/9.0),
    (910003,1,repeat('a',40),'RPL_2026_27_R19',1,7,1,0,0.5,0.3,0.2,ln(3.0),2.0/3.0,5.0/9.0);
  begin
    insert into ff_private.ff_m4_preliminary_metrics (
      github_run_id,github_run_attempt,code_sha,cohort,forecasts,abstentions,
      preliminary_scored,excluded_forecasts,
      mean_log_loss,mean_brier,mean_rps,prior_log_loss,prior_brier,prior_rps
    ) values (910004,1,repeat('b',40),'RPL_2026_27_R18',8,0,7,1,
              0.5,0.3,0.2,ln(3.0),2.0/3.0,5.0/9.0);
    raise exception 'duplicate ordinary cohort accepted';
  exception when unique_violation then null; end;
  for item in select * from (values
    ('RPL_2026_27_R15',6,2,5,1), ('RPL_2026_27_R15',8,0,4,4),
    ('RPL_2026_27_R17',6,2,2,4), ('RPL_2025_26_R20',6,2,2,4),
    ('RPL_2026_27_R20',0,8,0,0), ('RPL_2026_27_R20',7,2,6,1),
    ('RPL_2026_27_R20',6,2,7,-1), ('RPL_2026_27_R20',6,2,4,1),
    ('RPL_2026_27_R31',6,2,4,2)
  ) as invalid(cohort,f,a,n,excluded) loop
    begin
      insert into ff_private.ff_m4_preliminary_metrics (
        github_run_id,github_run_attempt,code_sha,cohort,forecasts,abstentions,
        preliminary_scored,excluded_forecasts,
        mean_log_loss,mean_brier,mean_rps,prior_log_loss,prior_brier,prior_rps
      ) values (910005,1,repeat('a',40),item.cohort,item.f,item.a,item.n,item.excluded,
                0.5,0.3,0.2,ln(3.0),2.0/3.0,5.0/9.0);
      raise exception 'invalid recurring aggregate accepted';
    exception when check_violation then null; end;
  end loop;
  if (select count(*) from ff_private.ff_m4_preliminary_metrics) <> 3 then
    raise exception 'unexpected synthetic cohort count';
  end if;
end;
$m4$;
rollback;
