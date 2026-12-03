-- M4-A6: private, append-only UNATTESTED evidence and candidate revisions.
-- NOT a settlement, source authentication, KDK clearance or scoring API.
-- The separately reviewed protected worker must verify pinned publisher URLs,
-- independent editorial provenance, exact A5 crosswalk, raw bodies and GitHub
-- OIDC RS256 audience/clock, plus a complete dated RFS/KDK review.
-- No live application, data collection or write authority is granted here.

create table ff_private.ff_m4_result_observations (
  id uuid primary key default gen_random_uuid(),
  capture_id uuid not null references ff_private.ff_m4_future_captures(id),
  observation_revision integer not null check (observation_revision > 0),
  source_issuer text not null check (
    source_issuer in ('openfoot','matchtv','official_club','rpl_protocol','rfs_kdk')),
  source_publisher text not null check (source_publisher ~ '^[a-z0-9_:-]{2,160}$'),
  source_fixture_ref text not null check (
    source_fixture_ref ~ '^[A-Za-z0-9_.:-]{2,160}$'),
  -- A locator is retained evidence, NEVER an instruction to fetch a URL.
  source_locator text check (source_locator is null or
    (length(source_locator) between 12 and 2048 and
     source_locator ~ '^https://[A-Za-z0-9.-]+/[^[:space:]#]+$')),
  source_response_sha256 text not null check (
    source_response_sha256 ~ '^[a-f0-9]{64}$'),
  -- Exact canonical metadata bytes, never a raw publisher body.
  source_context_manifest bytea,
  source_context_manifest_sha256 text,
  source_oidc_jwt text not null
    check (length(source_oidc_jwt) between 400 and 10000),
  source_jwk jsonb not null check (jsonb_typeof(source_jwk) = 'object'),
  source_token_sha256 text not null unique check (
    source_token_sha256 ~ '^[a-f0-9]{64}$' and
    source_token_sha256 =
      encode(sha256(convert_to(source_oidc_jwt,'UTF8')),'hex')),
  source_issued_at timestamptz not null,
  -- Separate detached runner receipt for exact context/scope bytes.
  -- The raw-body receipt above is never silently reinterpreted as context.
  context_receipt_audience text,
  context_receipt_jwt text,
  context_receipt_token_sha256 text unique,
  context_receipt_jwk jsonb,
  context_receipt_issued_at timestamptz,
  github_run_id bigint not null check (github_run_id > 0),
  github_run_attempt integer not null check (github_run_attempt > 0),
  code_sha text not null check (code_sha ~ '^[a-f0-9]{40}$'),
  fixture_key text not null,
  kickoff_at timestamptz not null,
  home_club_key text not null,
  away_club_key text not null,
  status text not null,
  result_kind text not null,
  home_goals integer check (home_goals between 0 and 20),
  away_goals integer check (away_goals between 0 and 20),
  -- Ordered credited clubs from a complete *claimed* counted-goal sequence.
  -- The protected parser must independently validate full-time events and
  -- source running scores. NULL is unknown; an empty array is explicit 0:0.
  counted_goal_clubs text[],
  kdk_scope_from timestamptz,
  kdk_scope_through timestamptz,
  kdk_scope_sha256 text check (kdk_scope_sha256 ~ '^[a-f0-9]{64}$'),
  -- Exact separate candidate-only KDK scope bytes; never a publisher body.
  kdk_scope_manifest bytea,
  kdk_decision_ref text check (
    kdk_decision_ref ~ '^https://www[.]rfs[.]ru/news/[0-9]+$' and
    kdk_decision_ref <> 'https://www.rfs.ru/news/225644'),
  kdk_decision_sha256 text check (kdk_decision_sha256 ~ '^[a-f0-9]{64}$'),
  recorded_at timestamptz not null default clock_timestamp(),
  result_attested boolean not null default false check (result_attested = false),
  publication_allowed boolean not null default false check (publication_allowed = false),
  holdout_2025_26_read boolean not null default false check (holdout_2025_26_read = false),
  check ((home_goals is null) = (away_goals is null)),
  check ((source_context_manifest is null) = (source_context_manifest_sha256 is null)),
  check (source_context_manifest is null or (
    source_issuer in ('official_club','rpl_protocol') and
    status='on_field_full_time_claim' and
    octet_length(source_context_manifest) between 2 and 32768 and
    source_context_manifest_sha256 ~ '^[a-f0-9]{64}$' and
    source_context_manifest_sha256=encode(sha256(source_context_manifest),'hex'))),
  constraint ff_m4_context_receipt_shape check (
    num_nonnulls(context_receipt_audience,context_receipt_jwt,
      context_receipt_token_sha256,context_receipt_jwk,context_receipt_issued_at)=0
    or (
      num_nonnulls(context_receipt_audience,context_receipt_jwt,
        context_receipt_token_sha256,context_receipt_jwk,context_receipt_issued_at)=5
      and length(context_receipt_jwt) between 400 and 10000
      and jsonb_typeof(context_receipt_jwk)='object'
      and context_receipt_token_sha256=encode(sha256(convert_to(context_receipt_jwt,'UTF8')),'hex')
      and context_receipt_token_sha256<>source_token_sha256
      and context_receipt_audience is not distinct from case
        when source_context_manifest is not null then
          'ff-m4-2026-27-official-witness-context-v1-sha256-'||source_context_manifest_sha256
        when kdk_scope_manifest is not null then
          'ff-m4-2026-27-kdk-scope-v1-sha256-'||kdk_scope_sha256 end
    )),
  check ((kdk_decision_ref is null) = (kdk_decision_sha256 is null)),
  check (kdk_scope_manifest is null or (
    source_issuer='rfs_kdk' and status in ('kdk_pending','kdk_ambiguous','kdk_adverse') and
    octet_length(kdk_scope_manifest) between 2 and 32768 and
    kdk_scope_sha256 is not null and
    kdk_scope_sha256=encode(sha256(kdk_scope_manifest),'hex'))),
  check (
    (source_issuer='openfoot' and source_publisher='openfoot' and
     home_goals is not null and counted_goal_clubs is null and
     ((status='finished' and result_kind='played') or
      (status='score_displayed_unverified' and result_kind='unknown')))
    or
    (source_issuer='matchtv' and source_publisher='matchtv' and
     home_goals is not null and counted_goal_clubs is null and
     status='score_displayed_unverified' and result_kind='unknown')
    or
    (source_issuer in ('official_club','rpl_protocol') and source_locator is not null and
     ((status='on_field_full_time_claim' and result_kind='played' and
       home_goals is not null and counted_goal_clubs is not null) or
      (status='official_unresolved' and result_kind='unknown' and counted_goal_clubs is null)))
    or
    (source_issuer='rfs_kdk' and source_publisher='rfs' and
     source_locator is not null and result_kind='unknown' and
     home_goals is null and counted_goal_clubs is null and
     status in ('kdk_pending','kdk_ambiguous','kdk_adverse','kdk_reviewed_no_adverse_claim'))
  ),
  check (
    (source_issuer='rfs_kdk' and kdk_scope_from is not null and
     kdk_scope_through is not null and kdk_scope_sha256 is not null and
     (status <> 'kdk_adverse' or kdk_decision_ref is not null))
    or
    (source_issuer <> 'rfs_kdk' and kdk_scope_from is null and
     kdk_scope_through is null and kdk_scope_sha256 is null and
     kdk_decision_ref is null and kdk_decision_sha256 is null)
  ),
  -- Re-observing unchanged bytes in a later protected run is legitimate.
  -- A token or an issuer/publisher within the same capture/run cannot replay.
  unique (capture_id,observation_revision),
  unique (capture_id,github_run_id,github_run_attempt,source_issuer,source_publisher)
);
create index ff_m4_result_observation_capture_idx
  on ff_private.ff_m4_result_observations(capture_id,recorded_at);

-- Independent trust domain: the digest covers manual structured facts only.
-- Neither the owner identity claim nor the manifest proves publisher content.
create table ff_private.ff_m4_manual_result_reviews (
  id uuid primary key default gen_random_uuid(),
  capture_id uuid not null references ff_private.ff_m4_future_captures(id),
  evidence_revision integer not null check (evidence_revision>0),
  primary_observation_id uuid not null references ff_private.ff_m4_result_observations(id),
  corroboration_observation_id uuid not null references ff_private.ff_m4_result_observations(id),
  manifest_bytes bytea not null check (octet_length(manifest_bytes) between 2 and 32768),
  manifest_sha256 text not null check (manifest_sha256=encode(sha256(manifest_bytes),'hex')),
  facts_replay_sha256 text not null check (facts_replay_sha256 ~ '^[a-f0-9]{64}$'),
  classification text not null check (classification in (
    'PRIVATE_MANUAL_RESULT_REVIEW_CANDIDATE',
    'PRIVATE_MANUAL_WITNESS_INCOMPLETE','PRIVATE_MANUAL_PLAY_UNRESOLVED',
    'PRIVATE_MANUAL_WITNESS_CONTRADICTORY','PRIVATE_MANUAL_KDK_UNRESOLVED',
    'PRIVATE_MANUAL_KDK_ADVERSE','PRIVATE_MANUAL_KDK_STALE')),
  inspected_at timestamptz not null,
  scope_through timestamptz,
  imported_at timestamptz not null default clock_timestamp(),
  import_actor text not null check (import_actor='StanleyLl0yd'),
  import_actor_id bigint not null check (import_actor_id=131160519),
  github_run_id bigint not null check (github_run_id>0),
  github_run_attempt integer not null check (github_run_attempt>0),
  code_sha text not null check (code_sha ~ '^[a-f0-9]{40}$'),
  publisher_authenticated boolean not null default false check (not publisher_authenticated),
  github_digest_time_attested boolean not null default false check (not github_digest_time_attested),
  played_final_attested boolean not null default false check (not played_final_attested),
  kdk_clearance_attested boolean not null default false check (not kdk_clearance_attested),
  settlement_authorized boolean not null default false check (not settlement_authorized),
  scoring_authorized boolean not null default false check (not scoring_authorized),
  model_approved boolean not null default false check (not model_approved),
  publication_allowed boolean not null default false check (not publication_allowed),
  holdout_2025_26_read boolean not null default false check (not holdout_2025_26_read),
  unique (capture_id,evidence_revision),
  unique (capture_id,manifest_sha256),
  unique (capture_id,facts_replay_sha256),
  unique (capture_id,github_run_id,github_run_attempt),
  check (primary_observation_id<>corroboration_observation_id)
);

-- Used only under the capture-row lock in READ COMMITTED; a volatile query
-- sees both routes' committed predecessors, not a stale outer snapshot.
create function ff_private.ff_m4_current_evidence_revision(p_capture uuid)
returns integer language sql volatile set search_path = '' as $m4$
  select greatest(
    coalesce((select max(observation_revision)
      from ff_private.ff_m4_result_observations where capture_id=p_capture),0),
    coalesce((select max(evidence_revision)
      from ff_private.ff_m4_manual_result_reviews where capture_id=p_capture),0))
$m4$;

create function ff_private.ff_m4_manual_review_insert_guard()
returns trigger language plpgsql set search_path = '' as $m4$
declare
  v_cap record;
  v_proof record;
  v_primary ff_private.ff_m4_result_observations%rowtype;
  v_other ff_private.ff_m4_result_observations%rowtype;
  v_observation ff_private.ff_m4_result_observations%rowtype;
  v_manifest jsonb;
  v_facts jsonb;
  v_discipline jsonb;
  v_claim jsonb;
  v_doc jsonb;
  v_goal jsonb;
  v_index integer;
  v_observed timestamptz;
  v_reviewed timestamptz;
begin
  if current_setting('transaction_isolation') <> 'read committed' then
    raise exception 'M4 result evidence requires read committed';
  end if;
  select fixture_key,competition,season,kickoff_at,home_club_key,away_club_key,captured_at
    into v_cap from ff_private.ff_m4_future_captures where id=new.capture_id for update;
  select source_match_id,committed_at into v_proof
    from ff_private.ff_m4_time_proofs where capture_id=new.capture_id for share;
  new.imported_at := clock_timestamp();
  v_manifest := convert_from(new.manifest_bytes,'UTF8')::jsonb;
  v_facts := v_manifest->'manualFacts';
  v_discipline := v_facts->'discipline';
  new.inspected_at := (v_manifest->>'inspectedAt')::timestamptz;
  new.scope_through := (v_discipline->>'scopeThrough')::timestamptz;
  new.facts_replay_sha256 := encode(sha256(convert_to(v_facts::text,'UTF8')),'hex');
  if v_cap.fixture_key is null or v_proof.source_match_id is null
     or v_cap.competition<>'RPL' or v_cap.season<>'2026/27'
     or v_cap.captured_at>=v_cap.kickoff_at-interval '15 minutes'
     or v_proof.committed_at>=v_cap.kickoff_at-interval '15 minutes'
     or jsonb_typeof(v_manifest) is distinct from 'object'
     or (select count(*) from jsonb_object_keys(v_manifest))<>7
     or v_manifest->>'schema' is distinct from 'ff-m4-manual-review-v1'
     or v_manifest->>'method' is distinct from 'MANUAL_DIRECT_REVIEW'
     or v_manifest->>'classification' is distinct from new.classification
     or v_manifest->>'sourceMatchId' is distinct from v_proof.source_match_id
     or (v_facts @> jsonb_build_object('fixtureKey',v_cap.fixture_key,
       'season','2026/27','round',15,'homeClub',v_cap.home_club_key,
       'awayClub',v_cap.away_club_key)) is distinct from true
     or jsonb_typeof(v_facts) is distinct from 'object'
     or (select count(*) from jsonb_object_keys(v_facts))<>9
     or (v_facts->>'kickoffAt')::timestamptz is distinct from v_cap.kickoff_at
     or (v_facts->>'publisherProvenance' in ('REVIEWED_INDEPENDENT','UNRESOLVED'))
       is distinct from true
     or jsonb_typeof(v_facts->'witnesses') is distinct from 'array'
     or jsonb_array_length(v_facts->'witnesses')>2
     or not (v_facts ? 'discipline')
     or new.inspected_at is null or new.inspected_at<v_cap.kickoff_at+interval '90 minutes'
     or new.inspected_at>new.imported_at or new.inspected_at<new.imported_at-interval '20 minutes'
     or jsonb_typeof(v_manifest->'providerClaims') is distinct from 'array'
     or jsonb_array_length(v_manifest->'providerClaims')<>2 then
    raise exception 'M4 manual review identity or clock mismatch';
  end if;
  select * into v_primary from ff_private.ff_m4_result_observations where id=new.primary_observation_id;
  select * into v_other from ff_private.ff_m4_result_observations where id=new.corroboration_observation_id;
  if v_primary.capture_id is distinct from new.capture_id
     or v_other.capture_id is distinct from new.capture_id
     or v_primary.source_issuer is distinct from 'openfoot'
     or v_other.source_issuer is distinct from 'matchtv'
     or v_primary.source_response_sha256=v_other.source_response_sha256
     or v_primary.home_goals is distinct from v_other.home_goals
     or v_primary.away_goals is distinct from v_other.away_goals
     or v_primary.source_issued_at<new.imported_at-interval '20 minutes'
     or v_other.source_issued_at<new.imported_at-interval '20 minutes'
     or v_primary.code_sha is distinct from new.code_sha
     or v_other.code_sha is distinct from new.code_sha
     or exists (select 1 from ff_private.ff_m4_result_observations o
       where o.capture_id=new.capture_id and (
         (o.source_issuer='openfoot' and o.observation_revision>v_primary.observation_revision)
         or (o.source_issuer='matchtv' and o.observation_revision>v_other.observation_revision))) then
    raise exception 'M4 manual review lacks current provider pair';
  end if;
  for v_index in 0..1 loop
    v_claim := v_manifest->'providerClaims'->v_index;
    if v_index=0 then v_observation := v_primary;
    else v_observation := v_other; end if;
    v_observed := (v_claim->>'observedAt')::timestamptz;
    if (v_claim @> jsonb_build_object('issuer',v_observation.source_issuer,
        'sourceFixtureRef',v_observation.source_fixture_ref,
        'bodySha256',v_observation.source_response_sha256,
        'status',v_observation.status,'resultKind',v_observation.result_kind,
        'score',to_jsonb(array[v_observation.home_goals,v_observation.away_goals]))) is distinct from true
       or (select count(*) from jsonb_object_keys(v_claim))<>7
       or v_observed is null or v_observed<v_cap.kickoff_at+interval '90 minutes'
       or date_trunc('second',v_observed)>v_observation.source_issued_at
       or v_observed<v_observation.source_issued_at-interval '5 minutes'
       or v_observed>new.inspected_at then
      raise exception 'M4 manual review provider manifest mismatch';
    end if;
  end loop;
  -- Bounded structured facts only; no extra fields for prose, raw bytes or JWTs.
  -- Canonical array ordering is required for the normalized replay fingerprint.
  if v_facts->'witnesses' is distinct from (
     select coalesce(jsonb_agg(value order by value->>'publisher' collate "C"),'[]'::jsonb)
     from jsonb_array_elements(v_facts->'witnesses'))
     or (select count(distinct value->>'publisher') from jsonb_array_elements(v_facts->'witnesses'))
       <>jsonb_array_length(v_facts->'witnesses') then
    raise exception 'M4 manual review witness order or duplicate mismatch';
  end if;
  for v_claim in select value from jsonb_array_elements(v_facts->'witnesses') loop
    v_reviewed := (v_claim->>'reviewedAt')::timestamptz;
    if jsonb_typeof(v_claim) is distinct from 'object'
       or (select count(*) from jsonb_object_keys(v_claim))<>7
       or (v_claim->>'publisher' ~ '^[a-z0-9_:-]{2,160}$') is distinct from true
       or (v_claim->>'locator' ~ '^https://[A-Za-z0-9.-]+/[^[:space:]#]+$') is distinct from true
       or length(v_claim->>'locator')>2048
       or v_reviewed is null or v_reviewed<v_cap.kickoff_at+interval '90 minutes'
       or v_reviewed>new.inspected_at
       or (v_claim->>'status' in ('PLAYED_FULL_TIME','UNKNOWN','AWARDED','ABANDONED','REVISED'))
         is distinct from true
       or jsonb_typeof(v_claim->'score') is distinct from 'array'
       or jsonb_array_length(v_claim->'score')<>2
       or exists (select 1 from jsonb_array_elements(v_claim->'score') s(value)
          where jsonb_typeof(s.value) is distinct from 'number'
             or (s.value::text ~ '^([0-9]|1[0-9]|20)$') is distinct from true)
       or jsonb_typeof(v_claim->'events') is distinct from 'array'
       or jsonb_array_length(v_claim->'events')>4
       or exists (select 1 from jsonb_array_elements(v_claim->'events') e(value)
          where e.value not in ('"KICKOFF"'::jsonb,'"HALF_TIME"'::jsonb,
            '"SECOND_HALF"'::jsonb,'"FULL_TIME"'::jsonb))
       or jsonb_typeof(v_claim->'goals') is distinct from 'array'
       or jsonb_array_length(v_claim->'goals')>40 then
      raise exception 'M4 manual review witness shape mismatch';
    end if;
    for v_goal in select value from jsonb_array_elements(v_claim->'goals') loop
      if jsonb_typeof(v_goal) is distinct from 'array' or jsonb_array_length(v_goal)<>3
         or (v_goal->>0 in (v_cap.home_club_key,v_cap.away_club_key)) is distinct from true
         or jsonb_typeof(v_goal->1) is distinct from 'number'
         or jsonb_typeof(v_goal->2) is distinct from 'number'
         or (v_goal->>1 ~ '^([0-9]|1[0-9]|20)$') is distinct from true
         or (v_goal->>2 ~ '^([0-9]|1[0-9]|20)$') is distinct from true then
        raise exception 'M4 manual review goal shape mismatch';
      end if;
    end loop;
  end loop;
  if v_discipline is distinct from 'null'::jsonb then
    v_reviewed := (v_discipline->>'reviewedAt')::timestamptz;
    if jsonb_typeof(v_discipline) is distinct from 'object'
       or (select count(*) from jsonb_object_keys(v_discipline))<>7
       or (v_discipline->>'scopeFrom')::timestamptz is distinct from v_cap.kickoff_at
       or new.scope_through is null or new.scope_through<v_cap.kickoff_at
       or v_reviewed is null or v_reviewed<new.scope_through
       or v_reviewed>new.inspected_at or v_reviewed>new.scope_through+interval '5 minutes'
       or v_discipline->>'archive' is distinct from 'https://www.rfs.ru/archive?tags=16'
       or v_discipline->>'appealArchive' is distinct from 'https://www.rfs.ru/archive?tags=22'
       or (v_discipline->>'coverage' in ('COMPLETE_AS_OF_REVIEW','INCOMPLETE'))
         is distinct from true
       or jsonb_typeof(v_discipline->'documents') is distinct from 'array'
       or jsonb_array_length(v_discipline->'documents')>32 then
      raise exception 'M4 manual review discipline scope mismatch';
    end if;
    if v_discipline->'documents' is distinct from (
       select coalesce(jsonb_agg(value order by value->>'locator' collate "C"),'[]'::jsonb)
       from jsonb_array_elements(v_discipline->'documents'))
       or (select count(distinct value->>'locator') from jsonb_array_elements(v_discipline->'documents'))
         <>jsonb_array_length(v_discipline->'documents') then
      raise exception 'M4 manual review discipline order or duplicate mismatch';
    end if;
    for v_doc in select value from jsonb_array_elements(v_discipline->'documents') loop
      if jsonb_typeof(v_doc) is distinct from 'object'
         or (select count(*) from jsonb_object_keys(v_doc))<>4
         or (v_doc->>'locator' ~ '^https://www[.]rfs[.]ru/news/[0-9]{1,12}$') is distinct from true
         or (v_doc->>'kind' in ('AGENDA','DECISION','APPEAL')) is distinct from true
         or (v_doc->>'publishedDate' ~ '^[0-9]{4}-[0-9]{2}-[0-9]{2}$') is distinct from true
         or (v_doc->>'publishedDate')::date < (v_cap.kickoff_at at time zone 'UTC')::date
         or (v_doc->>'publishedDate')::date > (new.scope_through at time zone 'UTC')::date
         or (v_doc->>'disposition' in ('HEARING_ANNOUNCED','SANCTIONS_ONLY','NO_RESULT_CHANGE',
             'UNRELATED','PENDING','ADVERSE','AMBIGUOUS')) is distinct from true then
        raise exception 'M4 manual review discipline document mismatch';
      end if;
    end loop;
  end if;
  if new.classification='PRIVATE_MANUAL_RESULT_REVIEW_CANDIDATE' and (
      new.scope_through is null or new.scope_through<new.inspected_at-interval '24 hours'
      or v_discipline->>'coverage' is distinct from 'COMPLETE_AS_OF_REVIEW'
      or exists (select 1 from ff_private.ff_m4_manual_result_reviews prior
        where prior.capture_id=new.capture_id and prior.scope_through>=new.scope_through)) then
    raise exception 'M4 manual candidate review scope did not advance';
  end if;
  -- Classification is a supplied claim, not SQL or publisher attestation.
  new.evidence_revision := ff_private.ff_m4_current_evidence_revision(new.capture_id)+1;
  return new;
end;
$m4$;

revoke all on function ff_private.ff_m4_current_evidence_revision(uuid),
  ff_private.ff_m4_manual_review_insert_guard()
  from public,anon,authenticated,service_role;
create trigger ff_m4_manual_review_server_clock before insert
  on ff_private.ff_m4_manual_result_reviews for each row
  execute function ff_private.ff_m4_manual_review_insert_guard();
alter table ff_private.ff_m4_manual_result_reviews enable row level security;
alter table ff_private.ff_m4_manual_result_reviews force row level security;
revoke all on ff_private.ff_m4_manual_result_reviews
  from public,anon,authenticated,service_role;
create trigger ff_m4_manual_reviews_immutable before update or delete
  on ff_private.ff_m4_manual_result_reviews for each row
  execute function ff_private.ff_reject_ingest_mutation();
create trigger ff_m4_manual_reviews_no_truncate before truncate
  on ff_private.ff_m4_manual_result_reviews for each statement
  execute function ff_private.ff_reject_ingest_mutation();
comment on table ff_private.ff_m4_manual_result_reviews is
 'Private append-only manual structured claims; not publisher authentication or settlement authority.';

create table ff_private.ff_m4_result_candidate_settlements (
  id uuid primary key default gen_random_uuid(),
  capture_id uuid not null references ff_private.ff_m4_future_captures(id),
  shadow_entry_id uuid not null references ff_private.ff_m4_shadow_entries(id),
  primary_observation_id uuid references ff_private.ff_m4_result_observations(id),
  corroboration_observation_id uuid references ff_private.ff_m4_result_observations(id),
  official_observation_id uuid references ff_private.ff_m4_result_observations(id),
  second_official_observation_id uuid references ff_private.ff_m4_result_observations(id),
  kdk_observation_id uuid references ff_private.ff_m4_result_observations(id),
  manual_review_id uuid references ff_private.ff_m4_manual_result_reviews(id),
  revision integer not null check (revision between 1 and 100),
  previous_settlement_id uuid references ff_private.ff_m4_result_candidate_settlements(id),
  -- Set by DB under the same capture lock as observation insertion. Any later
  -- observation makes this revision stale, regardless of its claimed score.
  evidence_cutoff_revision integer not null check (evidence_cutoff_revision > 0),
  home_goals integer check (home_goals between 0 and 20),
  away_goals integer check (away_goals between 0 and 20),
  recorded_at timestamptz not null default clock_timestamp(),
  state text not null default 'PRIVATE_RESULT_CANDIDATE_UNATTESTED'
    check (state in ('PRIVATE_RESULT_CANDIDATE_UNATTESTED','PRIVATE_RESULT_BLOCKED')),
  blocking_reason text check (blocking_reason in (
    'MISSING_EVIDENCE','CONTRADICTORY_EVIDENCE','KDK_UNRESOLVED',
    'OFFICIAL_CHANGE','SUPERSEDED_FORECAST','REVIEW_REQUIRED')),
  settlement_authorized boolean not null default false check (settlement_authorized = false),
  scoring_authorized boolean not null default false check (scoring_authorized = false),
  played_final_attested boolean not null default false check (played_final_attested = false),
  kdk_clearance_attested boolean not null default false check (kdk_clearance_attested = false),
  model_approved boolean not null default false check (model_approved = false),
  publication_allowed boolean not null default false check (publication_allowed = false),
  holdout_2025_26_read boolean not null default false check (holdout_2025_26_read = false),
  check (
    (state='PRIVATE_RESULT_CANDIDATE_UNATTESTED' and blocking_reason is null and
     primary_observation_id is not null and corroboration_observation_id is not null and
     home_goals is not null and away_goals is not null and (
       (manual_review_id is null and official_observation_id is not null and kdk_observation_id is not null)
       or (manual_review_id is not null and official_observation_id is null
         and second_official_observation_id is null and kdk_observation_id is null)))
    or
    (state='PRIVATE_RESULT_BLOCKED' and blocking_reason is not null and
     home_goals is null and away_goals is null)
  ),
  unique (capture_id,revision)
);
create index ff_m4_result_settlement_capture_idx
  on ff_private.ff_m4_result_candidate_settlements(capture_id,recorded_at);

create function ff_private.ff_m4_result_observation_insert_guard()
returns trigger language plpgsql set search_path = '' as $m4$
declare
  v_cap record;
  v_proof record;
  v_now timestamptz;
  v_goal text;
  v_home integer := 0;
  v_away integer := 0;
  v_prior_kdk ff_private.ff_m4_result_observations%rowtype;
  v_context jsonb;
  v_claim jsonb;
  v_expected_goals jsonb;
  v_receipt_publisher text;
  v_observed timestamptz;
  v_kdk_manifest jsonb;
  v_doc jsonb;
  v_inspected timestamptz;
  v_latest timestamptz;
  v_known_pending boolean;
  v_archive_count integer := 0;
  v_agenda_count integer := 0;
  v_has_adverse boolean := false;
  v_has_ambiguous boolean := false;
  v_has_pending boolean := false;
  v_has_decision_link boolean := false;
  v_classification text;
  v_expected_status text;
begin
  -- Both appenders serialize on the immutable capture row. At READ COMMITTED
  -- subsequent queries in these volatile trigger functions see committed
  -- predecessor rows. Reject stale-snapshot isolation rather than guess.
  if current_setting('transaction_isolation') <> 'read committed' then
    raise exception 'M4 result evidence requires read committed';
  end if;
  select fixture_key,competition,season,kickoff_at,home_club_key,away_club_key,captured_at
    into v_cap from ff_private.ff_m4_future_captures where id=new.capture_id for update;
  select source_match_id,committed_at into v_proof
    from ff_private.ff_m4_time_proofs where capture_id=new.capture_id for share;
  v_now := clock_timestamp();
  new.recorded_at := v_now;
  if v_cap.fixture_key is null or v_proof.source_match_id is null
     or v_cap.competition <> 'RPL' or v_cap.season <> '2026/27'
     or new.fixture_key is distinct from v_cap.fixture_key
     or new.kickoff_at is distinct from v_cap.kickoff_at
     or new.home_club_key is distinct from v_cap.home_club_key
     or new.away_club_key is distinct from v_cap.away_club_key
     or (new.source_issuer='openfoot' and
         new.source_fixture_ref is distinct from v_proof.source_match_id)
     or (new.source_issuer='matchtv' and
         (new.source_fixture_ref !~ '^matchtv:[0-9]{6,20}$' or
          new.source_fixture_ref = v_proof.source_match_id))
     or (new.source_issuer='official_club' and
         new.source_publisher not in (v_cap.home_club_key,v_cap.away_club_key))
     or (new.source_issuer='rpl_protocol' and new.source_publisher <> 'rpl')
     or v_cap.captured_at >= v_cap.kickoff_at - interval '15 minutes'
     or v_proof.committed_at >= v_cap.kickoff_at - interval '15 minutes'
     or new.source_issued_at < v_cap.kickoff_at + interval '90 minutes'
     or v_now < v_cap.kickoff_at + interval '90 minutes'
     or new.source_issued_at > v_now
     or new.source_issued_at < v_now - interval '20 minutes'
     or new.source_issued_at <= v_proof.committed_at then
    raise exception 'M4 result observation lacks fresh A5-linked postgame proof';
  end if;
  if new.context_receipt_issued_at is not null and (
     new.context_receipt_issued_at<new.source_issued_at
     or new.context_receipt_issued_at>new.source_issued_at+interval '5 minutes'
     or new.context_receipt_issued_at>v_now) then
    raise exception 'M4 detached context receipt clock mismatch';
  end if;
  -- A delayed older runner receipt cannot supersede a newer publisher
  -- observation, even if it is still within the permitted insertion window.
  if exists (select 1 from ff_private.ff_m4_result_observations o
      where o.capture_id=new.capture_id and o.source_issuer=new.source_issuer
        and o.source_publisher=new.source_publisher
        and o.source_issued_at>=new.source_issued_at) then
    raise exception 'M4 publisher observation clock did not advance';
  end if;
  if new.counted_goal_clubs is not null then
    if cardinality(new.counted_goal_clubs)>40 or
       (cardinality(new.counted_goal_clubs)>0 and
        (array_ndims(new.counted_goal_clubs) is distinct from 1 or
         array_lower(new.counted_goal_clubs,1) is distinct from 1)) then
      raise exception 'M4 invalid counted goal sequence';
    end if;
    foreach v_goal in array new.counted_goal_clubs loop
      if v_goal=v_cap.home_club_key then v_home := v_home+1;
      elsif v_goal=v_cap.away_club_key then v_away := v_away+1;
      else raise exception 'M4 invalid counted goal sequence';
      end if;
    end loop;
    if v_home is distinct from new.home_goals or v_away is distinct from new.away_goals then
      raise exception 'M4 invalid counted goal sequence';
    end if;
  end if;
  if new.source_context_manifest is not null then
    -- Structural linkage only, not signature or canonical encoding validation.
    if new.source_issuer not in ('official_club','rpl_protocol')
       or new.status<>'on_field_full_time_claim'
       or octet_length(new.source_context_manifest) not between 2 and 32768 then
      raise exception 'M4 context manifest requires bounded official full-time claim';
    end if;
    v_context := convert_from(new.source_context_manifest,'UTF8')::jsonb;
    v_receipt_publisher := case when new.source_issuer='rpl_protocol'
      then 'rpl_protocol:'||new.source_fixture_ref else new.source_publisher end;
    if jsonb_typeof(v_context) is distinct from 'object'
       or v_context->>'schema' is distinct from 'ff-m4-official-witness-context-v1'
       or v_context->>'receiptPublisher' is distinct from v_receipt_publisher
       or (v_context->'fixture' @> jsonb_build_object(
         'fixtureKey',v_cap.fixture_key,'sourceMatchId',v_proof.source_match_id,
         'competition',v_cap.competition,'season',v_cap.season,'round',15,
         'homeClub',v_cap.home_club_key,'awayClub',v_cap.away_club_key)) is distinct from true
       or (v_context#>>'{fixture,kickoffAt}')::timestamptz is distinct from v_cap.kickoff_at
       or jsonb_typeof(v_context->'providerClaims') is distinct from 'array'
       or jsonb_typeof(v_context->'witnessClaims') is distinct from 'array' then
      raise exception 'M4 context manifest identity mismatch';
    end if;
    if jsonb_array_length(v_context->'providerClaims')<>2
       or v_context#>>'{providerClaims,0,issuer}' is distinct from 'openfoot'
       or v_context#>>'{providerClaims,1,issuer}' is distinct from 'matchtv'
       or (new.source_issuer='rpl_protocol' and (
         v_context->>'evidenceRoute' is distinct from 'PROTOCOL_REFERENCE'
         or jsonb_array_length(v_context->'witnessClaims')<>1))
       or (new.source_issuer='official_club' and (
         v_context->>'evidenceRoute' is distinct from 'OPPOSING_CLUB_REPORTS'
         or jsonb_array_length(v_context->'witnessClaims')<>2
         or (v_context->'witnessClaims' @> jsonb_build_array(
           jsonb_build_object('publisher',v_cap.home_club_key),
           jsonb_build_object('publisher',v_cap.away_club_key))) is distinct from true)) then
      raise exception 'M4 context manifest route mismatch';
    end if;
    select value into v_claim from jsonb_array_elements(v_context->'witnessClaims')
      where value->>'publisher'=v_receipt_publisher;
    select coalesce(jsonb_agg(jsonb_build_array(g.club,g.h,g.a) order by g.ord),'[]'::jsonb)
      into v_expected_goals
      from (select club,ord,
        count(*) filter (where club=new.home_club_key) over (order by ord) as h,
        count(*) filter (where club=new.away_club_key) over (order by ord) as a
        from unnest(new.counted_goal_clubs) with ordinality as goal(club,ord)) g;
    v_observed := (v_claim->>'observedAt')::timestamptz;
    if v_claim is null or v_claim->>'locator' is distinct from new.source_locator
       or v_claim->>'bodySha256' is distinct from new.source_response_sha256
       or v_claim->'score' is distinct from to_jsonb(array[new.home_goals,new.away_goals])
       or v_claim->'events' is distinct from
          jsonb_build_array('KICKOFF','HALF_TIME','SECOND_HALF','FULL_TIME')
       or v_claim->'goals' is distinct from v_expected_goals
       or v_observed is null or v_observed<new.kickoff_at+interval '90 minutes'
       or date_trunc('second',v_observed)>new.source_issued_at
       or v_observed<new.source_issued_at-interval '5 minutes' then
      raise exception 'M4 context manifest witness mismatch';
    end if;
    if new.context_receipt_issued_at is not null and (
       exists (select 1 from jsonb_array_elements(
         (v_context->'providerClaims')||(v_context->'witnessClaims')) as claim
       where claim->>'observedAt' is null
         or date_trunc('second',(claim->>'observedAt')::timestamptz)>new.context_receipt_issued_at
         or (claim->>'observedAt')::timestamptz<new.kickoff_at+interval '90 minutes')
       or exists (select 1 from jsonb_array_elements(v_context->'witnessClaims') as claim
       where new.context_receipt_issued_at>(claim->>'observedAt')::timestamptz+interval '5 minutes')) then
      raise exception 'M4 detached context receipt observation mismatch';
    end if;
  end if;
  if new.source_issuer='rfs_kdk' then
    if new.source_locator is null or not (
         new.source_locator='https://www.rfs.ru/archive?tags=16' or
         new.source_locator ~ '^https://www[.]rfs[.]ru/news/[0-9]+$')
       or new.kdk_scope_from is null or new.kdk_scope_through is null
       or new.kdk_scope_from < '2026-07-01T00:00:00Z'::timestamptz
       or new.kdk_scope_from > v_cap.kickoff_at
       or new.kdk_scope_through < v_cap.kickoff_at + interval '90 minutes'
       or new.kdk_scope_through > new.source_issued_at then
      raise exception 'M4 invalid dated KDK review scope';
    end if;
    select * into v_prior_kdk from ff_private.ff_m4_result_observations
      where capture_id=new.capture_id and source_issuer='rfs_kdk'
      order by observation_revision desc limit 1;
    -- V1 scope manifests are explicitly incomplete. They cannot clear KDK.
    -- The existing capture lock prevents a later raw-only positive downgrade.
    if new.status='kdk_reviewed_no_adverse_claim' and (
       new.kdk_scope_manifest is not null or exists (
         select 1 from ff_private.ff_m4_result_observations o
         where o.capture_id=new.capture_id and o.kdk_scope_manifest is not null)) then
      raise exception 'M4 KDK scope manifest clearance or downgrade refused';
    end if;
    if new.kdk_scope_manifest is not null then
      if octet_length(new.kdk_scope_manifest) not between 2 and 32768 then
        raise exception 'M4 KDK scope manifest size refused';
      end if;
      v_kdk_manifest := convert_from(new.kdk_scope_manifest,'UTF8')::jsonb;
      v_known_pending := v_cap.fixture_key in (
        'rpl-2026-27-r15-20261121-1000','rpl-2026-27-r15-20261121-1215',
        'rpl-2026-27-r15-20261121-1645','rpl-2026-27-r15-20261122-1100');
      v_inspected := (v_kdk_manifest->>'inspectedAt')::timestamptz;
      v_latest := (v_kdk_manifest->>'latestEvidenceAt')::timestamptz;
      if jsonb_typeof(v_kdk_manifest) is distinct from 'object'
         or v_kdk_manifest->>'schema' is distinct from 'ff-m4-kdk-scope-v1'
         or (v_kdk_manifest->'fixture' @> jsonb_build_object(
           'fixtureKey',v_cap.fixture_key,'sourceMatchId',v_proof.source_match_id,
           'competition',v_cap.competition,'season',v_cap.season,'round',15,
           'homeClub',v_cap.home_club_key,'awayClub',v_cap.away_club_key)) is distinct from true
         or (v_kdk_manifest#>>'{fixture,kickoffAt}')::timestamptz is distinct from v_cap.kickoff_at
         or v_kdk_manifest->'knownPendingAgenda' is distinct from to_jsonb(v_known_pending)
         or v_kdk_manifest->'scopeComplete' is distinct from 'false'::jsonb
         or (v_kdk_manifest->>'scopeFrom')::timestamptz is distinct from new.kdk_scope_from
         or (v_kdk_manifest->>'scopeThrough')::timestamptz is distinct from new.kdk_scope_through
         or v_latest is null or v_latest<new.kickoff_at+interval '90 minutes'
         or v_latest>new.kdk_scope_through
         or v_inspected is null or v_inspected<new.kdk_scope_through
         or v_inspected>new.kdk_scope_through+interval '5 minutes'
         or date_trunc('second',v_inspected)>new.source_issued_at
         or v_inspected<new.source_issued_at-interval '5 minutes'
         or jsonb_typeof(v_kdk_manifest->'documents') is distinct from 'array' then
        raise exception 'M4 KDK scope manifest identity or clock mismatch';
      end if;
      if new.context_receipt_issued_at is not null and (
         new.context_receipt_issued_at<date_trunc('second',v_inspected)
         or new.context_receipt_issued_at>v_inspected+interval '5 minutes') then
        raise exception 'M4 detached KDK receipt inspection mismatch';
      end if;
      if jsonb_array_length(v_kdk_manifest->'documents') not between 1 and 16
         or (select count(distinct value->>'locator') from
             jsonb_array_elements(v_kdk_manifest->'documents'))
              <>jsonb_array_length(v_kdk_manifest->'documents')
         or (select count(distinct value->>'bodySha256') from
             jsonb_array_elements(v_kdk_manifest->'documents'))
              <>jsonb_array_length(v_kdk_manifest->'documents') then
        raise exception 'M4 KDK scope manifest duplicate or missing documents';
      end if;
      for v_doc in select value from jsonb_array_elements(v_kdk_manifest->'documents') loop
        v_observed := (v_doc->>'observedAt')::timestamptz;
        if jsonb_typeof(v_doc) is distinct from 'object'
           or (v_doc->>'bodySha256' ~ '^[a-f0-9]{64}$') is distinct from true
           or v_observed is null or v_observed<new.kdk_scope_through
           or v_observed>v_inspected then
          raise exception 'M4 KDK scope manifest document mismatch';
        end if;
        if v_doc->>'kind'='ARCHIVE' then
          if v_doc->>'locator' is distinct from 'https://www.rfs.ru/archive?tags=16'
             or new.source_locator is distinct from v_doc->>'locator'
             or new.source_response_sha256 is distinct from v_doc->>'bodySha256'
             or v_doc->>'issuedAt' is not null or v_doc->>'disposition' is not null
             or v_doc->>'fixtureKey' is not null then
            raise exception 'M4 KDK scope manifest archive mismatch';
          end if;
          v_archive_count := v_archive_count+1;
        elsif v_doc->>'kind'='AGENDA' then
          if v_doc->>'locator' is distinct from 'https://www.rfs.ru/news/225644'
             or v_doc->>'issuedAt' is not null or v_doc->>'disposition' is not null
             or v_doc->>'fixtureKey' is not null then
            raise exception 'M4 KDK scope manifest agenda mismatch';
          end if;
          v_agenda_count := v_agenda_count+1;
        elsif v_doc->>'kind'='DECISION' then
          v_observed := (v_doc->>'issuedAt')::timestamptz;
          if (v_doc->>'locator' ~ '^https://www[.]rfs[.]ru/news/[0-9]{1,12}$') is distinct from true
             or v_doc->>'locator'='https://www.rfs.ru/news/225644'
             or v_doc->>'fixtureKey' is distinct from new.fixture_key
             or v_observed is null or v_observed<new.kickoff_at
             or v_observed>new.kdk_scope_through
             or (v_known_pending and v_observed<'2026-11-26T00:00:00Z'::timestamptz)
             or (v_doc->>'disposition' in ('ADVERSE','AMBIGUOUS','PENDING','NO_ADVERSE_CLAIM'))
                is distinct from true then
            raise exception 'M4 KDK scope manifest decision mismatch';
          end if;
          v_has_adverse := v_has_adverse or (v_doc->>'disposition'='ADVERSE');
          v_has_ambiguous := v_has_ambiguous or (v_doc->>'disposition'='AMBIGUOUS');
          v_has_pending := v_has_pending or (v_doc->>'disposition'='PENDING');
          if new.kdk_decision_ref=v_doc->>'locator'
             and new.kdk_decision_sha256=v_doc->>'bodySha256'
             and (new.status<>'kdk_adverse' or v_doc->>'disposition'='ADVERSE') then
            v_has_decision_link := true;
          end if;
        else
          raise exception 'M4 KDK scope manifest document kind refused';
        end if;
      end loop;
      if v_archive_count<>1 or (v_known_pending and v_agenda_count<>1)
         or ((new.kdk_decision_ref is not null or new.status='kdk_adverse')
             and not v_has_decision_link) then
        raise exception 'M4 KDK scope manifest required document missing';
      end if;
      v_classification := case
        when v_has_adverse then 'PRIVATE_KDK_ADVERSE_CLAIM_BLOCKED'
        when v_has_ambiguous then 'PRIVATE_KDK_AMBIGUOUS_CLAIM_BLOCKED'
        when v_known_pending or v_has_pending then 'PRIVATE_KDK_PENDING_REVIEW_REQUIRED'
        else 'PRIVATE_KDK_SCOPE_UNREVIEWED' end;
      v_expected_status := case
        when v_has_adverse then 'kdk_adverse'
        when v_has_ambiguous then 'kdk_ambiguous'
        when v_known_pending or v_has_pending then 'kdk_pending'
        else 'kdk_ambiguous' end;
      if v_kdk_manifest->>'classification' is distinct from v_classification
         or new.status is distinct from v_expected_status then
        raise exception 'M4 KDK scope manifest classification mismatch';
      end if;
    end if;
    if new.status='kdk_reviewed_no_adverse_claim' then
      -- A scheduled hearing date passing, or a generic archive search, is not
      -- a resolution. Known pending round-15 cases require a claimed issued
      -- decision even if the worker has not yet retained the agenda itself.
      if (v_cap.fixture_key in (
            'rpl-2026-27-r15-20261121-1000','rpl-2026-27-r15-20261121-1215',
            'rpl-2026-27-r15-20261121-1645','rpl-2026-27-r15-20261122-1100')
          or v_prior_kdk.status in ('kdk_pending','kdk_ambiguous','kdk_adverse')
          or v_prior_kdk.kdk_decision_ref is not null)
         and new.kdk_decision_ref is null then
        raise exception 'M4 unresolved KDK proceeding requires issued decision evidence';
      end if;
      if new.source_locator='https://www.rfs.ru/news/225644' then
        raise exception 'M4 hearing agenda is not an issued disposition';
      end if;
      if exists (select 1 from ff_private.ff_m4_result_observations prior
           where prior.capture_id=new.capture_id and prior.source_issuer='rfs_kdk'
             and prior.status='kdk_adverse'
             and (new.kdk_decision_ref is not distinct from prior.kdk_decision_ref
               or new.kdk_decision_sha256 is not distinct from prior.kdk_decision_sha256)) then
        raise exception 'M4 adverse decision cannot clear itself';
      end if;
    end if;
    if v_prior_kdk.id is not null and
       (new.kdk_scope_through < v_prior_kdk.kdk_scope_through or
        new.kdk_scope_from > v_prior_kdk.kdk_scope_from) then
      raise exception 'M4 KDK review scope regressed';
    end if;
  end if;
  new.observation_revision := ff_private.ff_m4_current_evidence_revision(new.capture_id)+1;
  return new;
end;
$m4$;

create function ff_private.ff_m4_result_candidate_insert_guard()
returns trigger language plpgsql set search_path = '' as $m4$
declare
  v_cap record;
  v_entry record;
  v_primary ff_private.ff_m4_result_observations%rowtype;
  v_other ff_private.ff_m4_result_observations%rowtype;
  v_official ff_private.ff_m4_result_observations%rowtype;
  v_second ff_private.ff_m4_result_observations%rowtype;
  v_kdk ff_private.ff_m4_result_observations%rowtype;
  v_previous ff_private.ff_m4_result_candidate_settlements%rowtype;
  v_ids uuid[];
  v_now timestamptz;
  v_context jsonb;
  v_peer_context jsonb;
  v_manual ff_private.ff_m4_manual_result_reviews%rowtype;
  v_manual_facts jsonb;
  v_manual_discipline jsonb;
  v_manual_witness jsonb;
  v_manual_goal jsonb;
  v_manual_doc jsonb;
  v_manual_goals jsonb;
  v_manual_home integer;
  v_manual_away integer;
  v_manual_publishers text[] := array[]::text[];
  v_manual_locators text[] := array[]::text[];
  v_manual_known_pending boolean;
begin
  if current_setting('transaction_isolation') <> 'read committed' then
    raise exception 'M4 result evidence requires read committed';
  end if;
  select kickoff_at,fixture_key into v_cap
    from ff_private.ff_m4_future_captures where id=new.capture_id for update;
  select capture_id,fixture_key,revision,model_id,entry_kind,committed_at into v_entry
    from ff_private.ff_m4_shadow_entries where id=new.shadow_entry_id for share;
  v_now := clock_timestamp();
  new.recorded_at := v_now;
  new.evidence_cutoff_revision := ff_private.ff_m4_current_evidence_revision(new.capture_id);
  if v_cap.fixture_key is null or v_entry.fixture_key is null
     or v_entry.capture_id <> new.capture_id or v_entry.fixture_key <> v_cap.fixture_key
     or v_entry.entry_kind <> 'FORECAST'
     or v_entry.committed_at > v_cap.kickoff_at - interval '15 minutes'
     or v_now < v_cap.kickoff_at + interval '90 minutes'
     or new.evidence_cutoff_revision=0 then
    raise exception 'M4 candidate lacks valid pregame FORECAST or evidence';
  end if;
  select * into v_primary from ff_private.ff_m4_result_observations where id=new.primary_observation_id;
  select * into v_other from ff_private.ff_m4_result_observations where id=new.corroboration_observation_id;
  select * into v_official from ff_private.ff_m4_result_observations where id=new.official_observation_id;
  select * into v_second from ff_private.ff_m4_result_observations where id=new.second_official_observation_id;
  select * into v_kdk from ff_private.ff_m4_result_observations where id=new.kdk_observation_id;
  if (new.primary_observation_id is not null and
       (v_primary.capture_id is distinct from new.capture_id or v_primary.source_issuer is distinct from 'openfoot'))
     or (new.corroboration_observation_id is not null and
       (v_other.capture_id is distinct from new.capture_id or v_other.source_issuer is distinct from 'matchtv'))
     or (new.official_observation_id is not null and
       (v_official.capture_id is distinct from new.capture_id or
        v_official.source_issuer not in ('official_club','rpl_protocol')))
     or (new.second_official_observation_id is not null and
       (v_second.capture_id is distinct from new.capture_id or v_second.source_issuer is distinct from 'official_club'))
     or (new.kdk_observation_id is not null and
       (v_kdk.capture_id is distinct from new.capture_id or v_kdk.source_issuer is distinct from 'rfs_kdk')) then
    raise exception 'M4 result evidence role or capture mismatch';
  end if;
  select * into v_previous from ff_private.ff_m4_result_candidate_settlements
    where capture_id=new.capture_id order by revision desc limit 1;
  if (v_previous.id is null and (new.revision<>1 or new.previous_settlement_id is not null))
     or (v_previous.id is not null and
        (new.previous_settlement_id is distinct from v_previous.id
         or new.revision<>v_previous.revision+1
         or new.shadow_entry_id is distinct from v_previous.shadow_entry_id
         or new.evidence_cutoff_revision<v_previous.evidence_cutoff_revision
         or (new.evidence_cutoff_revision=v_previous.evidence_cutoff_revision
           and (new.state<>'PRIVATE_RESULT_BLOCKED' or
                v_previous.state='PRIVATE_RESULT_BLOCKED')))) then
    raise exception 'M4 result revision lineage invalid';
  end if;
  select * into v_manual from ff_private.ff_m4_manual_result_reviews
    where id=new.manual_review_id;
  if new.manual_review_id is not null and v_manual.capture_id is distinct from new.capture_id then
    raise exception 'M4 manual review capture mismatch';
  end if;
  -- A manual record, even incomplete or adverse, precludes routing around it
  -- via the older automatic-only admission path.
  if new.state<>'PRIVATE_RESULT_BLOCKED' and new.manual_review_id is null and exists (
    select 1 from ff_private.ff_m4_manual_result_reviews m where m.capture_id=new.capture_id) then
    raise exception 'M4 manual evidence requires hybrid candidate review';
  end if;
  -- A blocked revision is not a result: no score and no authority. It may
  -- preserve missing/contradictory evidence or a superseded FORECAST.
  if new.state='PRIVATE_RESULT_BLOCKED' then return new; end if;
  if new.manual_review_id is not null then
    -- Exact current manual route, not a forged automatic official observation.
    -- The protected caller must additionally validate the canonical bytes,
    -- exact allowlisted publisher locators, actor and actual provider receipts.
    if new.state is distinct from 'PRIVATE_RESULT_CANDIDATE_UNATTESTED'
       or v_manual.classification is distinct from 'PRIVATE_MANUAL_RESULT_REVIEW_CANDIDATE'
       or v_manual.evidence_revision<>new.evidence_cutoff_revision
       or v_manual.primary_observation_id is distinct from new.primary_observation_id
       or v_manual.corroboration_observation_id is distinct from new.corroboration_observation_id
       or v_primary.id is null or v_other.id is null
       or new.official_observation_id is not null or new.second_official_observation_id is not null
       or new.kdk_observation_id is not null
       or new.home_goals is distinct from v_primary.home_goals
       or new.away_goals is distinct from v_primary.away_goals
       or new.home_goals is distinct from v_other.home_goals
       or new.away_goals is distinct from v_other.away_goals
       or v_manual.imported_at<v_now-interval '20 minutes'
       or v_primary.source_issued_at<v_now-interval '20 minutes'
       or v_other.source_issued_at<v_now-interval '20 minutes'
       or v_manual.scope_through is null or v_manual.scope_through<v_now-interval '24 hours'
       or exists (select 1 from ff_private.ff_m4_shadow_entries e
         where e.fixture_key=v_cap.fixture_key and e.model_id=v_entry.model_id
           and e.revision>v_entry.revision) then
      raise exception 'M4 hybrid candidate lacks current manual/provider evidence';
    end if;
    v_manual_facts := convert_from(v_manual.manifest_bytes,'UTF8')::jsonb->'manualFacts';
    v_manual_discipline := v_manual_facts->'discipline';
    if v_manual_facts->>'publisherProvenance' is distinct from 'REVIEWED_INDEPENDENT'
       or jsonb_array_length(v_manual_facts->'witnesses') not between 1 and 2
       or v_manual_discipline->>'coverage' is distinct from 'COMPLETE_AS_OF_REVIEW' then
      raise exception 'M4 hybrid witness or discipline incomplete';
    end if;
    for v_manual_witness in select value from jsonb_array_elements(v_manual_facts->'witnesses') loop
      if v_manual_witness->>'status' is distinct from 'PLAYED_FULL_TIME'
         or v_manual_witness->'events' is distinct from
           jsonb_build_array('KICKOFF','HALF_TIME','SECOND_HALF','FULL_TIME')
         or v_manual_witness->'score' is distinct from to_jsonb(array[new.home_goals,new.away_goals])
         or (v_manual_witness->>'reviewedAt')::timestamptz>v_manual.scope_through
         or (v_manual_goals is not null and v_manual_goals is distinct from v_manual_witness->'goals') then
        raise exception 'M4 hybrid full-time witness contradiction';
      end if;
      v_manual_home := 0;
      v_manual_away := 0;
      for v_manual_goal in select value from jsonb_array_elements(v_manual_witness->'goals') loop
        if v_manual_goal->>0=v_primary.home_club_key then v_manual_home:=v_manual_home+1;
        elsif v_manual_goal->>0=v_primary.away_club_key then v_manual_away:=v_manual_away+1;
        else raise exception 'M4 hybrid counted-goal contradiction'; end if;
        if v_manual_goal->1 is distinct from to_jsonb(v_manual_home)
           or v_manual_goal->2 is distinct from to_jsonb(v_manual_away) then
          raise exception 'M4 hybrid counted-goal contradiction';
        end if;
      end loop;
      if v_manual_home<>new.home_goals or v_manual_away<>new.away_goals then
        raise exception 'M4 hybrid counted-goal contradiction';
      end if;
      v_manual_goals := v_manual_witness->'goals';
      v_manual_publishers := array_append(v_manual_publishers,v_manual_witness->>'publisher');
      v_manual_locators := array_append(v_manual_locators,v_manual_witness->>'locator');
    end loop;
    if not (
      (cardinality(v_manual_publishers)=2
        and v_primary.home_club_key=any(v_manual_publishers)
        and v_primary.away_club_key=any(v_manual_publishers)
        and v_manual_locators[1]<>v_manual_locators[2])
      or (cardinality(v_manual_publishers)=1
        and v_cap.fixture_key='rpl-2026-27-r15-20261122-1330'
        and v_manual_publishers[1]='rpl_protocol:114'
        and v_manual_locators[1]='https://dinamo-mx.ru/wp-content/uploads/2026/11/rpl_2026-2027_md15_dmh-spa_fr_ru.pdf')) then
      raise exception 'M4 hybrid independent witness route mismatch';
    end if;
    v_manual_known_pending := v_cap.fixture_key in (
      'rpl-2026-27-r15-20261121-1000','rpl-2026-27-r15-20261121-1215',
      'rpl-2026-27-r15-20261121-1645','rpl-2026-27-r15-20261122-1100');
    if (select count(distinct value->>'locator')
          from jsonb_array_elements(v_manual_discipline->'documents'))
          <>jsonb_array_length(v_manual_discipline->'documents') then
      raise exception 'M4 hybrid duplicate discipline documents';
    end if;
    for v_manual_doc in select value from jsonb_array_elements(v_manual_discipline->'documents') loop
      if v_manual_doc->>'disposition' in ('PENDING','ADVERSE','AMBIGUOUS')
         or (v_manual_doc->>'kind'='AGENDA' and v_manual_doc->>'disposition'
             not in ('HEARING_ANNOUNCED','UNRELATED'))
         or (v_manual_doc->>'disposition'='HEARING_ANNOUNCED' and (
             v_manual_doc->>'kind'<>'AGENDA' or not v_manual_known_pending
             or v_manual_doc->>'locator'<>'https://www.rfs.ru/news/225644'))
         or (v_manual_doc->>'locator'='https://www.rfs.ru/news/225644' and (
             v_manual_doc->>'kind'<>'AGENDA' or v_manual_doc->>'publishedDate'<>'2026-11-23'))
         or (v_manual_doc->>'locator'='https://www.rfs.ru/news/225665' and (
             v_manual_doc->>'kind'<>'DECISION' or v_manual_doc->>'publishedDate'<>'2026-11-26')) then
        raise exception 'M4 hybrid discipline unresolved';
      end if;
    end loop;
    if v_manual_known_pending and (
      not (v_manual_discipline->'documents' @> jsonb_build_array(jsonb_build_object(
        'locator','https://www.rfs.ru/news/225644','kind','AGENDA','disposition','HEARING_ANNOUNCED')))
      or not (v_manual_discipline->'documents' @> jsonb_build_array(jsonb_build_object(
        'locator','https://www.rfs.ru/news/225665','kind','DECISION','disposition','SANCTIONS_ONLY')))) then
      raise exception 'M4 hybrid issued decision required';
    end if;
    -- Conservative v1: no clearing past adverse/contradictory claims by
    -- changing route. Prior unresolved automatic KDK records also require a
    -- separately reviewed resolution mechanism; fresh manual scope is not it.
    if exists (select 1 from ff_private.ff_m4_result_observations o
      where o.capture_id=new.capture_id and (
        (o.home_goals is not null and (o.home_goals<>new.home_goals or o.away_goals<>new.away_goals))
        or (o.source_issuer in ('official_club','rpl_protocol') and (
          o.status<>'on_field_full_time_claim' or o.counted_goal_clubs is distinct from
            array(select value->>0 from jsonb_array_elements(v_manual_goals))))
        or (o.source_issuer='rfs_kdk' and (
          o.status<>'kdk_reviewed_no_adverse_claim' or o.kdk_scope_through>v_manual.scope_through))))
      or exists (select 1 from ff_private.ff_m4_manual_result_reviews prior
        where prior.capture_id=new.capture_id and prior.evidence_revision<v_manual.evidence_revision
          and (prior.classification in ('PRIVATE_MANUAL_WITNESS_CONTRADICTORY','PRIVATE_MANUAL_KDK_ADVERSE')
          or exists (select 1 from jsonb_array_elements(
              convert_from(prior.manifest_bytes,'UTF8')::jsonb#>'{manualFacts,witnesses}') w(value)
            where w.value->>'status' in ('AWARDED','ABANDONED','REVISED')
              or w.value->'score' is distinct from to_jsonb(array[new.home_goals,new.away_goals])
              or (w.value->>'status'='PLAYED_FULL_TIME'
                and w.value->'goals' is distinct from v_manual_goals))
          or exists (select 1 from jsonb_array_elements(coalesce(
              convert_from(prior.manifest_bytes,'UTF8')::jsonb#>'{manualFacts,discipline,documents}',
              '[]'::jsonb)) d(value) where
                d.value->>'disposition' in ('ADVERSE','PENDING','AMBIGUOUS')
                or (d.value->>'disposition'='HEARING_ANNOUNCED' and (
                  not v_manual_known_pending or
                  d.value->>'locator'<>'https://www.rfs.ru/news/225644'))))) then
      raise exception 'M4 hybrid prior adverse or contradictory evidence';
    end if;
    return new;
  end if;
  if new.state is distinct from 'PRIVATE_RESULT_CANDIDATE_UNATTESTED'
     or v_primary.id is null or v_other.id is null or v_official.id is null or v_kdk.id is null
     or v_official.status is distinct from 'on_field_full_time_claim'
     or v_kdk.status is distinct from 'kdk_reviewed_no_adverse_claim'
     or v_kdk.observation_revision<>new.evidence_cutoff_revision
     or new.home_goals is distinct from v_primary.home_goals
     or new.away_goals is distinct from v_primary.away_goals
     or v_other.home_goals is distinct from v_primary.home_goals
     or v_other.away_goals is distinct from v_primary.away_goals
     or v_official.home_goals is distinct from v_primary.home_goals
     or v_official.away_goals is distinct from v_primary.away_goals
     or not (
       (v_official.source_issuer='rpl_protocol' and v_second.id is null) or
       (v_official.source_issuer='official_club' and v_second.id is not null and
        v_official.source_publisher<>v_second.source_publisher and
        v_second.status='on_field_full_time_claim' and
        v_second.home_goals=v_primary.home_goals and v_second.away_goals=v_primary.away_goals and
        v_second.counted_goal_clubs=v_official.counted_goal_clubs))
     or v_kdk.kdk_scope_through < (
       select max(source_issued_at) from ff_private.ff_m4_result_observations o
       where o.capture_id=new.capture_id and o.observation_revision<new.evidence_cutoff_revision)
     or exists (select 1 from ff_private.ff_m4_shadow_entries e
       where e.fixture_key=v_cap.fixture_key and e.model_id=v_entry.model_id
         and e.revision>v_entry.revision) then
    raise exception 'M4 candidate lacks consistent official/KDK evidence';
  end if;
  v_ids := array_remove(array[v_primary.id,v_other.id,v_official.id,v_second.id,v_kdk.id],null);
  if (select count(distinct source_response_sha256)
        from ff_private.ff_m4_result_observations where id=any(v_ids))<>cardinality(v_ids)
     or exists (
       select 1 from ff_private.ff_m4_result_observations selected
       join ff_private.ff_m4_result_observations newer
         on newer.capture_id=selected.capture_id and newer.source_issuer=selected.source_issuer
         and newer.source_publisher=selected.source_publisher
         and newer.observation_revision>selected.observation_revision
       where selected.id=any(v_ids))
     or exists (
       -- A conflicting latest report cannot be hidden by selecting a
       -- convenient protocol or opposing-club pair. Only a new source claim
       -- from that publisher can supersede its earlier observation.
       select 1 from ff_private.ff_m4_result_observations o
       where o.capture_id=new.capture_id and o.source_issuer in ('official_club','rpl_protocol')
         and not exists (select 1 from ff_private.ff_m4_result_observations n
           where n.capture_id=o.capture_id and n.source_issuer=o.source_issuer
             and n.source_publisher=o.source_publisher and n.observation_revision>o.observation_revision)
         and (o.status<>'on_field_full_time_claim'
           or o.home_goals is distinct from v_primary.home_goals
           or o.away_goals is distinct from v_primary.away_goals
           or o.counted_goal_clubs is distinct from v_official.counted_goal_clubs)) then
    raise exception 'M4 duplicate, stale or contradictory result evidence';
  end if;
  -- Never combine a context-bound witness with a raw-only peer or a
  -- different batch. Raw-only candidates remain UNATTESTED structural rows,
  -- not a permitted operational fallback for a future protected worker.
  if v_official.source_context_manifest is null
     and v_second.source_context_manifest is null
     and exists (select 1 from ff_private.ff_m4_result_observations o
       where o.capture_id=new.capture_id and o.source_context_manifest is not null) then
    raise exception 'M4 context manifest downgrade refused';
  end if;
  if v_official.source_context_manifest is not null
     or v_second.source_context_manifest is not null then
    if v_official.source_context_manifest is null
       or (v_second.id is not null and v_second.source_context_manifest is null) then
      raise exception 'M4 context manifest batch incomplete';
    end if;
    v_context := convert_from(v_official.source_context_manifest,'UTF8')::jsonb;
    if v_second.id is not null then
      v_peer_context := convert_from(v_second.source_context_manifest,'UTF8')::jsonb;
      if (v_context-'receiptPublisher') is distinct from (v_peer_context-'receiptPublisher') then
        raise exception 'M4 context manifest batch mismatch';
      end if;
    end if;
    if (v_context->'providerClaims'->0 @> jsonb_build_object(
          'issuer','openfoot','sourceFixtureRef',v_primary.source_fixture_ref,
          'bodySha256',v_primary.source_response_sha256,'status',v_primary.status,
          'resultKind',v_primary.result_kind,
          'score',to_jsonb(array[v_primary.home_goals,v_primary.away_goals]))) is distinct from true
       or (v_context->'providerClaims'->1 @> jsonb_build_object(
          'issuer','matchtv','sourceFixtureRef',v_other.source_fixture_ref,
          'bodySha256',v_other.source_response_sha256,'status',v_other.status,
          'resultKind',v_other.result_kind,
          'score',to_jsonb(array[v_other.home_goals,v_other.away_goals]))) is distinct from true then
      raise exception 'M4 context manifest provider mismatch';
    end if;
  end if;
  return new;
end;
$m4$;

revoke all on function ff_private.ff_m4_result_observation_insert_guard()
  from public,anon,authenticated,service_role;
revoke all on function ff_private.ff_m4_result_candidate_insert_guard()
  from public,anon,authenticated,service_role;

create trigger ff_m4_result_observation_server_clock before insert
  on ff_private.ff_m4_result_observations for each row
  execute function ff_private.ff_m4_result_observation_insert_guard();
create trigger ff_m4_result_candidate_server_clock before insert
  on ff_private.ff_m4_result_candidate_settlements for each row
  execute function ff_private.ff_m4_result_candidate_insert_guard();

alter table ff_private.ff_m4_result_observations enable row level security;
alter table ff_private.ff_m4_result_observations force row level security;
alter table ff_private.ff_m4_result_candidate_settlements enable row level security;
alter table ff_private.ff_m4_result_candidate_settlements force row level security;
revoke all on ff_private.ff_m4_result_observations,
  ff_private.ff_m4_result_candidate_settlements
  from public,anon,authenticated,service_role;

create trigger ff_m4_result_observations_immutable before update or delete
  on ff_private.ff_m4_result_observations for each row
  execute function ff_private.ff_reject_ingest_mutation();
create trigger ff_m4_result_observations_no_truncate before truncate
  on ff_private.ff_m4_result_observations for each statement
  execute function ff_private.ff_reject_ingest_mutation();
create trigger ff_m4_candidate_results_immutable before update or delete
  on ff_private.ff_m4_result_candidate_settlements for each row
  execute function ff_private.ff_reject_ingest_mutation();
create trigger ff_m4_candidate_results_no_truncate before truncate
  on ff_private.ff_m4_result_candidate_settlements for each statement
  execute function ff_private.ff_reject_ingest_mutation();

comment on table ff_private.ff_m4_result_observations is
 'Private unverified source claims, raw-body digest and runner token; UNKNOWN is not played-final.';
comment on table ff_private.ff_m4_result_candidate_settlements is
 'Append-only UNATTESTED candidates/blocks. Any later automated or manual evidence supersedes the shared cutoff. No settlement, scoring or publication authority.';
