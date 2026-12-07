-- P1 fixed exploratory study, pre-registration #304 comment 7484648054.
-- NON_STRICT_RETROSPECTIVE. SELECT-only; 2018/19–2024/25, never 2025/26 or R15.
-- Preserve accepted M3 label exclusions and chronological folds; no model write.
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
), tagged AS (
 SELECT r.*,e.reason FROM raw r LEFT JOIN exclusions e
 ON r.season=e.season AND (r.kickoff_at AT TIME ZONE 'UTC')::date=e.day
 AND r.hg=e.hg AND r.ag=e.ag
), season_check AS (
 SELECT season,count(*) n,count(DISTINCT home_team_id) h,
 count(DISTINCT away_team_id) a,
 count(DISTINCT (home_team_id,away_team_id)) pairs,
 count(*) FILTER (WHERE status IS DISTINCT FROM 'finished' OR kickoff_at IS NULL
 OR source_match_id IS NULL OR home_team_id IS NULL OR away_team_id IS NULL
 OR hg IS NULL OR ag IS NULL OR hg<0 OR ag<0 OR hg>20 OR ag>20) invalid FROM raw GROUP BY season
), gate AS (
 SELECT count(*)=7 AND min(n)=240 AND max(n)=240
 AND min(h)=16 AND max(h)=16 AND min(a)=16 AND max(a)=16
 AND min(pairs)=240 AND max(pairs)=240 AND sum(invalid)=0
 AND (SELECT count(*)=7 FROM tagged WHERE reason IS NOT NULL)
 AND (SELECT count(DISTINCT (season,(kickoff_at AT TIME ZONE 'UTC')::date,hg,ag))=7
      FROM tagged WHERE reason IS NOT NULL) AS ok FROM season_check
), eligible AS (
 SELECT *,CASE WHEN hg>ag THEN 0 WHEN hg=ag THEN 1 ELSE 2 END label
 FROM tagged WHERE reason IS NULL
), fold AS (
 SELECT season,season_order FROM seasons WHERE season_order>=2
), variants(variant) AS (
 VALUES ('champion'),('decay_2_seasons')
), training AS (
 SELECT f.season_order fold,e.*,v.variant,
 CASE WHEN v.variant='champion' THEN 1.0::float8
 ELSE power(0.5::float8,(f.season_order-1-e.season_order)::float8/2.0) END AS w
 FROM fold f JOIN eligible e ON e.season_order<f.season_order
 CROSS JOIN variants v
), totals AS (
 SELECT fold,variant,count(*) n,sum(w) effective_n,
 sum(w*hg) home_goals,sum(w*ag) away_goals
 FROM training GROUP BY fold,variant
), league AS (
 SELECT fold,variant,n,(home_goals+20*1.35)/(effective_n+20) mu_h,
 (away_goals+20*1.05)/(effective_n+20) mu_a FROM totals
), home AS (
 SELECT fold,variant,home_team_id team,sum(w) n,
 sum(w*hg) scored,sum(w*ag) conceded
 FROM training GROUP BY fold,variant,home_team_id
), away AS (
 SELECT fold,variant,away_team_id team,sum(w) n,
 sum(w*ag) scored,sum(w*hg) conceded
 FROM training GROUP BY fold,variant,away_team_id
), rates AS (
 SELECT f.season validation_season,l.variant,l.n train_n,e.source_match_id,e.label,
 (h.team IS NULL OR a.team IS NULL) unseen,
 least(6.0,greatest(0.05,
 ((coalesce(h.scored,0)+12*l.mu_h)/(coalesce(h.n,0)+12)) *
 ((coalesce(a.conceded,0)+12*l.mu_h)/(coalesce(a.n,0)+12)) / l.mu_h)) lambda_h,
 least(6.0,greatest(0.05,
 ((coalesce(a.scored,0)+12*l.mu_a)/(coalesce(a.n,0)+12)) *
 ((coalesce(h.conceded,0)+12*l.mu_a)/(coalesce(h.n,0)+12)) / l.mu_a)) lambda_a
 FROM fold f JOIN eligible e ON e.season_order=f.season_order
 JOIN league l ON l.fold=f.season_order
 LEFT JOIN home h ON h.fold=f.season_order AND h.variant=l.variant AND h.team=e.home_team_id
 LEFT JOIN away a ON a.fold=f.season_order AND a.variant=l.variant AND a.team=e.away_team_id
), pmf AS (
 SELECT r.validation_season,r.variant,r.train_n,r.source_match_id,r.label,r.unseen,
 gh.g AS home_goals,ga.g AS away_goals,
 exp(-r.lambda_h-r.lambda_a)
 * power(r.lambda_h,gh.g) * power(r.lambda_a,ga.g)
 / factorial(gh.g::bigint) / factorial(ga.g::bigint) AS mass
 FROM rates r CROSS JOIN generate_series(0,30) gh(g)
 CROSS JOIN generate_series(0,30) ga(g)
), outcome AS (
 SELECT validation_season,variant,train_n,source_match_id,label,unseen,
 sum(mass) FILTER(WHERE home_goals>away_goals) AS wh,
 sum(mass) FILTER(WHERE home_goals=away_goals) AS wd,
 sum(mass) FILTER(WHERE home_goals<away_goals) AS wa,
 sum(mass) AS total
 FROM pmf GROUP BY validation_season,variant,train_n,source_match_id,label,unseen
), p AS (
 SELECT *,wh/total ph,wd/total pd,wa/total pa FROM outcome
), metrics AS (
 SELECT validation_season,variant,train_n,source_match_id,label,unseen,
 -ln(CASE label WHEN 0 THEN ph WHEN 1 THEN pd ELSE pa END) ll,
 power(ph-(label=0)::int,2)+power(pd-(label=1)::int,2)+power(pa-(label=2)::int,2) brier,
 power(ph-(label=0)::int,2)+power(ph+pd-(label<2)::int,2) rps
 FROM p
), paired AS (
 SELECT c.validation_season,c.train_n,c.unseen,
 c.ll champion_ll,d.ll decay_ll,c.brier champion_brier,d.brier decay_brier,
 c.rps champion_rps,d.rps decay_rps
 FROM metrics c JOIN metrics d ON d.validation_season=c.validation_season
 AND d.source_match_id=c.source_match_id AND d.label=c.label
 AND d.train_n=c.train_n AND d.unseen=c.unseen
 WHERE c.variant='champion' AND d.variant='decay_2_seasons'
), paired_gate AS (
 SELECT (SELECT ok FROM gate) AND (SELECT count(*) FROM rates)=2394
 AND (SELECT count(*) FROM metrics)=2394 AND count(*)=1197
 AND count(DISTINCT validation_season)=5
 AND count(*) FILTER(WHERE validation_season='2020/21')=238
 AND count(*) FILTER(WHERE validation_season='2021/22')=240
 AND count(*) FILTER(WHERE validation_season='2022/23')=239
 AND count(*) FILTER(WHERE validation_season='2023/24')=240
 AND count(*) FILTER(WHERE validation_season='2024/25')=240 AS ok
 FROM paired
), subsets(subset) AS (VALUES ('all'),('known_teams'))
SELECT s.subset,coalesce(validation_season,'ALL') validation_season,
 count(*)::int scored_n,count(*) FILTER(WHERE unseen)::int unseen_n,
 round(avg(champion_ll)::numeric,6) champion_log_loss,
 round(avg(decay_ll)::numeric,6) decay_log_loss,
 round(avg(champion_ll-decay_ll)::numeric,6) paired_log_loss_gain,
 round((1.96*stddev_samp(champion_ll-decay_ll)/sqrt(count(*)))::numeric,6)
 AS paired_gain_approx_95pct_halfwidth,
 round(avg(champion_brier)::numeric,6) champion_brier,
 round(avg(decay_brier)::numeric,6) decay_brier,
 round(avg(champion_rps)::numeric,6) champion_rps,
 round(avg(decay_rps)::numeric,6) decay_rps
FROM paired CROSS JOIN subsets s WHERE (SELECT ok FROM paired_gate)
 AND (s.subset='all' OR NOT unseen)
GROUP BY GROUPING SETS ((s.subset,validation_season),(s.subset))
ORDER BY s.subset,validation_season;
