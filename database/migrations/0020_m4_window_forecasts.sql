-- Preliminary date-window forecasts are deliberately separate from strict A5.
-- An owner-only append-only row records a forecast or abstention, never a
-- fictitious kickoff or final result. No dependency on unapplied 0017/0019.
create table ff_private.ff_m4_window_forecasts (
  id uuid primary key default gen_random_uuid(),
  season text not null default '2026/27' check (season='2026/27'),
  round_number smallint not null check (round_number between 18 and 30),
  home_club_key text not null check (home_club_key ~ '^[a-z][a-z0-9_]{0,63}$'),
  away_club_key text not null check (away_club_key ~ '^[a-z][a-z0-9_]{0,63}$'),
  fixture_key text generated always as
    ('rpl-2026-27-'||home_club_key||'-'||away_club_key) stored,
  window_start date not null,
  window_end date not null,
  -- No exact kickoff assertion in this preliminary tier.
  kickoff_at timestamptz check (kickoff_at is null),
  model_id uuid not null references ff_private.ff_m4_candidate_models(id),
  revision integer not null check (revision between 1 and 100),
  previous_entry_id uuid references ff_private.ff_m4_window_forecasts(id),
  source_issuer text not null default 'matchtv' check (source_issuer='matchtv'),
  source_sha256 text not null check (source_sha256 ~ '^[a-f0-9]{64}$'),
  observed_at timestamptz not null,
  code_sha text not null check (code_sha ~ '^[a-f0-9]{40}$'),
  github_run_id bigint not null check (github_run_id>0),
  github_run_attempt integer not null check (github_run_attempt>0),
  entry_kind text not null check (entry_kind in ('FORECAST','ABSTAIN')),
  abstention_reason text,
  home_provider_id text,
  away_provider_id text,
  home_win double precision check (home_win between 0 and 1),
  draw double precision check (draw between 0 and 1),
  away_win double precision check (away_win between 0 and 1),
  expected_home double precision check (expected_home between 0.05 and 6),
  expected_away double precision check (expected_away between 0.05 and 6),
  committed_at timestamptz not null default clock_timestamp(),
  classification text not null default 'PRIVATE_PRELIMINARY_WINDOW'
    check (classification='PRIVATE_PRELIMINARY_WINDOW'),
  publication_allowed boolean not null default false check (not publication_allowed),
  production_approved boolean not null default false check (not production_approved),
  holdout_2025_26_read boolean not null default false check (not holdout_2025_26_read),
  check (home_club_key<>away_club_key),
  check (window_start>=date '2027-01-01' and window_end<date '2027-07-01'
         and window_end-window_start between 0 and 7),
  check ((entry_kind='FORECAST' and abstention_reason is null
          and home_provider_id is not null and away_provider_id is not null
          and home_provider_id<>away_provider_id
          and home_win is not null and draw is not null and away_win is not null
          and expected_home is not null and expected_away is not null
          and abs(home_win+draw+away_win-1.0)<1e-9)
      or (entry_kind='ABSTAIN'
          and abstention_reason in ('UNKNOWN_OR_AMBIGUOUS_CLUB_ID','UNKNOWN_MODEL_CLUB_ID')
          and home_win is null and draw is null and away_win is null
          and expected_home is null and expected_away is null)),
  check (entry_kind<>'ABSTAIN' or abstention_reason is not null),
  unique (fixture_key,model_id,revision)
);
create index ff_m4_window_model_idx on ff_private.ff_m4_window_forecasts(model_id);
create index ff_m4_window_previous_idx on ff_private.ff_m4_window_forecasts(previous_entry_id);

create function ff_private.ff_m4_window_insert_guard()
returns trigger language plpgsql set search_path='' as $window$
declare
  v_now timestamptz := clock_timestamp();
  v_previous record;
  v_key text := 'rpl-2026-27-'||new.home_club_key||'-'||new.away_club_key;
begin
  perform pg_catalog.pg_advisory_xact_lock(pg_catalog.hashtextextended('window:'||v_key,0));
  -- Set the actual time AFTER acquiring the per-fixture lock.
  v_now := clock_timestamp();
  new.committed_at := v_now;
  if new.observed_at>v_now or new.observed_at<v_now-interval '2 hours'
     or v_now+interval '15 minutes'>(new.window_start::timestamp at time zone 'Europe/Moscow')
  then raise exception 'M4 window observation is stale or no longer prospective'; end if;
  if not exists (
    select 1 from ff_private.ff_m4_candidate_models m where m.id=new.model_id
      and m.model_state='SHADOW_CANDIDATE_UNAPPROVED'
      and not (m.production_approved or m.public_release_allowed or m.holdout_2025_26_read)
  ) then raise exception 'M4 window requires private candidate'; end if;
  select id,revision,round_number,window_start,window_end,committed_at
    into v_previous from ff_private.ff_m4_window_forecasts
    where fixture_key=v_key and model_id=new.model_id order by revision desc limit 1;
  if found then
    if new.revision<>v_previous.revision+1
       or new.previous_entry_id is distinct from v_previous.id
       or v_now<v_previous.committed_at
       or v_now+interval '15 minutes'>(v_previous.window_start::timestamp at time zone 'Europe/Moscow')
       or (new.round_number,new.window_start,new.window_end)=
          (v_previous.round_number,v_previous.window_start,v_previous.window_end)
    then raise exception 'M4 window duplicate or invalid revision'; end if;
  elsif new.revision<>1 or new.previous_entry_id is not null
  then raise exception 'M4 window initial revision invalid'; end if;
  return new;
end;
$window$;

revoke all on function ff_private.ff_m4_window_insert_guard() from public,anon,authenticated,service_role;
create trigger ff_m4_window_clock before insert on ff_private.ff_m4_window_forecasts
  for each row execute function ff_private.ff_m4_window_insert_guard();
create trigger ff_m4_window_immutable before update or delete on ff_private.ff_m4_window_forecasts
  for each row execute function ff_private.ff_reject_ingest_mutation();
create trigger ff_m4_window_no_truncate before truncate on ff_private.ff_m4_window_forecasts
  for each statement execute function ff_private.ff_reject_ingest_mutation();
alter table ff_private.ff_m4_window_forecasts enable row level security;
alter table ff_private.ff_m4_window_forecasts force row level security;
revoke all on ff_private.ff_m4_window_forecasts from public,anon,authenticated,service_role;
comment on table ff_private.ff_m4_window_forecasts is
  'Owner-only preliminary date-window forecasts; exact kickoff and strict A5 are not asserted.';
