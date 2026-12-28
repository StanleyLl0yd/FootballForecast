-- Disposable PG17 upgrade database base: shares cluster roles with the main
-- CI database; creates schema/auth harness only if this database is isolated.
create schema if not exists extensions;
create extension if not exists pgcrypto with schema extensions;
do $roles$
begin
  if not exists(select 1 from pg_roles where rolname='anon')
  then execute 'create role anon nologin'; end if;
  if not exists(select 1 from pg_roles where rolname='authenticated')
  then execute 'create role authenticated nologin'; end if;
  if not exists(select 1 from pg_roles where rolname='service_role')
  then execute 'create role service_role nologin bypassrls'; end if;
end;
$roles$;
create schema if not exists auth;
create table if not exists auth.users (id uuid primary key);
create or replace function auth.uid() returns uuid language sql stable as $$
  select nullif(current_setting('request.jwt.claim.sub', true), '')::uuid;
$$;
grant usage on schema auth to anon, authenticated;
grant execute on function auth.uid() to anon, authenticated;
