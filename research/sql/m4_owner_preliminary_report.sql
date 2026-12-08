-- Owner-only SELECT; preliminary provider agreement, never strict A6.
-- Refuse an ambiguous ordinary cohort rather than double-count its matches.
WITH stored AS (
  SELECT * FROM ff_private.ff_m4_preliminary_metrics
  WHERE classification='PRIVATE_PRELIMINARY_PROVIDER_AGREEMENT_UNVERIFIED'
    AND model_sha256='b3eeb4cf950c38507572c6c6b4e3db7f133cf7cc2ee0593b2d940c66394b0a0c'
    AND NOT (played_final_attested OR kdk_clearance_attested OR settlement_authorized
             OR model_approved OR publication_authorized OR holdout_2025_26_read)
), report AS (
  SELECT cohort, count(*) AS stored_cohorts,
         sum(tracked_fixtures) AS tracked_fixtures,
         sum(forecasts) AS forecasts, sum(abstentions) AS abstentions,
         sum(preliminary_scored) AS preliminary_scored,
         sum(excluded_forecasts) AS excluded_forecasts,
         sum(mean_log_loss*preliminary_scored)/sum(preliminary_scored) AS mean_log_loss,
         sum(mean_brier*preliminary_scored)/sum(preliminary_scored) AS mean_brier,
         sum(mean_rps*preliminary_scored)/sum(preliminary_scored) AS mean_rps,
         sum(prior_log_loss*preliminary_scored)/sum(preliminary_scored) AS prior_log_loss,
         sum(prior_brier*preliminary_scored)/sum(preliminary_scored) AS prior_brier,
         sum(prior_rps*preliminary_scored)/sum(preliminary_scored) AS prior_rps,
         CASE WHEN grouping(cohort)=0 THEN min(github_run_id) END AS github_run_id,
         CASE WHEN grouping(cohort)=0 THEN min(github_run_attempt) END AS github_run_attempt,
         CASE WHEN grouping(cohort)=0 THEN min(code_sha) END AS code_sha,
         max(recorded_at) AS latest_recorded_at
  FROM stored
  WHERE NOT EXISTS (SELECT 1 FROM stored GROUP BY cohort HAVING count(*)<>1)
  GROUP BY GROUPING SETS ((cohort),())
  HAVING count(*)>0 AND (grouping(cohort)=0 OR count(*)>1)
)
SELECT coalesce(cohort,'ALL_STORED_COHORTS') AS scope,
       'PRIVATE_PRELIMINARY_PROVIDER_AGREEMENT_UNVERIFIED' AS classification,
       stored_cohorts,tracked_fixtures,forecasts,abstentions,
       preliminary_scored,excluded_forecasts,
       forecasts::double precision/tracked_fixtures AS forecast_coverage,
       preliminary_scored::double precision/forecasts AS evaluated_forecast_fraction,
       mean_log_loss,mean_brier,mean_rps,prior_log_loss,prior_brier,prior_rps,
       mean_log_loss-prior_log_loss AS log_loss_delta,
       mean_brier-prior_brier AS brier_delta,mean_rps-prior_rps AS rps_delta,
       github_run_id,github_run_attempt,code_sha,latest_recorded_at
FROM report ORDER BY cohort NULLS LAST;
