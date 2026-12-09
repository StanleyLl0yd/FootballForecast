-- Rollback-only PG17 exercise of the new private preliminary ledger.
begin;
do $window$
declare
  candidate uuid;
  first_id uuid;
  second_id uuid;
  test_start date := greatest(date '2027-02-26', (clock_timestamp() at time zone 'Europe/Moscow')::date + 1);
  role_name text;
  privilege_name text;
begin
  if not exists (
    select 1 from pg_class c join pg_namespace n on n.oid=c.relnamespace
    where n.nspname='ff_private' and c.relname='ff_m4_window_forecasts'
      and c.relrowsecurity and c.relforcerowsecurity
  ) then raise exception 'window RLS missing'; end if;
  foreach role_name in array array['anon','authenticated','service_role'] loop
    foreach privilege_name in array array['SELECT','INSERT','UPDATE','DELETE','TRUNCATE','REFERENCES','TRIGGER'] loop
      if has_table_privilege(role_name,'ff_private.ff_m4_window_forecasts',privilege_name)
      then raise exception 'window client privilege'; end if;
    end loop;
  end loop;
  -- The live path is deliberately season-scoped. Once this season has
  -- ended, only the permanent structural assertions above are applicable.
  if test_start+4>=date '2027-07-01' then return; end if;
  insert into ff_private.ff_m4_candidate_models (
    model_version,training_scope,training_matches,distinct_clubs,
    source_manifest_sha256,eligible_rows_sha256,model_sha256,model_bytes,code_sha,github_run_id
  ) values ('m4-team-poisson-shrink12-shadow-v1','2018/19-2024/25-development-only',1673,26,
            repeat('a',64),repeat('b',64),encode(sha256(convert_to('synthetic-window-model','UTF8')),'hex'),
            convert_to('synthetic-window-model','UTF8'),repeat('c',40),9920001)
    returning id into candidate;
  insert into ff_private.ff_m4_window_forecasts (
    round_number,home_club_key,away_club_key,window_start,window_end,model_id,revision,
    source_sha256,observed_at,code_sha,github_run_id,github_run_attempt,entry_kind,
    home_provider_id,away_provider_id,home_win,draw,away_win,expected_home,expected_away,committed_at
  ) values (18,'zenit','akron',test_start,test_start+3,candidate,1,repeat('d',64),
            clock_timestamp(),repeat('c',40),9920002,1,'FORECAST','synthetic-home','synthetic-away',
            .5,.3,.2,1.2,.8,'2000-01-01'::timestamptz)
    returning id into first_id;
  if not exists (select 1 from ff_private.ff_m4_window_forecasts where id=first_id
    and fixture_key=concat('rpl-2026-27-', 'zenit', '-', 'akron') and kickoff_at is null
    and committed_at>='2026-07-01'::timestamptz and not publication_allowed
    and classification='PRIVATE_PRELIMINARY_WINDOW')
  then raise exception 'window identity or server clock invalid'; end if;
  -- Different fixture commits independently, despite unknown model club.
  insert into ff_private.ff_m4_window_forecasts (
    round_number,home_club_key,away_club_key,window_start,window_end,model_id,revision,
    source_sha256,observed_at,code_sha,github_run_id,github_run_attempt,entry_kind,abstention_reason
  ) values (18,'rostov','cska',test_start,test_start+3,candidate,1,repeat('d',64),
            clock_timestamp(),repeat('c',40),9920002,1,'ABSTAIN','UNKNOWN_MODEL_CLUB_ID');
  begin
    insert into ff_private.ff_m4_window_forecasts (
      round_number,home_club_key,away_club_key,window_start,window_end,model_id,revision,
      previous_entry_id,source_sha256,observed_at,code_sha,github_run_id,github_run_attempt,
      entry_kind,abstention_reason
    ) values (18,'zenit','akron',test_start,test_start+3,candidate,2,first_id,
              repeat('e',64),clock_timestamp(),repeat('c',40),9920003,1,
              'ABSTAIN','UNKNOWN_MODEL_CLUB_ID');
    raise exception 'duplicate window revision accepted';
  exception when raise_exception then
    if sqlerrm<>'M4 window duplicate or invalid revision' then raise; end if;
  end;
  insert into ff_private.ff_m4_window_forecasts (
    round_number,home_club_key,away_club_key,window_start,window_end,model_id,revision,
    previous_entry_id,source_sha256,observed_at,code_sha,github_run_id,github_run_attempt,
    entry_kind,abstention_reason
  ) values (18,'zenit','akron',test_start+1,test_start+4,candidate,2,first_id,
            repeat('e',64),clock_timestamp(),repeat('c',40),9920003,1,
            'ABSTAIN','UNKNOWN_MODEL_CLUB_ID') returning id into second_id;
  if (select count(*) from ff_private.ff_m4_window_forecasts where fixture_key=concat('rpl-2026-27-', 'zenit', '-', 'akron'))<>2
  then raise exception 'window revision history lost'; end if;
  begin
    insert into ff_private.ff_m4_window_forecasts (
      round_number,home_club_key,away_club_key,window_start,window_end,model_id,revision,
      source_sha256,observed_at,code_sha,github_run_id,github_run_attempt,entry_kind,abstention_reason
    ) values (18,'rubin','fakel',test_start,test_start+3,candidate,1,repeat('e',64),
              clock_timestamp()-interval '3 hours',repeat('c',40),9920004,1,
              'ABSTAIN','UNKNOWN_MODEL_CLUB_ID');
    raise exception 'stale window admitted';
  exception when raise_exception then
    if sqlerrm<>'M4 window observation is stale or no longer prospective' then raise; end if;
  end;
  begin
    update ff_private.ff_m4_window_forecasts set window_end=test_start+2 where id=first_id;
    raise exception 'window mutation accepted';
  exception when raise_exception then
    if sqlerrm='window mutation accepted' then raise; end if;
  end;
  begin
    delete from ff_private.ff_m4_window_forecasts where id=second_id;
    raise exception 'window deletion accepted';
  exception when raise_exception then
    if sqlerrm='window deletion accepted' then raise; end if;
  end;
end;
$window$;
rollback;
