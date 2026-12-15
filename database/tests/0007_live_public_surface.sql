-- M0: exact exposed public schema surface. Catalog-only, production-safe.
-- No DDL/DML. Reject every unreviewed relation or routine. The only optional
-- RPC is the explicitly owner-approved authenticated analytics gateway.
-- Complements 0005 grants/RLS and 0006 forecast-integrity fingerprints.
WITH expected_relations(relname) AS (
 VALUES ('ff_access_grants'),('ff_competitions'),('ff_forecast_outcomes'),
 ('ff_forecasts'),('ff_matches'),('ff_seasons'),('ff_source_records'),
 ('ff_sources'),('ff_teams')
), public_relations AS (
 SELECT c.relname, c.relkind::text AS relkind
 FROM pg_class c JOIN pg_namespace n ON n.oid = c.relnamespace
 WHERE n.nspname = 'public'
   AND c.relkind IN ('r','p','v','m','f','S')
), relation_integrity AS (
 SELECT count(*)::integer AS compared,
   count(*) FILTER (WHERE e.relname IS NULL OR a.relname IS NULL
     OR a.relkind IS DISTINCT FROM 'r')::integer AS broken
 FROM expected_relations e FULL OUTER JOIN public_relations a USING(relname)
), expected_functions(proname) AS (
 VALUES ('ff_append_only_guard'),('ff_guard_forecast_insert'),
        ('ff_guard_match_update'),('ff_guard_outcome_insert')
 UNION ALL
 SELECT 'ff_owner_analytics_rpc'
 WHERE EXISTS(select 1 from pg_proc p join pg_namespace n on n.oid=p.pronamespace
   where n.nspname='public' and p.proname='ff_owner_analytics_rpc')
), public_functions AS (
 SELECT p.proname, p.prokind::text AS prokind,
   p.prorettype AS return_oid, p.prosecdef, p.oid,
   p.provolatile, p.proconfig, p.proargnames, p.prosrc,
   pg_get_userbyid(p.proowner) AS owner_name,
   oidvectortypes(p.proargtypes) AS arguments
 FROM pg_proc p JOIN pg_namespace n ON n.oid=p.pronamespace
 WHERE n.nspname='public'
), function_integrity AS (
 SELECT count(*)::integer AS compared,
   count(*) FILTER (WHERE e.proname IS NULL OR a.proname IS NULL
     OR a.prokind IS DISTINCT FROM 'f'
     OR CASE WHEN e.proname='ff_owner_analytics_rpc' THEN
       a.return_oid IS DISTINCT FROM 'pg_catalog.jsonb'::regtype::oid
       OR a.prosecdef IS DISTINCT FROM true
       OR a.provolatile IS DISTINCT FROM 's'
       OR a.proconfig IS DISTINCT FROM array['search_path=""']
       OR a.arguments IS DISTINCT FROM 'integer, text'
       OR a.proargnames IS DISTINCT FROM array['p_round','p_team']
       OR a.owner_name IS DISTINCT FROM 'ff_owner_analytics'
       OR NOT has_function_privilege('authenticated',a.oid,'EXECUTE')
       OR has_function_privilege('authenticated',a.oid,'EXECUTE WITH GRANT OPTION')
       OR has_function_privilege('anon',a.oid,'EXECUTE')
       OR has_function_privilege('service_role',a.oid,'EXECUTE')
       OR (a.prosrc IS DISTINCT FROM $rpc$
begin
  if not exists(select 1 from ff_private.ff_owner_analytics_identity where allowed) then
    raise exception 'Owner analytics access denied' using errcode='42501';
  end if;
  return ff_private.ff_owner_analytics_snapshot(p_round,p_team);
end;
$rpc$
         AND a.prosrc IS DISTINCT FROM $rpc_catalog$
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
$rpc_catalog$
         AND a.prosrc IS DISTINCT FROM $rpc_round_history$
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
$rpc_round_history$
         AND a.prosrc IS DISTINCT FROM $rpc_current_form$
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
$rpc_current_form$
         AND a.prosrc IS DISTINCT FROM $rpc_rest_coverage$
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
$rpc_rest_coverage$
         AND a.prosrc IS DISTINCT FROM $rpc_cold_start_metrics$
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
$rpc_cold_start_metrics$)
     ELSE
       a.return_oid IS DISTINCT FROM 'pg_catalog.trigger'::regtype::oid
       OR a.prosecdef IS DISTINCT FROM false
       OR a.arguments IS DISTINCT FROM ''
     END)::integer AS broken
 FROM expected_functions e FULL OUTER JOIN public_functions a USING(proname)
)
SELECT 1 / CASE WHEN r.compared=9 AND r.broken=0
  AND f.compared IN (4,5) AND f.broken=0 THEN 1 ELSE 0 END
  AS ff_public_surface_attestation_pass,
  r.compared AS relation_count, r.broken AS relation_mismatches,
  f.compared AS function_count, f.broken AS function_mismatches
FROM relation_integrity r CROSS JOIN function_integrity f;
