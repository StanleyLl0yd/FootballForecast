-- Disposable PG17 rollback-only tests. Synthetic identities, never live Auth.
do $check$
begin
  if has_schema_privilege('ff_owner_analytics','auth','USAGE')
     or has_schema_privilege('ff_owner_analytics','public','CREATE')
     or pg_has_role('ff_analytics_ci_provisioner','ff_owner_analytics','SET')
     or pg_has_role('ff_analytics_ci_provisioner','ff_owner_analytics','USAGE')
     or has_any_column_privilege('ff_owner_analytics','auth.identities','SELECT')
     or has_any_column_privilege('ff_owner_analytics','auth.users','SELECT')
     or has_any_column_privilege('ff_owner_analytics','auth.sessions','SELECT')
     or has_table_privilege('authenticated','ff_private.ff_owner_analytics_identity','SELECT')
     or has_schema_privilege('authenticated','ff_private','USAGE')
     or has_function_privilege('authenticated','ff_private.ff_owner_analytics_snapshot(integer,text)','EXECUTE')
     or has_function_privilege('anon','public.ff_owner_analytics_rpc(integer,text)','EXECUTE')
     or has_function_privilege('service_role','public.ff_owner_analytics_rpc(integer,text)','EXECUTE')
  then raise exception 'RPC privilege boundary exceeded'; end if;
end;
$check$;

-- Verify the one permissible RPC plus the unchanged four trigger guards.
-- The surrounding runner separately executes the catalog surface attestation.
set local role authenticated;
set local request.jwt.claims = '{"role":"authenticated","sub":"00000000-0000-4000-8000-000000000101","session_id":"00000000-0000-4000-8000-000000000201"}';
do $owner$
declare result jsonb;
begin
  result:=public.ff_owner_analytics_rpc(18,'zenit');
  if result is null or result->>'version'<>'1' then
    raise exception 'owner session denied';
  end if;
  if public.ff_owner_analytics_rpc(99,'') is not null then
    raise exception 'invalid scope accepted';
  end if;
  begin
    perform ff_private.ff_owner_analytics_snapshot(0,'');
    raise exception 'direct inner report accepted';
  exception when insufficient_privilege then null;
  end;
end;
$owner$;

-- Same signed-session shape but different user, forged metadata, absent or
-- mismatched session, anonymous role claim and missing JWT must all deny.
do $denials$
declare claims text;
begin
  foreach claims in array array[
    '{"role":"authenticated","sub":"00000000-0000-4000-8000-000000000102","session_id":"00000000-0000-4000-8000-000000000202","user_metadata":{"provider_id":"131160519"}}',
    '{"role":"authenticated","sub":"00000000-0000-4000-8000-000000000101","session_id":"00000000-0000-4000-8000-000000000202"}',
    '{"role":"authenticated","sub":"00000000-0000-4000-8000-000000000101"}',
    '{"role":"anon","sub":"00000000-0000-4000-8000-000000000101","session_id":"00000000-0000-4000-8000-000000000201"}',
    '{}'
  ] loop
    perform set_config('request.jwt.claims',claims,true);
    begin
      perform public.ff_owner_analytics_rpc(0,'');
      raise exception 'non-owner RPC accepted';
    exception when insufficient_privilege then null;
    end;
  end loop;
end;
$denials$;
reset role;

-- Unlink the real provider identity while the synthetic JWT still exists.
delete from auth.identities where provider='github' and provider_id='131160519';
set local role authenticated;
set local request.jwt.claims = '{"role":"authenticated","sub":"00000000-0000-4000-8000-000000000101","session_id":"00000000-0000-4000-8000-000000000201"}';
do $unlinked$
begin
  begin
    perform public.ff_owner_analytics_rpc(0,'');
    raise exception 'unlinked owner accepted';
  exception when insufficient_privilege then null;
  end;
end;
$unlinked$;
reset role;
insert into auth.identities values ('00000000-0000-4000-8000-000000000101','github','131160519');
update auth.users set banned_until=statement_timestamp()+interval '1 hour' where id='00000000-0000-4000-8000-000000000101';
set local role authenticated;
do $banned$
begin
  begin
    perform public.ff_owner_analytics_rpc(0,'');
    raise exception 'banned owner accepted';
  exception when insufficient_privilege then null;
  end;
end;
$banned$;
reset role;
update auth.users set banned_until=null where id='00000000-0000-4000-8000-000000000101';
delete from auth.sessions where id='00000000-0000-4000-8000-000000000201';
set local role authenticated;
do $revoked$
begin
  begin
    perform public.ff_owner_analytics_rpc(0,'');
    raise exception 'revoked session accepted';
  exception when insufficient_privilege then null;
  end;
end;
$revoked$;
reset role;
insert into auth.sessions values ('00000000-0000-4000-8000-000000000201','00000000-0000-4000-8000-000000000101');
set local role anon;
do $anon$
begin
  begin
    perform public.ff_owner_analytics_rpc(0,'');
    raise exception 'anon RPC accepted';
  exception when insufficient_privilege then null;
  end;
end;
$anon$;
reset role;
set local role service_role;
do $service$
begin
  begin
    perform public.ff_owner_analytics_rpc(0,'');
    raise exception 'service RPC accepted';
  exception when insufficient_privilege then null;
  end;
end;
$service$;
reset role;
