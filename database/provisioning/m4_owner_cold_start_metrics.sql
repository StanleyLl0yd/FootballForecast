-- Owner-only U4e cold-start paired evaluation; deploy compatible web contract first.
do $preflight$
begin
  if (select count(*) from pg_roles where rolname in
      ('ff_owner_analytics','ff_owner_analytics_definer')
      and not (rolcanlogin or rolbypassrls or rolsuper or rolcreaterole
        or rolcreatedb or rolreplication or rolinherit))<>2
     or has_schema_privilege('ff_owner_analytics','public','CREATE')
     or has_schema_privilege('ff_owner_analytics_definer','ff_private','CREATE')
     or not exists(select 1 from pg_class where
       oid='ff_private.ff_m4_cold_start_forecasts'::regclass
       and relrowsecurity and relforcerowsecurity)
     or (select count(*) from pg_class where oid in (
       'ff_private.ff_m4_cold_start_result_revisions'::regclass,
       'ff_private.ff_m4_window_result_revisions'::regclass)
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
    'current_catalog',ff_private.ff_owner_current_catalog(),
    'round_refreshes',ff_private.ff_owner_round_refreshes(p_round,p_team),
    'cold_start_forecasts',ff_private.ff_owner_cold_start_forecasts(p_round,p_team),
    'current_form_forecasts',ff_private.ff_owner_current_form_forecasts(p_round,p_team),
    'current_form_metrics',ff_private.ff_owner_current_form_metrics(p_round,p_team),
    'rpl_rest_coverage',ff_private.ff_owner_rpl_rest_coverage(p_round,p_team));
end;
$previous$)
  then raise exception 'Cold-start metrics analytics prerequisites not satisfied'; end if;
end;
$preflight$;

-- Only additional scoring and collision-check columns on existing FORCE-RLS
-- relations. No new policies, client grants or provider identity output.
grant select (league_home_win,league_draw,league_away_win)
  on ff_private.ff_m4_cold_start_forecasts to ff_owner_analytics_definer;
grant select (result_day,reported_kickoff_at,matchtv_observed_at,source_match_id)
  on ff_private.ff_m4_cold_start_result_revisions to ff_owner_analytics_definer;
grant select (source_match_id)
  on ff_private.ff_m4_window_result_revisions to ff_owner_analytics_definer;

create function ff_private.ff_owner_cold_start_metrics(p_round integer,p_team text)
returns jsonb language sql stable security definer set search_path='' as $metrics$
select pg_catalog.to_jsonb(v) from (
-- Private SELECT-only paired evaluation of prospective cold-start records.
-- Potential targets are original model-coverage abstentions, not attempts.
-- Latest result revision governs scoring; no strict/champion metrics changed.
with targets as (
  select f.round_number,f.fixture_key,c.id,c.committed_at,c.home_win,c.draw,c.away_win,
         c.league_home_win,c.league_draw,c.league_away_win,
         s.state,s.revision,
         case when s.state='AGREED' and c.committed_at+interval '15 minutes'<=
                (s.result_day::timestamp at time zone 'Europe/Moscow')
              and s.reported_kickoff_at+interval '120 minutes'<=s.matchtv_observed_at
              and not (s.actual_kickoff_attested or s.played_final_attested
                       or s.publication_allowed or s.holdout_2025_26_read)
              and not exists(select 1 from ff_private.ff_m4_window_result_revisions o
                where o.source_match_id is not null and
                  ((o.fixture_key<>c.fixture_key and o.source_match_id=s.source_match_id)
                   or (o.fixture_key=c.fixture_key and o.source_match_id<>s.source_match_id)))
              then case when s.home_goals>s.away_goals then 0
                        when s.home_goals=s.away_goals then 1 else 2 end
         end outcome
  from ff_private.ff_m4_window_forecasts f
  join ff_private.ff_m4_candidate_models m on m.id=f.model_id
  left join ff_private.ff_m4_cold_start_forecasts c on c.original_id=f.id
    and c.fixture_key=f.fixture_key and c.round_number=f.round_number
    and c.model_sha256=m.model_sha256 and c.committed_at>=f.committed_at
    and c.committed_at<=statement_timestamp()
    and not(c.publication_allowed or c.production_approved or c.holdout_2025_26_read)
  left join lateral (
    select s.state,s.revision,s.result_day,s.reported_kickoff_at,s.matchtv_observed_at,
      s.source_match_id,s.home_goals,s.away_goals,s.actual_kickoff_attested,
      s.played_final_attested,s.publication_allowed,s.holdout_2025_26_read
    from ff_private.ff_m4_cold_start_result_revisions s
    where s.cold_start_id=c.id and s.fixture_key=c.fixture_key
      and s.committed_at>=c.committed_at and s.committed_at<=statement_timestamp()
    order by s.revision desc limit 1
  ) s on true
  where f.season='2026/27' and f.revision=1 and f.entry_kind='ABSTAIN'
    and f.abstention_reason='UNKNOWN_MODEL_CLUB_ID'
    and m.model_version='m4-team-poisson-shrink12-shadow-v1'
    and m.model_state='SHADOW_CANDIDATE_UNAPPROVED'
    and (p_round=0 or f.round_number=p_round)
    and (p_team='' or p_team in (f.home_club_key,f.away_club_key))
    and not(f.publication_allowed or f.production_approved or f.holdout_2025_26_read
            or m.public_release_allowed or m.production_approved or m.holdout_2025_26_read)
), scores as (
  select *,
    case when outcome is not null then
      -ln(case outcome when 0 then home_win when 1 then draw else away_win end) end cold_ll,
    case when outcome is not null then
      -ln(case outcome when 0 then league_home_win when 1 then league_draw else league_away_win end) end league_ll,
    case when outcome is not null then ln(3.0::float8) end uniform_ll,
    case when outcome is not null then
      power(home_win-(outcome=0)::int,2)+power(draw-(outcome=1)::int,2)
      +power(away_win-(outcome=2)::int,2) end cold_brier,
    case when outcome is not null then
      power(league_home_win-(outcome=0)::int,2)+power(league_draw-(outcome=1)::int,2)
      +power(league_away_win-(outcome=2)::int,2) end league_brier,
    case when outcome is not null then 2.0::float8/3 end uniform_brier,
    case when outcome is not null then
      power(home_win-(outcome=0)::int,2)+power(home_win+draw-(outcome<2)::int,2) end cold_rps,
    case when outcome is not null then
      power(league_home_win-(outcome=0)::int,2)
      +power(league_home_win+league_draw-(outcome<2)::int,2) end league_rps,
    case when outcome is not null then
      case when outcome=1 then 2.0::float8/9 else 5.0::float8/9 end end uniform_rps
  from targets
)
select case when grouping(round_number)=1 then 'ALL_COLD_START'
            else concat('RPL_2026_27_R',round_number) end scope,
       'PRIVATE_PROSPECTIVE_COLD_START' classification,
       count(*) potential_targets,count(id) captured,count(*)-count(id) not_captured,
       count(outcome) scored,count(id)-count(outcome) not_scored,
       count(id) filter(where state is null) pending,
       count(*) filter(where state='ADVERSE') adverse,
       count(*) filter(where state='UNRESOLVED' or (state='AGREED' and outcome is null)) unresolved,
       count(*) filter(where revision>1) corrected,
       count(id)::float8/nullif(count(*),0) capture_fraction,
       avg(cold_ll) cold_ll,avg(league_ll) league_ll,avg(uniform_ll) uniform_ll,
       avg(cold_brier) cold_brier,avg(league_brier) league_brier,avg(uniform_brier) uniform_brier,
       avg(cold_rps) cold_rps,avg(league_rps) league_rps,avg(uniform_rps) uniform_rps,
       avg(league_ll-cold_ll) league_ll_gain,
       1.96*stddev_samp(league_ll-cold_ll)/nullif(sqrt(count(outcome)::float8),0)
         league_gain_approx_halfwidth,
       avg(uniform_ll-cold_ll) uniform_ll_gain,
       1.96*stddev_samp(uniform_ll-cold_ll)/nullif(sqrt(count(outcome)::float8),0)
         uniform_gain_approx_halfwidth,
       false publication_allowed,false actual_kickoff_attested,false played_final_attested
from scores
group by grouping sets ((round_number),())
order by grouping(round_number),round_number
) v where v.scope='ALL_COLD_START';
$metrics$;
revoke all on function ff_private.ff_owner_cold_start_metrics(integer,text)
  from public,anon,authenticated,service_role;
grant execute on function ff_private.ff_owner_cold_start_metrics(integer,text) to ff_owner_analytics;
grant ff_owner_analytics_definer to current_user with admin false, inherit false, set true granted by current_user;
grant create on schema ff_private to ff_owner_analytics_definer;
alter function ff_private.ff_owner_cold_start_metrics(integer,text) owner to ff_owner_analytics_definer;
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
    'rpl_rest_coverage',ff_private.ff_owner_rpl_rest_coverage(p_round,p_team),
    'cold_start_metrics',ff_private.ff_owner_cold_start_metrics(p_round,p_team));
end;
$rpc$;
$ddl$;
  execute format('set local role %I',provisioner);
  execute format('revoke ff_owner_analytics from %I granted by %I',provisioner,provisioner);
end;
$upgrade$;
revoke create on schema public from ff_owner_analytics;
