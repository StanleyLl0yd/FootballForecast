-- D3b exploratory own-team short calendar-gap effect, read only.
-- Preregistered #304 comment 7698702385. No strict historical as-of claim.
-- Reuse only the seven frozen development snapshots/exclusions.
WITH seasons(season,season_order) AS (
 VALUES ('2018/19',0),('2019/20',1),('2020/21',2),('2021/22',3),
 ('2022/23',4),('2023/24',5),('2024/25',6)
), exclusions(season,day,hg,ag,reason) AS (
 VALUES
 ('2019/20','2020-06-27'::date,0,3,'technical'),
 ('2019/20','2020-07-01'::date,0,3,'technical'),
 ('2019/20','2020-07-16'::date,3,0,'technical'),
 ('2019/20','2020-07-22'::date,3,0,'technical'),
 ('2020/21','2020-09-13'::date,0,3,'technical'),
 ('2020/21','2020-09-19'::date,3,0,'technical'),
 ('2022/23','2023-03-19'::date,0,3,'revised_official')
), raw AS (
 SELECT y.season,y.season_order,m.source_match_id,m.home_team_id,
 m.away_team_id,m.kickoff_at,m.home_goals::int hg,m.away_goals::int ag,m.status
 FROM seasons y JOIN ff_private.ff_rpl_history_snapshots s ON s.season=y.season
 JOIN ff_private.ff_rpl_history_matches m ON m.snapshot_id=s.id
 WHERE s.source_name='OpenFoot Starter' AND NOT (s.model_training_approved OR s.holdout_read)
), tagged AS (
 SELECT r.*,e.reason FROM raw r LEFT JOIN exclusions e
 ON r.season=e.season AND (r.kickoff_at AT TIME ZONE 'UTC')::date=e.day
 AND r.hg=e.hg AND r.ag=e.ag
), appearances AS (
 SELECT season,source_match_id,home_team_id club,
 (kickoff_at AT TIME ZONE 'Europe/Moscow')::date AS match_day,reason FROM tagged
 UNION ALL
 SELECT season,source_match_id,away_team_id,
 (kickoff_at AT TIME ZONE 'Europe/Moscow')::date,reason FROM tagged
), previous_days AS (
 SELECT season,source_match_id,club,
 match_day-lag(match_day) OVER history gap,
 count(*) FILTER(WHERE reason IS NOT NULL) OVER (
   PARTITION BY season,club ORDER BY match_day,source_match_id
   ROWS BETWEEN UNBOUNDED PRECEDING AND 1 PRECEDING) prior_excluded
 FROM appearances
 WINDOW history AS (PARTITION BY season,club ORDER BY match_day,source_match_id)
), season_check AS (
 SELECT season,min(kickoff_at) first_kickoff,max(kickoff_at) last_kickoff,
 count(*) n,count(DISTINCT home_team_id) h,
 count(DISTINCT away_team_id) a,
 count(DISTINCT (home_team_id,away_team_id)) pairs,
 count(DISTINCT source_match_id) ids,
 count(*) FILTER (WHERE status IS DISTINCT FROM 'finished' OR kickoff_at IS NULL
 OR source_match_id IS NULL OR home_team_id IS NULL OR away_team_id IS NULL
 OR home_team_id=away_team_id OR hg IS NULL OR ag IS NULL OR hg<0 OR ag<0 OR hg>20 OR ag>20
 OR kickoff_at < make_timestamptz(left(season,4)::int,7,1,0,0,0,'UTC')
 OR kickoff_at >= make_timestamptz(left(season,4)::int+1,
   CASE WHEN season='2019/20' THEN 8 ELSE 7 END,1,0,0,0,'UTC')) invalid FROM raw GROUP BY season
), gate AS (
 SELECT count(*)=7 AND min(n)=240 AND max(n)=240
 AND min(h)=16 AND max(h)=16 AND min(a)=16 AND max(a)=16
 AND min(pairs)=240 AND max(pairs)=240 AND min(ids)=240 AND max(ids)=240 AND sum(invalid)=0
 AND NOT EXISTS (SELECT 1 FROM season_check earlier JOIN season_check later
   ON earlier.season<later.season WHERE earlier.last_kickoff>=later.first_kickoff)
 AND NOT EXISTS (SELECT 1 FROM appearances GROUP BY season,club,match_day HAVING count(*)>1)
 AND NOT EXISTS (SELECT 1 FROM appearances GROUP BY season,club HAVING count(*)<>30)
 AND NOT EXISTS (SELECT 1 FROM raw GROUP BY season,home_team_id HAVING count(*)<>15)
 AND NOT EXISTS (SELECT 1 FROM raw GROUP BY season,away_team_id HAVING count(*)<>15)
 AND (SELECT count(*)=7 FROM tagged WHERE reason IS NOT NULL)
 AND (SELECT count(DISTINCT (season,(kickoff_at AT TIME ZONE 'UTC')::date,hg,ag))=7
      FROM tagged WHERE reason IS NOT NULL) AS ok FROM season_check
), eligible AS (
 SELECT *,CASE WHEN hg>ag THEN 0 WHEN hg=ag THEN 1 ELSE 2 END label
 FROM tagged WHERE reason IS NULL
), fold AS (
 SELECT season,season_order FROM seasons WHERE season_order>=1
), training AS (
 SELECT f.season_order fold,e.* FROM fold f
 JOIN eligible e ON e.season_order<f.season_order
), totals AS (
 SELECT fold,count(*) n,sum(hg)::float8 home_goals,
 sum(ag)::float8 away_goals FROM training GROUP BY fold
), league AS (
 SELECT fold,n,(home_goals+20*1.35)/(n+20) mu_h,
 (away_goals+20*1.05)/(n+20) mu_a FROM totals
), home AS (
 SELECT fold,home_team_id team,count(*) n,
 sum(hg)::float8 scored,sum(ag)::float8 conceded
 FROM training GROUP BY fold,home_team_id
), away AS (
 SELECT fold,away_team_id team,count(*) n,
 sum(ag)::float8 scored,sum(hg)::float8 conceded
 FROM training GROUP BY fold,away_team_id
), champion_rates AS (
 SELECT f.season validation_season,f.season_order,e.source_match_id,e.label,e.hg,e.ag,
 (h.team IS NULL OR a.team IS NULL) unseen,
 CASE WHEN hp.prior_excluded=0 AND hp.gap>0 THEN hp.gap END home_gap,
 CASE WHEN ap.prior_excluded=0 AND ap.gap>0 THEN ap.gap END away_gap,
 least(6.0,greatest(0.05,
 ((coalesce(h.scored,0)+12*l.mu_h)/(coalesce(h.n,0)+12)) *
 ((coalesce(a.conceded,0)+12*l.mu_h)/(coalesce(a.n,0)+12)) / l.mu_h)) lambda_h,
 least(6.0,greatest(0.05,
 ((coalesce(a.scored,0)+12*l.mu_a)/(coalesce(a.n,0)+12)) *
 ((coalesce(h.conceded,0)+12*l.mu_a)/(coalesce(h.n,0)+12)) / l.mu_a)) lambda_a
 FROM fold f JOIN eligible e ON e.season_order=f.season_order
 JOIN league l ON l.fold=f.season_order
 LEFT JOIN home h ON h.fold=f.season_order AND h.team=e.home_team_id
 LEFT JOIN away a ON a.fold=f.season_order AND a.team=e.away_team_id
 JOIN previous_days hp ON hp.season=e.season AND hp.source_match_id=e.source_match_id
 AND hp.club=e.home_team_id
 JOIN previous_days ap ON ap.season=e.season AND ap.source_match_id=e.source_match_id
 AND ap.club=e.away_team_id
), known AS (
 SELECT *,home_gap BETWEEN 1 AND 3 short_h,away_gap BETWEEN 1 AND 3 short_a
 FROM champion_rates WHERE NOT unseen AND home_gap IS NOT NULL AND away_gap IS NOT NULL
), fit AS (
 -- Prior residuals use each earlier season's own prior-season fixed rates.
 SELECT f.season_order,
 count(*) FILTER(WHERE k.short_h)+count(*) FILTER(WHERE k.short_a) train_short_n,
 (20+coalesce(sum(CASE WHEN k.short_h THEN k.hg ELSE 0 END
                  +CASE WHEN k.short_a THEN k.ag ELSE 0 END),0)) /
 (20+coalesce(sum(CASE WHEN k.short_h THEN k.lambda_h ELSE 0 END
                  +CASE WHEN k.short_a THEN k.lambda_a ELSE 0 END),0)) factor
 FROM fold f LEFT JOIN known k ON k.season_order<f.season_order
 WHERE f.season_order>=2 GROUP BY f.season_order
), rates AS (
 SELECT k.validation_season,k.source_match_id,k.label,k.short_h OR k.short_a exposed,
 'baseline'::text variant,k.lambda_h,k.lambda_a FROM known k WHERE k.season_order>=2
 UNION ALL
 SELECT k.validation_season,k.source_match_id,k.label,k.short_h OR k.short_a,
 'calendar_gap'::text,
 least(6.0,greatest(0.05,k.lambda_h*CASE WHEN k.short_h THEN f.factor ELSE 1 END)),
 least(6.0,greatest(0.05,k.lambda_a*CASE WHEN k.short_a THEN f.factor ELSE 1 END))
 FROM known k JOIN fit f ON f.season_order=k.season_order
), pmf AS (
 SELECT r.validation_season,r.variant,r.source_match_id,r.label,r.exposed,
 gh.g home_goals,ga.g away_goals,
 exp(-r.lambda_h-r.lambda_a)*power(r.lambda_h,gh.g)*power(r.lambda_a,ga.g)
 / factorial(gh.g::bigint) / factorial(ga.g::bigint) mass
 FROM rates r CROSS JOIN generate_series(0,30) gh(g)
 CROSS JOIN generate_series(0,30) ga(g)
), outcome AS (
 SELECT validation_season,variant,source_match_id,label,exposed,
 sum(mass) FILTER(WHERE home_goals>away_goals) wh,
 sum(mass) FILTER(WHERE home_goals=away_goals) wd,
 sum(mass) FILTER(WHERE home_goals<away_goals) wa,sum(mass) total
 FROM pmf GROUP BY validation_season,variant,source_match_id,label,exposed
), p AS (
 SELECT *,wh/total ph,wd/total pd,wa/total pa FROM outcome
), metrics AS (
 SELECT validation_season,variant,source_match_id,label,exposed,
 -ln(CASE label WHEN 0 THEN ph WHEN 1 THEN pd ELSE pa END) ll,
 power(ph-(label=0)::int,2)+power(pd-(label=1)::int,2)+power(pa-(label=2)::int,2) brier,
 power(ph-(label=0)::int,2)+power(ph+pd-(label<2)::int,2) rps,
 least(ph,pd,pa)>0 AND abs(ph+pd+pa-1)<1e-10 valid
 FROM p
), paired AS (
 SELECT b.validation_season,b.source_match_id,b.exposed,b.ll baseline_ll,c.ll gap_ll,
 b.brier baseline_brier,c.brier gap_brier,b.rps baseline_rps,c.rps gap_rps
 FROM metrics b JOIN metrics c ON b.validation_season=c.validation_season
 AND b.source_match_id=c.source_match_id AND b.label=c.label AND b.exposed=c.exposed
 WHERE b.variant='baseline' AND c.variant='calendar_gap'
), paired_gate AS (
 SELECT (SELECT ok FROM gate)
 AND (SELECT count(*) FROM champion_rates WHERE season_order>=2)=1197
 AND (SELECT count(*) FROM fit)=5
 AND (SELECT bool_and(train_short_n>0 AND factor>0 AND factor<'Infinity'::float8) FROM fit)
 AND (SELECT count(*) FROM paired)=(SELECT count(*) FROM known WHERE season_order>=2)
 AND (SELECT count(*) FROM metrics)=2*(SELECT count(*) FROM paired)
 AND (SELECT count(DISTINCT (validation_season,variant,source_match_id))=count(*)
      AND coalesce(bool_and(valid IS TRUE),false) FROM metrics) AS ok
), denominators AS (
 SELECT validation_season,count(*) potential_n FROM champion_rates WHERE season_order>=2
 GROUP BY validation_season
), subsets(subset) AS (VALUES ('known_gaps'),('short_exposed'))
SELECT s.subset,d.validation_season,d.potential_n,f.train_short_n,f.factor,
 count(p.source_match_id) scored_n,
 count(p.source_match_id) FILTER(WHERE p.exposed) exposed_n,
 avg(p.baseline_ll) baseline_ll,avg(p.gap_ll) gap_ll,
 avg(p.baseline_ll-p.gap_ll) paired_ll_gain,
 1.96*stddev_samp(p.baseline_ll-p.gap_ll)/sqrt(nullif(count(p.source_match_id),0))
   paired_gain_approx_95pct_halfwidth,
 avg(p.baseline_brier) baseline_brier,avg(p.gap_brier) gap_brier,
 avg(p.baseline_rps) baseline_rps,avg(p.gap_rps) gap_rps
FROM denominators d JOIN fold y ON y.season=d.validation_season
 JOIN fit f ON f.season_order=y.season_order CROSS JOIN subsets s
 LEFT JOIN paired p ON p.validation_season=d.validation_season
 AND (s.subset='known_gaps' OR p.exposed)
WHERE (SELECT ok FROM paired_gate)
GROUP BY s.subset,d.validation_season,d.potential_n,f.train_short_n,f.factor
ORDER BY d.validation_season,s.subset;
