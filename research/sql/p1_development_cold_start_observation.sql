-- Fixed cold-start coverage study, pre-registration #304 comment 7628884797.
-- NON_STRICT_RETROSPECTIVE; SELECT-only accepted development folds.
-- No consumed holdout, prospective outcomes, model writes or approval.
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
), training_keys AS (
 SELECT fold,team FROM home UNION SELECT fold,team FROM away
), cohort AS (
 SELECT f.season validation_season,f.season_order,l.n train_n,e.source_match_id,e.label,
 (th.team IS NULL OR ta.team IS NULL) unseen,
 least(6.0,greatest(0.05,
 ((coalesce(h.scored,0)+12*l.mu_h)/(coalesce(h.n,0)+12)) *
 ((coalesce(a.conceded,0)+12*l.mu_h)/(coalesce(a.n,0)+12)) / l.mu_h)) lambda_h,
 least(6.0,greatest(0.05,
 ((coalesce(a.scored,0)+12*l.mu_a)/(coalesce(a.n,0)+12)) *
 ((coalesce(h.conceded,0)+12*l.mu_a)/(coalesce(h.n,0)+12)) / l.mu_a)) lambda_a,
 least(6.0,greatest(0.05,l.mu_h)) league_h,
 least(6.0,greatest(0.05,l.mu_a)) league_a
 FROM fold f JOIN eligible e ON e.season_order=f.season_order
 JOIN league l ON l.fold=f.season_order
 LEFT JOIN home h ON h.fold=f.season_order AND h.team=e.home_team_id
 LEFT JOIN away a ON a.fold=f.season_order AND a.team=e.away_team_id
 LEFT JOIN training_keys th ON th.fold=f.season_order AND th.team=e.home_team_id
 LEFT JOIN training_keys ta ON ta.fold=f.season_order AND ta.team=e.away_team_id
), cohort_gate AS (
 SELECT (SELECT ok FROM gate) AND count(*)=1197
 AND count(DISTINCT (validation_season,source_match_id))=1197
 AND count(*) FILTER(WHERE validation_season='2020/21' AND train_n=476)=238
 AND count(*) FILTER(WHERE validation_season='2021/22' AND train_n=714)=240
 AND count(*) FILTER(WHERE validation_season='2022/23' AND train_n=954)=239
 AND count(*) FILTER(WHERE validation_season='2023/24' AND train_n=1193)=240
 AND count(*) FILTER(WHERE validation_season='2024/25' AND train_n=1433)=240
 AND count(*) FILTER(WHERE unseen)>0 AS ok FROM cohort
), rates AS (
 SELECT validation_season,source_match_id,label,'cold'::text variant,lambda_h,lambda_a
 FROM cohort WHERE unseen
 UNION ALL
 SELECT validation_season,source_match_id,label,'league',league_h,league_a
 FROM cohort WHERE unseen
), pmf AS (
 SELECT r.validation_season,r.source_match_id,r.label,r.variant,gh.g h,ga.g a,
 exp(-r.lambda_h-r.lambda_a)*power(r.lambda_h,gh.g)*power(r.lambda_a,ga.g)
 / factorial(gh.g::bigint) / factorial(ga.g::bigint) mass
 FROM rates r CROSS JOIN generate_series(0,40) gh(g) CROSS JOIN generate_series(0,40) ga(g)
), outcomes AS (
 SELECT validation_season,source_match_id,label,variant,
 sum(mass) FILTER(WHERE h>a) wh,sum(mass) FILTER(WHERE h=a) wd,
 sum(mass) FILTER(WHERE h<a) wa,sum(mass) total
 FROM pmf GROUP BY validation_season,source_match_id,label,variant
), probs AS (
 SELECT validation_season,source_match_id,label,variant,wh/total ph,wd/total pd,wa/total pa,
 abs(total-1.0)<1e-10 AS mass_ok FROM outcomes
 UNION ALL
 SELECT validation_season,source_match_id,label,'uniform',1.0::float8/3,1.0::float8/3,1.0::float8/3,true
 FROM cohort WHERE unseen
), metrics AS (
 SELECT validation_season,source_match_id,label,variant,
 -ln(CASE label WHEN 0 THEN ph WHEN 1 THEN pd ELSE pa END) ll,
 power(ph-(label=0)::int,2)+power(pd-(label=1)::int,2)+power(pa-(label=2)::int,2) brier,
 power(ph-(label=0)::int,2)+power(ph+pd-(label<2)::int,2) rps,
 mass_ok AND least(ph,pd,pa)>0 AND abs(ph+pd+pa-1)<1e-10 valid
 FROM probs
), paired AS (
 SELECT c.validation_season,c.source_match_id,
 c.ll cold_ll,l.ll league_ll,u.ll uniform_ll,
 c.brier cold_brier,l.brier league_brier,u.brier uniform_brier,
 c.rps cold_rps,l.rps league_rps,u.rps uniform_rps
 FROM metrics c JOIN metrics l USING(validation_season,source_match_id,label)
 JOIN metrics u USING(validation_season,source_match_id,label)
 WHERE c.variant='cold' AND l.variant='league' AND u.variant='uniform'
), paired_gate AS (
 SELECT (SELECT ok FROM cohort_gate) AND count(*)=(SELECT count(*) FROM cohort WHERE unseen)
 AND (SELECT count(*)=3*(SELECT count(*) FROM cohort WHERE unseen)
      AND count(DISTINCT (validation_season,source_match_id,variant))=count(*)
      AND bool_and(valid IS TRUE) FROM metrics) AS ok FROM paired
), coverage AS (
 SELECT coalesce(validation_season,'ALL') validation_season,count(*)::int validation_n,
 count(*) FILTER(WHERE unseen)::int cold_n
 FROM cohort GROUP BY GROUPING SETS ((validation_season),())
), scores AS (
 SELECT coalesce(validation_season,'ALL') validation_season,count(*)::int scored_n,
 avg(cold_ll) cold_ll,avg(league_ll) league_ll,avg(uniform_ll) uniform_ll,
 avg(league_ll-cold_ll) league_gain,
 1.96*stddev_samp(league_ll-cold_ll)/sqrt(count(*)::float8) league_gain_halfwidth,
 avg(uniform_ll-cold_ll) uniform_gain,
 1.96*stddev_samp(uniform_ll-cold_ll)/sqrt(count(*)::float8) uniform_gain_halfwidth,
 avg(cold_brier) cold_brier,avg(league_brier) league_brier,avg(uniform_brier) uniform_brier,
 avg(cold_rps) cold_rps,avg(league_rps) league_rps,avg(uniform_rps) uniform_rps
 FROM paired GROUP BY GROUPING SETS ((validation_season),())
)
SELECT c.validation_season,c.validation_n,c.cold_n,coalesce(s.scored_n,0) scored_n,
 round(s.cold_ll::numeric,6) cold_ll,round(s.league_ll::numeric,6) league_ll,
 round(s.uniform_ll::numeric,6) uniform_ll,
 round(s.league_gain::numeric,6) league_gain,
 round(s.league_gain_halfwidth::numeric,6) league_gain_halfwidth,
 round(s.uniform_gain::numeric,6) uniform_gain,
 round(s.uniform_gain_halfwidth::numeric,6) uniform_gain_halfwidth,
 round(s.cold_brier::numeric,6) cold_brier,round(s.league_brier::numeric,6) league_brier,
 round(s.uniform_brier::numeric,6) uniform_brier,
 round(s.cold_rps::numeric,6) cold_rps,round(s.league_rps::numeric,6) league_rps,
 round(s.uniform_rps::numeric,6) uniform_rps,
 s.cold_ll<s.league_ll AND s.cold_ll<s.uniform_ll
 AND s.cold_brier<=s.league_brier AND s.cold_brier<=s.uniform_brier
 AND s.cold_rps<=s.league_rps AND s.cold_rps<=s.uniform_rps AS promising,
 s.league_gain>s.league_gain_halfwidth AS positive_approx_interval
FROM coverage c LEFT JOIN scores s USING(validation_season)
WHERE (SELECT ok FROM paired_gate)
ORDER BY c.validation_season;
