-- Disposable PG17 only, inside the existing rollback transaction.
do $check$
declare actor text;
begin
  foreach actor in array array['anon','authenticated','service_role','ff_owner_analytics'] loop
    if has_table_privilege(actor,'ff_private.ff_current_rpl_catalog_observations',
         'SELECT,INSERT,UPDATE,DELETE,TRUNCATE,REFERENCES,TRIGGER')
       or has_any_column_privilege(actor,'ff_private.ff_current_rpl_catalog_observations',
         'SELECT,INSERT,UPDATE,REFERENCES')
    then raise exception 'Current catalog direct access accepted'; end if;
    if actor<>'ff_owner_analytics' and
       has_function_privilege(actor,'ff_private.ff_owner_current_catalog()','EXECUTE')
    then raise exception 'Current catalog helper exposed'; end if;
  end loop;
  if not has_function_privilege('ff_owner_analytics','ff_private.ff_owner_current_catalog()','EXECUTE')
     or has_table_privilege('ff_owner_analytics_definer','ff_private.ff_current_rpl_catalog_observations',
       'SELECT,INSERT,UPDATE,DELETE,TRUNCATE,REFERENCES,TRIGGER')
     or has_column_privilege('ff_owner_analytics_definer','ff_private.ff_current_rpl_catalog_observations',
       'rsssf_sha256','SELECT')
     or not has_column_privilege('ff_owner_analytics_definer','ff_private.ff_current_rpl_catalog_observations',
       'facts','SELECT')
     or has_schema_privilege('ff_owner_analytics','public','CREATE')
     or has_schema_privilege('ff_owner_analytics_definer','ff_private','CREATE')
     or pg_has_role('ff_analytics_ci_provisioner','ff_owner_analytics','SET')
     or pg_has_role('ff_analytics_ci_provisioner','ff_owner_analytics_definer','SET')
     or pg_has_role('ff_analytics_ci_provisioner','ff_owner_analytics','USAGE')
     or pg_has_role('ff_analytics_ci_provisioner','ff_owner_analytics_definer','USAGE')
     or not exists(select 1 from pg_proc where oid='ff_private.ff_owner_current_catalog()'::regprocedure
       and pg_get_userbyid(proowner)='ff_owner_analytics_definer' and prosecdef
       and provolatile='s' and proconfig=array['search_path=""'])
  then raise exception 'Current catalog helper privilege boundary invalid'; end if;
end;
$check$;
set local role authenticated;
set local request.jwt.claims = '{"role":"authenticated","sub":"00000000-0000-4000-8000-000000000101","session_id":"00000000-0000-4000-8000-000000000201"}';
do $empty$
declare s jsonb;
begin
  s:=public.ff_owner_analytics_rpc(0,'');
  if s is null or s->'current_catalog' is distinct from 'null'::jsonb
  then raise exception 'Empty catalog must remain unknown'; end if;
  begin
    perform ff_private.ff_owner_current_catalog();
    raise exception 'Direct catalog helper accepted';
  exception when insufficient_privilege then null;
  end;
end;
$empty$;
reset role;

do $seed$
declare
  today date:=(clock_timestamp() at time zone 'Europe/Moscow')::date;
  prior_day date;
  played jsonb;
  future jsonb;
begin
  if today<date '2026-07-01' or today>=date '2027-07-01' then return; end if;
  prior_day:=today;
  played:=jsonb_build_array(jsonb_build_object('round_number',17,'home','zenit',
    'away','fakel','window_start',prior_day::text,'window_end',prior_day::text,
    'home_goals',1,'away_goals',0));
  future:=jsonb_build_array(jsonb_build_object('round_number',18,'home','rostov',
    'away','cska','window_start',today::text,'window_end',today::text,
    'home_goals',null,'away_goals',null));
  insert into ff_private.ff_current_rpl_catalog_observations
    (observed_at,rsssf_sha256,matchtv_sha256,code_sha,github_run_id,github_run_attempt,
     rsssf_unique_candidates,matchtv_unique_candidates,agreed_finished,agreed_scheduled,excluded,facts)
    values(clock_timestamp()-interval '1 second',repeat('a',64),repeat('b',64),repeat('c',40),
      99240361,1,1,1,1,0,239,played),
     (clock_timestamp(),repeat('a',64),repeat('b',64),repeat('c',40),
      99240362,1,2,2,1,1,238,played||future);
end;
$seed$;
set local role authenticated;
set local request.jwt.claims = '{"role":"authenticated","sub":"00000000-0000-4000-8000-000000000101","session_id":"00000000-0000-4000-8000-000000000201"}';
do $owner$
declare
  s jsonb:=public.ff_owner_analytics_rpc(18,'zenit');
  catalog jsonb;
  today date:=(clock_timestamp() at time zone 'Europe/Moscow')::date;
begin
  if s is null or public.ff_owner_analytics_rpc(99,'') is not null
  then raise exception 'Owner RPC scope contract changed'; end if;
  catalog:=s->'current_catalog';
  if today>=date '2026-07-01' and today<date '2027-07-01' then
    if catalog is null or catalog->>'season'<>'2026/27'
      or catalog->>'agreed_finished'<>'1' or catalog->>'agreed_scheduled'<>'1'
      or catalog->>'excluded'<>'238' or jsonb_array_length(catalog->'facts')<>2
      or catalog ?| array['rsssf_sha256','matchtv_sha256','code_sha','github_run_id','id']
    then raise exception 'Latest catalog projection invalid'; end if;
    if catalog is distinct from public.ff_owner_analytics_rpc(0,'')->'current_catalog'
    then raise exception 'Season catalog unexpectedly truncated by forecast filter'; end if;
  elsif catalog is distinct from 'null'::jsonb then
    raise exception 'Unexpected synthetic catalog';
  end if;
end;
$owner$;
reset role;
