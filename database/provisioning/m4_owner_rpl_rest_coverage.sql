-- Owner-only D3a coverage extension; deploy compatible web contract first.
do $preflight$
begin
  if (select count(*) from pg_roles where rolname in
      ('ff_owner_analytics','ff_owner_analytics_definer')
      and not (rolcanlogin or rolbypassrls or rolsuper or rolcreaterole
        or rolcreatedb or rolreplication or rolinherit))<>2
     or has_schema_privilege('ff_owner_analytics','public','CREATE')
     or has_schema_privilege('ff_owner_analytics_definer','ff_private','CREATE')
     or not exists(select 1 from pg_class where
       oid='ff_private.ff_m4_rpl_rest_context'::regclass
       and relrowsecurity and relforcerowsecurity)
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
    'current_catalog',ff_private.ff_owner_current_catalog(),
    'round_refreshes',ff_private.ff_owner_round_refreshes(p_round,p_team),
    'cold_start_forecasts',ff_private.ff_owner_cold_start_forecasts(p_round,p_team),
    'current_form_forecasts',ff_private.ff_owner_current_form_forecasts(p_round,p_team),
    'current_form_metrics',ff_private.ff_owner_current_form_metrics(p_round,p_team));
end;
$previous$)
  then raise exception 'RPL rest coverage analytics prerequisites not satisfied'; end if;
end;
$preflight$;

grant select (id) on ff_private.ff_m4_round_refresh_checks to ff_owner_analytics_definer;
grant select (refresh_id,method,home_previous_day,away_previous_day,committed_at,
  publication_allowed,production_approved,holdout_2025_26_read)
  on ff_private.ff_m4_rpl_rest_context to ff_owner_analytics_definer;
create policy ff_owner_analytics_select on ff_private.ff_m4_rpl_rest_context
  for select to ff_owner_analytics_definer using
    (not (publication_allowed or production_approved or holdout_2025_26_read));

create function ff_private.ff_owner_rpl_rest_coverage(p_round integer,p_team text)
returns jsonb language sql stable security definer set search_path='' as $coverage$
select pg_catalog.jsonb_agg(pg_catalog.to_jsonb(v) order by v.stage)
from (
-- Owner-only feature availability, not forecast accuracy.
-- All unchanged original rechecks, including those before D3a activation.
-- FIRST/LATEST select by the actual D1 clock, not feature availability.
with stages(stage) as (values ('ALL_RECHECKS'),('FIRST_RECHECK'),('LATEST_RECHECK')),
checks as (
  select r.id,r.original_id,r.round_number,r.checked_at,
    c.refresh_id as captured,c.home_previous_day,c.away_previous_day,
    row_number() over(partition by r.original_id order by r.checked_at,r.id) as first_rank,
    row_number() over(partition by r.original_id order by r.checked_at desc,r.id desc) as latest_rank
  from ff_private.ff_m4_round_refresh_checks r
  join ff_private.ff_m4_window_forecasts f on f.id=r.original_id
  join ff_private.ff_m4_candidate_models m on m.id=f.model_id
  left join ff_private.ff_m4_rpl_rest_context c on c.refresh_id=r.id
    and c.committed_at>=r.checked_at and c.committed_at<=statement_timestamp()
    and c.method='m4-rpl-calendar-separation-v1'
    and not (c.publication_allowed or c.production_approved or c.holdout_2025_26_read)
  where f.season='2026/27' and f.revision=1 and f.entry_kind='FORECAST'
    and (p_round=0 or f.round_number=p_round)
    and (p_team='' or p_team in (f.home_club_key,f.away_club_key))
    and r.checked_at>=f.committed_at and r.checked_at<=statement_timestamp()
    and r.status='UNCHANGED_FORECAST' and r.fixture_key=f.fixture_key
    and r.model_sha256=m.model_sha256
    and m.model_version='m4-team-poisson-shrink12-shadow-v1'
    and m.model_state='SHADOW_CANDIDATE_UNAPPROVED'
    and not (f.publication_allowed or f.production_approved or f.holdout_2025_26_read
      or r.publication_allowed or r.production_approved or r.holdout_2025_26_read
      or m.public_release_allowed or m.production_approved or m.holdout_2025_26_read)
)
select stages.stage,count(c.id) as rechecks,count(distinct c.original_id) as distinct_fixtures,
  count(c.captured) as captured,count(c.id)-count(c.captured) as not_captured,
  count(*) filter(where c.captured is not null and c.home_previous_day is not null) as known_home,
  count(*) filter(where c.captured is not null and c.away_previous_day is not null) as known_away,
  count(*) filter(where c.captured is not null and c.home_previous_day is not null
    and c.away_previous_day is not null) as both_known,
  count(*) filter(where c.captured is not null and
    (c.home_previous_day is null)<>(c.away_previous_day is null)) as one_known,
  count(*) filter(where c.captured is not null and c.home_previous_day is null
    and c.away_previous_day is null) as neither_known,
  false as publication_allowed
from stages
left join checks c on stages.stage='ALL_RECHECKS'
  or (stages.stage='FIRST_RECHECK' and c.first_rank=1)
  or (stages.stage='LATEST_RECHECK' and c.latest_rank=1)
group by stages.stage
order by stages.stage
) v;
$coverage$;
revoke all on function ff_private.ff_owner_rpl_rest_coverage(integer,text)
  from public,anon,authenticated,service_role;
grant execute on function ff_private.ff_owner_rpl_rest_coverage(integer,text) to ff_owner_analytics;
grant ff_owner_analytics_definer to current_user with admin false, inherit false, set true granted by current_user;
grant create on schema ff_private to ff_owner_analytics_definer;
alter function ff_private.ff_owner_rpl_rest_coverage(integer,text) owner to ff_owner_analytics_definer;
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
    'cold_start_forecasts',ff_private.ff_owner_cold_start_forecasts(p_round,p_team),
    'current_form_forecasts',ff_private.ff_owner_current_form_forecasts(p_round,p_team),
    'current_form_metrics',ff_private.ff_owner_current_form_metrics(p_round,p_team),
    'rpl_rest_coverage',ff_private.ff_owner_rpl_rest_coverage(p_round,p_team));
end;
$rpc$;
$ddl$;
  execute format('set local role %I',provisioner);
  execute format('revoke ff_owner_analytics from %I granted by %I',provisioner,provisioner);
end;
$upgrade$;
revoke create on schema public from ff_owner_analytics;
