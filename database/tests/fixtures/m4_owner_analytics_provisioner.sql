-- Disposable PG17 only, inside the surrounding rollback transaction.
-- Supabase's postgres is a CREATEROLE schema/table owner, not a superuser.
create role ff_analytics_ci_provisioner nologin noinherit nosuperuser createrole nocreatedb noreplication nobypassrls;
alter schema ff_private owner to ff_analytics_ci_provisioner;
alter table ff_private.ff_m4_candidate_models owner to ff_analytics_ci_provisioner;
alter table ff_private.ff_m4_future_captures owner to ff_analytics_ci_provisioner;
alter table ff_private.ff_m4_time_proofs owner to ff_analytics_ci_provisioner;
alter table ff_private.ff_m4_shadow_entries owner to ff_analytics_ci_provisioner;
alter table ff_private.ff_m4_window_forecasts owner to ff_analytics_ci_provisioner;
alter table ff_private.ff_m4_window_schedule_revisions owner to ff_analytics_ci_provisioner;
alter table ff_private.ff_m4_window_result_revisions owner to ff_analytics_ci_provisioner;
alter table ff_private.ff_m4_preliminary_metrics owner to ff_analytics_ci_provisioner;
alter table ff_private.ff_current_rpl_catalog_observations owner to ff_analytics_ci_provisioner;
alter table ff_private.ff_current_rpl_catalog_supplements owner to ff_analytics_ci_provisioner;
alter table ff_private.ff_m4_round_refresh_checks owner to ff_analytics_ci_provisioner;
alter table ff_private.ff_m4_cold_start_forecasts owner to ff_analytics_ci_provisioner;
alter table ff_private.ff_m4_cold_start_result_revisions owner to ff_analytics_ci_provisioner;
alter table ff_private.ff_m4_current_form_forecasts owner to ff_analytics_ci_provisioner;
alter table ff_private.ff_m4_rpl_rest_context owner to ff_analytics_ci_provisioner;
alter function ff_private.ff_current_rpl_catalog_supplement_projection(jsonb,date)
  owner to ff_analytics_ci_provisioner;
-- Model managed Auth catalog access without granting it to the reader.
alter table auth.users add column is_anonymous boolean not null default false;
alter table auth.users add column banned_until timestamptz;
create table auth.identities (user_id uuid not null references auth.users(id),
  provider text not null, provider_id text not null, unique(provider,provider_id));
create table auth.sessions (id uuid primary key,user_id uuid not null references auth.users(id));
create or replace function auth.uid() returns uuid language sql stable as $uid$
  select coalesce(nullif(current_setting('request.jwt.claim.sub',true),''),
    nullif(current_setting('request.jwt.claims',true),'')::jsonb->>'sub')::uuid;
$uid$;
insert into auth.users(id) values ('00000000-0000-4000-8000-000000000101'),
  ('00000000-0000-4000-8000-000000000102');
insert into auth.identities values ('00000000-0000-4000-8000-000000000101','github','131160519'),
  ('00000000-0000-4000-8000-000000000102','github','999999999');
insert into auth.sessions values ('00000000-0000-4000-8000-000000000201','00000000-0000-4000-8000-000000000101'),
  ('00000000-0000-4000-8000-000000000202','00000000-0000-4000-8000-000000000102');
grant usage on schema auth to ff_analytics_ci_provisioner;
grant select on auth.users,auth.identities,auth.sessions to ff_analytics_ci_provisioner;
grant create on schema public to ff_analytics_ci_provisioner with grant option;
set local role ff_analytics_ci_provisioner;
set local createrole_self_grant = '';
do $managed$
begin
  if current_user <> 'ff_analytics_ci_provisioner' or
     (select rolsuper from pg_roles where rolname=current_user)
     or not (select rolcreaterole from pg_roles where rolname=current_user)
  then raise exception 'managed non-superuser provisioning test not active'; end if;
end;
$managed$;
