// Only the fixed, current-season read contract crosses this boundary.
// No database credentials, tokens, provider IDs or arbitrary JSON are returned.
export const CLUBS: Readonly<Record<string, string>> = Object.freeze({
  rostov:'Ростов', krylya:'Крылья Советов', orenburg:'Оренбург', baltika:'Балтика',
  akron:'Акрон', fakel:'Факел', rubin:'Рубин', zenit:'Зенит', cska:'ЦСКА',
  akhmat:'Ахмат', dynamo_moscow:'Динамо Москва', krasnodar:'Краснодар',
  dynamo_makhachkala:'Динамо Махачкала', spartak:'Спартак', rodina:'Родина',
  lokomotiv:'Локомотив',
});
export type Scope = {round:number; team:string};
export type Scoreline = {home:number; away:number; probability:number};
type BaseForecast = {
  fixture_key:string; round_number:number; home_club_key:string; away_club_key:string;
  zenit_match:boolean; revision:number; entry_kind:'FORECAST'|'ABSTAIN';
  abstention_reason:string|null; model_version:string;
  home_win:number|null; draw:number|null; away_win:number|null;
  expected_home:number|null; expected_away:number|null;
  derived_top_scorelines:Scoreline[]|null; derived_score_grid_tail:number|null;
  derived_over_2_5:number|null; derived_under_2_5:number|null; derived_both_teams_score:number|null;
};
export type WindowForecast = BaseForecast & {
  window_start:string; window_end:string; committed_at:string;
  agreed_scheduled_local_day:string|null; agreed_scheduled_kickoff_at:string|null;
  latest_schedule_revision:number|null; latest_result_revision:number|null;
  latest_result_state:'AGREED'|'UNRESOLVED'|'ADVERSE'|null;
  latest_result_reason:string|null; latest_reported_result_day:string|null;
  agreed_home_goals:number|null; agreed_away_goals:number|null;
  lifecycle_status:'ABSTAIN'|'ADVERSE'|'UNRESOLVED'|'PRELIMINARY_RESULT_AGREEMENT'|
    'SCHEDULE_AGREEMENT'|'DATE_AGREEMENT'|'WINDOW_ONLY';
  eligible_original_for_preliminary_evaluation:boolean;
};
export type StrictForecast = BaseForecast & {kickoff_at:string; forecast_committed_at:string};
export type Metrics = {
  scope:string; tracked_fixtures:number; forecasts:number; abstentions:number; preliminary_scored:number;
  forecast_coverage:number|null; evaluated_forecast_fraction:number|null;
  mean_log_loss:number|null; mean_brier:number|null; mean_rps:number|null;
  prior_log_loss:number|null; prior_brier:number|null; prior_rps:number|null;
  log_loss_delta:number|null; brier_delta:number|null; rps_delta:number|null;
};
export type WindowMetrics = Metrics & {
  not_scored:number; pending:number; adverse:number; unresolved:number;
  latest_result_observation:string|null;
};
export type StrictMetrics = Metrics & {excluded_forecasts:number; latest_recorded_at:string};
export type Schedule = {
  fixture_key:string; revision:number; round_number:number; agreed_local_day:string;
  scheduled_kickoff_at:string|null; committed_at:string;
};
export type Result = {
  fixture_key:string; revision:number; result_day:string;
  state:'AGREED'|'UNRESOLVED'|'ADVERSE'; reason:string;
  reported_kickoff_at:string|null; home_goals:number|null; away_goals:number|null; committed_at:string;
};
export type CatalogFact = {
  round_number:number; home:string; away:string; window_start:string; window_end:string;
  home_goals:number|null; away_goals:number|null;
};
export type CatalogSupplement = {
  fact:CatalogFact; reviewed_on:string; source_a:string; source_b:string;
};
export type CurrentCatalog = {
  season:'2026/27'; observed_at:string; committed_at:string;
  agreed_finished:number; agreed_scheduled:number; excluded:number; facts:CatalogFact[];
  supplements?:CatalogSupplement[];
};
export type RoundRefresh = {
  fixture_key:string; round_number:number; check_day:string; checked_at:string; observed_at:string;
  status:'UNCHANGED_FORECAST'|'UNCHANGED_ABSTENTION'|'INPUT_OR_OUTPUT_CHANGED';
  corroborated_schedule:boolean;
};
export type ColdStartForecast = {
  fixture_key:string; round_number:number; home_unseen:boolean; away_unseen:boolean;
  home_win:number; draw:number; away_win:number; observed_at:string; committed_at:string;
  result_state:Result['state']|null; result_home_goals:number|null; result_away_goals:number|null;
  result_committed_at:string|null;
};
export type CurrentFormForecast = {
  fixture_key:string; revision:number; home_win:number; draw:number; away_win:number;
  expected_home:number; expected_away:number; source_cut_at:string; committed_at:string;
};
export type ColdStartMetrics = {
  scope:'ALL_COLD_START'; classification:'PRIVATE_PROSPECTIVE_COLD_START';
  potential_targets:number; captured:number; not_captured:number; scored:number; not_scored:number;
  pending:number; adverse:number; unresolved:number; corrected:number; capture_fraction:number|null;
  cold_ll:number|null; league_ll:number|null; uniform_ll:number|null;
  cold_brier:number|null; league_brier:number|null; uniform_brier:number|null;
  cold_rps:number|null; league_rps:number|null; uniform_rps:number|null;
  league_ll_gain:number|null; league_gain_approx_halfwidth:number|null;
  uniform_ll_gain:number|null; uniform_gain_approx_halfwidth:number|null;
  publication_allowed:false; actual_kickoff_attested:false; played_final_attested:false;
};
export type CurrentFormMetric = {
  stage:'FIRST'|'LATEST'|'LATEST_VS_FIRST'; scope:'ALL_CURRENT_FORM';
  potential_targets:number; captured:number; scored:number; not_captured:number;
  pending:number; adverse:number; unresolved:number; corrected:number;
  baseline_ll:number|null; challenger_ll:number|null; paired_ll_gain:number|null;
  paired_gain_approx_95pct_halfwidth:number|null; baseline_brier:number|null;
  challenger_brier:number|null; baseline_rps:number|null; challenger_rps:number|null;
  publication_allowed:false; played_final_attested:false;
};
export type CalendarContextCoverage = {
  stage:'ALL_RECHECKS'|'FIRST_RECHECK'|'LATEST_RECHECK';
  rechecks:number; distinct_fixtures:number; captured:number; not_captured:number;
  known_home:number; known_away:number; both_known:number; one_known:number; neither_known:number;
  publication_allowed:false;
};
export type Snapshot = {
  version:1; read_at:string; window_forecasts:WindowForecast[]; strict_forecasts:StrictForecast[];
  window_metrics:WindowMetrics[]; strict_metrics:StrictMetrics[]; schedules:Schedule[]; results:Result[];
  current_catalog?:CurrentCatalog|null;
  round_refreshes?:RoundRefresh[];
  cold_start_forecasts?:ColdStartForecast[];
  cold_start_metrics?:ColdStartMetrics;
  current_form_forecasts?:CurrentFormForecast[];
  current_form_metrics?:CurrentFormMetric[];
  rpl_rest_coverage?:CalendarContextCoverage[];
};

type Row=Record<string,unknown>;
const obj=(x:unknown):x is Row => typeof x==='object' && x!==null && !Array.isArray(x);
const keys=(x:Row, names:string) => {
  const expected=names.split(' ');
  return Object.keys(x).length===expected.length && expected.every(k=>Object.hasOwn(x,k));
};
const str=(x:unknown):x is string => typeof x==='string' && x.length>0 && x.length<=200;
const slug=(x:unknown):x is string => typeof x==='string' && Object.hasOwn(CLUBS,x);
const num=(x:unknown, lo:number, hi:number):x is number =>
  typeof x==='number' && Number.isFinite(x) && x>=lo && x<=hi;
const int=(x:unknown,lo:number,hi:number):x is number => num(x,lo,hi) && Number.isInteger(x);
const near=(x:number,y:number) => Math.abs(x-y)<1e-8;
const day=(x:unknown):x is string => typeof x==='string' && /^\d{4}-\d{2}-\d{2}$/.test(x)
  && Number.isFinite(Date.parse(x)) && new Date(x).toISOString().slice(0,10)===x;
const instant=(x:unknown):x is string => typeof x==='string'
  && /^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d+)?(?:Z|[+-]\d{2}:\d{2})$/.test(x)
  && Number.isFinite(Date.parse(x));
const nullable=(x:unknown, check:(v:unknown)=>boolean) => x===null || check(x);
const revision=(x:unknown) => int(x,1,100);
const round=(x:unknown) => int(x,15,30);
const state=(x:unknown) => x==='AGREED'||x==='UNRESOLVED'||x==='ADVERSE';
const goals=(x:unknown) => int(x,0,30);
const fixture=(x:unknown) => typeof x==='string' && /^rpl-2026-27-[a-z0-9_-]{1,94}$/.test(x);
const baseKeys='fixture_key round_number home_club_key away_club_key zenit_match revision entry_kind abstention_reason model_version home_win draw away_win expected_home expected_away derived_top_scorelines derived_score_grid_tail derived_over_2_5 derived_under_2_5 derived_both_teams_score';
const numberFields=['home_win','draw','away_win','expected_home','expected_away','derived_top_scorelines','derived_score_grid_tail','derived_over_2_5','derived_under_2_5','derived_both_teams_score'];

function forecast(x:Row):boolean {
  if(!fixture(x.fixture_key)||!round(x.round_number)||!slug(x.home_club_key)||!slug(x.away_club_key)
    ||x.home_club_key===x.away_club_key||x.zenit_match!==(x.home_club_key==='zenit'||x.away_club_key==='zenit')
    ||!revision(x.revision)||x.model_version!=='m4-team-poisson-shrink12-shadow-v1') return false;
  if(x.entry_kind==='ABSTAIN') return str(x.abstention_reason)&&numberFields.every(k=>x[k]===null);
  if(x.entry_kind!=='FORECAST'||x.abstention_reason!==null) return false;
  if(!num(x.home_win,0,1)||!num(x.draw,0,1)||!num(x.away_win,0,1)
    ||!near(x.home_win+x.draw+x.away_win,1)||!num(x.expected_home,.05,6)||!num(x.expected_away,.05,6)
    ||!num(x.derived_score_grid_tail,0,1)||!num(x.derived_over_2_5,0,1)
    ||!num(x.derived_under_2_5,0,1)||!near(x.derived_over_2_5+x.derived_under_2_5,1)
    ||!num(x.derived_both_teams_score,0,1)||!Array.isArray(x.derived_top_scorelines)
    ||x.derived_top_scorelines.length!==3) return false;
  return x.derived_top_scorelines.every(s=>obj(s)&&keys(s,'home away probability')
    &&int(s.home,0,8)&&int(s.away,0,8)&&num(s.probability,0,1));
}
function windowRow(x:unknown):boolean {
  if(!obj(x)||!keys(x,baseKeys+' window_start window_end committed_at agreed_scheduled_local_day agreed_scheduled_kickoff_at latest_schedule_revision latest_result_revision latest_result_state latest_result_reason latest_reported_result_day agreed_home_goals agreed_away_goals lifecycle_status eligible_original_for_preliminary_evaluation')
    ||!forecast(x)||!day(x.window_start)||!day(x.window_end)||x.window_start>x.window_end
    ||!instant(x.committed_at)||!nullable(x.agreed_scheduled_local_day,day)
    ||!nullable(x.agreed_scheduled_kickoff_at,instant)||!nullable(x.latest_schedule_revision,revision)
    ||!nullable(x.latest_result_revision,revision)||!nullable(x.latest_result_state,state)
    ||!nullable(x.latest_result_reason,str)||!nullable(x.latest_reported_result_day,day)
    ||!nullable(x.agreed_home_goals,goals)||!nullable(x.agreed_away_goals,goals)
    ||typeof x.eligible_original_for_preliminary_evaluation!=='boolean') return false;
  if(x.latest_result_state==='AGREED' ? (!goals(x.agreed_home_goals)||!goals(x.agreed_away_goals))
    : (x.agreed_home_goals!==null||x.agreed_away_goals!==null)) return false;
  const expected=x.entry_kind==='ABSTAIN'?'ABSTAIN':x.latest_result_state==='ADVERSE'?'ADVERSE':
    x.latest_result_state==='UNRESOLVED'?'UNRESOLVED':x.latest_result_state==='AGREED'?'PRELIMINARY_RESULT_AGREEMENT':
    x.agreed_scheduled_kickoff_at!==null?'SCHEDULE_AGREEMENT':x.latest_schedule_revision!==null?'DATE_AGREEMENT':'WINDOW_ONLY';
  return x.lifecycle_status===expected&&(!x.eligible_original_for_preliminary_evaluation||
    (x.revision===1&&x.entry_kind==='FORECAST'&&x.latest_result_state==='AGREED'));
}
function strictRow(x:unknown):boolean {
  return obj(x)&&keys(x,baseKeys+' kickoff_at forecast_committed_at')&&forecast(x)
    &&instant(x.kickoff_at)&&instant(x.forecast_committed_at);
}
const metricKeys='scope tracked_fixtures forecasts abstentions preliminary_scored forecast_coverage evaluated_forecast_fraction mean_log_loss mean_brier mean_rps prior_log_loss prior_brier prior_rps log_loss_delta brier_delta rps_delta';
function metric(x:Row):boolean {
  if(!str(x.scope)||!int(x.tracked_fixtures,0,24000)||!int(x.forecasts,0,x.tracked_fixtures)
    ||!int(x.abstentions,0,x.tracked_fixtures)||x.forecasts+x.abstentions!==x.tracked_fixtures
    ||!int(x.preliminary_scored,0,x.forecasts)) return false;
  if(x.tracked_fixtures===0 ? x.forecast_coverage!==null :
    !num(x.forecast_coverage,0,1)||!near(x.forecast_coverage,x.forecasts/x.tracked_fixtures)) return false;
  if(x.forecasts===0 ? x.evaluated_forecast_fraction!==null :
    !num(x.evaluated_forecast_fraction,0,1)||!near(x.evaluated_forecast_fraction,x.preliminary_scored/x.forecasts)) return false;
  return ['log_loss','brier','rps'].every(k=>{
    const a=x['mean_'+k], b=x['prior_'+k], d=x[k+'_delta'];
    return x.preliminary_scored===0 ? a===null&&b===null&&d===null :
      num(a,0,35)&&num(b,0,35)&&num(d,-35,35)&&near(a-b,d);
  });
}
function windowMetric(x:unknown):boolean {
  return obj(x)&&keys(x,metricKeys+' not_scored pending adverse unresolved latest_result_observation')
    &&metric(x)&&int(x.forecasts,0,24000)&&int(x.preliminary_scored,0,x.forecasts)
    &&x.not_scored===x.forecasts-x.preliminary_scored
    &&int(x.pending,0,x.forecasts)&&int(x.adverse,0,x.forecasts)&&int(x.unresolved,0,x.forecasts)
    &&nullable(x.latest_result_observation,instant);
}
function strictMetric(x:unknown):boolean {
  return obj(x)&&keys(x,metricKeys+' excluded_forecasts latest_recorded_at')&&metric(x)
    &&int(x.forecasts,0,24000)&&int(x.preliminary_scored,0,x.forecasts)
    &&x.excluded_forecasts===x.forecasts-x.preliminary_scored&&instant(x.latest_recorded_at);
}
function schedule(x:unknown):boolean {
  return obj(x)&&keys(x,'fixture_key revision round_number agreed_local_day scheduled_kickoff_at committed_at')
    &&fixture(x.fixture_key)&&revision(x.revision)&&round(x.round_number)&&day(x.agreed_local_day)
    &&nullable(x.scheduled_kickoff_at,instant)&&instant(x.committed_at);
}
function result(x:unknown):boolean {
  return obj(x)&&keys(x,'fixture_key revision result_day state reason reported_kickoff_at home_goals away_goals committed_at')
    &&fixture(x.fixture_key)&&revision(x.revision)&&day(x.result_day)&&state(x.state)&&str(x.reason)
    &&instant(x.committed_at)&&(x.state==='AGREED'
      ? instant(x.reported_kickoff_at)&&goals(x.home_goals)&&goals(x.away_goals)
      : x.reported_kickoff_at===null&&x.home_goals===null&&x.away_goals===null);
}
const rows=(x:unknown,check:(row:unknown)=>boolean,max=1001) =>
  Array.isArray(x)&&x.length<=max&&x.every(check);
function moscowDay(value:string):string {
  return new Date(Date.parse(value)+3*60*60*1000).toISOString().slice(0,10);
}
function catalogFact(f:unknown,observed:string):f is CatalogFact {
  if(!obj(f)||!keys(f,'round_number home away window_start window_end home_goals away_goals')
    ||!int(f.round_number,1,30)||!slug(f.home)||!slug(f.away)||f.home===f.away
    ||!day(f.window_start)||!day(f.window_end)||f.window_start<'2026-07-01'
    ||f.window_end>='2027-07-01'||f.window_start>f.window_end
    ||Date.parse(f.window_end)-Date.parse(f.window_start)>14*86400000)return false;
  return f.home_goals===null&&f.away_goals===null ? f.window_end>=observed :
    int(f.home_goals,0,20)&&int(f.away_goals,0,20)&&f.window_start===f.window_end
    &&f.window_end<=observed;
}
const supplementHosts=new Set(['pfc-cska.com','www.championat.com','pfcks.ru',
  'fcakron.ru','www.sport-express.ru']);
function evidenceUrl(value:unknown):value is string {
  if(typeof value!=='string'||value.length>512)return false;
  try {
    const url=new URL(value);
    return url.protocol==='https:'&&supplementHosts.has(url.hostname)
      &&!url.username&&!url.password&&!url.port;
  }catch{return false;}
}
function catalog(value:unknown,readAt:string):boolean {
  if(value===null)return true;
  if(!obj(value)||!keys(value,'season observed_at committed_at agreed_finished agreed_scheduled excluded facts'
    +(Object.hasOwn(value,'supplements')?' supplements':''))
    ||value.season!=='2026/27'||!instant(value.observed_at)||!instant(value.committed_at)
    ||Date.parse(value.observed_at)>Date.parse(value.committed_at)
    ||Date.parse(value.committed_at)>Date.parse(readAt)
    ||Date.parse(value.committed_at)-Date.parse(value.observed_at)>7200000
    ||!int(value.agreed_finished,0,240)||!int(value.agreed_scheduled,0,240)
    ||!int(value.excluded,0,239)||value.agreed_finished+value.agreed_scheduled+value.excluded!==240
    ||!Array.isArray(value.facts)||value.facts.length!==value.agreed_finished+value.agreed_scheduled)return false;
  const observed=moscowDay(value.observed_at);
  if(observed<'2026-07-01'||observed>='2027-07-01')return false;
  const pairs=new Set<string>(),roundClubs=new Set<string>();
  const unique=(f:CatalogFact)=>{
    const pair=f.home+':'+f.away;
    const home=f.round_number+':'+f.home,away=f.round_number+':'+f.away;
    if(pairs.has(pair)||roundClubs.has(home)||roundClubs.has(away))return false;
    pairs.add(pair);roundClubs.add(home);roundClubs.add(away);
    return true;
  };
  let finished=0;
  for(const f of value.facts){
    if(!catalogFact(f,observed)||!unique(f))return false;
    if(f.home_goals!==null)finished++;
  }
  if(finished!==value.agreed_finished)return false;
  if(!Object.hasOwn(value,'supplements'))return true;
  if(!Array.isArray(value.supplements)||value.supplements.length>Math.min(value.excluded,5))return false;
  const readDay=moscowDay(readAt);
  for(const s of value.supplements){
    if(!obj(s)||!keys(s,'fact reviewed_on source_a source_b')||!day(s.reviewed_on)
      ||s.reviewed_on<'2026-07-01'||s.reviewed_on>readDay||readDay>='2027-07-01'
      ||!evidenceUrl(s.source_a)||!evidenceUrl(s.source_b)
      ||new URL(s.source_a).hostname===new URL(s.source_b).hostname
      ||!catalogFact(s.fact,s.reviewed_on)
      ||(s.fact.home_goals===null&&s.fact.window_end<readDay)||!unique(s.fact))return false;
  }
  return true;
}
function refreshHistory(value:unknown,readAt:string,forecasts:unknown):boolean {
  if(!Array.isArray(value)||value.length>1001||!Array.isArray(forecasts))return false;
  const originals=new Map<string,WindowForecast>();
  for(const f of forecasts as WindowForecast[]){
    if(f.revision!==1)continue;
    if(originals.has(f.fixture_key))return false;
    originals.set(f.fixture_key,f);
  }
  const seen=new Set<string>();
  for(const x of value){
    if(!obj(x)||!keys(x,'fixture_key round_number check_day checked_at observed_at status corroborated_schedule')
      ||!fixture(x.fixture_key)||!int(x.round_number,18,30)||!day(x.check_day)
      ||!instant(x.checked_at)||!instant(x.observed_at)||moscowDay(x.checked_at)!==x.check_day
      ||moscowDay(x.observed_at)!==x.check_day||Date.parse(x.observed_at)>Date.parse(x.checked_at)
      ||Date.parse(x.checked_at)-Date.parse(x.observed_at)>7200000
      ||Date.parse(x.checked_at)>Date.parse(readAt)||typeof x.corroborated_schedule!=='boolean'
      ||typeof x.status!=='string'
      ||!['UNCHANGED_FORECAST','UNCHANGED_ABSTENTION','INPUT_OR_OUTPUT_CHANGED'].includes(x.status)
      ||typeof x.fixture_key!=='string')return false;
    const f=originals.get(x.fixture_key),key=x.fixture_key+':'+x.check_day;
    if(!f||seen.has(key)||Date.parse(x.checked_at)<Date.parse(f.committed_at)
      ||(x.status==='UNCHANGED_FORECAST'&&f.entry_kind!=='FORECAST')
      ||(x.status==='UNCHANGED_ABSTENTION'&&f.entry_kind!=='ABSTAIN'))return false;
    seen.add(key);
  }
  return true;
}
export function roundRefreshLabel(status:RoundRefresh['status']):string {
  return status==='UNCHANGED_FORECAST'?'Вероятности не изменились':
    status==='UNCHANGED_ABSTENTION'?'Причина воздержания не изменилась':
    'Входные данные или решение изменились; новый прогноз не сохранён';
}
function coldStartHistory(value:unknown,readAt:string,forecasts:unknown):boolean {
  if(!Array.isArray(value)||value.length>104||!Array.isArray(forecasts))return false;
  const originals=new Map<string,WindowForecast>();
  for(const f of forecasts as WindowForecast[]){
    if(f.revision!==1)continue;
    if(originals.has(f.fixture_key))return false;
    originals.set(f.fixture_key,f);
  }
  const seen=new Set<string>();
  for(const x of value){
    if(!obj(x)||!keys(x,'fixture_key round_number home_unseen away_unseen home_win draw away_win observed_at committed_at result_state result_home_goals result_away_goals result_committed_at')
      ||!fixture(x.fixture_key)||typeof x.fixture_key!=='string'||!int(x.round_number,18,30)
      ||typeof x.home_unseen!=='boolean'||typeof x.away_unseen!=='boolean'||!(x.home_unseen||x.away_unseen)
      ||!num(x.home_win,Number.MIN_VALUE,1)||!num(x.draw,Number.MIN_VALUE,1)||!num(x.away_win,Number.MIN_VALUE,1)
      ||!near(x.home_win+x.draw+x.away_win,1)||!instant(x.observed_at)||!instant(x.committed_at)
      ||Date.parse(x.observed_at)>Date.parse(x.committed_at)
      ||Date.parse(x.committed_at)-Date.parse(x.observed_at)>7200000
      ||Date.parse(x.committed_at)>Date.parse(readAt)
      ||!nullable(x.result_state,state)||!nullable(x.result_committed_at,instant))return false;
    const f=originals.get(x.fixture_key);
    if(!f||seen.has(x.fixture_key)||f.entry_kind!=='ABSTAIN'||f.abstention_reason!=='UNKNOWN_MODEL_CLUB_ID'
      ||f.round_number!==x.round_number||Date.parse(x.committed_at)<Date.parse(f.committed_at)
      ||Date.parse(x.committed_at)+900000>Date.parse(f.window_start+'T00:00:00+03:00'))return false;
    if(x.result_state==='AGREED'?!goals(x.result_home_goals)||!goals(x.result_away_goals):
      x.result_home_goals!==null||x.result_away_goals!==null)return false;
    if(x.result_state===null?x.result_committed_at!==null:
      x.result_committed_at===null||Date.parse(x.result_committed_at as string)<Date.parse(x.committed_at)
        ||Date.parse(x.result_committed_at as string)>Date.parse(readAt))return false;
    seen.add(x.fixture_key);
  }
  return true;
}
function currentFormHistory(value:unknown,readAt:string,forecasts:unknown):boolean {
  if(!Array.isArray(value)||value.length>1001||!Array.isArray(forecasts))return false;
  const originals=new Map<string,WindowForecast>();
  for(const f of forecasts as WindowForecast[]){
    if(f.revision!==1)continue;
    if(originals.has(f.fixture_key))return false;
    originals.set(f.fixture_key,f);
  }
  const seen=new Set<string>();
  const newest=new Map<string,CurrentFormForecast>();
  for(const x of value){
    if(!obj(x)||!keys(x,'fixture_key revision home_win draw away_win expected_home expected_away source_cut_at committed_at')
      ||!fixture(x.fixture_key)||typeof x.fixture_key!=='string'||!int(x.revision,1,240)
      ||!num(x.home_win,Number.MIN_VALUE,1)||!num(x.draw,Number.MIN_VALUE,1)||!num(x.away_win,Number.MIN_VALUE,1)
      ||!near(x.home_win+x.draw+x.away_win,1)||!num(x.expected_home,.05,6)||!num(x.expected_away,.05,6)
      ||!instant(x.source_cut_at)||!instant(x.committed_at)
      ||Date.parse(x.source_cut_at)>Date.parse(x.committed_at)||Date.parse(x.committed_at)>Date.parse(readAt))return false;
    const f=originals.get(x.fixture_key),key=x.fixture_key+':'+x.revision;
    if(!f||f.entry_kind!=='FORECAST'||seen.has(key)
      ||Date.parse(x.source_cut_at)<Date.parse(f.committed_at))return false;
    const later=newest.get(x.fixture_key);
    if(later&&(later.revision!==x.revision+1
      ||Date.parse(later.source_cut_at)<Date.parse(x.committed_at)))return false;
    seen.add(key);
    newest.set(x.fixture_key,x as CurrentFormForecast);
  }
  return value.length===1001||[...newest.values()].every(x=>x.revision===1);
}
function coldStartMetrics(x:unknown):boolean {
  if(!obj(x)||!keys(x,'scope classification potential_targets captured not_captured scored not_scored pending adverse unresolved corrected capture_fraction cold_ll league_ll uniform_ll cold_brier league_brier uniform_brier cold_rps league_rps uniform_rps league_ll_gain league_gain_approx_halfwidth uniform_ll_gain uniform_gain_approx_halfwidth publication_allowed actual_kickoff_attested played_final_attested')
    ||x.scope!=='ALL_COLD_START'||x.classification!=='PRIVATE_PROSPECTIVE_COLD_START'
    ||x.publication_allowed!==false||x.actual_kickoff_attested!==false||x.played_final_attested!==false
    ||!int(x.potential_targets,0,104)||!int(x.captured,0,x.potential_targets)
    ||x.not_captured!==x.potential_targets-x.captured||!int(x.scored,0,x.captured)
    ||x.not_scored!==x.captured-x.scored||!int(x.pending,0,x.captured)
    ||!int(x.adverse,0,x.captured)||!int(x.unresolved,0,x.captured)
    ||x.pending+x.adverse+x.unresolved+x.scored!==x.captured||!int(x.corrected,0,x.captured)
    ||(x.potential_targets===0?x.capture_fraction!==null:
      !num(x.capture_fraction,0,1)||!near(x.capture_fraction,x.captured/x.potential_targets)))return false;
  const measures=[x.cold_ll,x.league_ll,x.uniform_ll,x.cold_brier,x.league_brier,x.uniform_brier,
    x.cold_rps,x.league_rps,x.uniform_rps,x.league_ll_gain,x.uniform_ll_gain,
    x.league_gain_approx_halfwidth,x.uniform_gain_approx_halfwidth];
  if(x.scored===0)return measures.every(v=>v===null);
  return num(x.cold_ll,0,35)&&num(x.league_ll,0,35)&&num(x.uniform_ll,0,35)
    &&near(x.uniform_ll,Math.log(3))&&num(x.cold_brier,0,2)&&num(x.league_brier,0,2)
    &&num(x.uniform_brier,0,2)&&near(x.uniform_brier,2/3)
    &&num(x.cold_rps,0,2)&&num(x.league_rps,0,2)&&num(x.uniform_rps,0,2)
    &&x.uniform_rps>=2/9-1e-8&&x.uniform_rps<=5/9+1e-8
    &&num(x.league_ll_gain,-35,35)&&near(x.league_ll_gain,x.league_ll-x.cold_ll)
    &&num(x.uniform_ll_gain,-35,35)&&near(x.uniform_ll_gain,x.uniform_ll-x.cold_ll)
    &&(x.scored===1?x.league_gain_approx_halfwidth===null&&x.uniform_gain_approx_halfwidth===null:
      num(x.league_gain_approx_halfwidth,0,100)&&num(x.uniform_gain_approx_halfwidth,0,100));
}
function currentFormMetrics(value:unknown):boolean {
  if(!Array.isArray(value)||![0,2,3].includes(value.length))return false;
  const seen=new Map<string,CurrentFormMetric>();
  for(const x of value){
    if(!obj(x)||!keys(x,'stage scope potential_targets captured scored not_captured pending adverse unresolved corrected baseline_ll challenger_ll paired_ll_gain paired_gain_approx_95pct_halfwidth baseline_brier challenger_brier baseline_rps challenger_rps publication_allowed played_final_attested')
      ||(x.stage!=='FIRST'&&x.stage!=='LATEST'&&x.stage!=='LATEST_VS_FIRST')||seen.has(x.stage)||x.scope!=='ALL_CURRENT_FORM'
      ||x.publication_allowed!==false||x.played_final_attested!==false
      ||!int(x.potential_targets,0,104)||!int(x.captured,0,x.potential_targets)
      ||!int(x.scored,0,x.captured)||x.not_captured!==x.potential_targets-x.captured
      ||!int(x.pending,0,x.captured)||!int(x.adverse,0,x.captured)||!int(x.unresolved,0,x.captured)
      ||x.pending+x.adverse+x.unresolved+x.scored!==x.captured||!int(x.corrected,0,x.captured))return false;
    if(x.scored===0){
      if([x.baseline_ll,x.challenger_ll,x.paired_ll_gain,x.paired_gain_approx_95pct_halfwidth,
        x.baseline_brier,x.challenger_brier,x.baseline_rps,x.challenger_rps].some(v=>v!==null))return false;
    }else{
      if(!num(x.baseline_ll,0,35)||!num(x.challenger_ll,0,35)||!num(x.paired_ll_gain,-35,35)
        ||!near(x.paired_ll_gain,x.baseline_ll-x.challenger_ll)
        ||!num(x.baseline_brier,0,2)||!num(x.challenger_brier,0,2)
        ||!num(x.baseline_rps,0,2)||!num(x.challenger_rps,0,2)
        ||(x.scored===1?x.paired_gain_approx_95pct_halfwidth!==null:
          !num(x.paired_gain_approx_95pct_halfwidth,0,100)))return false;
    }
    seen.set(x.stage,x as CurrentFormMetric);
  }
  if(value.length===0)return true;
  const first=seen.get('FIRST'),latest=seen.get('LATEST'),paired=seen.get('LATEST_VS_FIRST');
  if(!first||!latest||first.potential_targets!==latest.potential_targets
    ||(value.length===3)!==Boolean(paired))return false;
  return !paired||(paired.potential_targets===first.potential_targets
    &&paired.captured<=Math.min(first.captured,latest.captured)
    &&paired.scored<=Math.min(first.scored,latest.scored));
}
function calendarContextCoverage(value:unknown):boolean {
  if(!Array.isArray(value)||value.length!==3)return false;
  const seen=new Map<string,CalendarContextCoverage>();
  for(const x of value){
    if(!obj(x)||!keys(x,'stage rechecks distinct_fixtures captured not_captured known_home known_away both_known one_known neither_known publication_allowed')
      ||(x.stage!=='ALL_RECHECKS'&&x.stage!=='FIRST_RECHECK'&&x.stage!=='LATEST_RECHECK')||seen.has(x.stage)
      ||x.publication_allowed!==false||!int(x.rechecks,0,50000)
      ||!int(x.distinct_fixtures,0,Math.min(104,x.rechecks))||!int(x.captured,0,x.rechecks)
      ||x.not_captured!==x.rechecks-x.captured
      ||!int(x.known_home,0,x.captured)||!int(x.known_away,0,x.captured)
      ||!int(x.both_known,0,Math.min(x.known_home,x.known_away))
      ||!int(x.one_known,0,x.captured)||!int(x.neither_known,0,x.captured)
      ||x.both_known+x.one_known+x.neither_known!==x.captured
      ||x.known_home+x.known_away!==2*x.both_known+x.one_known
      ||(x.rechecks>0&&x.distinct_fixtures===0)
      ||(x.stage!=='ALL_RECHECKS'&&x.rechecks!==x.distinct_fixtures))return false;
    seen.set(x.stage,x as CalendarContextCoverage);
  }
  const all=seen.get('ALL_RECHECKS')!;
  return ['FIRST_RECHECK','LATEST_RECHECK'].every(stage=>{
    const row=seen.get(stage)!;
    return row.distinct_fixtures===all.distinct_fixtures
      &&row.captured<=all.captured&&row.not_captured<=all.not_captured
      &&row.known_home<=all.known_home&&row.known_away<=all.known_away
      &&row.both_known<=all.both_known&&row.one_known<=all.one_known
      &&row.neither_known<=all.neither_known;
  });
}
export function parseOwnerSnapshot(value:unknown):Snapshot|null {
  if(!obj(value)||!keys(value,'version read_at window_forecasts strict_forecasts window_metrics strict_metrics schedules results'+(Object.hasOwn(value,'current_catalog')?' current_catalog':'')+(Object.hasOwn(value,'round_refreshes')?' round_refreshes':'')+(Object.hasOwn(value,'cold_start_forecasts')?' cold_start_forecasts':'')+(Object.hasOwn(value,'cold_start_metrics')?' cold_start_metrics':'')+(Object.hasOwn(value,'current_form_forecasts')?' current_form_forecasts':'')+(Object.hasOwn(value,'current_form_metrics')?' current_form_metrics':'')+(Object.hasOwn(value,'rpl_rest_coverage')?' rpl_rest_coverage':''))
    ||value.version!==1||!instant(value.read_at)
    ||!rows(value.window_forecasts,windowRow)||!rows(value.strict_forecasts,strictRow)
    ||!rows(value.window_metrics,windowMetric,32)||!rows(value.strict_metrics,strictMetric,32)
    ||!rows(value.schedules,schedule)||!rows(value.results,result)
    ||(Object.hasOwn(value,'current_catalog')&&!catalog(value.current_catalog,value.read_at))
    ||(Object.hasOwn(value,'round_refreshes')&&!refreshHistory(value.round_refreshes,value.read_at,value.window_forecasts))
    ||(Object.hasOwn(value,'cold_start_forecasts')&&!coldStartHistory(value.cold_start_forecasts,value.read_at,value.window_forecasts))
    ||(Object.hasOwn(value,'cold_start_metrics')&&!coldStartMetrics(value.cold_start_metrics))
    ||(Object.hasOwn(value,'current_form_forecasts')&&!currentFormHistory(value.current_form_forecasts,value.read_at,value.window_forecasts))
    ||(Object.hasOwn(value,'current_form_metrics')&&!currentFormMetrics(value.current_form_metrics))
    ||(Object.hasOwn(value,'rpl_rest_coverage')&&!calendarContextCoverage(value.rpl_rest_coverage))) return null;
  return value as unknown as Snapshot;
}

type LatestEvidence<T> =
  | {state:'RECORDED';row:T}
  | {state:'NOT_RECORDED'|'UNAVAILABLE'|'INCOMPLETE'};

export type MatchUpdateEvidence = {
  refresh:LatestEvidence<RoundRefresh>;
  form:LatestEvidence<CurrentFormForecast>|{state:'NOT_APPLICABLE'};
};

function latestEvidence<T extends {fixture_key:string}>(
  rows:readonly T[]|undefined,fixtureKey:string,isLater:(a:T,b:T)=>boolean,
):LatestEvidence<T> {
  if(rows===undefined)return {state:'UNAVAILABLE'};
  // The bounded RPC's overflow sentinel cannot prove that absent records are missing.
  // Do not label a truncated response as the complete latest per-fixture history.
  if(rows.length>1000)return {state:'INCOMPLETE'};
  let latest:T|undefined;
  for(const row of rows){
    if(row.fixture_key===fixtureKey&&(!latest||isLater(row,latest)))latest=row;
  }
  return latest?{state:'RECORDED',row:latest}:{state:'NOT_RECORDED'};
}

// Only use the parsed, owner-scoped snapshot; never infer revisions from checks.
export function matchUpdateEvidence(s:Snapshot,f:WindowForecast):MatchUpdateEvidence|null {
  if(f.revision!==1||s.window_forecasts.length>1000
    ||s.window_forecasts.filter(x=>x.fixture_key===f.fixture_key&&x.revision===1).length!==1
    ||!s.window_forecasts.includes(f))return null;
  return {
    refresh:latestEvidence(s.round_refreshes,f.fixture_key,
      (a,b)=>Date.parse(a.checked_at)>Date.parse(b.checked_at)),
    form:f.entry_kind==='FORECAST'?latestEvidence(s.current_form_forecasts,f.fixture_key,
      (a,b)=>a.revision>b.revision):{state:'NOT_APPLICABLE'},
  };
}

export function parseOwnerScope(params:Record<string,string|string[]|undefined>):Scope {
  const n=typeof params.round==='string'&&/^\d{1,2}$/.test(params.round)?Number(params.round):0;
  return {round:round(n)?n:0,team:slug(params.team)?params.team:''};
}
export function parseCatalogRound(params:Record<string,string|string[]|undefined>):number {
  const n=typeof params.catalog_round==='string'&&/^\d{1,2}$/.test(params.catalog_round)?Number(params.catalog_round):0;
  return int(n,1,30)?n:0;
}
export function catalogFactLabel(f:CatalogFact,readAt:string):string {
  if(f.home_goals!==null)return 'Согласованный результат';
  return f.window_end<moscowDay(readAt)?'Прошедшее окно · результат неизвестен':'Календарное окно · время в каталоге не указано';
}
export function catalogEntries(c:CurrentCatalog):Array<{fact:CatalogFact;evidence:CatalogSupplement|null}> {
  return [...c.facts.map(fact=>({fact,evidence:null})),
    ...(c.supplements??[]).map(evidence=>({fact:evidence.fact,evidence}))];
}
export type CatalogForecastStatus =
  | {state:'FORECAST'|'ABSTAIN';original:WindowForecast}
  | {state:'OUTSIDE_SCOPE'|'NOT_CAPTURED'|'UNAVAILABLE'|'ROUND_MISMATCH'};

export function catalogForecastStatus(fact:CatalogFact,rows:readonly WindowForecast[],scope:Scope):CatalogForecastStatus {
  // A scoped response cannot establish absence outside its filter or when truncated.
  if(fact.round_number<18||(scope.round!==0&&scope.round!==fact.round_number)
    ||(scope.team!==''&&scope.team!==fact.home&&scope.team!==fact.away))
    return {state:'OUTSIDE_SCOPE'};
  if(rows.length>1000)return {state:'UNAVAILABLE'};
  const pair=rows.filter(f=>f.home_club_key===fact.home&&f.away_club_key===fact.away);
  if(!pair.length)return {state:'NOT_CAPTURED'};
  const originals=pair.filter(f=>f.revision===1);
  if(originals.length!==1||pair.some(f=>f.fixture_key!==originals[0].fixture_key))
    return {state:'UNAVAILABLE'};
  const original=originals[0];
  if(original.round_number!==fact.round_number)return {state:'ROUND_MISMATCH'};
  return {state:original.entry_kind,original};
}

/** A separate schedule observation is not a replacement for the factual catalog. */
export function catalogScheduleLabel(fact:CatalogFact,status:CatalogForecastStatus,readAt:string):string|null {
  if(fact.home_goals!==null||!('original' in status))return null;
  const f=status.original;
  if(f.latest_schedule_revision===null||!isUpcomingWindow(f,readAt))return null;
  if(f.agreed_scheduled_kickoff_at!==null)
    return 'Согласованное плановое время: '+displayTime(f.agreed_scheduled_kickoff_at);
  if(f.agreed_scheduled_local_day!==null)
    return 'Согласованная дата: '+displayDay(f.agreed_scheduled_local_day)+' · время неизвестно';
  return null;
}

export function summarizeCatalogTeam(c:CurrentCatalog,team:string) {
  const facts=catalogEntries(c).filter(({fact:f})=>f.home===team||f.away===team);
  const played=facts.filter(({fact:f})=>f.home_goals!==null&&f.away_goals!==null);
  const results=played.map(({fact:f,evidence})=>{
    const home=f.home===team;
    const scored=(home?f.home_goals:f.away_goals)!;
    const conceded=(home?f.away_goals:f.home_goals)!;
    return {round:f.round_number,day:f.window_end,opponent:home?f.away:f.home,
      home,scored,conceded,evidence,outcome:scored>conceded?'W':scored===conceded?'D':'L'};
  }).sort((a,b)=>b.day.localeCompare(a.day)||b.round-a.round);
  const wins=results.filter(f=>f.outcome==='W').length;
  const draws=results.filter(f=>f.outcome==='D').length;
  return {tracked:facts.length,played:played.length,scheduled:facts.length-played.length,
    missing:30-facts.length,wins,draws,losses:played.length-wins-draws,points:wins*3+draws,
    goalsFor:results.reduce((n,f)=>n+f.scored,0),
    goalsAgainst:results.reduce((n,f)=>n+f.conceded,0),recent:results.slice(0,5)};
}
export function clubName(key:string):string {return Object.hasOwn(CLUBS,key)?CLUBS[key]:key;}
export function displayDay(value:string):string {
  return new Intl.DateTimeFormat('ru-RU',{timeZone:'UTC',day:'numeric',month:'short',year:'numeric'})
    .format(new Date(value+'T00:00:00Z'));
}
export function displayTime(value:string):string {
  return new Intl.DateTimeFormat('ru-RU',{timeZone:'Europe/Moscow',day:'numeric',month:'short',
    year:'numeric',hour:'2-digit',minute:'2-digit'}).format(new Date(value))+' МСК';
}
export function percent(value:number|null):string {
  return value===null?'—':new Intl.NumberFormat('ru-RU',{style:'percent',maximumFractionDigits:1}).format(value);
}
export function decimal(value:number|null,digits=3):string {
  return value===null?'—':new Intl.NumberFormat('ru-RU',{minimumFractionDigits:digits,maximumFractionDigits:digits}).format(value);
}
export function lifecycleLabel(value:string):string {
  return ({
    ABSTAIN:'Воздержание', ADVERSE:'Исключён', UNRESOLVED:'Спорный результат',
    PRELIMINARY_RESULT_AGREEMENT:'Предварительный результат',
    SCHEDULE_AGREEMENT:'Согласованное время', DATE_AGREEMENT:'Согласованная дата',
    WINDOW_ONLY:'Календарное окно', AGREED:'Предварительное совпадение источников',
  } as Record<string,string>)[value]??'Не определено';
}
export function reasonLabel(value:string|null):string {
  if(value===null)return '—';
  return ({
    UNKNOWN_MODEL_CLUB_ID:'Недостаточно данных модели о команде',
    UNKNOWN_OR_AMBIGUOUS_CLUB_ID:'Не подтверждена идентичность команды',
    CALENDAR_AMBIGUITY:'Неоднозначный календарь',
    PROVIDER_IDENTITY:'Не совпала идентичность матча',
    PROVIDER_STATUS:'Не подтверждён статус',
    PROVIDER_DISAGREEMENT:'Источники расходятся',
    CHRONOLOGY:'Не подтверждена допустимая хронология',
    EXPLICIT_ADVERSE:'Технический или иной исключённый исход',
    PROVIDER_AGREEMENT:'Совпадение источников',
  } as Record<string,string>)[value]??value;
}

export function isUpcomingWindow(f:WindowForecast,readAt:string):boolean {
  if(f.latest_result_state!==null)return false;
  const now=Date.parse(readAt);
  if(!Number.isFinite(now))return false;
  if(f.agreed_scheduled_kickoff_at!==null)
    return Date.parse(f.agreed_scheduled_kickoff_at)>now;
  const moscowDay=new Date(now+3*60*60*1000).toISOString().slice(0,10);
  return (f.agreed_scheduled_local_day??f.window_end)>=moscowDay;
}

type ExpectedTeamTotals = {
  forecasts:number; expectedPoints:number|null; expectedFor:number|null;
  expectedAgainst:number|null; meanWinProbability:number|null;
};
export type TeamForecastSummary = {
  team:string; tracked:number; forecasts:number; abstentions:number;
  upcoming:ExpectedTeamTotals & {tracked:number};
  evaluated:ExpectedTeamTotals & {actualPoints:number|null; actualFor:number|null; actualAgainst:number|null};
};

function teamForecastValues(f:WindowForecast,team:string) {
  if(f.entry_kind!=='FORECAST'||f.home_win===null||f.draw===null||f.away_win===null
    ||f.expected_home===null||f.expected_away===null)return null;
  const home=f.home_club_key===team;
  const win=home?f.home_win:f.away_win;
  return {win,points:3*win+f.draw,goalsFor:home?f.expected_home:f.expected_away,
    goalsAgainst:home?f.expected_away:f.expected_home};
}

function sumTeamExpectations(rows:readonly WindowForecast[],team:string):ExpectedTeamTotals {
  const values=rows.map(f=>teamForecastValues(f,team)).filter(v=>v!==null);
  if(!values.length)return {forecasts:0,expectedPoints:null,expectedFor:null,
    expectedAgainst:null,meanWinProbability:null};
  return {
    forecasts:values.length,
    expectedPoints:values.reduce((sum,v)=>sum+v.points,0),
    expectedFor:values.reduce((sum,v)=>sum+v.goalsFor,0),
    expectedAgainst:values.reduce((sum,v)=>sum+v.goalsAgainst,0),
    meanWinProbability:values.reduce((sum,v)=>sum+v.win,0)/values.length,
  };
}

export function summarizeTeamForecasts(rows:readonly WindowForecast[],scope:Scope,
  readAt:string):TeamForecastSummary|null {
  // Do not aggregate truncated history or count revised predictions as matches.
  if(rows.length>1000||!instant(readAt))return null;
  const team=scope.team||'zenit';
  if(!slug(team))return null;
  const selected=rows.filter(f=>(scope.round===0||f.round_number===scope.round)
    &&(f.home_club_key===team||f.away_club_key===team));
  const originals=new Map<string,WindowForecast>();
  for(const f of selected){
    if(f.revision!==1)continue;
    if(originals.has(f.fixture_key))return null;
    originals.set(f.fixture_key,f);
  }
  if(selected.some(f=>!originals.has(f.fixture_key)))return null;
  const tracked=[...originals.values()];
  const forecastCount=tracked.filter(f=>f.entry_kind==='FORECAST').length;
  const upcoming=tracked.filter(f=>isUpcomingWindow(f,readAt));
  const evaluated=tracked.filter(f=>f.entry_kind==='FORECAST'
    &&f.eligible_original_for_preliminary_evaluation&&f.latest_result_state==='AGREED'
    &&f.agreed_home_goals!==null&&f.agreed_away_goals!==null);
  let actualPoints=0,actualFor=0,actualAgainst=0;
  for(const f of evaluated){
    const home=f.home_club_key===team;
    const scored=home?f.agreed_home_goals:f.agreed_away_goals;
    const conceded=home?f.agreed_away_goals:f.agreed_home_goals;
    if(scored===null||conceded===null)return null;
    actualFor+=scored;actualAgainst+=conceded;
    actualPoints+=scored>conceded?3:scored===conceded?1:0;
  }
  return {
    team,tracked:tracked.length,forecasts:forecastCount,abstentions:tracked.length-forecastCount,
    upcoming:{tracked:upcoming.length,...sumTeamExpectations(upcoming,team)},
    evaluated:{...sumTeamExpectations(evaluated,team),
      actualPoints:evaluated.length?actualPoints:null,actualFor:evaluated.length?actualFor:null,
      actualAgainst:evaluated.length?actualAgainst:null},
  };
}

export function nearestCatalogRound(c:CurrentCatalog,readAt:string):number|null {
  if(!instant(readAt))return null;
  const today=moscowDay(readAt);
  const upcoming=catalogEntries(c).map(({fact})=>fact)
    .filter(f=>f.home_goals===null&&f.away_goals===null&&f.window_end>=today)
    .sort((a,b)=>a.window_start.localeCompare(b.window_start)||a.round_number-b.round_number);
  return upcoming[0]?.round_number??null;
}

export type Standing={team:string;played:number;wins:number;draws:number;losses:number;
  goalsFor:number;goalsAgainst:number;points:number};

/** Provisional score-only table, never an official league ranking. */
export function provisionalStandings(s:Snapshot):Standing[]|null {
  const c=s.current_catalog;
  if(!c||!instant(s.read_at)||!catalog(c,s.read_at)||s.window_forecasts.length>1000)return null;
  const today=moscowDay(s.read_at);
  const facts=catalogEntries(c).map(({fact})=>fact);
  if(facts.length!==240||facts.some(f=>f.home_goals===null&&f.window_end<today))return null;
  // The validated full directed fixture set contains every pair and all 30 rounds.
  const table=new Map<string,Standing>(Object.keys(CLUBS).map(team=>[team,{
    team,played:0,wins:0,draws:0,losses:0,goalsFor:0,goalsAgainst:0,points:0,
  }]));
  const byPair=new Map(facts.map(f=>[f.home+':'+f.away,f]));
  const originals=new Set<string>();
  for(const f of s.window_forecasts){
    if(f.revision!==1)continue;
    const key=f.home_club_key+':'+f.away_club_key;
    if(originals.has(key))return null;
    originals.add(key);
    if(f.latest_result_state===null)continue;
    const fact=byPair.get(key);
    if(!fact)return null;
    if(f.latest_result_state==='AGREED'){
      if(fact.home_goals!==f.agreed_home_goals||fact.away_goals!==f.agreed_away_goals
        ||fact.window_end!==f.latest_reported_result_day)return null;
    }else if(fact.home_goals!==null)return null;
  }
  const playedDays=new Set<string>();
  for(const f of facts){
    if(f.home_goals===null||f.away_goals===null)continue;
    for(const team of [f.home,f.away]){
      const key=f.window_end+':'+team;
      if(playedDays.has(key))return null;
      playedDays.add(key);
    }
    const h=table.get(f.home),a=table.get(f.away);
    if(!h||!a)return null;
    h.played++;a.played++;h.goalsFor+=f.home_goals;h.goalsAgainst+=f.away_goals;
    a.goalsFor+=f.away_goals;a.goalsAgainst+=f.home_goals;
    if(f.home_goals>f.away_goals){h.wins++;a.losses++;h.points+=3;}
    else if(f.home_goals<f.away_goals){a.wins++;h.losses++;a.points+=3;}
    else{h.draws++;a.draws++;h.points++;a.points++;}
  }
  if(![...table.values()].some(t=>t.played>0))return null;
  return [...table.values()].sort((a,b)=>b.points-a.points
    ||(b.goalsFor-b.goalsAgainst)-(a.goalsFor-a.goalsAgainst)
    ||b.goalsFor-a.goalsFor||clubName(a.team).localeCompare(clubName(b.team),'ru'));
}
