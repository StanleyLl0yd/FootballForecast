-- Preserve the original immutable predictions and previous exact schedule
-- observations. A corroborated calendar day is not an exact kickoff.
alter table ff_private.ff_m4_window_schedule_revisions
  add column agreed_local_day date,
  alter column scheduled_kickoff_at drop not null,
  add constraint ff_m4_schedule_day_present check (
    scheduled_kickoff_at is not null or agreed_local_day is not null),
  add constraint ff_m4_schedule_day_scope check (
    agreed_local_day is null or (
      agreed_local_day>=date '2027-01-01' and agreed_local_day<date '2027-07-01'
      and (scheduled_kickoff_at is null or
           agreed_local_day=(scheduled_kickoff_at at time zone 'Europe/Moscow')::date)));

create or replace function ff_private.ff_m4_window_schedule_guard()
returns trigger language plpgsql set search_path='' as $schedule$
declare
  v_now timestamptz;
  v_cutoff timestamptz;
  v_anchor record;
  v_previous record;
begin
  perform pg_catalog.pg_advisory_xact_lock(
    pg_catalog.hashtextextended('window-schedule:'||new.fixture_key,0));
  v_now := clock_timestamp();
  new.committed_at := v_now;
  -- Legacy exact-only writers remain valid; existing rows are not mutated.
  new.agreed_local_day := coalesce(new.agreed_local_day,
      (new.scheduled_kickoff_at at time zone 'Europe/Moscow')::date);
  v_cutoff := coalesce(new.scheduled_kickoff_at,
      new.agreed_local_day::timestamp at time zone 'Europe/Moscow');
  select fixture_key,revision,committed_at into v_anchor
    from ff_private.ff_m4_window_forecasts where id=new.window_forecast_id;
  if not found or v_anchor.fixture_key is distinct from new.fixture_key
      or v_anchor.revision<>1 or v_anchor.committed_at>v_now
  then raise exception 'M4 schedule requires original window anchor'; end if;
  if v_cutoff is null or v_anchor.committed_at+interval '15 minutes'>v_cutoff
     or new.matchtv_observed_at<v_now-interval '2 hours'
     or new.openfoot_observed_at<new.matchtv_observed_at
     or new.openfoot_observed_at>v_now
     or v_now+interval '15 minutes'>v_cutoff
  then raise exception 'M4 schedule requires fresh future agreement'; end if;
  if exists(select 1 from ff_private.ff_m4_window_schedule_revisions
            where fixture_key<>new.fixture_key and source_match_id=new.source_match_id)
  then raise exception 'M4 schedule cross-fixture identity mismatch'; end if;
  select id,window_forecast_id,revision,source_match_id,round_number,scheduled_kickoff_at,
         coalesce(agreed_local_day,
           (scheduled_kickoff_at at time zone 'Europe/Moscow')::date) as local_day
    into v_previous from ff_private.ff_m4_window_schedule_revisions
    where fixture_key=new.fixture_key order by revision desc limit 1;
  if found then
    if new.revision<>v_previous.revision+1 or new.previous_id is distinct from v_previous.id
       or new.window_forecast_id<>v_previous.window_forecast_id
       or new.source_match_id<>v_previous.source_match_id
       or v_now+interval '15 minutes'>coalesce(v_previous.scheduled_kickoff_at,
            v_previous.local_day::timestamp at time zone 'Europe/Moscow')
       or (new.round_number,new.agreed_local_day,new.scheduled_kickoff_at)
          is not distinct from
          (v_previous.round_number,v_previous.local_day,v_previous.scheduled_kickoff_at)
    then raise exception 'M4 schedule duplicate or invalid revision'; end if;
  elsif new.revision<>1 or new.previous_id is not null
  then raise exception 'M4 schedule initial revision invalid'; end if;
  return new;
end;
$schedule$;
revoke all on function ff_private.ff_m4_window_schedule_guard()
  from public,anon,authenticated,service_role;
comment on column ff_private.ff_m4_window_schedule_revisions.agreed_local_day is
  'Corroborated Moscow calendar day; nullable only for legacy exact-time observations. Not actual kickoff.';
