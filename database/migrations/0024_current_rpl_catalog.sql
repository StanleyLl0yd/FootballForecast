-- Current-season factual observations only; never forecast or holdout input mutation.
create table ff_private.ff_current_rpl_catalog_observations (
  id uuid primary key default gen_random_uuid(),
  season text not null default '2026/27' check (season='2026/27'),
  observed_at timestamptz not null,
  committed_at timestamptz not null default clock_timestamp(),
  rsssf_sha256 text not null check (rsssf_sha256 ~ '^[a-f0-9]{64}$'),
  matchtv_sha256 text not null check (matchtv_sha256 ~ '^[a-f0-9]{64}$'),
  code_sha text not null check (code_sha ~ '^[a-f0-9]{40}$'),
  github_run_id bigint not null check (github_run_id>0),
  github_run_attempt integer not null check (github_run_attempt>0),
  rsssf_unique_candidates integer not null check (rsssf_unique_candidates between 1 and 240),
  matchtv_unique_candidates integer not null check (matchtv_unique_candidates between 1 and 240),
  agreed_finished integer not null check (agreed_finished between 0 and 240),
  agreed_scheduled integer not null check (agreed_scheduled between 0 and 240),
  excluded integer not null check (excluded between 0 and 239),
  facts jsonb not null check (jsonb_typeof(facts)='array'),
  publication_allowed boolean not null default false check (not publication_allowed),
  holdout_2025_26_read boolean not null default false check (not holdout_2025_26_read),
  check (agreed_finished+agreed_scheduled+excluded=240),
  check (agreed_finished+agreed_scheduled<=least(rsssf_unique_candidates,matchtv_unique_candidates)),
  check (jsonb_array_length(facts)=agreed_finished+agreed_scheduled),
  unique (github_run_id,github_run_attempt)
);
create index ff_current_rpl_observed_idx
  on ff_private.ff_current_rpl_catalog_observations(observed_at desc);
alter table ff_private.ff_current_rpl_catalog_observations enable row level security;
alter table ff_private.ff_current_rpl_catalog_observations force row level security;
revoke all on ff_private.ff_current_rpl_catalog_observations
  from public,anon,authenticated,service_role;

create function ff_private.ff_current_rpl_catalog_guard()
returns trigger language plpgsql set search_path='' as $catalog$
declare
  row_data jsonb;
  h text;
  a text;
  start_day date;
  end_day date;
  today date;
  goals_h integer;
  goals_a integer;
  n integer;
  finished integer:=0;
  seen text[]:=array[]::text[];
  seen_round_clubs text[]:=array[]::text[];
  clubs constant text[]:=array[
    'akhmat','akron','baltika','cska','dynamo_makhachkala','dynamo_moscow','fakel',
    'krasnodar','krylya','lokomotiv','orenburg','rodina','rostov','rubin','spartak','zenit'];
begin
  perform pg_catalog.pg_advisory_xact_lock(
    pg_catalog.hashtextextended('footballforecast:current-rpl-catalog',0));
  new.committed_at:=clock_timestamp();
  today:=(new.observed_at at time zone 'Europe/Moscow')::date;
  if new.observed_at>new.committed_at or new.observed_at<new.committed_at-interval '2 hours'
    or today<date '2026-07-01' or today>=date '2027-07-01'
    or jsonb_typeof(new.facts)<>'array' or jsonb_array_length(new.facts) not between 1 and 240
  then raise exception 'Current catalog invalid observation'; end if;
  for row_data in select value from jsonb_array_elements(new.facts)
  loop
    if jsonb_typeof(row_data)<>'object'
      or (select count(*) from jsonb_object_keys(row_data))<>7
      or not (row_data ?& array['round_number','home','away','window_start',
        'window_end','home_goals','away_goals'])
      or jsonb_typeof(row_data->'round_number')<>'number'
      or jsonb_typeof(row_data->'home')<>'string' or jsonb_typeof(row_data->'away')<>'string'
      or jsonb_typeof(row_data->'window_start')<>'string'
      or jsonb_typeof(row_data->'window_end')<>'string'
      or (row_data->>'window_start') !~ '^[0-9]{4}-[0-9]{2}-[0-9]{2}$'
      or (row_data->>'window_end') !~ '^[0-9]{4}-[0-9]{2}-[0-9]{2}$'
    then raise exception 'Current catalog invalid fact'; end if;
    h:=row_data->>'home'; a:=row_data->>'away';
    n:=(row_data->>'round_number')::integer;
    start_day:=(row_data->>'window_start')::date;
    end_day:=(row_data->>'window_end')::date;
    if n not between 1 and 30 or not(h=any(clubs) and a=any(clubs)) or h=a
      or (h||':'||a)=any(seen)
      or (n||':'||h)=any(seen_round_clubs) or (n||':'||a)=any(seen_round_clubs)
      or start_day<date '2026-07-01' or end_day>=date '2027-07-01'
      or end_day-start_day not between 0 and 14
    then raise exception 'Current catalog invalid identity or window'; end if;
    seen:=array_append(seen,h||':'||a);
    seen_round_clubs:=array_append(array_append(seen_round_clubs,n||':'||h),n||':'||a);
    if row_data->'home_goals'='null'::jsonb and row_data->'away_goals'='null'::jsonb then
      if end_day<today then raise exception 'Current catalog stale unscored fact'; end if;
    else
      if jsonb_typeof(row_data->'home_goals')<>'number'
        or jsonb_typeof(row_data->'away_goals')<>'number'
        or (row_data->>'home_goals') !~ '^[0-9]{1,2}$'
        or (row_data->>'away_goals') !~ '^[0-9]{1,2}$'
      then raise exception 'Current catalog invalid score'; end if;
      goals_h:=(row_data->>'home_goals')::integer;
      goals_a:=(row_data->>'away_goals')::integer;
      if goals_h not between 0 and 20 or goals_a not between 0 and 20
        or start_day<>end_day or end_day>today
      then raise exception 'Current catalog invalid result date or score'; end if;
      finished:=finished+1;
    end if;
  end loop;
  if finished<>new.agreed_finished then raise exception 'Current catalog score count mismatch'; end if;
  return new;
end;
$catalog$;
revoke all on function ff_private.ff_current_rpl_catalog_guard()
  from public,anon,authenticated,service_role;
create trigger ff_current_rpl_catalog_insert before insert
  on ff_private.ff_current_rpl_catalog_observations
  for each row execute function ff_private.ff_current_rpl_catalog_guard();
create trigger ff_current_rpl_catalog_immutable before update or delete
  on ff_private.ff_current_rpl_catalog_observations
  for each row execute function ff_private.ff_reject_ingest_mutation();
create trigger ff_current_rpl_catalog_no_truncate before truncate
  on ff_private.ff_current_rpl_catalog_observations
  for each statement execute function ff_private.ff_reject_ingest_mutation();
