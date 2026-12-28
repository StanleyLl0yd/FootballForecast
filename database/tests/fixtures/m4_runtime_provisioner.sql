-- Disposable PG17 only, inside the surrounding rollback transaction.
-- Simulates a minimally privileged non-superuser schema/table owner with
-- CREATEROLE (no login) running the M4 runtime provisioning artifact.
create role ff_m4_ci_runtime_provisioner nologin noinherit nosuperuser createrole
  nocreatedb noreplication nobypassrls;
alter schema ff_private owner to ff_m4_ci_runtime_provisioner;
do $owner$
declare
  obj record;
begin
  for obj in
    select c.relname,c.relkind from pg_catalog.pg_class c
    join pg_catalog.pg_namespace n on n.oid=c.relnamespace
    where n.nspname='ff_private' and c.relkind in ('r','p')
  loop
    execute format('alter table ff_private.%I owner to ff_m4_ci_runtime_provisioner',
      obj.relname);
  end loop;
  for obj in
    select p.oid::regprocedure as signature
    from pg_catalog.pg_proc p
    join pg_catalog.pg_namespace n on n.oid=p.pronamespace
    where n.nspname='ff_private'
  loop
    execute format('alter function %s owner to ff_m4_ci_runtime_provisioner',
      obj.signature);
  end loop;
end;
$owner$;
grant usage on schema ff_private to ff_m4_ci_runtime_provisioner;
set local role ff_m4_ci_runtime_provisioner;
set local createrole_self_grant = '';
do $managed$
begin
  if current_user <> 'ff_m4_ci_runtime_provisioner' or
     (select rolsuper from pg_catalog.pg_roles where rolname=current_user)
     or not (select rolcreaterole from pg_catalog.pg_roles where rolname=current_user)
  then raise exception 'managed non-superuser runtime provisioning test not active'; end if;
end;
$managed$;
