-- Disposable managed-provisioner PG17 test; inside the existing rollback transaction.
do $check$
declare actor text;
begin
  foreach actor in array array['anon','authenticated','service_role','ff_owner_analytics'] loop
    if has_table_privilege(actor,'ff_private.ff_current_rpl_catalog_supplements',
        'SELECT,INSERT,UPDATE,DELETE,TRUNCATE,REFERENCES,TRIGGER')
      or has_any_column_privilege(actor,'ff_private.ff_current_rpl_catalog_supplements',
        'SELECT,INSERT,UPDATE,REFERENCES')
      or has_function_privilege(actor,
        'ff_private.ff_current_rpl_catalog_supplement_projection(jsonb,date)','EXECUTE')
    then raise exception 'Direct supplement access accepted'; end if;
  end loop;
  if has_table_privilege('ff_owner_analytics_definer','ff_private.ff_current_rpl_catalog_supplements',
      'SELECT,INSERT,UPDATE,DELETE,TRUNCATE,REFERENCES,TRIGGER')
    or has_any_column_privilege('ff_owner_analytics_definer','ff_private.ff_current_rpl_catalog_supplements',
      'INSERT,UPDATE,REFERENCES')
    or not has_column_privilege('ff_owner_analytics_definer','ff_private.ff_current_rpl_catalog_supplements',
      'source_a','SELECT')
    or not has_function_privilege('ff_owner_analytics_definer',
      'ff_private.ff_current_rpl_catalog_supplement_projection(jsonb,date)','EXECUTE')
    or has_schema_privilege('ff_owner_analytics_definer','ff_private','CREATE')
    or pg_has_role('ff_analytics_ci_provisioner','ff_owner_analytics_definer','SET')
    or pg_has_role('ff_analytics_ci_provisioner','ff_owner_analytics_definer','USAGE')
    or not exists(select 1 from pg_proc where oid='ff_private.ff_owner_current_catalog()'::regprocedure
      and pg_get_userbyid(proowner)='ff_owner_analytics_definer'
      and prosecdef and provolatile='s' and proconfig=array['search_path=""'])
  then raise exception 'Supplement definer boundary invalid'; end if;
end;
$check$;

set local role ff_owner_analytics_definer;
do $projection$
begin
  if jsonb_array_length(ff_private.ff_current_rpl_catalog_supplement_projection(
    '[]',date '2026-12-10'))<>5 then raise exception 'Scoped supplement projection missing'; end if;
end;
$projection$;
reset role;

do $owner$
declare
  expected jsonb;
  s jsonb;
  primary_facts jsonb;
begin
  select facts into primary_facts from ff_private.ff_current_rpl_catalog_observations
    order by observed_at desc,committed_at desc,github_run_id desc,github_run_attempt desc limit 1;
  if primary_facts is not null then
    expected:=ff_private.ff_current_rpl_catalog_supplement_projection(
      primary_facts,(statement_timestamp() at time zone 'Europe/Moscow')::date);
  end if;
  execute 'set local role authenticated';
  perform set_config('request.jwt.claims',
    '{"role":"authenticated","sub":"00000000-0000-4000-8000-000000000101","session_id":"00000000-0000-4000-8000-000000000201"}',true);
  s:=public.ff_owner_analytics_rpc(0,'');
  if s is null then raise exception 'Owner snapshot missing'; end if;
  if primary_facts is null then
    if s->'current_catalog' is distinct from 'null'::jsonb
    then raise exception 'Supplements created absent primary snapshot'; end if;
  elsif s->'current_catalog'->'facts' is distinct from primary_facts
    or s->'current_catalog'->'supplements' is distinct from expected
    or s->'current_catalog'->>'agreed_finished'<>'1'
    or s->'current_catalog'->>'agreed_scheduled'<>'1'
    or s->'current_catalog'->>'excluded'<>'238'
  then raise exception 'Reviewed supplement changed primary observation or projection'; end if;
  begin
    perform ff_private.ff_current_rpl_catalog_supplement_projection('[]',date '2026-12-10');
    raise exception 'Direct authenticated projection accepted';
  exception when insufficient_privilege then null;
  end;
  execute 'reset role';
end;
$owner$;
