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
