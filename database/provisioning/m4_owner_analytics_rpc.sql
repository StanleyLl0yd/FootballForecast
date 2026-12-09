-- Owner-approved, separately applied provisioning; existing NOLOGIN roles and
-- FORCE-RLS snapshot are prerequisites. Run atomically as the reviewed
-- managed provisioner. No password, secret, public tables or auth-schema grant.
do $preflight$
begin
  if (select count(*) from pg_roles where rolname in
      ('ff_owner_analytics','ff_owner_analytics_definer')
      and not (rolcanlogin or rolbypassrls or rolsuper or rolcreaterole
        or rolcreatedb or rolreplication or rolinherit)) <> 2
     or has_schema_privilege('ff_owner_analytics','public','CREATE')
     or has_schema_privilege('ff_owner_analytics','auth','USAGE')
     or not has_function_privilege('ff_owner_analytics','auth.uid()','EXECUTE')
     or not has_function_privilege('ff_owner_analytics',
       'ff_private.ff_owner_analytics_snapshot(integer,text)','EXECUTE')
     or (select count(*) from auth.identities
       where provider='github' and provider_id='131160519') <> 1
  then raise exception 'Owner analytics RPC prerequisites not satisfied'; end if;
end;
$preflight$;

-- The view owner already has trusted Auth catalog access. The reader receives
-- only a boolean filtered by the current verified PostgREST JWT/session.
-- No user UUID, identity row, email, token or auth table is granted to it.
create view ff_private.ff_owner_analytics_identity
  with (security_barrier=true, security_invoker=false) as
select true as allowed
from auth.identities i
join auth.users u on u.id=i.user_id
join auth.sessions s on s.user_id=u.id
where i.provider='github' and i.provider_id='131160519'
  and u.id=auth.uid()
  and u.id::text=(nullif(current_setting('request.jwt.claims',true),'')::jsonb->>'sub')
  and s.id::text=(nullif(current_setting('request.jwt.claims',true),'')::jsonb->>'session_id')
  and (nullif(current_setting('request.jwt.claims',true),'')::jsonb->>'role')='authenticated'
  and u.is_anonymous is false
  and (u.banned_until is null or u.banned_until<=statement_timestamp());
revoke all on ff_private.ff_owner_analytics_identity from public,anon,authenticated,service_role;
grant select on ff_private.ff_owner_analytics_identity to ff_owner_analytics;

-- SECURITY DEFINER executes as the existing restricted NOLOGIN reader, not
-- as postgres. The inner snapshot has its separate FORCE-RLS definer.
-- Authorization runs before the report; no client-supplied identity argument.
create function public.ff_owner_analytics_rpc(p_round integer,p_team text)
returns jsonb language plpgsql stable security definer set search_path='' as $rpc$
begin
  if not exists(select 1 from ff_private.ff_owner_analytics_identity where allowed) then
    raise exception 'Owner analytics access denied' using errcode='42501';
  end if;
  return ff_private.ff_owner_analytics_snapshot(p_round,p_team);
end;
$rpc$;
revoke all on function public.ff_owner_analytics_rpc(integer,text) from public,anon,authenticated,service_role;
grant execute on function public.ff_owner_analytics_rpc(integer,text) to authenticated;
grant ff_owner_analytics to current_user with admin false, inherit false, set true granted by current_user;
grant create on schema public to ff_owner_analytics;
alter function public.ff_owner_analytics_rpc(integer,text) owner to ff_owner_analytics;
revoke create on schema public from ff_owner_analytics;
revoke ff_owner_analytics from current_user granted by current_user;
