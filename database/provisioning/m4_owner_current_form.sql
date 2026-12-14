-- Add read-only D2 history and matched evaluation after the U4a upgrade.
-- The web contract is deployed first. Existing owner identity remains mandatory.
do $preflight$
begin
  if (select count(*) from pg_roles where rolname in
      ('ff_owner_analytics','ff_owner_analytics_definer')
      and not (rolcanlogin or rolbypassrls or rolsuper or rolcreaterole
        or rolcreatedb or rolreplication or rolinherit))<>2
     or has_schema_privilege('ff_owner_analytics','public','CREATE')
     or has_schema_privilege('ff_owner_analytics_definer','ff_private','CREATE')
     or not exists(select 1 from pg_class where
       oid='ff_private.ff_m4_current_form_forecasts'::regclass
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
    'cold_start_forecasts',ff_private.ff_owner_cold_start_forecasts(p_round,p_team));
end;
$previous$)
  then raise exception 'Current form analytics prerequisites not satisfied'; end if;
end;
$preflight$;

grant select (id,original_id,fixture_key,revision,model_sha256,method,source_cut_at,
  home_win,draw,away_win,expected_home,expected_away,committed_at,
  publication_allowed,production_approved,holdout_2025_26_read)
  on ff_private.ff_m4_current_form_forecasts to ff_owner_analytics_definer;
create policy ff_owner_analytics_select on ff_private.ff_m4_current_form_forecasts
  for select to ff_owner_analytics_definer using
    (not (publication_allowed or production_approved or holdout_2025_26_read));

create function ff_private.ff_owner_current_form_forecasts(p_round integer,p_team text)
returns jsonb language sql stable security definer set search_path='' as $history$
select coalesce(pg_catalog.jsonb_agg(pg_catalog.to_jsonb(v) order by v.committed_at desc,
  v.fixture_key,v.revision desc),'[]'::jsonb)
from (
  select c.fixture_key,c.revision,c.home_win,c.draw,c.away_win,
         c.expected_home,c.expected_away,c.source_cut_at,c.committed_at
  from ff_private.ff_m4_current_form_forecasts c
  join ff_private.ff_m4_window_forecasts f on f.id=c.original_id and f.fixture_key=c.fixture_key
  join ff_private.ff_m4_candidate_models m on m.id=f.model_id and m.model_sha256=c.model_sha256
  where f.season='2026/27' and f.revision=1 and f.entry_kind='FORECAST'
    and m.model_version='m4-team-poisson-shrink12-shadow-v1'
    and m.model_state='SHADOW_CANDIDATE_UNAPPROVED'
    and c.method='m4-current-venue-form-shrink12-v1'
    and not (f.publication_allowed or f.production_approved or f.holdout_2025_26_read
      or c.publication_allowed or c.production_approved or c.holdout_2025_26_read
      or m.public_release_allowed or m.production_approved or m.holdout_2025_26_read)
    and (p_round=0 or f.round_number=p_round)
    and (p_team='' or p_team in (f.home_club_key,f.away_club_key))
    and c.committed_at>=f.committed_at and c.committed_at<=statement_timestamp()
  order by c.committed_at desc,c.fixture_key,c.revision desc limit 1001
) v;
$history$;

create function ff_private.ff_owner_current_form_metrics(p_round integer,p_team text)
returns jsonb language sql stable security definer set search_path='' as $metrics$
-- Same scoring query as research/sql/m4_owner_current_form_evaluation.sql,
-- with explicit columns for the existing restricted reader, scoped before scoring.
select coalesce(pg_catalog.jsonb_agg(pg_catalog.to_jsonb(v) order by v.stage),'[]'::jsonb)
from (-- Paired prospective form evaluation, private SELECT-only.
-- Compare first and latest form versions separately with the original
-- frozen forecast on exactly the eligible scored fixtures in each group.
with stages(stage) as (values ('FIRST'),('LATEST')),
targets as (
  select stages.stage,f.round_number,f.id,f.home_win,f.draw,f.away_win,
         c.id as form_id,c.revision,c.home_win as form_h,c.draw as form_d,c.away_win as form_a,
         s.state,s.revision as result_revision,
         case when c.id is not null and s.state='AGREED'
           and c.committed_at+interval '15 minutes'<=(s.result_day::timestamp at time zone 'Europe/Moscow')
           and f.committed_at+interval '15 minutes'<=(s.result_day::timestamp at time zone 'Europe/Moscow')
           and s.reported_kickoff_at+interval '120 minutes'<=s.matchtv_observed_at
           and not (s.actual_kickoff_attested or s.played_final_attested
                    or s.publication_allowed or s.holdout_2025_26_read)
           then case when s.home_goals>s.away_goals then 0
                     when s.home_goals=s.away_goals then 1 else 2 end
         end outcome
  from ff_private.ff_m4_window_forecasts f
  join ff_private.ff_m4_candidate_models m on m.id=f.model_id
  cross join stages
  left join lateral (
    select c.id,c.revision,c.home_win,c.draw,c.away_win,c.committed_at
    from ff_private.ff_m4_current_form_forecasts c
    where c.original_id=f.id and c.fixture_key=f.fixture_key
      and c.model_sha256=m.model_sha256 and c.method='m4-current-venue-form-shrink12-v1'
      and not (c.publication_allowed or c.production_approved or c.holdout_2025_26_read)
    order by case when stages.stage='FIRST' then c.revision else -c.revision end
    limit 1
  ) c on true
  left join lateral (
    select s.state,s.revision,s.result_day,s.reported_kickoff_at,s.matchtv_observed_at,
           s.actual_kickoff_attested,s.played_final_attested,s.publication_allowed,
           s.holdout_2025_26_read,s.home_goals,s.away_goals
    from ff_private.ff_m4_window_result_revisions s
    where s.window_forecast_id=f.id and s.fixture_key=f.fixture_key
    order by s.revision desc limit 1
  ) s on true
  where f.season='2026/27' and f.revision=1 and f.entry_kind='FORECAST'
    and m.model_version='m4-team-poisson-shrink12-shadow-v1'
    and (p_round=0 or f.round_number=p_round)
    and (p_team='' or p_team in (f.home_club_key,f.away_club_key))
    and not (f.publication_allowed or f.production_approved or f.holdout_2025_26_read
      or m.public_release_allowed or m.production_approved or m.holdout_2025_26_read)
), scores as (
  select *,
    case when outcome is not null then
      -ln(greatest(case outcome when 0 then home_win when 1 then draw else away_win end,1e-15)) end base_ll,
    case when outcome is not null then
      -ln(greatest(case outcome when 0 then form_h when 1 then form_d else form_a end,1e-15)) end form_ll,
    case when outcome is not null then
      power(home_win-(outcome=0)::int,2)+power(draw-(outcome=1)::int,2)
      +power(away_win-(outcome=2)::int,2) end base_brier,
    case when outcome is not null then
      power(form_h-(outcome=0)::int,2)+power(form_d-(outcome=1)::int,2)
      +power(form_a-(outcome=2)::int,2) end form_brier,
    case when outcome is not null then
      power(home_win-(outcome=0)::int,2)+power(home_win+draw-(outcome<2)::int,2) end base_rps,
    case when outcome is not null then
      power(form_h-(outcome=0)::int,2)+power(form_h+form_d-(outcome<2)::int,2) end form_rps
  from targets
)
select stage,case when grouping(round_number)=1 then 'ALL_CURRENT_FORM'
       else concat('RPL_2026_27_R',round_number) end as scope,
       count(*) as potential_targets,count(form_id) as captured,count(outcome) as scored,
       count(*)-count(form_id) as not_captured,
       count(*) filter(where form_id is not null and state is null) as pending,
       count(*) filter(where form_id is not null and state='ADVERSE') as adverse,
       count(*) filter(where form_id is not null and
         (state='UNRESOLVED' or (state='AGREED' and outcome is null))) as unresolved,
       count(*) filter(where form_id is not null and result_revision>1) as corrected,
       avg(base_ll) as baseline_ll,avg(form_ll) as challenger_ll,
       avg(base_ll-form_ll) as paired_ll_gain,
       1.96*stddev_samp(base_ll-form_ll)/sqrt(nullif(count(outcome),0)) as paired_gain_approx_95pct_halfwidth,
       avg(base_brier) as baseline_brier,avg(form_brier) as challenger_brier,
       avg(base_rps) as baseline_rps,avg(form_rps) as challenger_rps,
       false as publication_allowed,false as played_final_attested
from scores
group by grouping sets ((stage,round_number),(stage))
order by stage,grouping(round_number),round_number
) v where v.scope='ALL_CURRENT_FORM';
$metrics$;

revoke all on function ff_private.ff_owner_current_form_forecasts(integer,text),
  ff_private.ff_owner_current_form_metrics(integer,text) from public,anon,authenticated,service_role;
grant execute on function ff_private.ff_owner_current_form_forecasts(integer,text),
  ff_private.ff_owner_current_form_metrics(integer,text) to ff_owner_analytics;
grant ff_owner_analytics_definer to current_user with admin false, inherit false, set true granted by current_user;
grant create on schema ff_private to ff_owner_analytics_definer;
alter function ff_private.ff_owner_current_form_forecasts(integer,text) owner to ff_owner_analytics_definer;
alter function ff_private.ff_owner_current_form_metrics(integer,text) owner to ff_owner_analytics_definer;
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
    'current_form_metrics',ff_private.ff_owner_current_form_metrics(p_round,p_team));
end;
$rpc$;
$ddl$;
  execute format('set local role %I',provisioner);
  execute format('revoke ff_owner_analytics from %I granted by %I',provisioner,provisioner);
end;
$upgrade$;
revoke create on schema public from ff_owner_analytics;
