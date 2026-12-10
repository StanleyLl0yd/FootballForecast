begin;
do $check$
begin
  if not exists(select 1 from pg_class c join pg_namespace n on n.oid=c.relnamespace
    where n.nspname='ff_private' and c.relname='ff_current_rpl_catalog_observations'
    and c.relrowsecurity and c.relforcerowsecurity)
    or has_table_privilege('authenticated','ff_private.ff_current_rpl_catalog_observations','SELECT,INSERT,UPDATE,DELETE')
    or has_table_privilege('anon','ff_private.ff_current_rpl_catalog_observations','SELECT,INSERT,UPDATE,DELETE')
    or has_table_privilege('service_role','ff_private.ff_current_rpl_catalog_observations','SELECT,INSERT,UPDATE,DELETE')
  then raise exception 'current catalog access boundary failed'; end if;
end;
$check$;
-- The disposable test can run beyond this fixed season. Exercise constraints
-- against the live clock only while the current season is in scope.
do $test$
declare
  today date:=(clock_timestamp() at time zone 'Europe/Moscow')::date;
  payload jsonb;
  bad jsonb;
  saved uuid;
begin
  if today<date '2026-07-01' or today>=date '2027-07-01' then return; end if;
  payload:=jsonb_build_array(jsonb_build_object(
    'round_number',17,'home','zenit','away','baltika','window_start',today::text,
    'window_end',today::text,'home_goals',1,'away_goals',1));
  insert into ff_private.ff_current_rpl_catalog_observations
    (observed_at,rsssf_sha256,matchtv_sha256,code_sha,github_run_id,github_run_attempt,
     rsssf_unique_candidates,matchtv_unique_candidates,agreed_finished,agreed_scheduled,excluded,facts)
    values(clock_timestamp(),repeat('a',64),repeat('b',64),repeat('c',40),9001,1,1,1,1,0,239,payload)
    returning id into saved;
  begin
    update ff_private.ff_current_rpl_catalog_observations set facts='[]'::jsonb where id=saved;
    raise exception 'catalog mutation accepted' using errcode='XX000';
  exception when raise_exception then null;
  end;
  begin
    delete from ff_private.ff_current_rpl_catalog_observations where id=saved;
    raise exception 'catalog deletion accepted' using errcode='XX000';
  exception when raise_exception then null;
  end;
  foreach bad in array array[
    jsonb_set(payload,'{0,home_goals}','true'::jsonb),
    jsonb_set(payload,'{0,away}','"zenit"'::jsonb),
    jsonb_set(payload,'{0,round_number}','31'::jsonb),
    jsonb_set(payload,'{0,window_end}',to_jsonb((today+1)::text)),
    jsonb_set(payload,'{0,extra}','true'::jsonb,true)
  ] loop
    begin
      insert into ff_private.ff_current_rpl_catalog_observations
        (observed_at,rsssf_sha256,matchtv_sha256,code_sha,github_run_id,github_run_attempt,
         rsssf_unique_candidates,matchtv_unique_candidates,agreed_finished,agreed_scheduled,excluded,facts)
        values(clock_timestamp(),repeat('a',64),repeat('b',64),repeat('c',40),9002,1,1,1,1,0,239,bad);
      raise exception 'invalid catalog fact accepted' using errcode='XX000';
    exception when raise_exception or check_violation then null;
    end;
  end loop;
end;
$test$;
rollback;
