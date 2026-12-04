-- Disposable PostgreSQL 17 ONLY. Synthetic A5 bootstrapping is rolled back.
-- Superuser test deliberately disables ONLY the original A5 BEFORE INSERT
-- clock guards during fixture setup to simulate a past 2026/27 game.
-- Never run this test on live Supabase. No raw match records/credentials.
\echo 'M4 A6: private postgame evidence candidate RLS and mutation regression'

\if :{?m4_disposable_ci}
\else
\echo 'FAIL: A6 test requires explicit disposable CI flag'
select 1 / 0 as refused_without_disposable_ci_flag;
\endif

-- Fail before any privileged synthetic setup on any database containing
-- existing protected model/A5 records. Never touch real prospective rows.
select 1 / case when
  current_setting('server_version_num')::integer between 170000 and 179999
  and (select count(*) from ff_private.ff_m4_candidate_models)=0
  and (select count(*) from ff_private.ff_m4_future_captures)=0
  and (select count(*) from ff_private.ff_m4_time_proofs)=0
  and (select count(*) from ff_private.ff_m4_shadow_entries)=0
then 1 else 0 end as empty_disposable_m4_only;


select 1 / case when (
  select count(*) from pg_class c
  where c.oid in (
    'ff_private.ff_m4_result_observations'::regclass,
    'ff_private.ff_m4_result_candidate_settlements'::regclass,
    'ff_private.ff_m4_manual_result_reviews'::regclass)
    and c.relrowsecurity and c.relforcerowsecurity
)=3
and not exists (
  select 1 from unnest(array['anon','authenticated','service_role']) as roles(role_name)
  cross join unnest(array[
    'ff_private.ff_m4_result_observations','ff_private.ff_m4_result_candidate_settlements',
    'ff_private.ff_m4_manual_result_reviews'
  ]) as relations(relation_name)
  cross join unnest(array['SELECT','INSERT','UPDATE','DELETE','TRUNCATE','REFERENCES','TRIGGER']) as privileges(privilege_name)
  where has_table_privilege(role_name::regrole,relation_name::regclass,privilege_name)
)
and not exists (
  select 1 from unnest(array['anon','authenticated','service_role']) as roles(role_name)
  cross join unnest(array[
    'ff_private.ff_m4_result_observation_insert_guard()',
    'ff_private.ff_m4_result_candidate_insert_guard()',
    'ff_private.ff_m4_manual_review_insert_guard()',
    'ff_private.ff_m4_current_evidence_revision(uuid)'
  ]) as functions(function_name)
  where has_function_privilege(role_name::regrole,function_name::regprocedure,'EXECUTE')
)
then 1 else 0 end as private_result_rls_denial;

begin;
-- A real A5 capture cannot be inserted AFTER kickoff. Only a disposable,
-- rollback-only test DB may bootstrap synthetic pre-match provenance this way.
alter table ff_private.ff_m4_future_captures
  disable trigger ff_m4_capture_server_clock;
alter table ff_private.ff_m4_time_proofs
  disable trigger ff_m4_proof_server_clock;
alter table ff_private.ff_m4_shadow_entries
  disable trigger ff_m4_entry_pre_kickoff;

insert into ff_private.ff_m4_candidate_models (
  model_version,training_scope,training_matches,distinct_clubs,
  source_manifest_sha256,eligible_rows_sha256,model_sha256,model_bytes,
  code_sha,github_run_id
) values (
  'm4-team-poisson-shrink12-shadow-v1',
  '2018/19-2024/25-development-only',1673,26,
  repeat('a',64),repeat('b',64),
  encode(sha256(convert_to('synthetic-a6-model','UTF8')),'hex'),
  convert_to('synthetic-a6-model','UTF8'),
  repeat('4',40),989876500
);
insert into ff_private.ff_m4_future_captures (
  fixture_key,competition,season,home_club_key,away_club_key,
  kickoff_at,status,revision_kind,source_revision_sha256,
  kickoff_evidence_sha256,team_mapping_sha256,
  source_issuer,kickoff_issuer,source_mac_sha256,kickoff_mac_sha256,
  source_observed_at,kickoff_observed_at,captured_at
) values (
  concat('rpl-','synthetic-a6-result-1'),'RPL','2026/27','zenit','rubin',
  '2026-11-13T16:30:00Z'::timestamptz,'scheduled','none',
  repeat('1',64),repeat('2',64),
  encode(sha256(convert_to(concat_ws(chr(10),
    concat('rpl-','synthetic-a6-result-1'),'match-synthetic-a6','zenit',
    'team-zenit','rubin','team-rubin') || chr(10),'UTF8')),'hex'),
  'openfoot','matchtv',
  encode(sha256(convert_to(repeat('a',512),'UTF8')),'hex'),
  encode(sha256(convert_to(repeat('b',512),'UTF8')),'hex'),
  '2026-11-11T16:30:00Z'::timestamptz,
  '2026-11-11T16:30:01Z'::timestamptz,
  '2026-11-11T16:30:05Z'::timestamptz
);
insert into ff_private.ff_m4_time_proofs (
  capture_id,github_run_id,github_run_attempt,code_sha,
  source_match_id,home_provider_team_id,away_provider_team_id,
  source_oidc_jwt,kickoff_oidc_jwt,source_jwk,kickoff_jwk,
  source_token_sha256,kickoff_token_sha256,
  source_issued_at,kickoff_issued_at,committed_at
)
select c.id,989876501,1,repeat('4',40),
  'match-synthetic-a6','team-zenit','team-rubin',
  repeat('a',512),repeat('b',512),
  '{"kid":"a","kty":"RSA"}'::jsonb,'{"kid":"b","kty":"RSA"}'::jsonb,
  encode(sha256(convert_to(repeat('a',512),'UTF8')),'hex'),
  encode(sha256(convert_to(repeat('b',512),'UTF8')),'hex'),
  c.kickoff_at-interval '2 days',
  c.kickoff_at-interval '2 days'+interval '1 second',
  c.kickoff_at-interval '2 days'+interval '5 seconds'
from ff_private.ff_m4_future_captures c
where c.fixture_key=concat('rpl-','synthetic-a6-result-1');
insert into ff_private.ff_m4_shadow_entries (
  capture_id,model_id,fixture_key,revision,idempotency_sha256,
  entry_kind,home_win,draw,away_win,expected_home,expected_away,
  prediction_sha256,committed_at
)
select c.id,m.id,c.fixture_key,1,repeat('3',64),
  'FORECAST',0.5,0.3,0.2,1.2,0.8,repeat('5',64),
  c.kickoff_at-interval '1 day'
from ff_private.ff_m4_future_captures c
cross join ff_private.ff_m4_candidate_models m
where c.fixture_key=concat('rpl-','synthetic-a6-result-1');

alter table ff_private.ff_m4_future_captures
  enable trigger ff_m4_capture_server_clock;
alter table ff_private.ff_m4_time_proofs
  enable trigger ff_m4_proof_server_clock;
alter table ff_private.ff_m4_shadow_entries
  enable trigger ff_m4_entry_pre_kickoff;

-- Fake JWTs are used ONLY to test DB structure/linkage, never authenticity.
create temporary table a6_test_scope (unused boolean) on commit drop;
-- The synthetic fixture deliberately has no real score or provider body.
create function pg_temp.a6_observe(
  p_issuer text,p_publisher text,p_ref text,p_status text,p_kind text,
  p_home integer,p_away integer,p_goals text[],p_tag text,p_run bigint,
  p_decision text default null,p_decision_digest text default null,
  p_issued timestamptz default null,p_body_tag text default null,
  p_context bytea default null,p_context_digest text default null,
  p_kdk_manifest bytea default null,p_kdk_digest text default null,
  p_receipt jsonb default null
) returns uuid language plpgsql as $test$
declare
  v_id uuid;
  v_issued timestamptz := coalesce(p_issued,clock_timestamp()-interval '1 second');
  v_token text := repeat('synthetic-token-',32)||p_tag;
begin
  insert into ff_private.ff_m4_result_observations (
    capture_id,source_issuer,source_publisher,source_fixture_ref,source_locator,
    source_response_sha256,source_oidc_jwt,source_jwk,source_token_sha256,
    source_issued_at,github_run_id,github_run_attempt,code_sha,fixture_key,kickoff_at,
    home_club_key,away_club_key,status,result_kind,home_goals,away_goals,
    counted_goal_clubs,kdk_scope_from,kdk_scope_through,kdk_scope_sha256,
    kdk_decision_ref,kdk_decision_sha256,observation_revision,recorded_at,
    source_context_manifest,source_context_manifest_sha256,kdk_scope_manifest,
    context_receipt_audience,context_receipt_jwt,context_receipt_token_sha256,
    context_receipt_jwk,context_receipt_issued_at
  )
  select c.id,p_issuer,p_publisher,p_ref,
    case when p_issuer='rfs_kdk' then 'https://www.rfs.ru/archive?tags=16'
         when p_issuer in ('official_club','rpl_protocol') then 'https://synthetic.invalid/'||p_ref
         else null end,
    encode(sha256(convert_to('synthetic-body:'||coalesce(p_body_tag,p_tag),'UTF8')),'hex'),
    v_token,'{"kid":"synthetic","kty":"RSA"}'::jsonb,
    encode(sha256(convert_to(v_token,'UTF8')),'hex'),
    v_issued,p_run,1,repeat('7',40),c.fixture_key,c.kickoff_at,
    c.home_club_key,c.away_club_key,p_status,p_kind,p_home,p_away,p_goals,
    case when p_issuer='rfs_kdk' then c.kickoff_at end,
    case when p_issuer='rfs_kdk' then v_issued end,
    case when p_issuer='rfs_kdk' then coalesce(p_kdk_digest,
      encode(sha256(p_kdk_manifest),'hex'),encode(sha256(convert_to('scope:'||p_tag,'UTF8')),'hex')) end,
    p_decision,p_decision_digest,999,'2010-01-01'::timestamptz,
    p_context,coalesce(p_context_digest,encode(sha256(p_context),'hex')),p_kdk_manifest,
    p_receipt->>'audience',p_receipt->>'jwt',p_receipt->>'digest',
    p_receipt->'jwk',(p_receipt->>'issuedAt')::timestamptz
  from ff_private.ff_m4_future_captures c
  where c.fixture_key=concat('rpl-','synthetic-a6-result-1') returning id into v_id;
  return v_id;
end;
$test$;

create function pg_temp.a6_candidate(
  p_revision integer,p_previous uuid,p_primary uuid,p_other uuid,
  p_official uuid,p_second uuid,p_kdk uuid,
  p_state text default 'PRIVATE_RESULT_CANDIDATE_UNATTESTED',
  p_reason text default null,p_entry uuid default null,
  p_home integer default 2,p_away integer default 1,p_authorize boolean default false
) returns uuid language plpgsql as $test$
declare v_id uuid;
begin
  insert into ff_private.ff_m4_result_candidate_settlements (
    capture_id,shadow_entry_id,primary_observation_id,corroboration_observation_id,
    official_observation_id,second_official_observation_id,kdk_observation_id,
    revision,previous_settlement_id,evidence_cutoff_revision,home_goals,away_goals,
    state,blocking_reason,recorded_at,scoring_authorized
  )
  select c.id,coalesce(p_entry,e.id),p_primary,p_other,p_official,p_second,p_kdk,
    p_revision,p_previous,999,
    case when p_state='PRIVATE_RESULT_BLOCKED' then null else p_home end,
    case when p_state='PRIVATE_RESULT_BLOCKED' then null else p_away end,
    p_state,p_reason,'2010-01-01'::timestamptz,p_authorize
  from ff_private.ff_m4_future_captures c
  join ff_private.ff_m4_shadow_entries e on e.capture_id=c.id and e.revision=1
  where c.fixture_key=concat('rpl-','synthetic-a6-result-1') returning id into v_id;
  return v_id;
end;
$test$;

-- Synthetic JSONB bytes test SQL structure, never canonical encoding or JWT.
create function pg_temp.a6_context(
  p_primary uuid,p_other uuid,p_reports jsonb,p_receipt text,p_route text
) returns jsonb language sql as $test$
  select jsonb_build_object(
    'schema','ff-m4-official-witness-context-v1',
    'fixture',jsonb_build_object('fixtureKey',c.fixture_key,'sourceMatchId',t.source_match_id,
      'competition',c.competition,'season',c.season,'round',15,'kickoffAt',c.kickoff_at,
      'homeClub',c.home_club_key,'awayClub',c.away_club_key),
    'providerClaims',jsonb_build_array(
      jsonb_build_object('issuer',p.source_issuer,'sourceFixtureRef',p.source_fixture_ref,
        'bodySha256',p.source_response_sha256,'observedAt',p.source_issued_at,
        'status',p.status,'resultKind',p.result_kind,'score',array[p.home_goals,p.away_goals]),
      jsonb_build_object('issuer',m.source_issuer,'sourceFixtureRef',m.source_fixture_ref,
        'bodySha256',m.source_response_sha256,'observedAt',m.source_issued_at,
        'status',m.status,'resultKind',m.result_kind,'score',array[m.home_goals,m.away_goals])),
    'evidenceRoute',p_route,'witnessClaims',p_reports,'receiptPublisher',p_receipt)
  from ff_private.ff_m4_result_observations p
  join ff_private.ff_m4_result_observations m on m.capture_id=p.capture_id
  join ff_private.ff_m4_future_captures c on c.id=p.capture_id
  join ff_private.ff_m4_time_proofs t on t.capture_id=c.id
  where p.id=p_primary and m.id=p_other;
$test$;

create function pg_temp.a6_context_report(
  p_publisher text,p_ref text,p_body_tag text,p_observed timestamptz
) returns jsonb language sql as $test$
  select jsonb_build_object('publisher',p_publisher,
    'locator','https://synthetic.invalid/'||p_ref,
    'bodySha256',encode(sha256(convert_to('synthetic-body:'||p_body_tag,'UTF8')),'hex'),
    'observedAt',p_observed,'score',array[2,1],
    'events',jsonb_build_array('KICKOFF','HALF_TIME','SECOND_HALF','FULL_TIME'),
    'goals','[["zenit",1,0],["rubin",1,1],["zenit",2,1]]'::jsonb);
$test$;

create function pg_temp.a6_detached_receipt(p_audience text,p_tag text,p_issued timestamptz)
returns jsonb language sql as $test$
  select jsonb_build_object('audience',p_audience,'jwt',t.token,
    'digest',encode(sha256(convert_to(t.token,'UTF8')),'hex'),
    'jwk',jsonb_build_object('kid','synthetic-context','kty','RSA'),'issuedAt',p_issued)
  from (select repeat('synthetic-context-',32)||p_tag as token) t;
$test$;

-- A test must fail if the command succeeds, or if it fails for an unrelated
-- reason. Constant synthetic SQL only; never callable from production roles.
create function pg_temp.a6_reject(p_command text,p_expected text)
returns void language plpgsql as $test$
declare v_error text; v_state text;
begin
  begin
    execute p_command;
  exception when others then
    get stacked diagnostics v_error=message_text,v_state=returned_sqlstate;
    if v_error=p_expected or v_state=p_expected then return; end if;
    raise exception 'Unexpected rejection (%): %',v_state,v_error;
  end;
  raise exception 'Expected rejection but command succeeded: %',p_expected;
end;
$test$;

do $m4$
declare
  p uuid; m uuid; w1 uuid; w2 uuid; k uuid; s1 uuid; s2 uuid; s3 uuid; s4 uuid;
  pending uuid; conflicting uuid; wrong_goals uuid; old_k uuid; new_p uuid;
  protocol uuid; v_abstain uuid; v_cap uuid; v_entry uuid;
  v_context jsonb; v_reports jsonb; v_bytes bytea; v_observed timestamptz;
  v_trial uuid;
  v_receipt jsonb;
  v_mutated_bytes bytea;
  v_kdk_receipt_command constant text := $q$select pg_temp.a6_observe(
    'rfs_kdk','rfs','scope-synthetic-v1','kdk_ambiguous','unknown',
    null,null,null,'kdk-v1',989876540,null,null,%L::timestamptz,
    null,null,null,%L::bytea,null,%L::jsonb)$q$;
  candidate_state constant text := 'PRIVATE_RESULT_CANDIDATE_UNATTESTED';
  blocked_state constant text := 'PRIVATE_RESULT_BLOCKED';
  consistent_error constant text := 'M4 candidate lacks consistent official/KDK evidence';
  role_error constant text := 'M4 result evidence role or capture mismatch';
  stale_error constant text := 'M4 duplicate, stale or contradictory result evidence';
  lineage_error constant text := 'M4 result revision lineage invalid';
begin
  select id into v_cap from ff_private.ff_m4_future_captures;
  select id into v_entry from ff_private.ff_m4_shadow_entries;
  p := pg_temp.a6_observe('openfoot','openfoot','match-synthetic-a6',
    'score_displayed_unverified','unknown',2,1,null,'p',989876502);
  m := pg_temp.a6_observe('matchtv','matchtv','matchtv:123456789',
    'score_displayed_unverified','unknown',2,1,null,'m',989876503);
  if (select count(*) from ff_private.ff_m4_result_observations
       where result_kind='unknown' and status='score_displayed_unverified'
         and result_attested=false and recorded_at>source_issued_at
         and observation_revision in (1,2))<>2 then
    raise exception 'Provider UNKNOWN was not preserved or DB clock/ordinal was not used';
  end if;

  -- Neither two agreeing providers nor a fabricated MatchTV played field is proof.
  perform pg_temp.a6_reject(format(
    'select pg_temp.a6_candidate(1,null,%L,%L,null,null,null)',p,m),consistent_error);
  perform pg_temp.a6_reject($q$select pg_temp.a6_observe(
    'matchtv','matchtv','matchtv:123456789','finished','played',2,1,null,
    'fake-played',989876504)$q$,'23514');
  perform pg_temp.a6_reject($q$select pg_temp.a6_observe(
    'openfoot','openfoot','wrong-match-reference','score_displayed_unverified','unknown',
    2,1,null,'wrong-id',989876504)$q$,'M4 result observation lacks fresh A5-linked postgame proof');
  perform pg_temp.a6_reject($q$select pg_temp.a6_observe(
    'openfoot','openfoot','match-synthetic-a6','score_displayed_unverified','unknown',
    2,1,null,'stale-clock',989876504,null,null,clock_timestamp()-interval '1 hour')$q$,
    'M4 result observation lacks fresh A5-linked postgame proof');
  perform pg_temp.a6_reject($q$select pg_temp.a6_observe(
    'openfoot','openfoot','match-synthetic-a6','awarded','technical',3,0,null,
    'technical',989876504)$q$,'23514');

  w1 := pg_temp.a6_observe('official_club','zenit','club-synthetic-home',
    'on_field_full_time_claim','played',2,1,array['zenit','rubin','zenit'],'w1',989876504);
  perform pg_temp.a6_reject($q$select pg_temp.a6_observe(
    'official_club','rubin','club-synthetic-away','on_field_full_time_claim','played',
    2,1,array['rubin','rubin','zenit'],'wrong-direction',989876505)$q$,
    'M4 invalid counted goal sequence');
  perform pg_temp.a6_reject($q$select pg_temp.a6_observe(
    'official_club','not-a-participant','club-synthetic-away','on_field_full_time_claim','played',
    2,1,array['zenit','rubin','zenit'],'wrong-publisher',989876505)$q$,
    'M4 result observation lacks fresh A5-linked postgame proof');
  w2 := pg_temp.a6_observe('official_club','rubin','club-synthetic-away',
    'on_field_full_time_claim','played',2,1,array['zenit','rubin','zenit'],'w2',989876505);
  perform pg_temp.a6_reject(format(
    'select pg_temp.a6_candidate(1,null,%L,%L,%L,%L,null)',p,m,w1,w2),consistent_error);

  pending := pg_temp.a6_observe('rfs_kdk','rfs','scope-synthetic-pending',
    'kdk_pending','unknown',null,null,null,'pending',989876506);
  perform pg_temp.a6_reject(format(
    'select pg_temp.a6_candidate(1,null,%L,%L,%L,%L,%L)',p,m,w1,w2,pending),consistent_error);
  perform pg_temp.a6_reject($q$select pg_temp.a6_observe(
    'rfs_kdk','rfs','scope-synthetic-cleared','kdk_reviewed_no_adverse_claim','unknown',
    null,null,null,'missing-decision',989876507)$q$,
    'M4 unresolved KDK proceeding requires issued decision evidence');
  perform pg_temp.a6_reject($q$select pg_temp.a6_observe(
    'rfs_kdk','rfs','scope-synthetic-cleared','kdk_reviewed_no_adverse_claim','unknown',
    null,null,null,'agenda',989876507,'https://www.rfs.ru/news/225644',repeat('a',64))$q$,'23514');

  k := pg_temp.a6_observe('rfs_kdk','rfs','scope-synthetic-reviewed',
    'kdk_reviewed_no_adverse_claim','unknown',null,null,null,'k',989876507,
    'https://www.rfs.ru/news/999999999',repeat('a',64));
  -- Single club, duplicate witness, swapped providers and wrong score fail.
  perform pg_temp.a6_reject(format(
    'select pg_temp.a6_candidate(1,null,%L,%L,%L,null,%L)',p,m,w1,k),consistent_error);
  perform pg_temp.a6_reject(format(
    'select pg_temp.a6_candidate(1,null,%L,%L,%L,%L,%L)',p,m,w1,w1,k),consistent_error);
  perform pg_temp.a6_reject(format(
    'select pg_temp.a6_candidate(1,null,%L,%L,%L,%L,%L)',m,p,w1,w2,k),role_error);
  perform pg_temp.a6_reject(format(
    'select pg_temp.a6_candidate(1,null,%L,%L,%L,%L,%L,%L,null,null,3,1)',
    p,m,w1,w2,k,candidate_state),consistent_error);
  perform pg_temp.a6_reject(format(
    'select pg_temp.a6_candidate(1,null,%L,%L,%L,%L,%L,%L,null,null,2,1,true)',
    p,m,w1,w2,k,candidate_state),'23514');
  s1 := pg_temp.a6_candidate(1,null,p,m,w1,w2,k);
  if not exists (select 1 from ff_private.ff_m4_result_candidate_settlements s
       where s.id=s1 and s.evidence_cutoff_revision=6 and s.revision=1
         and s.recorded_at>'2026-11-13T16:30:00Z'::timestamptz
         and not s.settlement_authorized and not s.scoring_authorized
         and not s.played_final_attested and not s.kdk_clearance_attested
         and not s.model_approved and not s.publication_allowed and not s.holdout_2025_26_read) then
    raise exception 'Candidate was not strictly unattested or DB cutoff was spoofable';
  end if;
  perform pg_temp.a6_reject(format(
    'select pg_temp.a6_candidate(2,%L,%L,%L,%L,%L,%L)',s1,p,m,w1,w2,k),lineage_error);

  -- Repeated unchanged provider body in a *different run* is retained.
  -- Reusing the token or same capture/publisher/run is refused.
  new_p := pg_temp.a6_observe('openfoot','openfoot','match-synthetic-a6',
    'score_displayed_unverified','unknown',2,1,null,'p-later',989876508,null,null,null,'p');
  perform pg_temp.a6_reject($q$select pg_temp.a6_observe(
    'openfoot','openfoot','match-synthetic-a6','score_displayed_unverified','unknown',
    2,1,null,'late-older',989876521,null,null,clock_timestamp()-interval '5 minutes')$q$,
    'M4 publisher observation clock did not advance');
  perform pg_temp.a6_reject($q$select pg_temp.a6_observe(
    'openfoot','openfoot','match-synthetic-a6','score_displayed_unverified','unknown',
    2,1,null,'p',989876509)$q$,'23505');
  perform pg_temp.a6_reject($q$select pg_temp.a6_observe(
    'openfoot','openfoot','match-synthetic-a6','score_displayed_unverified','unknown',
    2,1,null,'same-run',989876508)$q$,'23505');
  if not exists (select 1 from ff_private.ff_m4_result_candidate_settlements s
       where s.id=s1 and s.evidence_cutoff_revision <
         (select max(observation_revision) from ff_private.ff_m4_result_observations
          where capture_id=s.capture_id)) then
    raise exception 'New evidence did not make the previous cutoff stale';
  end if;
  perform pg_temp.a6_reject(format(
    'select pg_temp.a6_candidate(2,%L,%L,%L,%L,%L,%L)',s1,new_p,m,w1,w2,k),consistent_error);

  conflicting := pg_temp.a6_observe('official_club','rubin','club-synthetic-away',
    'official_unresolved','unknown',2,1,null,'conflict',989876509);
  old_k := k;
  k := pg_temp.a6_observe('rfs_kdk','rfs','scope-synthetic-reviewed',
    'kdk_reviewed_no_adverse_claim','unknown',null,null,null,'k-new',989876510,
    'https://www.rfs.ru/news/999999999',repeat('a',64));
  perform pg_temp.a6_reject(format(
    'select pg_temp.a6_candidate(2,%L,%L,%L,%L,%L,%L)',s1,new_p,m,w1,w2,k),stale_error);
  protocol := pg_temp.a6_observe('rpl_protocol','rpl','protocol-synthetic',
    'on_field_full_time_claim','played',2,1,array['zenit','rubin','zenit'],'protocol',989876511);
  k := pg_temp.a6_observe('rfs_kdk','rfs','scope-synthetic-reviewed',
    'kdk_reviewed_no_adverse_claim','unknown',null,null,null,'k-protocol',989876512,
    'https://www.rfs.ru/news/999999999',repeat('a',64));
  -- A protocol cannot hide a newer unresolved official club report.
  perform pg_temp.a6_reject(format(
    'select pg_temp.a6_candidate(2,%L,%L,%L,%L,null,%L)',s1,new_p,m,protocol,k),stale_error);
  perform pg_temp.a6_reject(format(
    'select pg_temp.a6_candidate(3,%L,%L,%L,%L,null,%L,%L,%L)',
    s1,new_p,m,protocol,k,blocked_state,'CONTRADICTORY_EVIDENCE'),lineage_error);
  s2 := pg_temp.a6_candidate(2,s1,new_p,m,w1,conflicting,k,blocked_state,
    'CONTRADICTORY_EVIDENCE');

  -- Correction from the same publisher keeps the old claim but can supersede it.
  wrong_goals := pg_temp.a6_observe('official_club','rubin','club-synthetic-away',
    'on_field_full_time_claim','played',2,1,array['rubin','zenit','zenit'],'other-order',989876513);
  k := pg_temp.a6_observe('rfs_kdk','rfs','scope-synthetic-reviewed',
    'kdk_reviewed_no_adverse_claim','unknown',null,null,null,'k-order',989876514,
    'https://www.rfs.ru/news/999999999',repeat('a',64));
  perform pg_temp.a6_reject(format(
    'select pg_temp.a6_candidate(3,%L,%L,%L,%L,%L,%L)',s2,new_p,m,w1,wrong_goals,k),consistent_error);
  w2 := pg_temp.a6_observe('official_club','rubin','club-synthetic-away',
    'on_field_full_time_claim','played',2,1,array['zenit','rubin','zenit'],
    'duplicate-body',989876519,null,null,null,'w1');
  k := pg_temp.a6_observe('rfs_kdk','rfs','scope-synthetic-reviewed',
    'kdk_reviewed_no_adverse_claim','unknown',null,null,null,'k-duplicate',989876520,
    'https://www.rfs.ru/news/999999999',repeat('a',64));
  perform pg_temp.a6_reject(format(
    'select pg_temp.a6_candidate(3,%L,%L,%L,%L,%L,%L)',s2,new_p,m,w1,w2,k),stale_error);
  w2 := pg_temp.a6_observe('official_club','rubin','club-synthetic-away',
    'on_field_full_time_claim','played',2,1,array['zenit','rubin','zenit'],'corrected',989876515);
  k := pg_temp.a6_observe('rfs_kdk','rfs','scope-synthetic-reviewed',
    'kdk_reviewed_no_adverse_claim','unknown',null,null,null,'k-corrected',989876516,
    'https://www.rfs.ru/news/999999999',repeat('a',64));
  -- Mixed raw/context witnesses and different complete contexts are refused.
  v_observed := clock_timestamp()-interval '2 seconds';
  v_reports := jsonb_build_array(
    pg_temp.a6_context_report('zenit','club-synthetic-home','w1',v_observed),
    pg_temp.a6_context_report('rubin','club-synthetic-away','context-away',v_observed));
  v_context := pg_temp.a6_context(new_p,m,v_reports,'rubin','OPPOSING_CLUB_REPORTS');
  w2 := pg_temp.a6_observe('official_club','rubin','club-synthetic-away',
    'on_field_full_time_claim','played',2,1,array['zenit','rubin','zenit'],
    'context-away',989876530,null,null,null,null,convert_to(v_context::text,'UTF8'));
  k := pg_temp.a6_observe('rfs_kdk','rfs','scope-synthetic-reviewed',
    'kdk_reviewed_no_adverse_claim','unknown',null,null,null,'k-mixed',989876531,
    'https://www.rfs.ru/news/999999999',repeat('a',64));
  perform pg_temp.a6_reject(format(
    'select pg_temp.a6_candidate(3,%L,%L,%L,%L,%L,%L)',s2,new_p,m,w1,w2,k),
    'M4 context manifest batch incomplete');

  v_reports := jsonb_build_array(
    pg_temp.a6_context_report('zenit','club-synthetic-home','context-home',v_observed),
    pg_temp.a6_context_report('rubin','club-synthetic-away','context-away',v_observed));
  v_context := pg_temp.a6_context(new_p,m,v_reports,'zenit','OPPOSING_CLUB_REPORTS');
  w1 := pg_temp.a6_observe('official_club','zenit','club-synthetic-home',
    'on_field_full_time_claim','played',2,1,array['zenit','rubin','zenit'],
    'context-home',989876532,null,null,null,null,convert_to(v_context::text,'UTF8'));
  k := pg_temp.a6_observe('rfs_kdk','rfs','scope-synthetic-reviewed',
    'kdk_reviewed_no_adverse_claim','unknown',null,null,null,'k-context-mismatch',989876533,
    'https://www.rfs.ru/news/999999999',repeat('a',64));
  perform pg_temp.a6_reject(format(
    'select pg_temp.a6_candidate(3,%L,%L,%L,%L,%L,%L)',s2,new_p,m,w1,w2,k),
    'M4 context manifest batch mismatch');

  v_context := jsonb_set(v_context,'{receiptPublisher}',to_jsonb('rubin'::text));
  w2 := pg_temp.a6_observe('official_club','rubin','club-synthetic-away',
    'on_field_full_time_claim','played',2,1,array['zenit','rubin','zenit'],
    'context-away-rebound',989876534,null,null,null,'context-away',
    convert_to(v_context::text,'UTF8'));
  k := pg_temp.a6_observe('rfs_kdk','rfs','scope-synthetic-reviewed',
    'kdk_reviewed_no_adverse_claim','unknown',null,null,null,'k-context-pair',989876535,
    'https://www.rfs.ru/news/999999999',repeat('a',64));
  -- The earlier consistent raw-only protocol must not be used to bypass
  -- retained contextual evidence, even though all score claims agree.
  perform pg_temp.a6_reject(format(
    'select pg_temp.a6_candidate(3,%L,%L,%L,%L,null,%L)',s2,new_p,m,protocol,k),
    'M4 context manifest downgrade refused');
  begin
    v_trial := pg_temp.a6_candidate(3,s2,new_p,m,w1,w2,k);
    if v_trial is null then raise exception 'Context pair not retained'; end if;
    raise exception using errcode='ZX001',message='Rollback synthetic context pair trial';
  exception when sqlstate 'ZX001' then null;
  end;

  v_observed := clock_timestamp()-interval '2 seconds';
  v_context := pg_temp.a6_context(new_p,m,jsonb_build_array(
    pg_temp.a6_context_report('rpl_protocol:999999','999999','context-protocol',v_observed)),
    'rpl_protocol:999999','PROTOCOL_REFERENCE');
  v_bytes := convert_to(v_context::text,'UTF8');
  perform pg_temp.a6_reject(format(
    $q$select pg_temp.a6_observe('rpl_protocol','rpl','999999','on_field_full_time_claim',
      'played',2,1,array['zenit','rubin','zenit'],'context-protocol',989876536,
      null,null,null,null,%L::bytea,%L)$q$,v_bytes,repeat('f',64)),'23514');
  perform pg_temp.a6_reject(format(
    $q$select pg_temp.a6_observe('rpl_protocol','rpl','999999','on_field_full_time_claim',
      'played',2,1,array['zenit','rubin','zenit'],'context-protocol',989876536,
      null,null,null,null,%L::bytea)$q$,
    convert_to(jsonb_set(v_context,'{fixture,sourceMatchId}',to_jsonb('wrong'::text))::text,'UTF8')),
    'M4 context manifest identity mismatch');
  perform pg_temp.a6_reject(format(
    $q$select pg_temp.a6_observe('rpl_protocol','rpl','999999','on_field_full_time_claim',
      'played',2,1,array['zenit','rubin','zenit'],'context-protocol',989876536,
      null,null,null,null,%L::bytea)$q$,
    convert_to(jsonb_set(v_context,'{witnessClaims,0,goals}','[]'::jsonb)::text,'UTF8')),
    'M4 context manifest witness mismatch');
  protocol := pg_temp.a6_observe('rpl_protocol','rpl','999999',
    'on_field_full_time_claim','played',2,1,array['zenit','rubin','zenit'],
    'context-protocol-wrong-provider',989876536,null,null,null,'context-protocol',
    convert_to(jsonb_set(v_context,'{providerClaims,0,bodySha256}',
      to_jsonb(repeat('e',64)))::text,'UTF8'));
  k := pg_temp.a6_observe('rfs_kdk','rfs','scope-synthetic-reviewed',
    'kdk_reviewed_no_adverse_claim','unknown',null,null,null,'k-context-provider',989876537,
    'https://www.rfs.ru/news/999999999',repeat('a',64));
  perform pg_temp.a6_reject(format(
    'select pg_temp.a6_candidate(3,%L,%L,%L,%L,null,%L)',s2,new_p,m,protocol,k),
    'M4 context manifest provider mismatch');
  v_receipt := pg_temp.a6_detached_receipt(
    'ff-m4-2026-27-official-witness-context-v1-sha256-'||encode(sha256(v_bytes),'hex'),
    'official',clock_timestamp()-interval '100 milliseconds');
  protocol := pg_temp.a6_observe('rpl_protocol','rpl','999999',
    'on_field_full_time_claim','played',2,1,array['zenit','rubin','zenit'],
    'context-protocol-corrected',989876538,null,null,null,'context-protocol',v_bytes,
    null,null,null,v_receipt);
  if not exists (select 1 from ff_private.ff_m4_result_observations o
    where o.id=protocol and o.source_context_manifest=v_bytes and
      o.source_context_manifest_sha256=encode(sha256(v_bytes),'hex') and
      o.context_receipt_jwt=v_receipt->>'jwt' and
      o.context_receipt_token_sha256=v_receipt->>'digest' and
      o.context_receipt_audience=v_receipt->>'audience' and
      o.context_receipt_jwk=v_receipt->'jwk' and
      o.context_receipt_issued_at=(v_receipt->>'issuedAt')::timestamptz and
      o.context_receipt_token_sha256<>o.source_token_sha256 and not o.result_attested) then
    raise exception 'Exact context manifest bytes not retained';
  end if;
  -- A new row or claimed issuance time cannot replay the detached JWT.
  perform pg_temp.a6_reject(format(
    $q$select pg_temp.a6_observe('rpl_protocol','rpl','999999',
      'on_field_full_time_claim','played',2,1,array['zenit','rubin','zenit'],
      'context-protocol-replay',989876599,null,null,null,'context-protocol',
      %L::bytea,null,null,null,%L::jsonb)$q$,
    v_bytes,jsonb_set(v_receipt,'{issuedAt}',to_jsonb(clock_timestamp()-interval '100 milliseconds'))),
    '23505');
  v_mutated_bytes := convert_to(jsonb_set(v_context,'{providerClaims,0,observedAt}',
    to_jsonb(clock_timestamp()+interval '1 minute'))::text,'UTF8');
  perform pg_temp.a6_reject(format(
    $q$select pg_temp.a6_observe('rpl_protocol','rpl','999999',
      'on_field_full_time_claim','played',2,1,array['zenit','rubin','zenit'],
      'context-protocol-future',989876598,null,null,null,'context-protocol',
      %L::bytea,null,null,null,%L::jsonb)$q$,
    v_mutated_bytes,pg_temp.a6_detached_receipt(
      'ff-m4-2026-27-official-witness-context-v1-sha256-'||encode(sha256(v_mutated_bytes),'hex'),
      'future',clock_timestamp()-interval '100 milliseconds')),
    'M4 detached context receipt observation mismatch');
  k := pg_temp.a6_observe('rfs_kdk','rfs','scope-synthetic-reviewed',
    'kdk_reviewed_no_adverse_claim','unknown',null,null,null,'k-context-final',989876539,
    'https://www.rfs.ru/news/999999999',repeat('a',64));
  s3 := pg_temp.a6_candidate(3,s2,new_p,m,protocol,null,k);
  if (select count(*) from ff_private.ff_m4_result_candidate_settlements)<>3 or
     not exists (select 1 from ff_private.ff_m4_result_candidate_settlements
       where id=s2 and previous_settlement_id=s1 and state=blocked_state
         and home_goals is null and away_goals is null and blocking_reason='CONTRADICTORY_EVIDENCE') or
     not exists (select 1 from ff_private.ff_m4_result_candidate_settlements
       where id=s3 and previous_settlement_id=s2 and state=candidate_state) or
     not exists (select 1 from ff_private.ff_m4_result_observations
       where id=conflicting and result_kind='unknown') then
    raise exception 'Append-only blocked/corrected lineage was not retained';
  end if;

  -- A later provenance review may revoke a candidate without new raw bytes.
  -- No positive candidate or repeated block can reuse that unchanged cutoff.
  s4 := pg_temp.a6_candidate(4,s3,new_p,m,protocol,null,k,blocked_state,'REVIEW_REQUIRED');
  if not exists (
    select 1 from ff_private.ff_m4_result_candidate_settlements b
    join ff_private.ff_m4_result_candidate_settlements a on a.id=b.previous_settlement_id
    where b.id=s4 and a.id=s3 and b.evidence_cutoff_revision=a.evidence_cutoff_revision
      and b.state=blocked_state and b.home_goals is null and b.away_goals is null
  ) then raise exception 'Same-cutoff fail-closed revocation not retained'; end if;
  perform pg_temp.a6_reject(format(
    'select pg_temp.a6_candidate(5,%L,%L,%L,%L,null,%L)',s4,new_p,m,protocol,k),lineage_error);
  perform pg_temp.a6_reject(format(
    'select pg_temp.a6_candidate(5,%L,%L,%L,%L,null,%L,%L,%L)',
    s4,new_p,m,protocol,k,blocked_state,'REVIEW_REQUIRED'),lineage_error);

  -- An adverse issued decision cannot be cleared by citing itself.
  pending := pg_temp.a6_observe('rfs_kdk','rfs','scope-synthetic-adverse',
    'kdk_adverse','unknown',null,null,null,'adverse',989876517,
    'https://www.rfs.ru/news/999999998',repeat('b',64));
  perform pg_temp.a6_reject(format(
    'select pg_temp.a6_candidate(5,%L,%L,%L,%L,null,%L)',s4,new_p,m,protocol,pending),consistent_error);
  perform pg_temp.a6_reject($q$select pg_temp.a6_observe(
    'rfs_kdk','rfs','scope-synthetic-reviewed','kdk_reviewed_no_adverse_claim','unknown',
    null,null,null,'self-clear',989876518,'https://www.rfs.ru/news/999999998',repeat('b',64))$q$,
    'M4 adverse decision cannot clear itself');

  -- A superseding ABSTAIN is never itself a candidate, even a BLOCKED one.
  alter table ff_private.ff_m4_shadow_entries disable trigger ff_m4_entry_pre_kickoff;
  insert into ff_private.ff_m4_shadow_entries (
    capture_id,model_id,fixture_key,revision,previous_entry_id,
    idempotency_sha256,entry_kind,abstention_reason,committed_at
  ) select e.capture_id,e.model_id,e.fixture_key,2,e.id,repeat('e',64),
    'ABSTAIN','UNKNOWN_MODEL_CLUB_ID',e.committed_at+interval '1 minute'
    from ff_private.ff_m4_shadow_entries e where e.id=v_entry returning id into v_abstain;
  alter table ff_private.ff_m4_shadow_entries enable trigger ff_m4_entry_pre_kickoff;
  k := pg_temp.a6_observe('rfs_kdk','rfs','scope-synthetic-reviewed',
    'kdk_reviewed_no_adverse_claim','unknown',null,null,null,'new-decision',989876518,
    'https://www.rfs.ru/news/999999997',repeat('c',64));
  perform pg_temp.a6_reject(format(
    'select pg_temp.a6_candidate(5,%L,%L,%L,%L,null,%L,%L,null,%L)',
    s4,new_p,m,protocol,k,candidate_state,v_abstain),
    'M4 candidate lacks valid pregame FORECAST or evidence');
  perform pg_temp.a6_reject(format(
    'select pg_temp.a6_candidate(5,%L,%L,%L,%L,null,%L)',s4,new_p,m,protocol,k),consistent_error);

  -- V1 scope manifests are incomplete: exact bytes, never clearance.
  v_observed := clock_timestamp()-interval '1 second';
  select jsonb_build_object('schema','ff-m4-kdk-scope-v1',
    'fixture',jsonb_build_object('fixtureKey',c.fixture_key,'sourceMatchId',t.source_match_id,
      'competition',c.competition,'season',c.season,'round',15,'kickoffAt',c.kickoff_at,
      'homeClub',c.home_club_key,'awayClub',c.away_club_key),
    'scopeFrom',c.kickoff_at,'scopeThrough',v_observed,
    'latestEvidenceAt',v_observed,'inspectedAt',v_observed,
    'knownPendingAgenda',false,'scopeComplete',false,
    'classification','PRIVATE_KDK_SCOPE_UNREVIEWED',
    'documents',jsonb_build_array(jsonb_build_object('kind','ARCHIVE',
      'locator','https://www.rfs.ru/archive?tags=16',
      'bodySha256',encode(sha256(convert_to('synthetic-body:kdk-v1','UTF8')),'hex'),
      'observedAt',v_observed,'issuedAt',null,'disposition',null,'fixtureKey',null)))
    into v_context from ff_private.ff_m4_future_captures c
    join ff_private.ff_m4_time_proofs t on t.capture_id=c.id
    where c.id=v_cap;
  v_bytes := convert_to(v_context::text,'UTF8');
  perform pg_temp.a6_reject(format(
    $q$select pg_temp.a6_observe('rfs_kdk','rfs','scope-synthetic-v1','kdk_ambiguous','unknown',
      null,null,null,'kdk-v1',989876540,null,null,%L::timestamptz,null,null,null,%L::bytea,%L)$q$,
    v_observed,v_bytes,repeat('f',64)),'23514');
  perform pg_temp.a6_reject(format(
    $q$select pg_temp.a6_observe('rfs_kdk','rfs','scope-synthetic-v1','kdk_ambiguous','unknown',
      null,null,null,'kdk-v1',989876540,null,null,%L::timestamptz,null,null,null,%L::bytea)$q$,
    v_observed,convert_to(jsonb_set(v_context,'{scopeComplete}','true'::jsonb)::text,'UTF8')),
    'M4 KDK scope manifest identity or clock mismatch');
  perform pg_temp.a6_reject(format(
    $q$select pg_temp.a6_observe('rfs_kdk','rfs','scope-synthetic-v1','kdk_ambiguous','unknown',
      null,null,null,'kdk-v1',989876540,null,null,%L::timestamptz,null,null,null,%L::bytea)$q$,
    v_observed,convert_to(jsonb_set(v_context,'{documents,0,bodySha256}',
       to_jsonb(repeat('f',64)))::text,'UTF8')),
    'M4 KDK scope manifest archive mismatch');
  perform pg_temp.a6_reject(format(
    $q$select pg_temp.a6_observe('rfs_kdk','rfs','scope-synthetic-v1','kdk_pending','unknown',
      null,null,null,'kdk-v1',989876540,null,null,%L::timestamptz,null,null,null,%L::bytea)$q$,
    v_observed,v_bytes),'M4 KDK scope manifest classification mismatch');
  perform pg_temp.a6_reject(format(
    $q$select pg_temp.a6_observe('rfs_kdk','rfs','scope-synthetic-v1','kdk_reviewed_no_adverse_claim','unknown',
      null,null,null,'kdk-v1',989876540,null,null,%L::timestamptz,null,null,null,%L::bytea)$q$,
    v_observed,v_bytes),'M4 KDK scope manifest clearance or downgrade refused');
  v_receipt := pg_temp.a6_detached_receipt(
    'ff-m4-2026-27-kdk-scope-v1-sha256-'||encode(sha256(v_bytes),'hex'),
    'kdk',v_observed);
  -- Each detached receipt must be complete, distinct and bound to its own manifest.
  perform pg_temp.a6_reject(format(
    v_kdk_receipt_command,v_observed,null,v_receipt),'23514');
  perform pg_temp.a6_reject(format(
    v_kdk_receipt_command,v_observed,v_bytes,v_receipt-'jwk'),'23514');
  perform pg_temp.a6_reject(format(
    v_kdk_receipt_command,v_observed,v_bytes,
    jsonb_set(v_receipt,'{audience}',to_jsonb(
      'ff-m4-2026-27-official-witness-context-v1-sha256-'||encode(sha256(v_bytes),'hex')))),
    '23514');
  perform pg_temp.a6_reject(format(
    v_kdk_receipt_command,v_observed,v_bytes,
    jsonb_set(v_receipt,'{digest}',to_jsonb(repeat('f',64)))),'23514');
  perform pg_temp.a6_reject(format(
    v_kdk_receipt_command,v_observed,v_bytes,
    v_receipt||jsonb_build_object('jwt',repeat('synthetic-token-',32)||'kdk-v1',
      'digest',encode(sha256(convert_to(repeat('synthetic-token-',32)||'kdk-v1','UTF8')),'hex'))),
    '23514');
  perform pg_temp.a6_reject(format(
    v_kdk_receipt_command,v_observed,v_bytes,
    jsonb_set(v_receipt,'{issuedAt}',to_jsonb(v_observed-interval '1 second'))),
    'M4 detached context receipt clock mismatch');
  perform pg_temp.a6_reject(format(
    v_kdk_receipt_command,v_observed,v_bytes,
    jsonb_set(v_receipt,'{issuedAt}',to_jsonb(clock_timestamp()+interval '1 minute'))),
    'M4 detached context receipt clock mismatch');
  k := pg_temp.a6_observe('rfs_kdk','rfs','scope-synthetic-v1','kdk_ambiguous','unknown',
    null,null,null,'kdk-v1',989876540,null,null,v_observed,null,null,null,v_bytes,
    null,v_receipt);
  if not exists (select 1 from ff_private.ff_m4_result_observations o
    where o.id=k and o.kdk_scope_manifest=v_bytes
      and o.kdk_scope_sha256=encode(sha256(v_bytes),'hex')
      and o.context_receipt_jwt=v_receipt->>'jwt'
      and o.context_receipt_token_sha256=v_receipt->>'digest'
      and o.context_receipt_audience=v_receipt->>'audience' and not o.result_attested) then
    raise exception 'Exact KDK scope manifest bytes not retained';
  end if;
  perform pg_temp.a6_reject($q$select pg_temp.a6_observe(
    'rfs_kdk','rfs','scope-synthetic-reviewed','kdk_reviewed_no_adverse_claim','unknown',
    null,null,null,'kdk-v1-downgrade',989876541,'https://www.rfs.ru/news/999999996',
    repeat('d',64))$q$,'M4 KDK scope manifest clearance or downgrade refused');

  -- Keep adverse disposition linkage explicit; a different decision hash or
  -- a duplicate document cannot stand in for the selected adverse decision.
  v_observed := clock_timestamp()-interval '1 second';
  v_reports := jsonb_build_array(
    jsonb_set(v_context->'documents'->0,'{observedAt}',to_jsonb(v_observed)),
    jsonb_build_object('kind','DECISION','locator','https://www.rfs.ru/news/999999995',
      'bodySha256',repeat('e',64),'observedAt',v_observed,
      'issuedAt',v_observed,'disposition','ADVERSE',
      'fixtureKey',v_context#>>'{fixture,fixtureKey}'));
  v_context := v_context || jsonb_build_object(
    'scopeThrough',v_observed,'latestEvidenceAt',v_observed,'inspectedAt',v_observed,
    'documents',v_reports,'classification','PRIVATE_KDK_ADVERSE_CLAIM_BLOCKED');
  v_bytes := convert_to(v_context::text,'UTF8');
  perform pg_temp.a6_reject(format(
    $q$select pg_temp.a6_observe('rfs_kdk','rfs','scope-synthetic-v1','kdk_adverse','unknown',
      null,null,null,'kdk-v1-adverse',989876542,'https://www.rfs.ru/news/999999995',
      %L,%L::timestamptz,'kdk-v1',null,null,%L::bytea)$q$,
    repeat('f',64),v_observed,v_bytes),'M4 KDK scope manifest required document missing');
  perform pg_temp.a6_reject(format(
    $q$select pg_temp.a6_observe('rfs_kdk','rfs','scope-synthetic-v1','kdk_adverse','unknown',
      null,null,null,'kdk-v1-adverse',989876542,'https://www.rfs.ru/news/999999995',
      %L,%L::timestamptz,'kdk-v1',null,null,%L::bytea)$q$,
    repeat('e',64),v_observed,convert_to(jsonb_set(v_context,'{documents}',
      v_reports || jsonb_build_array(v_reports->1))::text,'UTF8')),
    'M4 KDK scope manifest duplicate or missing documents');
  k := pg_temp.a6_observe('rfs_kdk','rfs','scope-synthetic-v1','kdk_adverse','unknown',
    null,null,null,'kdk-v1-adverse',989876542,'https://www.rfs.ru/news/999999995',
    repeat('e',64),v_observed,'kdk-v1',null,null,v_bytes);
  if not exists (select 1 from ff_private.ff_m4_result_observations o
    where o.id=k and o.status='kdk_adverse' and o.kdk_scope_manifest=v_bytes
      and o.kdk_decision_sha256=repeat('e',64) and not o.result_attested) then
    raise exception 'Adverse KDK scope decision linkage not retained';
  end if;

  -- Even structurally valid rows cannot be authorized, edited, or truncated.
  perform pg_temp.a6_reject(format(
    'update ff_private.ff_m4_result_observations set result_kind=%L where id=%L','played',p),
    'Source snapshot history is append-only');
  perform pg_temp.a6_reject(format(
    'update ff_private.ff_m4_result_candidate_settlements set scoring_authorized=true where id=%L',s3),
    'Source snapshot history is append-only');
  perform pg_temp.a6_reject('delete from ff_private.ff_m4_result_candidate_settlements',
    'Source snapshot history is append-only');
  perform pg_temp.a6_reject('truncate ff_private.ff_m4_result_observations cascade',
    'Source snapshot history is append-only');
end;
$m4$;
-- Synthetic manual claim only. No raw publisher bytes or manual JWT.
create function pg_temp.a6_manual_manifest(p_primary uuid,p_other uuid)
returns jsonb language sql as $test$
  select jsonb_build_object(
    'schema','ff-m4-manual-review-v1','method','MANUAL_DIRECT_REVIEW',
    'classification','PRIVATE_MANUAL_WITNESS_INCOMPLETE',
    'sourceMatchId',t.source_match_id,'inspectedAt',clock_timestamp(),
    'manualFacts',jsonb_build_object('fixtureKey',c.fixture_key,'season',c.season,
      'round',15,'kickoffAt',c.kickoff_at,'homeClub',c.home_club_key,
      'awayClub',c.away_club_key,'publisherProvenance','UNRESOLVED',
      'witnesses','[]'::jsonb,'discipline',null),
    'providerClaims',jsonb_build_array(
      jsonb_build_object('issuer',p.source_issuer,'sourceFixtureRef',p.source_fixture_ref,
        'bodySha256',p.source_response_sha256,'observedAt',p.source_issued_at,
        'status',p.status,'resultKind',p.result_kind,'score',array[p.home_goals,p.away_goals]),
      jsonb_build_object('issuer',m.source_issuer,'sourceFixtureRef',m.source_fixture_ref,
        'bodySha256',m.source_response_sha256,'observedAt',m.source_issued_at,
        'status',m.status,'resultKind',m.result_kind,'score',array[m.home_goals,m.away_goals])))
  from ff_private.ff_m4_result_observations p
  join ff_private.ff_m4_result_observations m on m.capture_id=p.capture_id
  join ff_private.ff_m4_future_captures c on c.id=p.capture_id
  join ff_private.ff_m4_time_proofs t on t.capture_id=c.id
  where p.id=p_primary and m.id=p_other;
$test$;

create function pg_temp.a6_manual(p_primary uuid,p_other uuid,p_manifest jsonb,p_run bigint)
returns uuid language plpgsql as $test$
declare v_id uuid;
begin
  insert into ff_private.ff_m4_manual_result_reviews (
    capture_id,primary_observation_id,corroboration_observation_id,
    manifest_bytes,manifest_sha256,classification,import_actor,import_actor_id,
    github_run_id,github_run_attempt,code_sha,evidence_revision,imported_at)
  select p.capture_id,p_primary,p_other,convert_to(p_manifest::text,'UTF8'),
    encode(sha256(convert_to(p_manifest::text,'UTF8')),'hex'),
    p_manifest->>'classification','StanleyLl0yd',131160519,p_run,1,p.code_sha,
    999,'2010-01-01'::timestamptz
  from ff_private.ff_m4_result_observations p where p.id=p_primary
  returning id into v_id;
  return v_id;
end;
$test$;

do $test$
declare
  p uuid;
  m uuid;
  c uuid;
  x uuid;
  k uuid;
  v_cutoff integer;
  v_manifest jsonb;
  v_previous ff_private.ff_m4_result_candidate_settlements%rowtype;
  v_blocked uuid;
begin
  select capture_id,id into c,p from ff_private.ff_m4_result_observations
    where source_issuer='openfoot' order by observation_revision desc limit 1;
  select id into m from ff_private.ff_m4_result_observations
    where capture_id=c and source_issuer='matchtv' order by observation_revision desc limit 1;
  v_cutoff := ff_private.ff_m4_current_evidence_revision(c);
  v_manifest := pg_temp.a6_manual_manifest(p,m);
  perform pg_temp.a6_reject(format(
    'select pg_temp.a6_manual(%L,%L,%L,989876600)',p,m,
    jsonb_set(v_manifest,'{providerClaims,0,bodySha256}',to_jsonb(repeat('f',64)))),
    'M4 manual review provider manifest mismatch');
  perform pg_temp.a6_reject(format(
    'select pg_temp.a6_manual(%L,%L,%L,989876600)',p,m,
    jsonb_set(v_manifest,'{manualFacts,season}',to_jsonb('invalid'::text))),
    'M4 manual review identity or clock mismatch');
  x := pg_temp.a6_manual(p,m,v_manifest,989876600);
  if not exists (select 1 from ff_private.ff_m4_manual_result_reviews
    where id=x and evidence_revision=v_cutoff+1
      and imported_at>='2026-07-01'::timestamptz and not publisher_authenticated
      and not scoring_authorized and not settlement_authorized) then
    raise exception 'M4 shared manual cutoff or import clock failed';
  end if;
  perform pg_temp.a6_reject(format(
    'select pg_temp.a6_manual(%L,%L,%L,989876601)',p,m,v_manifest),'23505');
  perform pg_temp.a6_reject(format(
    'select pg_temp.a6_manual(%L,%L,%L,989876602)',p,m,
    jsonb_set(v_manifest,'{inspectedAt}',to_jsonb(clock_timestamp()))),'23505');
  -- Existing automatic lineage cannot bypass the manual route.
  select * into v_previous from ff_private.ff_m4_result_candidate_settlements
    where capture_id=c order by revision desc limit 1;
  perform pg_temp.a6_reject(format(
    'select pg_temp.a6_candidate(%s,%L,%L,%L,%L,null,%L)',
    v_previous.revision+1,v_previous.id,p,m,v_previous.official_observation_id,
    v_previous.kdk_observation_id),'M4 manual evidence requires hybrid candidate review');
  insert into ff_private.ff_m4_result_candidate_settlements (
    capture_id,shadow_entry_id,revision,previous_settlement_id,state,blocking_reason,
    manual_review_id)
  values(c,v_previous.shadow_entry_id,v_previous.revision+1,v_previous.id,
    'PRIVATE_RESULT_BLOCKED','REVIEW_REQUIRED',x) returning id into v_blocked;
  if not exists (select 1 from ff_private.ff_m4_result_candidate_settlements
    where id=v_blocked and evidence_cutoff_revision=v_cutoff+1 and manual_review_id=x) then
    raise exception 'M4 blocked lineage did not consume shared manual cutoff';
  end if;
  k := pg_temp.a6_observe('matchtv','matchtv','matchtv:123456789',
    'score_displayed_unverified','unknown',2,1,null,'manual-cutoff-next',989876603);
  if not exists (select 1 from ff_private.ff_m4_result_observations
    where id=k and observation_revision=v_cutoff+2)
     or ff_private.ff_m4_current_evidence_revision(c)<>v_cutoff+2 then
    raise exception 'M4 automatic append did not share manual evidence ordinal';
  end if;
  perform pg_temp.a6_reject(format(
    'select pg_temp.a6_manual(%L,%L,%L,989876604)',p,m,v_manifest),
    'M4 manual review lacks current provider pair');
  perform pg_temp.a6_reject('update ff_private.ff_m4_manual_result_reviews set scoring_authorized=true',
    'Source snapshot history is append-only');
  perform pg_temp.a6_reject('delete from ff_private.ff_m4_manual_result_reviews',
    'Source snapshot history is append-only');
  perform pg_temp.a6_reject('truncate ff_private.ff_m4_manual_result_reviews cascade',
    'Source snapshot history is append-only');
end;
$test$;


-- Disposable role probe: row locks need narrowly scoped UPDATE ACLs and
-- RLS visibility, but must not permit mutation of the immutable A5 ledger.
create role ff_m4_a6_ci_lock_probe nologin noinherit nosuperuser
  nocreatedb nocreaterole nobypassrls;
grant usage on schema ff_private to ff_m4_a6_ci_lock_probe;
grant select on ff_private.ff_m4_future_captures,
  ff_private.ff_m4_time_proofs, ff_private.ff_m4_shadow_entries
  to ff_m4_a6_ci_lock_probe;

create policy a6_ci_lock_read on ff_private.ff_m4_future_captures
  for select to ff_m4_a6_ci_lock_probe using (true);
create policy a6_ci_lock_read on ff_private.ff_m4_time_proofs
  for select to ff_m4_a6_ci_lock_probe using (true);
create policy a6_ci_lock_read on ff_private.ff_m4_shadow_entries
  for select to ff_m4_a6_ci_lock_probe using (true);

set local role ff_m4_a6_ci_lock_probe;
do $test$
declare
  rel regclass;
  v_id uuid;
begin
  foreach rel in array array[
    'ff_private.ff_m4_future_captures'::regclass,
    'ff_private.ff_m4_time_proofs'::regclass,
    'ff_private.ff_m4_shadow_entries'::regclass
  ] loop
    execute format('select id from %s limit 1',rel) into v_id;
    if v_id is null then
      raise exception 'A6 lock probe lacks visible synthetic row';
    end if;
    begin
      execute format('select id from %s limit 1 for update',rel) into v_id;
      raise exception 'A6 SELECT-only role unexpectedly obtained row lock';
    exception when insufficient_privilege then
      null;
    end;
    begin
      execute format('select id from %s limit 1 for share',rel) into v_id;
      raise exception 'A6 SELECT-only role unexpectedly obtained share lock';
    exception when insufficient_privilege then
      null;
    end;
  end loop;
end;
$test$;
reset role;

grant update (id) on ff_private.ff_m4_future_captures to ff_m4_a6_ci_lock_probe;
grant update (id) on ff_private.ff_m4_time_proofs to ff_m4_a6_ci_lock_probe;
grant update (id) on ff_private.ff_m4_shadow_entries to ff_m4_a6_ci_lock_probe;

set local role ff_m4_a6_ci_lock_probe;
do $test$
declare
  rel regclass;
  v_id uuid;
begin
  foreach rel in array array[
    'ff_private.ff_m4_future_captures'::regclass,
    'ff_private.ff_m4_time_proofs'::regclass,
    'ff_private.ff_m4_shadow_entries'::regclass
  ] loop
    execute format('select id from %s limit 1 for update',rel) into v_id;
    if v_id is not null then
      raise exception 'A6 lock ignored missing UPDATE RLS policy';
    end if;
    execute format('select id from %s limit 1 for share',rel) into v_id;
    if v_id is not null then
      raise exception 'A6 share lock ignored missing UPDATE RLS policy';
    end if;
  end loop;
end;
$test$;
reset role;

create policy a6_ci_lock_update on ff_private.ff_m4_future_captures
  for update to ff_m4_a6_ci_lock_probe using (true) with check (false);
create policy a6_ci_lock_update on ff_private.ff_m4_time_proofs
  for update to ff_m4_a6_ci_lock_probe using (true) with check (false);
create policy a6_ci_lock_update on ff_private.ff_m4_shadow_entries
  for update to ff_m4_a6_ci_lock_probe using (true) with check (false);

set local role ff_m4_a6_ci_lock_probe;
do $test$
declare
  rel regclass;
  v_id uuid;
begin
  foreach rel in array array[
    'ff_private.ff_m4_future_captures'::regclass,
    'ff_private.ff_m4_time_proofs'::regclass,
    'ff_private.ff_m4_shadow_entries'::regclass
  ] loop
    if has_table_privilege(current_user,rel,'UPDATE')
       or has_table_privilege(current_user,rel,'INSERT')
       or has_table_privilege(current_user,rel,'DELETE')
       or has_table_privilege(current_user,rel,'TRUNCATE')
       or not has_column_privilege(current_user,rel,'id','UPDATE')
       or exists (
         select 1 from pg_attribute a
         where a.attrelid=rel and a.attnum>0 and not a.attisdropped
           and a.attname<>'id'
           and has_column_privilege(current_user,rel,a.attname,'UPDATE')
       ) then
      raise exception 'A6 lock probe has unexpected privileges';
    end if;
    execute format('select id from %s limit 1 for update',rel) into v_id;
    if v_id is null then
      raise exception 'A6 constrained role could not obtain row lock';
    end if;
    execute format('select id from %s limit 1 for share',rel) into v_id;
    if v_id is null then
      raise exception 'A6 constrained role could not obtain share lock';
    end if;
    begin
      execute format('update %s set id=id where id=$1',rel) using v_id;
      raise exception 'A6 constrained role unexpectedly mutated A5 ledger';
    exception when raise_exception then
      if sqlerrm<>'Source snapshot history is append-only' then
        raise;
      end if;
    end;
  end loop;
end;
$test$;
reset role;
\echo 'PASS: disposable non-owner A5 row locks with immutable mutation denial'


-- Disposable invoker probe, not an operational writer or verified receipts.
grant select,insert on ff_private.ff_m4_result_observations,
  ff_private.ff_m4_manual_result_reviews,
  ff_private.ff_m4_result_candidate_settlements to ff_m4_a6_ci_lock_probe;
grant execute on function ff_private.ff_m4_current_evidence_revision(uuid)
  to ff_m4_a6_ci_lock_probe;
create policy a6_ci_append_read on ff_private.ff_m4_result_observations
  for select to ff_m4_a6_ci_lock_probe using (true);
create policy a6_ci_append_read on ff_private.ff_m4_manual_result_reviews
  for select to ff_m4_a6_ci_lock_probe using (true);
create policy a6_ci_append_read on ff_private.ff_m4_result_candidate_settlements
  for select to ff_m4_a6_ci_lock_probe using (true);
create policy a6_ci_append_insert on ff_private.ff_m4_result_observations
  for insert to ff_m4_a6_ci_lock_probe with check (true);
create policy a6_ci_append_insert on ff_private.ff_m4_manual_result_reviews
  for insert to ff_m4_a6_ci_lock_probe with check (true);
create policy a6_ci_append_insert on ff_private.ff_m4_result_candidate_settlements
  for insert to ff_m4_a6_ci_lock_probe with check (true);

set local role ff_m4_a6_ci_lock_probe;
do $test$
declare
  rel regclass;
  v_cap ff_private.ff_m4_future_captures%rowtype;
  v_proof ff_private.ff_m4_time_proofs%rowtype;
  v_previous ff_private.ff_m4_result_candidate_settlements%rowtype;
  v_obs ff_private.ff_m4_result_observations%rowtype;
  v_primary ff_private.ff_m4_result_observations%rowtype;
  v_other ff_private.ff_m4_result_observations%rowtype;
  v_manual ff_private.ff_m4_manual_result_reviews%rowtype;
  v_blocked ff_private.ff_m4_result_candidate_settlements%rowtype;
  v_manifest jsonb;
  v_bytes bytea;
  v_inspected timestamptz;
  v_token text;
  v_issuer text;
  v_cutoff integer;
  v_before_observations bigint;
  v_before_manual bigint;
  v_before_candidates bigint;
  v_run constant bigint := 989876605;
  v_code constant text := repeat('7',40);
  v_abort constant text := 'A6 disposable intentional rollback sentinel';
  v_aborted boolean;
begin
  foreach rel in array array[
    'ff_private.ff_m4_result_observations'::regclass,
    'ff_private.ff_m4_manual_result_reviews'::regclass,
    'ff_private.ff_m4_result_candidate_settlements'::regclass
  ] loop
    if not has_table_privilege(current_user,rel,'SELECT')
       or not has_table_privilege(current_user,rel,'INSERT')
       or has_any_column_privilege(current_user,rel,'UPDATE')
       or has_table_privilege(current_user,rel,'DELETE')
       or has_table_privilege(current_user,rel,'TRUNCATE') then
      raise exception 'A6 disposable append role has unexpected ACL';
    end if;
  end loop;
  select * into strict v_cap from ff_private.ff_m4_future_captures
    where fixture_key=concat('rpl-','synthetic-a6-result-1') for update;
  select * into strict v_proof from ff_private.ff_m4_time_proofs
    where capture_id=v_cap.id for share;
  select * into strict v_previous from ff_private.ff_m4_result_candidate_settlements
    where capture_id=v_cap.id order by revision desc limit 1;
  v_cutoff := ff_private.ff_m4_current_evidence_revision(v_cap.id);
  select count(*) into v_before_observations from ff_private.ff_m4_result_observations
    where capture_id=v_cap.id;
  select count(*) into v_before_manual from ff_private.ff_m4_manual_result_reviews
    where capture_id=v_cap.id;
  select count(*) into v_before_candidates from ff_private.ff_m4_result_candidate_settlements
    where capture_id=v_cap.id;

  -- First pass is deliberately aborted after all inserts; the identical run
  -- and synthetic token strings must then be reusable only because it rolled back.
  for pass in 1..2 loop
    v_aborted := false;
    begin
      foreach v_issuer in array array['openfoot','matchtv'] loop
        v_token := repeat('synthetic-invoker-token-',24)||v_issuer;
        insert into ff_private.ff_m4_result_observations (
          capture_id,source_issuer,source_publisher,source_fixture_ref,
          source_response_sha256,source_oidc_jwt,source_jwk,source_token_sha256,
          source_issued_at,github_run_id,github_run_attempt,code_sha,
          fixture_key,kickoff_at,home_club_key,away_club_key,
          status,result_kind,home_goals,away_goals)
        values (v_cap.id,v_issuer,v_issuer,
          case when v_issuer='openfoot' then v_proof.source_match_id
               else 'matchtv:123456789' end,
          encode(sha256(convert_to('synthetic-invoker-body:'||v_issuer,'UTF8')),'hex'),
          v_token,jsonb_build_object('kid','synthetic','kty','RSA'),
          encode(sha256(convert_to(v_token,'UTF8')),'hex'),clock_timestamp(),
          v_run,1,v_code,v_cap.fixture_key,v_cap.kickoff_at,
          v_cap.home_club_key,v_cap.away_club_key,
          'score_displayed_unverified','unknown',2,1)
        returning * into v_obs;
        if v_issuer='openfoot' then v_primary := v_obs;
        else v_other := v_obs; end if;
      end loop;

      v_inspected := clock_timestamp();
      select jsonb_build_object(
        'schema','ff-m4-manual-review-v1','method','MANUAL_DIRECT_REVIEW',
        'classification','PRIVATE_MANUAL_WITNESS_INCOMPLETE',
        'sourceMatchId',v_proof.source_match_id,'inspectedAt',v_inspected,
        'manualFacts',jsonb_build_object('fixtureKey',v_cap.fixture_key,
          'season',v_cap.season,'round',15,'kickoffAt',v_cap.kickoff_at,
          'homeClub',v_cap.home_club_key,'awayClub',v_cap.away_club_key,
          'publisherProvenance','UNRESOLVED','witnesses','[]'::jsonb,
          'discipline',jsonb_build_object('scopeFrom',v_cap.kickoff_at,
            'scopeThrough',v_inspected,'reviewedAt',v_inspected,
            'archive','https://www.rfs.ru/archive?tags=16',
            'appealArchive','https://www.rfs.ru/archive?tags=22',
            'coverage','INCOMPLETE','documents','[]'::jsonb)),
        'providerClaims',jsonb_agg(jsonb_build_object(
          'issuer',o.source_issuer,'sourceFixtureRef',o.source_fixture_ref,
          'bodySha256',o.source_response_sha256,'observedAt',o.source_issued_at,
          'status',o.status,'resultKind',o.result_kind,'score',array[o.home_goals,o.away_goals])
          order by case when o.source_issuer='openfoot' then 0 else 1 end))
      into v_manifest from ff_private.ff_m4_result_observations o
      where o.id in (v_primary.id,v_other.id);
      v_bytes := convert_to(v_manifest::text,'UTF8');
      insert into ff_private.ff_m4_manual_result_reviews (
        capture_id,primary_observation_id,corroboration_observation_id,
        manifest_bytes,manifest_sha256,classification,import_actor,import_actor_id,
        github_run_id,github_run_attempt,code_sha)
      values (v_cap.id,v_primary.id,v_other.id,v_bytes,
        encode(sha256(v_bytes),'hex'),'PRIVATE_MANUAL_WITNESS_INCOMPLETE',
        'StanleyLl0yd',131160519,v_run,1,v_code)
      returning * into v_manual;
      insert into ff_private.ff_m4_result_candidate_settlements (
        capture_id,shadow_entry_id,revision,previous_settlement_id,state,blocking_reason,
        primary_observation_id,corroboration_observation_id,manual_review_id)
      values (v_cap.id,v_previous.shadow_entry_id,v_previous.revision+1,v_previous.id,
        'PRIVATE_RESULT_BLOCKED','REVIEW_REQUIRED',v_primary.id,v_other.id,v_manual.id)
      returning * into v_blocked;

      if v_primary.observation_revision<>v_cutoff+1
         or v_other.observation_revision<>v_cutoff+2
         or v_manual.evidence_revision<>v_cutoff+3
         or v_blocked.evidence_cutoff_revision<>v_cutoff+3
         or ff_private.ff_m4_current_evidence_revision(v_cap.id)<>v_cutoff+3
         or v_manual.manifest_bytes is distinct from v_bytes
         or v_manual.manifest_sha256 is distinct from encode(sha256(v_bytes),'hex')
         or v_manual.facts_replay_sha256 is distinct from
           encode(sha256(convert_to((v_manifest->'manualFacts')::text,'UTF8')),'hex')
         or v_manual.github_run_id<>v_run or v_manual.github_run_attempt<>1
         or v_primary.github_run_id<>v_run or v_other.github_run_id<>v_run
         or v_primary.github_run_attempt<>1 or v_other.github_run_attempt<>1
         or v_manual.code_sha<>v_code or v_primary.code_sha<>v_code or v_other.code_sha<>v_code
         or v_manual.publisher_authenticated or v_manual.github_digest_time_attested
         or v_manual.scoring_authorized or v_manual.settlement_authorized
         or v_primary.result_attested or v_other.result_attested
         or v_blocked.state<>'PRIVATE_RESULT_BLOCKED'
         or v_blocked.home_goals is not null or v_blocked.away_goals is not null
         or v_blocked.scoring_authorized or v_blocked.settlement_authorized
         or v_blocked.played_final_attested or v_blocked.kdk_clearance_attested
         or v_blocked.model_approved or v_blocked.publication_allowed
         or v_blocked.holdout_2025_26_read
         or not exists (select 1 from ff_private.ff_m4_manual_result_reviews
                        where id=v_manual.id and manifest_bytes=v_bytes)
         or not exists (select 1 from ff_private.ff_m4_result_candidate_settlements
                        where id=v_blocked.id and manual_review_id=v_manual.id
                          and shadow_entry_id=v_previous.shadow_entry_id) then
        raise exception 'A6 disposable append readback mismatch';
      end if;
      if pass=1 then raise exception using message=v_abort; end if;
    exception when raise_exception then
      if pass<>1 or sqlerrm<>v_abort then raise; end if;
      v_aborted := true;
    end;
    if pass=1 and (not v_aborted
       or ff_private.ff_m4_current_evidence_revision(v_cap.id)<>v_cutoff
       or (select count(*) from ff_private.ff_m4_result_observations
           where capture_id=v_cap.id)<>v_before_observations
       or (select count(*) from ff_private.ff_m4_manual_result_reviews
           where capture_id=v_cap.id)<>v_before_manual
       or (select count(*) from ff_private.ff_m4_result_candidate_settlements
           where capture_id=v_cap.id)<>v_before_candidates) then
      raise exception 'A6 disposable rollback left partial evidence';
    end if;
  end loop;
  if (select count(*) from ff_private.ff_m4_result_observations
      where capture_id=v_cap.id)<>v_before_observations+2
     or (select count(*) from ff_private.ff_m4_manual_result_reviews
         where capture_id=v_cap.id)<>v_before_manual+1
     or (select count(*) from ff_private.ff_m4_result_candidate_settlements
         where capture_id=v_cap.id)<>v_before_candidates+1 then
    raise exception 'A6 disposable retry did not retain exactly one batch';
  end if;
end;
$test$;
reset role;
\echo 'PASS: disposable non-owner append, blocked readback and atomic rollback/retry'


do $test$
declare
  v_cap uuid;
  v_abstain uuid;
  v_previous ff_private.ff_m4_result_candidate_settlements%rowtype;
  v_next ff_private.ff_m4_result_candidate_settlements%rowtype;
  v_primary uuid;
  v_cutoff integer;
  v_count bigint;
  v_constraint text;
begin
  select id into strict v_cap from ff_private.ff_m4_future_captures
    where fixture_key=concat('rpl-','synthetic-a6-result-1');
  select id into strict v_abstain from ff_private.ff_m4_shadow_entries
    where capture_id=v_cap and entry_kind='ABSTAIN';
  select * into strict v_previous from ff_private.ff_m4_result_candidate_settlements
    where capture_id=v_cap order by revision desc limit 1;
  if v_previous.revision>=100 or v_previous.state<>'PRIVATE_RESULT_BLOCKED' then
    raise exception 'A6 revision ceiling fixture invalid';
  end if;
  v_primary := pg_temp.a6_observe('openfoot','openfoot','match-synthetic-a6',
    'score_displayed_unverified','unknown',2,1,null,'ceiling-start',989877000,
    null,null,clock_timestamp());
  perform pg_temp.a6_reject(format(
    'select pg_temp.a6_candidate(%s,%L,%L,null,null,null,null,%L,%L,%L)',
    v_previous.revision+1,v_previous.id,v_primary,
    'PRIVATE_RESULT_BLOCKED','SUPERSEDED_FORECAST',v_abstain),
    'M4 candidate lacks valid pregame FORECAST or evidence');

  for rev in v_previous.revision+1..100 loop
    if rev>v_previous.revision+1 then
      raise exception 'A6 revision ceiling lost predecessor';
    end if;
    if rev>1 and ff_private.ff_m4_current_evidence_revision(v_cap)=
      v_previous.evidence_cutoff_revision then
      v_primary := pg_temp.a6_observe('openfoot','openfoot','match-synthetic-a6',
        'score_displayed_unverified','unknown',2,1,null,'ceiling-'||rev,989877000+rev,
        null,null,clock_timestamp());
    end if;
    insert into ff_private.ff_m4_result_candidate_settlements (
      capture_id,shadow_entry_id,revision,previous_settlement_id,state,
      blocking_reason,primary_observation_id)
    values (v_cap,v_previous.shadow_entry_id,rev,v_previous.id,
      'PRIVATE_RESULT_BLOCKED','SUPERSEDED_FORECAST',v_primary)
    returning * into v_next;
    if v_next.revision<>rev or v_next.previous_settlement_id is distinct from v_previous.id
       or v_next.shadow_entry_id is distinct from v_previous.shadow_entry_id
       or v_next.evidence_cutoff_revision<>v_previous.evidence_cutoff_revision+1
       or v_next.state<>'PRIVATE_RESULT_BLOCKED'
       or v_next.home_goals is not null or v_next.away_goals is not null
       or v_next.settlement_authorized or v_next.scoring_authorized
       or v_next.played_final_attested or v_next.kdk_clearance_attested
       or v_next.model_approved or v_next.publication_allowed
       or v_next.holdout_2025_26_read then
      raise exception 'A6 revision ceiling lineage/readback mismatch';
    end if;
    v_previous := v_next;
  end loop;

  v_cutoff := ff_private.ff_m4_current_evidence_revision(v_cap);
  select count(*) into v_count from ff_private.ff_m4_result_observations
    where capture_id=v_cap;
  if v_previous.revision<>100 or (select count(*) from
      ff_private.ff_m4_result_candidate_settlements where capture_id=v_cap)<>100 then
    raise exception 'A6 revision ceiling not reached';
  end if;
  begin
    v_primary := pg_temp.a6_observe('openfoot','openfoot','match-synthetic-a6',
      'score_displayed_unverified','unknown',2,1,null,'ceiling-overflow',989877101,
      null,null,clock_timestamp());
    insert into ff_private.ff_m4_result_candidate_settlements (
      capture_id,shadow_entry_id,revision,previous_settlement_id,state,
      blocking_reason,primary_observation_id)
    values (v_cap,v_previous.shadow_entry_id,101,v_previous.id,
      'PRIVATE_RESULT_BLOCKED','SUPERSEDED_FORECAST',v_primary);
    raise exception 'A6 revision 101 unexpectedly admitted';
  exception when check_violation then
    get stacked diagnostics v_constraint=constraint_name;
    if v_constraint is distinct from 'ff_m4_result_candidate_settlements_revision_check' then
      raise;
    end if;
  end;
  if ff_private.ff_m4_current_evidence_revision(v_cap)<>v_cutoff
     or (select count(*) from ff_private.ff_m4_result_observations
         where capture_id=v_cap)<>v_count
     or (select count(*) from ff_private.ff_m4_result_candidate_settlements
         where capture_id=v_cap)<>100
     or not exists (select 1 from ff_private.ff_m4_result_candidate_settlements
         where id=v_previous.id and revision=100 and evidence_cutoff_revision=v_cutoff) then
    raise exception 'A6 revision exhaustion left partial evidence';
  end if;
  perform pg_temp.a6_reject(
    'select pg_temp.a6_candidate(1,null,null,null,null,null,null,'||
    quote_literal('PRIVATE_RESULT_BLOCKED')||','||quote_literal('REVIEW_REQUIRED')||')',
    'M4 result revision lineage invalid');
end;
$test$;
\echo 'PASS: A6 revision 100 retained, revision 101 and reset refused, overflow batch rolled back'

rollback;

select 1 / case when
  (select count(*) from ff_private.ff_m4_result_observations)=0
  and (select count(*) from ff_private.ff_m4_manual_result_reviews)=0
  and (select count(*) from ff_private.ff_m4_result_candidate_settlements)=0
  and (select count(*) from ff_private.ff_m4_future_captures)=0
  and (select count(*) from ff_private.ff_m4_time_proofs)=0
  and (select count(*) from ff_private.ff_m4_shadow_entries)=0
  and to_regrole('ff_m4_a6_ci_lock_probe') is null
then 1 else 0 end as all_a6_synthetic_rows_rolled_back;
\echo 'PASS: A6 UNKNOWN, independent official witnesses, dated KDK, blocked/corrected immutable revisions'
