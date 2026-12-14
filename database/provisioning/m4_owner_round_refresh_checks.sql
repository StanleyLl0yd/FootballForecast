-- Atomic owner-only extension after reviewed 0027 and current catalog provisioning.
-- No new public routine, credentials, direct browser table access or writes.
do $preflight$
begin
  if (select count(*) from pg_roles where rolname in
      ('ff_owner_analytics','ff_owner_analytics_definer')
      and not (rolcanlogin or rolbypassrls or rolsuper or rolcreaterole
        or rolcreatedb or rolreplication or rolinherit))<>2
     or has_schema_privilege('ff_owner_analytics','public','CREATE')
     or has_schema_privilege('ff_owner_analytics_definer','ff_private','CREATE')
     or has_schema_privilege('ff_owner_analytics','auth','USAGE')
     or not has_function_privilege('ff_owner_analytics',
       'ff_private.ff_owner_analytics_snapshot(integer,text)','EXECUTE')
     or not has_function_privilege('ff_owner_analytics',
       'ff_private.ff_owner_current_catalog()','EXECUTE')
     or not exists(select 1 from pg_class where
       oid='ff_private.ff_m4_round_refresh_checks'::regclass
       and relrowsecurity and relforcerowsecurity)
     or (select count(*) from pg_class where oid in (
       'ff_private.ff_m4_cold_start_forecasts'::regclass,
       'ff_private.ff_m4_cold_start_result_revisions'::regclass)
       and relrowsecurity and relforcerowsecurity)<>2
     or not exists(select 1 from pg_proc where
       oid='public.ff_owner_analytics_rpc(integer,text)'::regprocedure
       and pg_get_userbyid(proowner)='ff_owner_analytics'
       and prosecdef and provolatile='s' and proconfig=array['search_path=""']
       and prosrc=$previous$
declare snapshot jsonb;
begin
  if not exists(select 1 from ff_private.ff_owner_analytics_identity where allowed) then
    raise exception 'Owner analytics access denied' using errcode='42501';
  end if;
  snapshot:=ff_private.ff_owner_analytics_snapshot(p_round,p_team);
  if snapshot is null then return null; end if;
  return snapshot || pg_catalog.jsonb_build_object(
    'current_catalog',ff_private.ff_owner_current_catalog());
end;
$previous$)
  then raise exception 'Round refresh analytics prerequisites not satisfied'; end if;
end;
$preflight$;

grant select (original_id,fixture_key,round_number,check_day,checked_at,observed_at,
  status,schedule_id,model_sha256,publication_allowed,production_approved,holdout_2025_26_read)
  on ff_private.ff_m4_round_refresh_checks to ff_owner_analytics_definer;
create policy ff_owner_analytics_select on ff_private.ff_m4_round_refresh_checks
  for select to ff_owner_analytics_definer using
    (not (publication_allowed or production_approved or holdout_2025_26_read));

create function ff_private.ff_owner_round_refreshes(p_round integer,p_team text)
returns jsonb language sql stable security definer set search_path='' as $refresh$
select coalesce(pg_catalog.jsonb_agg(pg_catalog.jsonb_build_object(
  'fixture_key',r.fixture_key,'round_number',r.round_number,'check_day',r.check_day,
  'checked_at',r.checked_at,'observed_at',r.observed_at,'status',r.status,
  'corroborated_schedule',r.schedule_id is not null)
  order by r.checked_at desc,r.fixture_key),'[]'::jsonb)
from (
  select c.fixture_key,c.round_number,c.check_day,c.checked_at,c.observed_at,c.status,c.schedule_id
  from ff_private.ff_m4_round_refresh_checks c
  join ff_private.ff_m4_window_forecasts f on f.id=c.original_id and f.fixture_key=c.fixture_key
  join ff_private.ff_m4_candidate_models m on m.id=f.model_id and m.model_sha256=c.model_sha256
  where f.season='2026/27' and f.revision=1
    and m.model_version='m4-team-poisson-shrink12-shadow-v1'
    and m.model_state='SHADOW_CANDIDATE_UNAPPROVED'
    and not (f.publication_allowed or f.production_approved or f.holdout_2025_26_read
      or c.publication_allowed or c.production_approved or c.holdout_2025_26_read
      or m.public_release_allowed or m.production_approved or m.holdout_2025_26_read)
    and (p_round=0 or f.round_number=p_round)
    and (p_team='' or p_team in (f.home_club_key,f.away_club_key))
    and c.checked_at>=f.committed_at and c.checked_at<=statement_timestamp()
  order by c.checked_at desc,c.fixture_key
  limit 1001
) r;
$refresh$;
revoke all on function ff_private.ff_owner_round_refreshes(integer,text)
  from public,anon,authenticated,service_role;
grant execute on function ff_private.ff_owner_round_refreshes(integer,text) to ff_owner_analytics;
-- Separate experimental predictions are not replacements for original abstentions.
grant select (id,original_id,fixture_key,round_number,model_sha256,home_unseen,away_unseen,
  home_win,draw,away_win,observed_at,committed_at,publication_allowed,production_approved,
  holdout_2025_26_read) on ff_private.ff_m4_cold_start_forecasts to ff_owner_analytics_definer;
create policy ff_owner_analytics_select on ff_private.ff_m4_cold_start_forecasts
  for select to ff_owner_analytics_definer using
    (not (publication_allowed or production_approved or holdout_2025_26_read));
grant select (cold_start_id,fixture_key,revision,state,home_goals,away_goals,committed_at,
  actual_kickoff_attested,played_final_attested,publication_allowed,holdout_2025_26_read)
  on ff_private.ff_m4_cold_start_result_revisions to ff_owner_analytics_definer;
create policy ff_owner_analytics_select on ff_private.ff_m4_cold_start_result_revisions
  for select to ff_owner_analytics_definer using
    (not (actual_kickoff_attested or played_final_attested or publication_allowed or holdout_2025_26_read));

create function ff_private.ff_owner_cold_start_forecasts(p_round integer,p_team text)
returns jsonb language sql stable security definer set search_path='' as $cold$
select coalesce(pg_catalog.jsonb_agg(pg_catalog.jsonb_build_object(
  'fixture_key',c.fixture_key,'round_number',c.round_number,
  'home_unseen',c.home_unseen,'away_unseen',c.away_unseen,
  'home_win',c.home_win,'draw',c.draw,'away_win',c.away_win,
  'observed_at',c.observed_at,'committed_at',c.committed_at,
  'result_state',s.state,'result_home_goals',s.home_goals,'result_away_goals',s.away_goals,
  'result_committed_at',s.committed_at) order by c.round_number,c.fixture_key),'[]'::jsonb)
from ff_private.ff_m4_cold_start_forecasts c
join ff_private.ff_m4_window_forecasts f on f.id=c.original_id and f.fixture_key=c.fixture_key
join ff_private.ff_m4_candidate_models m on m.id=f.model_id and m.model_sha256=c.model_sha256
left join lateral (
  select s.state,s.home_goals,s.away_goals,s.committed_at
  from ff_private.ff_m4_cold_start_result_revisions s
  where s.cold_start_id=c.id and s.fixture_key=c.fixture_key
    and not (s.actual_kickoff_attested or s.played_final_attested
             or s.publication_allowed or s.holdout_2025_26_read)
    and s.committed_at>=c.committed_at and s.committed_at<=statement_timestamp()
  order by s.revision desc limit 1
) s on true
where f.season='2026/27' and f.revision=1 and f.entry_kind='ABSTAIN'
  and f.abstention_reason='UNKNOWN_MODEL_CLUB_ID' and f.round_number=c.round_number
  and m.model_version='m4-team-poisson-shrink12-shadow-v1'
  and m.model_state='SHADOW_CANDIDATE_UNAPPROVED'
  and not (f.publication_allowed or f.production_approved or f.holdout_2025_26_read
    or c.publication_allowed or c.production_approved or c.holdout_2025_26_read
    or m.public_release_allowed or m.production_approved or m.holdout_2025_26_read)
  and c.committed_at>=f.committed_at and c.committed_at<=statement_timestamp()
  and (p_round=0 or f.round_number=p_round)
  and (p_team='' or p_team in (f.home_club_key,f.away_club_key));
$cold$;
revoke all on function ff_private.ff_owner_cold_start_forecasts(integer,text)
  from public,anon,authenticated,service_role;
grant execute on function ff_private.ff_owner_cold_start_forecasts(integer,text) to ff_owner_analytics;

grant ff_owner_analytics_definer to current_user with admin false, inherit false, set true granted by current_user;
grant create on schema ff_private to ff_owner_analytics_definer;
alter function ff_private.ff_owner_round_refreshes(integer,text) owner to ff_owner_analytics_definer;
alter function ff_private.ff_owner_cold_start_forecasts(integer,text) owner to ff_owner_analytics_definer;
revoke create on schema ff_private from ff_owner_analytics_definer;
revoke ff_owner_analytics_definer from current_user granted by current_user;

grant create on schema public to ff_owner_analytics;
do $upgrade$
declare provisioner text:=current_user;
begin
  execute format('grant ff_owner_analytics to %I with admin false, inherit false, set true granted by %I',
    provisioner,provisioner);
  execute 'set local role ff_owner_analytics';
  execute $ddl$
create or replace function public.ff_owner_analytics_rpc(p_round integer,p_team text)
returns jsonb language plpgsql stable security definer set search_path='' as $rpc$
declare snapshot jsonb;
begin
  if not exists(select 1 from ff_private.ff_owner_analytics_identity where allowed) then
    raise exception 'Owner analytics access denied' using errcode='42501';
  end if;
  snapshot:=ff_private.ff_owner_analytics_snapshot(p_round,p_team);
  if snapshot is null then return null; end if;
  return snapshot || pg_catalog.jsonb_build_object(
    'current_catalog',ff_private.ff_owner_current_catalog(),
    'round_refreshes',ff_private.ff_owner_round_refreshes(p_round,p_team),
    'cold_start_forecasts',ff_private.ff_owner_cold_start_forecasts(p_round,p_team));
end;
$rpc$;
$ddl$;
  execute format('set local role %I',provisioner);
  execute format('revoke ff_owner_analytics from %I granted by %I',provisioner,provisioner);
end;
$upgrade$;
revoke create on schema public from ff_owner_analytics;
