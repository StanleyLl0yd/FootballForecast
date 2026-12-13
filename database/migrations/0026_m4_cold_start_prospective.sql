-- Separate prospective research capture; never revise original abstentions.
-- Protocol: #304 comment 7675557978. No public grants or model approval.
create table ff_private.ff_m4_cold_start_forecasts (
  id uuid primary key default gen_random_uuid(),
  original_id uuid not null unique references ff_private.ff_m4_window_forecasts(id),
  fixture_key text not null unique,
  round_number smallint not null check (round_number between 18 and 30),
  window_start date not null,
  window_end date not null,
  displayed_day date not null,
  model_sha256 text not null check (model_sha256 ~ '^[a-f0-9]{64}$'),
  home_model_key text not null check (home_model_key ~ '^[A-Za-z0-9_.:-]{2,160}$'),
  away_model_key text not null check (away_model_key ~ '^[A-Za-z0-9_.:-]{2,160}$'),
  home_unseen boolean not null,
  away_unseen boolean not null,
  home_win double precision not null check (home_win>0 and home_win<=1),
  draw double precision not null check (draw>0 and draw<=1),
  away_win double precision not null check (away_win>0 and away_win<=1),
  league_home_win double precision not null check (league_home_win>0 and league_home_win<=1),
  league_draw double precision not null check (league_draw>0 and league_draw<=1),
  league_away_win double precision not null check (league_away_win>0 and league_away_win<=1),
  source_sha256 text not null check (source_sha256 ~ '^[a-f0-9]{64}$'),
  observed_at timestamptz not null,
  code_sha text not null check (code_sha ~ '^[a-f0-9]{40}$'),
  github_run_id bigint not null check (github_run_id>0),
  github_run_attempt integer not null check (github_run_attempt>0),
  committed_at timestamptz not null default clock_timestamp(),
  classification text not null default 'PRIVATE_PROSPECTIVE_COLD_START'
    check (classification='PRIVATE_PROSPECTIVE_COLD_START'),
  publication_allowed boolean not null default false check (not publication_allowed),
  production_approved boolean not null default false check (not production_approved),
  holdout_2025_26_read boolean not null default false check (not holdout_2025_26_read),
  check (home_model_key<>away_model_key and (home_unseen or away_unseen)),
  check (displayed_day between window_start and window_end),
  check (window_start>=date '2027-01-01' and window_end<date '2027-07-01'
         and window_end-window_start between 0 and 7),
  check (abs(home_win+draw+away_win-1.0)<1e-9),
  check (abs(league_home_win+league_draw+league_away_win-1.0)<1e-9)
);

create function ff_private.ff_m4_cold_start_capture_guard()
returns trigger language plpgsql set search_path='' as $capture$
declare
  v_now timestamptz;
  v_anchor record;
  v_keys text[];
  v_home text;
  v_away text;
begin
  perform pg_catalog.pg_advisory_xact_lock(pg_catalog.hashtextextended('window:'||new.fixture_key,0));
  perform pg_catalog.pg_advisory_xact_lock(pg_catalog.hashtextextended('window-schedule:'||new.fixture_key,0));
  perform pg_catalog.pg_advisory_xact_lock(pg_catalog.hashtextextended('window-result:'||new.fixture_key,0));
  v_now := clock_timestamp();
  new.committed_at := v_now;
  select f.*,m.model_sha256,m.model_bytes into v_anchor
    from ff_private.ff_m4_window_forecasts f
    join ff_private.ff_m4_candidate_models m on m.id=f.model_id
    where f.id=new.original_id and f.season='2026/27' and f.revision=1
      and f.entry_kind='ABSTAIN' and f.abstention_reason='UNKNOWN_MODEL_CLUB_ID'
      and f.home_provider_id is not null and f.away_provider_id is not null
      and f.home_provider_id<>f.away_provider_id
      and not (f.publication_allowed or f.production_approved or f.holdout_2025_26_read
               or m.production_approved or m.public_release_allowed or m.holdout_2025_26_read)
      and m.model_state='SHADOW_CANDIDATE_UNAPPROVED';
  if not found or v_anchor.fixture_key<>new.fixture_key
     or (v_anchor.round_number,v_anchor.window_start,v_anchor.window_end)
       is distinct from (new.round_number,new.window_start,new.window_end)
     or v_anchor.model_sha256<>new.model_sha256
     or v_now<v_anchor.committed_at or new.observed_at<v_anchor.observed_at
     or new.observed_at>v_now or new.observed_at<v_now-interval '2 hours'
     or v_now+interval '15 minutes'>(new.window_start::timestamp at time zone 'Europe/Moscow')
  then raise exception 'M4 cold-start requires fresh prospective original abstention'; end if;
  if exists(select 1 from ff_private.ff_m4_window_forecasts
            where fixture_key=new.fixture_key and model_id=v_anchor.model_id and revision<>1)
     or exists(select 1 from ff_private.ff_m4_window_result_revisions where fixture_key=new.fixture_key)
     or exists(select 1 from ff_private.ff_m4_window_schedule_revisions s
               where s.fixture_key=new.fixture_key and
                 (s.round_number<>new.round_number or
                  coalesce(s.agreed_local_day,(s.scheduled_kickoff_at at time zone 'Europe/Moscow')::date)
                    not between new.window_start and new.window_end))
  then raise exception 'M4 cold-start original window changed or already observed result'; end if;
  select array_agg(t->>0) into v_keys from jsonb_array_elements(
    convert_from(v_anchor.model_bytes,'UTF8')::jsonb->'teams') t;
  if cardinality(v_keys) is distinct from 26
     or (select count(distinct k) from unnest(v_keys) k)<>26
  then raise exception 'M4 cold-start requires frozen model key set'; end if;
  v_home := v_anchor.home_provider_id;
  v_away := v_anchor.away_provider_id;
  -- Same sole reviewed spelling alias; caller additionally checks the full
  -- independently verified current ID map for collisions.
  if v_anchor.home_club_key='dynamo_moscow' and v_home~'^team_dynamo_moscow_[a-z]{4}$'
     and not (v_home=any(v_keys)) and replace(v_home,'dynamo','dinamo')=any(v_keys)
  then v_home := replace(v_home,'dynamo','dinamo'); end if;
  if v_anchor.away_club_key='dynamo_moscow' and v_away~'^team_dynamo_moscow_[a-z]{4}$'
     and not (v_away=any(v_keys)) and replace(v_away,'dynamo','dinamo')=any(v_keys)
  then v_away := replace(v_away,'dynamo','dinamo'); end if;
  if (new.home_model_key,new.away_model_key,new.home_unseen,new.away_unseen)
     is distinct from (v_home,v_away,not(v_home=any(v_keys)),not(v_away=any(v_keys)))
  then raise exception 'M4 cold-start model identity mismatch'; end if;
  return new;
end;
$capture$;
revoke all on function ff_private.ff_m4_cold_start_capture_guard() from public,anon,authenticated,service_role;
create trigger ff_m4_cold_start_clock before insert on ff_private.ff_m4_cold_start_forecasts
  for each row execute function ff_private.ff_m4_cold_start_capture_guard();
create trigger ff_m4_cold_start_immutable before update or delete on ff_private.ff_m4_cold_start_forecasts
  for each row execute function ff_private.ff_reject_ingest_mutation();
create trigger ff_m4_cold_start_no_truncate before truncate on ff_private.ff_m4_cold_start_forecasts
  for each statement execute function ff_private.ff_reject_ingest_mutation();
alter table ff_private.ff_m4_cold_start_forecasts enable row level security;
alter table ff_private.ff_m4_cold_start_forecasts force row level security;
revoke all on ff_private.ff_m4_cold_start_forecasts from public,anon,authenticated,service_role;

-- Separate result lineage, same independent preliminary provider agreement
-- and corrections as 0022, but the anchor clock is the challenger issue time.
create table ff_private.ff_m4_cold_start_result_revisions (
  id uuid primary key default gen_random_uuid(),
  cold_start_id uuid not null references ff_private.ff_m4_cold_start_forecasts(id),
  fixture_key text not null,
  revision integer not null check (revision between 1 and 100),
  previous_id uuid references ff_private.ff_m4_cold_start_result_revisions(id),
  result_day date not null check (result_day>=date '2027-01-01' and result_day<date '2027-07-01'),
  state text not null check (state in ('AGREED','UNRESOLVED','ADVERSE')),
  reason text not null,
  source_match_id text check (source_match_id ~ '^[A-Za-z0-9_.:-]{2,160}$'),
  reported_kickoff_at timestamptz,
  home_goals smallint check (home_goals between 0 and 30),
  away_goals smallint check (away_goals between 0 and 30),
  matchtv_sha256 text not null check (matchtv_sha256 ~ '^[a-f0-9]{64}$'),
  openfoot_sha256 text check (openfoot_sha256 ~ '^[a-f0-9]{64}$'),
  matchtv_observed_at timestamptz not null,
  openfoot_observed_at timestamptz,
  code_sha text not null check (code_sha ~ '^[a-f0-9]{40}$'),
  github_run_id bigint not null check (github_run_id>0),
  github_run_attempt integer not null check (github_run_attempt>0),
  committed_at timestamptz not null default clock_timestamp(),
  classification text not null default 'PRIVATE_COLD_START_RESULT_AGREEMENT'
    check (classification='PRIVATE_COLD_START_RESULT_AGREEMENT'),
  publication_allowed boolean not null default false check (not publication_allowed),
  actual_kickoff_attested boolean not null default false check (not actual_kickoff_attested),
  played_final_attested boolean not null default false check (not played_final_attested),
  holdout_2025_26_read boolean not null default false check (not holdout_2025_26_read),
  check ((openfoot_sha256 is null)=(openfoot_observed_at is null)),
  check (openfoot_sha256 is null or matchtv_sha256<>openfoot_sha256),
  check (
    (state='AGREED' and reason='PROVIDER_AGREEMENT' and source_match_id is not null
      and reported_kickoff_at is not null and home_goals is not null and away_goals is not null
      and openfoot_sha256 is not null
      and (reported_kickoff_at at time zone 'Europe/Moscow')::date=result_day)
    or
    (state<>'AGREED' and source_match_id is null and reported_kickoff_at is null
      and home_goals is null and away_goals is null
      and ((state='ADVERSE' and reason='EXPLICIT_ADVERSE' and openfoot_sha256 is not null)
        or (state='UNRESOLVED' and reason in (
          'CALENDAR_AMBIGUITY','PROVIDER_IDENTITY','PROVIDER_STATUS',
          'PROVIDER_DISAGREEMENT','CHRONOLOGY'))))
  ),
  unique (fixture_key,revision)
);
create index ff_m4_cold_start_result_anchor_idx
  on ff_private.ff_m4_cold_start_result_revisions(cold_start_id);
create index ff_m4_cold_start_result_previous_idx
  on ff_private.ff_m4_cold_start_result_revisions(previous_id);

create function ff_private.ff_m4_cold_start_result_guard()
returns trigger language plpgsql set search_path='' as $result$
declare
  v_now timestamptz;
  v_anchor record;
  v_previous record;
begin
  perform pg_catalog.pg_advisory_xact_lock(
    pg_catalog.hashtextextended('window-result:'||new.fixture_key,0));
  v_now := clock_timestamp();
  new.committed_at := v_now;
  select fixture_key,committed_at into v_anchor
    from ff_private.ff_m4_cold_start_forecasts where id=new.cold_start_id;
  if not found or v_anchor.fixture_key is distinct from new.fixture_key
      or v_anchor.committed_at>new.matchtv_observed_at
  then raise exception 'M4 result requires cold-start forecast anchor'; end if;
  if new.matchtv_observed_at>v_now or new.matchtv_observed_at<v_now-interval '2 hours'
     or new.result_day>(new.matchtv_observed_at at time zone 'Europe/Moscow')::date
     or (new.openfoot_observed_at is not null and
         (new.openfoot_observed_at<new.matchtv_observed_at or new.openfoot_observed_at>v_now))
  then raise exception 'M4 result requires fresh post-match observation'; end if;
  if new.state='AGREED' and (
      v_anchor.committed_at+interval '15 minutes'>
          (new.result_day::timestamp at time zone 'Europe/Moscow')
      or new.reported_kickoff_at+interval '120 minutes'>new.matchtv_observed_at
      or exists(select 1 from ff_private.ff_m4_window_schedule_revisions
                where fixture_key=new.fixture_key and source_match_id<>new.source_match_id)
      or exists(select 1 from ff_private.ff_m4_cold_start_result_revisions
                where fixture_key=new.fixture_key and source_match_id is not null
                  and source_match_id<>new.source_match_id)
      or exists(select 1 from ff_private.ff_m4_window_schedule_revisions
                where fixture_key<>new.fixture_key and source_match_id=new.source_match_id)
      or exists(select 1 from ff_private.ff_m4_cold_start_result_revisions
                where fixture_key<>new.fixture_key and source_match_id=new.source_match_id)
      or exists(select 1 from ff_private.ff_m4_window_result_revisions
                where source_match_id is not null and
                  ((fixture_key<>new.fixture_key and source_match_id=new.source_match_id)
                   or (fixture_key=new.fixture_key and source_match_id<>new.source_match_id))))
  then raise exception 'M4 result chronology or stable identity mismatch'; end if;
  select id,cold_start_id,revision,result_day,state,reason,source_match_id,
         reported_kickoff_at,home_goals,away_goals,committed_at
    into v_previous from ff_private.ff_m4_cold_start_result_revisions
    where fixture_key=new.fixture_key order by revision desc limit 1;
  if found then
    if new.revision<>v_previous.revision+1 or new.previous_id is distinct from v_previous.id
       or new.cold_start_id<>v_previous.cold_start_id
       or v_previous.state='ADVERSE' or new.matchtv_observed_at<v_previous.committed_at
       or (new.result_day,new.state,new.reason,new.source_match_id,new.reported_kickoff_at,
           new.home_goals,new.away_goals) is not distinct from
          (v_previous.result_day,v_previous.state,v_previous.reason,v_previous.source_match_id,
           v_previous.reported_kickoff_at,v_previous.home_goals,v_previous.away_goals)
    then raise exception 'M4 result duplicate, stale or invalid revision'; end if;
  elsif new.revision<>1 or new.previous_id is not null
  then raise exception 'M4 result initial revision invalid'; end if;
  return new;
end;
$result$;
revoke all on function ff_private.ff_m4_cold_start_result_guard()
  from public,anon,authenticated,service_role;
create trigger ff_m4_cold_start_result_clock before insert
  on ff_private.ff_m4_cold_start_result_revisions for each row
  execute function ff_private.ff_m4_cold_start_result_guard();
create trigger ff_m4_cold_start_result_immutable before update or delete
  on ff_private.ff_m4_cold_start_result_revisions for each row
  execute function ff_private.ff_reject_ingest_mutation();
create trigger ff_m4_cold_start_result_no_truncate before truncate
  on ff_private.ff_m4_cold_start_result_revisions for each statement
  execute function ff_private.ff_reject_ingest_mutation();
alter table ff_private.ff_m4_cold_start_result_revisions enable row level security;
alter table ff_private.ff_m4_cold_start_result_revisions force row level security;
revoke all on ff_private.ff_m4_cold_start_result_revisions from public,anon,authenticated,service_role;
