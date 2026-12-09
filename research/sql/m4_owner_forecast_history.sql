-- Owner-only SELECT through the existing private database connection.
-- Each row is an immutable revision, not a selected or settled prediction.
SELECT c.fixture_key, c.home_club_key, c.away_club_key,
       ('zenit' IN (c.home_club_key,c.away_club_key)) AS zenit_match,
       c.kickoff_at, c.captured_at, p.committed_at AS proof_committed_at,
       e.committed_at AS forecast_committed_at, e.revision, e.entry_kind,
       e.abstention_reason, e.home_win, e.draw, e.away_win,
       e.expected_home, e.expected_away,
       e.expected_home+e.expected_away AS expected_total,
       markets.top_scorelines AS derived_top_scorelines,
       markets.tail_mass AS derived_score_grid_tail,
       markets.over_2_5 AS derived_over_2_5,
       CASE WHEN markets.over_2_5 IS NOT NULL THEN 1.0-markets.over_2_5 END AS derived_under_2_5,
       markets.btts AS derived_both_teams_score,
       extract(epoch FROM c.kickoff_at-e.committed_at)/60 AS lead_minutes,
       m.model_version, m.model_sha256, p.github_run_id, p.code_sha,
       e.entry_state, e.publication_allowed
FROM ff_private.ff_m4_shadow_entries e
JOIN ff_private.ff_m4_future_captures c
  ON c.id=e.capture_id AND c.fixture_key=e.fixture_key
JOIN ff_private.ff_m4_time_proofs p ON p.capture_id=c.id
JOIN ff_private.ff_m4_candidate_models m ON m.id=e.model_id
-- Read-only analytical derivation for the stored independent-Poisson rates.
-- Same unnormalized 0..8 score grid as the frozen Python model, with the
-- residual mass explicit. Totals and BTTS integrate the unbounded model.
LEFT JOIN LATERAL (
  SELECT jsonb_agg(jsonb_build_object('home',h,'away',a,'probability',probability)
                   ORDER BY probability DESC,h,a) FILTER (WHERE rank<=3) AS top_scorelines,
         CASE WHEN count(*)>0 THEN greatest(0.0,1.0-sum(probability)) END AS tail_mass,
         CASE WHEN count(*)>0 THEN 1.0-exp(-total)*(1.0+total+total*total/2.0) END AS over_2_5,
         CASE WHEN count(*)>0 THEN (1.0-exp(-e.expected_home))*(1.0-exp(-e.expected_away)) END AS btts
  FROM (
    SELECT h,a,probability,row_number() OVER (ORDER BY probability DESC,h,a) AS rank
    FROM (
      SELECT h,a,exp(-e.expected_home)*power(e.expected_home,h::double precision)/factorial(h)::double precision
                 *exp(-e.expected_away)*power(e.expected_away,a::double precision)/factorial(a)::double precision AS probability
      FROM generate_series(0,8) AS home(h) CROSS JOIN generate_series(0,8) AS away(a)
      WHERE e.entry_kind='FORECAST'
        AND m.model_version='m4-team-poisson-shrink12-shadow-v1'
        AND e.expected_home BETWEEN 0.05 AND 6.0 AND e.expected_away BETWEEN 0.05 AND 6.0
    ) grid
  ) ranked
  CROSS JOIN LATERAL (SELECT e.expected_home+e.expected_away AS total) rates
  GROUP BY total
) markets ON true
WHERE c.competition='RPL' AND c.season='2026/27'
  AND c.fixture_key ~ '^rpl-2026-27-r(15|17|1[89]|2[0-9]|30)-[0-9]{8}-[0-9]{4}$'
  AND right(c.fixture_key,13)=to_char(c.kickoff_at AT TIME ZONE 'UTC','YYYYMMDD-HH24MI')
  AND c.captured_at<=p.committed_at AND p.committed_at<=e.committed_at
  AND e.committed_at+interval '15 minutes'<=c.kickoff_at
  AND c.source_issuer='openfoot' AND c.kickoff_issuer='matchtv'
  AND m.model_state='SHADOW_CANDIDATE_UNAPPROVED'
  AND e.entry_state='PRIVATE_SHADOW_UNAPPROVED'
  AND NOT (c.publication_allowed OR p.publication_allowed OR e.publication_allowed
           OR m.public_release_allowed OR m.production_approved OR p.model_approved
           OR c.holdout_2025_26_read OR p.holdout_2025_26_read
           OR e.holdout_2025_26_read OR m.holdout_2025_26_read)
ORDER BY c.kickoff_at,c.fixture_key,m.model_sha256,e.revision;
