-- Five individually corroborated facts excluded by the primary 2026/27 sources.
-- Dated evidence, not a fresh provider observation or official settlement.
create table ff_private.ff_current_rpl_catalog_supplements (
  season text not null default '2026/27' check (season='2026/27'),
  round_number integer not null check (round_number between 1 and 30),
  home text not null,
  away text not null,
  window_start date not null,
  window_end date not null,
  home_goals integer,
  away_goals integer,
  reviewed_on date not null check (reviewed_on>=date '2026-07-01' and reviewed_on<date '2027-07-01'),
  source_a text not null check (source_a like 'https://%'),
  source_b text not null check (source_b like 'https://%' and source_b<>source_a),
  publication_allowed boolean not null default false check (not publication_allowed),
  holdout_2025_26_read boolean not null default false check (not holdout_2025_26_read),
  primary key (season,home,away),
  check (home<>away and home in
    ('akhmat','akron','baltika','cska','dynamo_makhachkala','dynamo_moscow','fakel',
     'krasnodar','krylya','lokomotiv','orenburg','rodina','rostov','rubin','spartak','zenit')
    and away in
    ('akhmat','akron','baltika','cska','dynamo_makhachkala','dynamo_moscow','fakel',
     'krasnodar','krylya','lokomotiv','orenburg','rodina','rostov','rubin','spartak','zenit')),
  check (window_start>=date '2026-07-01' and window_end<date '2027-07-01'
    and window_end-window_start between 0 and 14),
  check ((home_goals is null and away_goals is null and window_end>=reviewed_on)
    or (home_goals is not null and away_goals is not null
      and home_goals between 0 and 20 and away_goals between 0 and 20
      and window_start=window_end and window_end<=reviewed_on))
);

insert into ff_private.ff_current_rpl_catalog_supplements
  (round_number,home,away,window_start,window_end,home_goals,away_goals,
   reviewed_on,source_a,source_b)
values
  (3,'cska','rostov','2026-08-08','2026-08-08',0,0,'2026-12-10',
   'https://pfc-cska.com/ru/matchi/kalendar-matchej/32245/',
   'https://www.championat.com/football/_russiapl/tournament/7096/match/1318590/'),
  (18,'rostov','cska','2027-02-26','2027-03-01',null,null,'2026-12-10',
   'https://pfc-cska.com/ru/matchi/kalendar-matchej/',
   'https://www.championat.com/football/_russiapl/tournament/7096/calendar/'),
  (24,'zenit','krylya','2027-04-16','2027-04-19',null,null,'2026-12-10',
   'https://pfcks.ru/news/novosti_4792.html?type=1',
   'https://www.championat.com/football/_russiapl/tournament/7096/calendar/'),
  (24,'akron','krasnodar','2027-04-16','2027-04-19',null,null,'2026-12-10',
   'https://fcakron.ru/news/2448',
   'https://www.championat.com/football/_russiapl/tournament/7096/calendar/'),
  (26,'zenit','krasnodar','2027-04-30','2027-05-03',null,null,'2026-12-10',
   'https://www.sport-express.ru/football/rfpl/news/rpl-sezon-2026-2027-polnyy-kalendar-chempionata-rossii-2435415/',
   'https://www.championat.com/football/_russiapl/tournament/7096/calendar/');

alter table ff_private.ff_current_rpl_catalog_supplements enable row level security;
alter table ff_private.ff_current_rpl_catalog_supplements force row level security;
revoke all on ff_private.ff_current_rpl_catalog_supplements
  from public,anon,authenticated,service_role;

create trigger ff_current_rpl_supplements_immutable
  before update or delete on ff_private.ff_current_rpl_catalog_supplements
  for each row execute function ff_private.ff_reject_ingest_mutation();
create trigger ff_current_rpl_supplements_no_truncate
  before truncate on ff_private.ff_current_rpl_catalog_supplements
  for each statement execute function ff_private.ff_reject_ingest_mutation();

-- Input is the validated primary snapshot. Output remains separate, with
-- original evidence and its review date, never a modified source observation.
create function ff_private.ff_current_rpl_catalog_supplement_projection(
  p_primary jsonb,p_read_day date)
returns jsonb language sql stable security invoker set search_path='' as $supplements$
select coalesce(jsonb_agg(jsonb_build_object(
  'fact',jsonb_build_object('round_number',s.round_number,'home',s.home,'away',s.away,
    'window_start',s.window_start,'window_end',s.window_end,
    'home_goals',s.home_goals,'away_goals',s.away_goals),
  'reviewed_on',s.reviewed_on,'source_a',s.source_a,'source_b',s.source_b)
  order by s.round_number,s.home,s.away),'[]'::jsonb)
from ff_private.ff_current_rpl_catalog_supplements s
where s.season='2026/27' and not (s.publication_allowed or s.holdout_2025_26_read)
  and jsonb_typeof(p_primary)='array'
  and p_read_day>=s.reviewed_on and p_read_day<date '2027-07-01'
  and (s.home_goals is not null or s.window_end>=p_read_day)
  and not exists (
    select 1 from jsonb_array_elements(p_primary) p(f)
    where (p.f->>'home'=s.home and p.f->>'away'=s.away)
      or ((p.f->>'round_number')::integer=s.round_number
        and (p.f->>'home' in (s.home,s.away) or p.f->>'away' in (s.home,s.away)))
  );
$supplements$;
revoke all on function ff_private.ff_current_rpl_catalog_supplement_projection(jsonb,date)
  from public,anon,authenticated,service_role;
