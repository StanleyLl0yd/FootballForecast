import assert from 'node:assert/strict';
import {test} from 'node:test';
import {readFileSync} from 'node:fs';
import {catalogEntries,catalogFactLabel,catalogForecastStatus,catalogScheduleLabel,isUpcomingWindow,matchUpdateEvidence,parseCatalogRound,parseOwnerScope,parseOwnerSnapshot,summarizeCatalogTeam,summarizeTeamForecasts} from '../lib/owner-analytics-contract.ts';

const NOW='2026-12-09T11:00:00+00:00';
const base={
  version:1,read_at:NOW,window_forecasts:[],strict_forecasts:[],window_metrics:[],
  strict_metrics:[],schedules:[],results:[],
};
const f={
  fixture_key:'rpl-2026-27-zenit-fakel',round_number:18,home_club_key:'zenit',away_club_key:'fakel',
  zenit_match:true,revision:1,entry_kind:'FORECAST',abstention_reason:null,
  model_version:'m4-team-poisson-shrink12-shadow-v1',home_win:.5,draw:.3,away_win:.2,
  expected_home:1.2,expected_away:.8,derived_top_scorelines:[
    {home:1,away:0,probability:.16},{home:0,away:0,probability:.13},{home:1,away:1,probability:.12}],
  derived_score_grid_tail:.001,derived_over_2_5:.32,derived_under_2_5:.68,derived_both_teams_score:.38,
  window_start:'2027-02-26',window_end:'2027-03-01',committed_at:NOW,
  agreed_scheduled_local_day:null,agreed_scheduled_kickoff_at:null,latest_schedule_revision:null,
  latest_result_revision:null,latest_result_state:null,latest_result_reason:null,latest_reported_result_day:null,
  agreed_home_goals:null,agreed_away_goals:null,lifecycle_status:'WINDOW_ONLY',
  eligible_original_for_preliminary_evaluation:false,
};
test('real contract distinguishes empty, pending and excluded observations',()=>{
  assert.ok(parseOwnerSnapshot(base));
  assert.ok(parseOwnerSnapshot({...base,window_forecasts:[f]}));
  assert.equal(parseOwnerSnapshot({...base,window_forecasts:[{...f,home_win:.9}]}),null);
  assert.equal(parseOwnerSnapshot({...base,window_forecasts:[{...f,model_bytes:'private'}]}),null);
  assert.equal(parseOwnerSnapshot({...base,window_forecasts:[{...f,agreed_home_goals:2}]}),null);
  assert.equal(parseOwnerSnapshot({...base,window_forecasts:[{...f,eligible_original_for_preliminary_evaluation:true}]}),null);
  assert.ok(parseOwnerSnapshot({...base,window_forecasts:[{...f,lifecycle_status:'UNRESOLVED',
    latest_result_revision:2,latest_result_state:'UNRESOLVED',latest_result_reason:'PROVIDER_DISAGREEMENT'}]}));
  assert.equal(parseOwnerSnapshot({...base,source_body:'private'}),null);
  assert.equal(parseOwnerSnapshot({...base,read_at:'not a date'}),null);
});
test('filters are bounded and permit all current RPL teams',()=>{
  assert.deepEqual(parseOwnerScope({round:'18',team:'zenit'}),{round:18,team:'zenit'});
  assert.deepEqual(parseOwnerScope({round:'99',team:'__proto__'}),{round:0,team:''});
  assert.deepEqual(parseOwnerScope({round:['18'],team:['zenit']}),{round:0,team:''});
});
test('only the protected server reader invokes the authenticated RPC without logs',()=>{
  const reader=readFileSync(new URL('../lib/owner-analytics.ts',import.meta.url),'utf8');
  const route=readFileSync(new URL('../app/(console)/admin/analytics/page.tsx',import.meta.url),'utf8');
  assert.match(reader,/import 'server-only'/);
  assert.ok(reader.indexOf('await requireOwner()')<reader.indexOf('await serverClient()'));
  assert.ok(reader.indexOf('await requireOwner()')<reader.indexOf("supabase.rpc("));
  assert.match(reader,/rpc\('ff_owner_analytics_rpc',\{\s*p_round:scope\.round,p_team:scope\.team,/);
  assert.match(reader,/abortSignal\(AbortSignal\.timeout\(8000\)\)/);
  assert.match(reader,/parseOwnerSnapshot\(data\)/);
  assert.doesNotMatch(reader,/console\.(log|error|warn)|service_role|SUPABASE_SERVICE|DATABASE_URL|from 'postgres'/);
  assert.match(route,/import 'server-only'/);
  assert.match(route,/dynamic='force-dynamic'/);
  assert.match(route,/revalidate=0/);
  assert.doesNotMatch(route,/'use client'|'use server'|dangerouslySetInnerHTML|process\.env/);
});

test('abstentions and pending aggregate metrics are not numeric zeroes',()=>{
  const absent={...f,entry_kind:'ABSTAIN',abstention_reason:'UNKNOWN_MODEL_CLUB_ID',
    home_win:null,draw:null,away_win:null,expected_home:null,expected_away:null,
    derived_top_scorelines:null,derived_score_grid_tail:null,derived_over_2_5:null,
    derived_under_2_5:null,derived_both_teams_score:null,lifecycle_status:'ABSTAIN'};
  const metric={scope:'ALL_WINDOW_FIXTURES',tracked_fixtures:2,forecasts:1,abstentions:1,
    preliminary_scored:0,forecast_coverage:.5,evaluated_forecast_fraction:0,
    mean_log_loss:null,mean_brier:null,mean_rps:null,prior_log_loss:null,prior_brier:null,
    prior_rps:null,log_loss_delta:null,brier_delta:null,rps_delta:null,not_scored:1,
    pending:1,adverse:0,unresolved:0,latest_result_observation:null};
  assert.ok(parseOwnerSnapshot({...base,window_forecasts:[absent],window_metrics:[metric]}));
  assert.equal(parseOwnerSnapshot({...base,window_metrics:[{...metric,mean_log_loss:0}]}),null);
  assert.equal(parseOwnerSnapshot({...base,window_forecasts:[{...absent,home_win:0}]}),null);
  const scored={...metric,preliminary_scored:1,evaluated_forecast_fraction:1,
    mean_log_loss:.7,prior_log_loss:1.1,log_loss_delta:-.4,
    mean_brier:.4,prior_brier:.6,brier_delta:-.2,mean_rps:.2,prior_rps:.3,rps_delta:-.1,
    not_scored:0,pending:0,latest_result_observation:NOW};
  assert.ok(parseOwnerSnapshot({...base,window_metrics:[scored]}));
  assert.equal(parseOwnerSnapshot({...base,window_metrics:[{...scored,log_loss_delta:.5}]}),null);
});

const teamFixture=(home,away)=>['rpl','2026','27',home,away].join('-');

test('team summaries use original forecasts and team-perspective points and goals',()=>{
  const away={...f,fixture_key:teamFixture('cska','zenit'),round_number:19,home_club_key:'cska',away_club_key:'zenit',
    home_win:.6,draw:.25,away_win:.15,expected_home:1.6,expected_away:.6};
  const revised={...f,revision:2,home_win:.9,draw:.05,away_win:.05};
  const absent={...f,fixture_key:teamFixture('zenit','rodina'),round_number:20,away_club_key:'rodina',
    entry_kind:'ABSTAIN',abstention_reason:'UNKNOWN_MODEL_CLUB_ID',
    home_win:null,draw:null,away_win:null,expected_home:null,expected_away:null,
    derived_top_scorelines:null,derived_score_grid_tail:null,derived_over_2_5:null,
    derived_under_2_5:null,derived_both_teams_score:null,lifecycle_status:'ABSTAIN'};
  const s=summarizeTeamForecasts([f,away,revised,absent],{round:0,team:''},NOW);
  assert.equal(s.team,'zenit');
  assert.equal(s.tracked,3);
  assert.equal(s.forecasts,2);
  assert.equal(s.abstentions,1);
  assert.equal(s.upcoming.tracked,3);
  assert.equal(s.upcoming.forecasts,2);
  assert.ok(Math.abs(s.upcoming.expectedPoints-(1.8+.7))<1e-10);
  assert.ok(Math.abs(s.upcoming.expectedFor-1.8)<1e-10);
  assert.ok(Math.abs(s.upcoming.expectedAgainst-2.4)<1e-10);
  assert.ok(Math.abs(s.upcoming.meanWinProbability-.325)<1e-10);
  assert.equal(s.evaluated.actualPoints,null);
  assert.equal(s.evaluated.expectedPoints,null);
  const scoped=summarizeTeamForecasts([f,away,revised,absent],{round:19,team:'cska'},NOW);
  assert.equal(scoped.tracked,1);
  assert.ok(Math.abs(scoped.upcoming.expectedPoints-2.05)<1e-10);
  const onlyAbstain=summarizeTeamForecasts([absent],{round:0,team:'zenit'},NOW);
  assert.equal(onlyAbstain.upcoming.expectedPoints,null);
  assert.equal(onlyAbstain.upcoming.meanWinProbability,null);
});

test('team outcome comparison uses the exact eligible original subset, not pending or adverse results',()=>{
  const settled={...f,latest_result_state:'AGREED',latest_result_revision:1,
    latest_result_reason:'PROVIDER_AGREEMENT',agreed_home_goals:1,agreed_away_goals:2,
    lifecycle_status:'PRELIMINARY_RESULT_AGREEMENT',eligible_original_for_preliminary_evaluation:true};
  const away={...settled,fixture_key:teamFixture('cska','zenit'),home_club_key:'cska',away_club_key:'zenit',
    round_number:19,agreed_home_goals:1,agreed_away_goals:1};
  const pending={...f,fixture_key:teamFixture('zenit','rostov'),away_club_key:'rostov'};
  const excluded={...settled,fixture_key:teamFixture('zenit','krasnodar'),away_club_key:'krasnodar',
    eligible_original_for_preliminary_evaluation:false};
  const adverse={...f,fixture_key:teamFixture('zenit','akron'),away_club_key:'akron',
    latest_result_state:'ADVERSE',latest_result_revision:1,lifecycle_status:'ADVERSE'};
  const s=summarizeTeamForecasts([settled,away,pending,excluded,adverse],{round:0,team:'zenit'},NOW);
  assert.equal(s.evaluated.forecasts,2);
  assert.equal(s.evaluated.actualPoints,1);
  assert.equal(s.evaluated.actualFor,2);
  assert.equal(s.evaluated.actualAgainst,3);
  assert.ok(Math.abs(s.evaluated.expectedPoints-2.7)<1e-10);
  assert.equal(s.upcoming.tracked,1);
  assert.equal(s.upcoming.forecasts,1);
  assert.equal(summarizeTeamForecasts([settled],{round:0,team:'zenit'},NOW).evaluated.actualPoints,0);
});

test('team summaries refuse incomplete and ambiguous originals or truncated history',()=>{
  assert.equal(summarizeTeamForecasts([f,f],{round:0,team:'zenit'},NOW),null);
  assert.equal(summarizeTeamForecasts([{...f,revision:2}],{round:0,team:'zenit'},NOW),null);
  assert.equal(summarizeTeamForecasts(Array(1001).fill(f),{round:0,team:'zenit'},NOW),null);
  assert.equal(summarizeTeamForecasts([f],{round:0,team:'zenit'},'invalid'),null);
  assert.equal(summarizeTeamForecasts([f],{round:0,team:'cska'},NOW).tracked,0);
  assert.equal(isUpcomingWindow(f,'2027-03-01T20:59:59Z'),true);
  assert.equal(isUpcomingWindow(f,'2027-03-01T21:00:00Z'),false);
  assert.equal(isUpcomingWindow({...f,agreed_scheduled_kickoff_at:'2027-02-26T14:00:00Z'},
    '2027-02-26T14:00:00Z'),false);
  assert.equal(isUpcomingWindow({...f,agreed_scheduled_kickoff_at:'2027-02-26T14:00:00Z'},
    '2027-02-26T13:59:59Z'),true);
});


test('current catalog is backward compatible, bounded, and rejects malformed factual observations',()=>{
  const past={round_number:17,home:'zenit',away:'fakel',window_start:'2026-12-05',
    window_end:'2026-12-05',home_goals:2,away_goals:0};
  const future={round_number:18,home:'cska',away:'zenit',window_start:'2027-02-26',
    window_end:'2027-03-01',home_goals:null,away_goals:null};
  const c={season:'2026/27',observed_at:'2026-12-09T10:00:00Z',committed_at:'2026-12-09T10:00:01Z',
    agreed_finished:1,agreed_scheduled:1,excluded:238,facts:[past,future]};
  assert.ok(parseOwnerSnapshot(base));
  assert.ok(parseOwnerSnapshot({...base,current_catalog:null}));
  assert.ok(parseOwnerSnapshot({...base,current_catalog:c}));
  const bad=[
    {...c,excluded:237},
    {...c,observed_at:'2026-12-10T10:00:00Z'},
    {...c,committed_at:'2026-12-10T10:00:00Z'},
    {...c,source_body:'private'},
    {...c,facts:[{...past,home_goals:true},future]},
    {...c,facts:[{...past,home_goals:21},future]},
    {...c,facts:[{...past,window_end:'2026-12-06'},future]},
    {...c,facts:[past,{...future,home:'zenit',away:'fakel'}]},
    {...c,facts:[past,{...future,round_number:17}]},
    {...c,facts:[past,{...future,window_start:'2026-12-01',window_end:'2026-12-02'}]},
    {...c,facts:[{...past,source_id:'private'},future]},
  ];
  for(const value of bad)assert.equal(parseOwnerSnapshot({...base,current_catalog:value}),null);
  assert.equal(parseCatalogRound({catalog_round:'1'}),1);
  assert.equal(parseCatalogRound({catalog_round:'31'}),0);
  assert.equal(parseCatalogRound({catalog_round:['1']}),0);
  assert.match(catalogFactLabel(future,NOW),/Календарное окно/);
  assert.match(catalogFactLabel(future,'2027-03-02T00:00:00Z'),/результат неизвестен/);
});
test('catalog form uses confirmed home/away scores only, with missing fixtures explicit',()=>{
  const fact=(round,home,away,day,h,a)=>({round_number:round,home,away,window_start:day,
    window_end:day,home_goals:h,away_goals:a});
  const c={facts:[
    fact(16,'cska','zenit','2026-11-29',1,1),
    fact(17,'zenit','fakel','2026-12-05',2,0),
    fact(14,'rostov','zenit','2026-11-15',3,1),
    fact(18,'zenit','akron','2027-02-26',null,null),
  ]};
  const s=summarizeCatalogTeam(c,'zenit');
  assert.equal(s.tracked,4);
  assert.equal(s.played,3);
  assert.equal(s.scheduled,1);
  assert.equal(s.missing,26);
  assert.deepEqual([s.wins,s.draws,s.losses,s.points,s.goalsFor,s.goalsAgainst],[1,1,1,4,4,4]);
  assert.deepEqual(s.recent.map(x=>[x.round,x.outcome,x.scored,x.conceded]),
    [[17,'W',2,0],[16,'D',1,1],[14,'L',1,3]]);
  assert.equal(summarizeCatalogTeam(c,'rodina').played,0);
});

test('reviewed catalog supplements remain distinct, expire and never override primary facts',()=>{
  const readAt='2026-12-10T11:00:00Z';
  const primary={round_number:17,home:'zenit',away:'fakel',window_start:'2026-12-05',
    window_end:'2026-12-05',home_goals:2,away_goals:0};
  const fact={round_number:3,home:'cska',away:'zenit',window_start:'2026-08-08',
    window_end:'2026-08-08',home_goals:0,away_goals:1};
  const reviewed={fact,reviewed_on:'2026-12-10',source_a:'https://pfc-cska.com/example',
    source_b:'https://www.championat.com/example'};
  const future={...reviewed,fact:{...fact,round_number:24,home:'zenit',away:'krylya',
    window_start:'2027-04-16',window_end:'2027-04-19',home_goals:null,away_goals:null}};
  const c={season:'2026/27',observed_at:NOW,committed_at:NOW,agreed_finished:1,
    agreed_scheduled:0,excluded:239,facts:[primary],supplements:[reviewed,future]};
  const snapshot=value=>parseOwnerSnapshot({...base,read_at:readAt,current_catalog:value});
  assert.ok(snapshot(c));
  assert.ok(snapshot({...c,supplements:[]}));
  assert.equal(catalogEntries(c).length,3);
  assert.equal(c.agreed_finished,1);
  assert.equal(c.excluded,239);
  const summary=summarizeCatalogTeam(c,'zenit');
  assert.deepEqual([summary.tracked,summary.played,summary.wins,summary.goalsFor,summary.missing],[3,2,2,3,27]);
  assert.equal(summary.recent[1].evidence,reviewed);
  for(const bad of [
    {...reviewed,reviewed_on:'2026-12-11'},
    {...reviewed,reviewed_on:'2026-08-07'},
    {...reviewed,source_a:'https://pfc-cska.com@invalid.example/'},
    {...reviewed,source_a:'javascript:alert(1)'},
    {...reviewed,source_b:'https://pfc-cska.com/other'},
    {...reviewed,source_body:'not allowed'},
    {...reviewed,fact:primary},
    {...reviewed,fact:{...fact,round_number:17}},
    {...future,fact:{...future.fact,window_start:'2026-12-09',window_end:'2026-12-09'}},
  ])assert.equal(snapshot({...c,supplements:[bad]}),null);
  assert.equal(snapshot({...c,supplements:[reviewed,reviewed]}),null);
  assert.equal(parseOwnerSnapshot({...base,read_at:'2027-04-20T00:00:00Z',
    current_catalog:c}),null);
  assert.ok(parseOwnerSnapshot({...base,read_at:'2027-04-20T00:00:00Z',
    current_catalog:{...c,supplements:[reviewed]}}));
});

test('catalog coverage matches only the immutable original directed fixture in scope',()=>{
  const fact={round_number:18,home:'zenit',away:'fakel',window_start:f.window_start,
    window_end:f.window_end,home_goals:null,away_goals:null};
  const all={round:0,team:''};
  const revised={...f,revision:2,home_win:.9};
  const abstain={...f,entry_kind:'ABSTAIN',abstention_reason:'UNKNOWN_MODEL_CLUB_ID'};
  assert.deepEqual(catalogForecastStatus(fact,[f,revised],all),{state:'FORECAST',original:f});
  assert.deepEqual(catalogForecastStatus(fact,[abstain],all),{state:'ABSTAIN',original:abstain});
  assert.equal(catalogForecastStatus(fact,[],all).state,'NOT_CAPTURED');
  assert.equal(catalogForecastStatus(fact,[{...f,home_club_key:'fakel',away_club_key:'zenit'}],all).state,'NOT_CAPTURED');
  assert.equal(catalogForecastStatus({...fact,round_number:17},[],all).state,'OUTSIDE_SCOPE');
  assert.equal(catalogForecastStatus(fact,[],{round:17,team:''}).state,'OUTSIDE_SCOPE');
  assert.equal(catalogForecastStatus(fact,[],{round:19,team:''}).state,'OUTSIDE_SCOPE');
  assert.equal(catalogForecastStatus(fact,[],{round:0,team:'cska'}).state,'OUTSIDE_SCOPE');
  assert.equal(catalogForecastStatus(fact,[f],{round:18,team:'fakel'}).state,'FORECAST');
  assert.equal(catalogForecastStatus(fact,[f,f],all).state,'UNAVAILABLE');
  assert.equal(catalogForecastStatus(fact,[revised],all).state,'UNAVAILABLE');
  assert.equal(catalogForecastStatus(fact,[f,{...revised,fixture_key:'rpl-2026-27-other'}],all).state,'UNAVAILABLE');
  assert.equal(catalogForecastStatus(fact,Array(1001).fill(f),all).state,'UNAVAILABLE');
  assert.equal(catalogForecastStatus({...fact,round_number:19},[f],all).state,'ROUND_MISMATCH');
  assert.equal(catalogForecastStatus({...fact,home_goals:2,away_goals:0},[f],all).state,'FORECAST');
});


test('catalog retains its window and displays only an eligible separate plan',()=>{
  const fact={round_number:18,home:'zenit',away:'fakel',window_start:f.window_start,
    window_end:f.window_end,home_goals:null,away_goals:null};
  const all={round:0,team:''};
  const plan={...f,latest_schedule_revision:1,agreed_scheduled_local_day:'2027-02-26',
    agreed_scheduled_kickoff_at:'2027-02-26T14:00:00Z',lifecycle_status:'SCHEDULE_AGREEMENT'};
  const label=(row,readAt=NOW,entry=fact)=>catalogScheduleLabel(entry,catalogForecastStatus(entry,[row],all),readAt);
  assert.match(catalogFactLabel(fact,NOW),/время в каталоге не указано/);
  assert.match(label(plan),/^Согласованное плановое время: .*17:00 МСК$/);
  assert.match(label({...plan,agreed_scheduled_kickoff_at:null}),/^Согласованная дата: .*время неизвестно$/);
  assert.equal(label(f),null);
  assert.equal(label({...plan,latest_schedule_revision:null}),null);
  assert.equal(label({...plan,latest_result_state:'ADVERSE'}),null);
  assert.equal(label(plan,'2027-02-26T14:00:00Z'),null);
  assert.equal(label(plan,NOW,{...fact,home_goals:1,away_goals:0}),null);
  assert.equal(catalogScheduleLabel(fact,catalogForecastStatus(fact,[plan,plan],all),NOW),null);
  assert.equal(catalogScheduleLabel(fact,catalogForecastStatus(fact,[plan],{round:19,team:''}),NOW),null);
});


test('round refresh projection is optional, bounded, and never a new forecast',()=>{
  const readAt='2026-12-14T08:00:00Z';
  const check={fixture_key:f.fixture_key,round_number:18,check_day:'2026-12-14',
    checked_at:'2026-12-14T07:00:00Z',observed_at:'2026-12-14T06:59:00Z',
    status:'UNCHANGED_FORECAST',corroborated_schedule:false};
  const snapshot=(round_refreshes)=>parseOwnerSnapshot({...base,read_at:readAt,window_forecasts:[f],round_refreshes});
  assert.ok(snapshot([]));
  assert.ok(snapshot([check]));
  for(const bad of [
    {...check,source_sha256:'private'}, {...check,fixture_key:'rpl-2026-27-other'},
    {...check,status:'UNCHANGED_ABSTENTION'}, {...check,status:['UNCHANGED_FORECAST']}, {...check,check_day:'2026-12-15'},
    {...check,observed_at:'2026-12-14T07:01:00Z'}, {...check,checked_at:'2026-12-14T09:00:00Z'},
    {...check,observed_at:'2026-12-14T04:59:00Z'}, {...check,corroborated_schedule:1},
  ])assert.equal(snapshot([bad]),null);
  assert.equal(snapshot([check,check]),null);
  assert.equal(snapshot(Array(1002).fill(check)),null);
  assert.ok(parseOwnerSnapshot({...base,read_at:readAt,window_forecasts:[f]}));
});

test('cold-start read contract preserves original abstention and actual issue time',()=>{
  const readAt='2026-12-14T08:00:00Z';
  const original={...f,entry_kind:'ABSTAIN',abstention_reason:'UNKNOWN_MODEL_CLUB_ID',
    home_win:null,draw:null,away_win:null,expected_home:null,expected_away:null,
    derived_top_scorelines:null,derived_score_grid_tail:null,derived_over_2_5:null,
    derived_under_2_5:null,derived_both_teams_score:null,lifecycle_status:'ABSTAIN'};
  const cold={fixture_key:f.fixture_key,round_number:18,home_unseen:false,away_unseen:true,
    home_win:.5,draw:.3,away_win:.2,observed_at:'2026-12-14T06:59:00Z',
    committed_at:'2026-12-14T07:00:00Z',result_state:null,result_home_goals:null,
    result_away_goals:null,result_committed_at:null};
  const snapshot=(rows,anchor=original)=>parseOwnerSnapshot({...base,read_at:readAt,
    window_forecasts:[anchor],cold_start_forecasts:rows});
  assert.ok(snapshot([cold]));
  assert.ok(snapshot([]));
  assert.equal(snapshot([cold],f),null);
  for(const bad of [{...cold,home_model_key:'private'},{...cold,away_unseen:false},
    {...cold,home_win:0},{...cold,home_win:.9},{...cold,round_number:19},
    {...cold,committed_at:'2026-12-14T09:00:00Z'},{...cold,result_home_goals:1},
    {...cold,result_state:'AGREED'},{...cold,result_state:'UNRESOLVED',result_committed_at:null}])
    assert.equal(snapshot([bad]),null);
  assert.equal(snapshot([cold,cold]),null);
  assert.ok(snapshot([{...cold,result_state:'UNRESOLVED',result_committed_at:'2026-12-14T07:30:00Z'}]));
  assert.equal(snapshot([{...cold,result_state:'UNRESOLVED',result_committed_at:'2026-12-14T06:00:00Z'}]),null);
});

test('form history and matched metrics are distinct from original forecasts',()=>{
  const readAt='2026-12-14T08:00:00Z';
  const v={fixture_key:f.fixture_key,revision:1,home_win:.6,draw:.25,away_win:.15,
    expected_home:1.4,expected_away:.7,source_cut_at:'2026-12-14T06:59:00Z',
    committed_at:'2026-12-14T07:00:00Z'};
  const m={stage:'FIRST',scope:'ALL_CURRENT_FORM',potential_targets:1,captured:1,scored:0,
    not_captured:0,pending:1,adverse:0,unresolved:0,corrected:0,baseline_ll:null,challenger_ll:null,
    paired_ll_gain:null,paired_gain_approx_95pct_halfwidth:null,baseline_brier:null,challenger_brier:null,
    baseline_rps:null,challenger_rps:null,publication_allowed:false,played_final_attested:false};
  const snapshot=(history,metrics=[m,{...m,stage:'LATEST'}])=>parseOwnerSnapshot({
    ...base,read_at:readAt,window_forecasts:[f],current_form_forecasts:history,current_form_metrics:metrics});
  assert.ok(snapshot([v]));
  assert.ok(snapshot([v],[]));
  for(const bad of [{...v,input_sha256:'private'},{...v,home_win:.9},{...v,revision:2},
    {...v,source_cut_at:'2026-12-14T07:01:00Z'},{...v,committed_at:'2026-12-14T09:00:00Z'}])
    assert.equal(snapshot([bad]),null);
  assert.equal(snapshot([v,v]),null);
  assert.equal(snapshot([v],[m,m]),null);
  assert.equal(snapshot([v],[{...m,challenger_ll:1},{...m,stage:'LATEST'}]),null);
  assert.equal(snapshot([v],[{...m,scored:1},{...m,stage:'LATEST'}]),null);
  const scored={...m,scored:1,pending:0,baseline_ll:1.1,challenger_ll:1,paired_ll_gain:.1,
    baseline_brier:.38,challenger_brier:.245,baseline_rps:.29,challenger_rps:.1825};
  assert.ok(snapshot([v],[scored,{...scored,stage:'LATEST'}]));
  assert.equal(snapshot([v],[{...scored,paired_ll_gain:.3},{...scored,stage:'LATEST'}]),null);
});

test('calendar context coverage distinguishes missing observations and unknown teams',()=>{
  const row={stage:'ALL_RECHECKS',rechecks:4,distinct_fixtures:2,captured:3,not_captured:1,
    known_home:2,known_away:1,both_known:1,one_known:1,neither_known:1,publication_allowed:false};
  const first={...row,stage:'FIRST_RECHECK',rechecks:2,captured:1,not_captured:1,
    known_home:0,known_away:0,both_known:0,one_known:0,neither_known:1};
  const latest={...row,stage:'LATEST_RECHECK',rechecks:2,captured:2,not_captured:0,
    known_home:2,known_away:1,both_known:1,one_known:1,neither_known:0};
  const snapshot=(rpl_rest_coverage)=>parseOwnerSnapshot({...base,rpl_rest_coverage});
  assert.ok(snapshot([row,first,latest]));
  const empty=[row,first,latest].map(x=>({...x,rechecks:0,distinct_fixtures:0,captured:0,
    not_captured:0,known_home:0,known_away:0,both_known:0,one_known:0,neither_known:0}));
  assert.ok(snapshot(empty));
  assert.ok(parseOwnerSnapshot(base));
  for(const bad of [{...row,publication_allowed:true},{...row,input_sha256:'private'},
    {...row,known_home:3},{...row,both_known:2},{...row,not_captured:0},
    {...row,distinct_fixtures:0},{...row,stage:'UNKNOWN'},{...row,rechecks:4.5},
    {...row,neither_known:0}])assert.equal(snapshot([bad,first,latest]),null);
  for(const bad of [{...first,rechecks:3,not_captured:2},{...first,distinct_fixtures:1}])
    assert.equal(snapshot([row,bad,latest]),null);
  assert.equal(snapshot([row,first]),null);
  assert.equal(snapshot([row,first,first]),null);
  assert.equal(snapshot([row,{...first,captured:2,not_captured:0,
    neither_known:2},latest]),null);
});

test('match card evidence keeps actual checks and dynamic versions separate',()=>{
  const readAt='2026-12-14T08:00:00Z';
  const check={fixture_key:f.fixture_key,round_number:18,check_day:'2026-12-14',
    checked_at:'2026-12-14T07:00:00Z',observed_at:'2026-12-14T06:59:00Z',
    status:'INPUT_OR_OUTPUT_CHANGED',corroborated_schedule:false};
  const earlier={...check,check_day:'2026-12-13',checked_at:'2026-12-13T07:00:00Z',
    observed_at:'2026-12-13T06:59:00Z',status:'UNCHANGED_FORECAST'};
  const v={fixture_key:f.fixture_key,revision:1,home_win:.6,draw:.25,away_win:.15,
    expected_home:1.4,expected_away:.7,source_cut_at:'2026-12-13T06:59:00Z',
    committed_at:'2026-12-13T07:00:00Z'};
  const v2={...v,revision:2,home_win:.55,draw:.3,away_win:.15,
    source_cut_at:'2026-12-14T06:59:00Z',committed_at:'2026-12-14T07:00:00Z'};
  const s=parseOwnerSnapshot({...base,read_at:readAt,window_forecasts:[f],
    round_refreshes:[earlier,check],current_form_forecasts:[v2,v]});
  assert.ok(s);
  assert.deepEqual(matchUpdateEvidence(s,s.window_forecasts[0]),{
    refresh:{state:'RECORDED',row:check},form:{state:'RECORDED',row:v2}});
  assert.equal(s.window_forecasts[0].home_win,.5);
  const old=parseOwnerSnapshot({...base,window_forecasts:[f]});
  assert.deepEqual(matchUpdateEvidence(old,f),{
    refresh:{state:'UNAVAILABLE'},form:{state:'UNAVAILABLE'}});
  assert.deepEqual(matchUpdateEvidence({...s,round_refreshes:[check],current_form_forecasts:[]},f),{
    refresh:{state:'RECORDED',row:check},form:{state:'NOT_RECORDED'}});
  assert.deepEqual(matchUpdateEvidence({...s,round_refreshes:[],current_form_forecasts:[v2,v]},f),{
    refresh:{state:'NOT_RECORDED'},form:{state:'RECORDED',row:v2}});
  assert.equal(matchUpdateEvidence({...s,round_refreshes:Array(1001).fill(check)},f).refresh.state,'INCOMPLETE');
  assert.equal(matchUpdateEvidence({...s,current_form_forecasts:Array(1001).fill(v)},f).form.state,'INCOMPLETE');
  assert.equal(matchUpdateEvidence({...s,window_forecasts:[f,f]},f),null);
  assert.equal(matchUpdateEvidence(s,{...f,revision:2}),null);
  assert.equal(matchUpdateEvidence(s,{...f}),null);
  const abstain={...f,entry_kind:'ABSTAIN',home_win:null,draw:null,away_win:null};
  assert.equal(matchUpdateEvidence({...s,window_forecasts:[abstain]},abstain).form.state,'NOT_APPLICABLE');
});

test('form horizon report requires a complete matched comparison or legacy two-stage response',()=>{
  const m={stage:'FIRST',scope:'ALL_CURRENT_FORM',potential_targets:3,captured:2,scored:1,
    not_captured:1,pending:1,adverse:0,unresolved:0,corrected:0,baseline_ll:1.1,challenger_ll:1,
    paired_ll_gain:.1,paired_gain_approx_95pct_halfwidth:null,baseline_brier:.38,challenger_brier:.245,
    baseline_rps:.29,challenger_rps:.1825,publication_allowed:false,played_final_attested:false};
  const latest={...m,stage:'LATEST',challenger_ll:.9,paired_ll_gain:.2};
  const paired={...m,stage:'LATEST_VS_FIRST',captured:1,not_captured:2,pending:0,
    baseline_ll:1,challenger_ll:.9,paired_ll_gain:.1,baseline_brier:.245,challenger_brier:.2,
    baseline_rps:.1825,challenger_rps:.15};
  const parse=rows=>parseOwnerSnapshot({...base,current_form_metrics:rows});
  assert.ok(parse([m,latest]));
  assert.ok(parse([m,latest,paired]));
  assert.equal(parse([m,paired]),null);
  assert.equal(parse([latest,paired]),null);
  assert.equal(parse([m,latest,{...paired,potential_targets:4,not_captured:3}]),null);
  assert.equal(parse([m,latest,{...paired,captured:3,not_captured:0,pending:2}]),null);
  assert.equal(parse([m,latest,{...paired,scored:2,captured:2,not_captured:1,
    paired_gain_approx_95pct_halfwidth:.1}]),null);
});

test('cold-start evaluation distinguishes absence and same-cohort preliminary scores',()=>{
  const empty={scope:'ALL_COLD_START',classification:'PRIVATE_PROSPECTIVE_COLD_START',
    potential_targets:0,captured:0,not_captured:0,scored:0,not_scored:0,pending:0,adverse:0,
    unresolved:0,corrected:0,capture_fraction:null,cold_ll:null,league_ll:null,uniform_ll:null,
    cold_brier:null,league_brier:null,uniform_brier:null,cold_rps:null,league_rps:null,uniform_rps:null,
    league_ll_gain:null,league_gain_approx_halfwidth:null,uniform_ll_gain:null,uniform_gain_approx_halfwidth:null,
    publication_allowed:false,actual_kickoff_attested:false,played_final_attested:false};
  const parse=cold_start_metrics=>parseOwnerSnapshot({...base,cold_start_metrics});
  assert.ok(parseOwnerSnapshot(base));
  assert.ok(parse(empty));
  const pending={...empty,potential_targets:2,captured:1,not_captured:1,not_scored:1,pending:1,capture_fraction:.5};
  assert.ok(parse(pending));
  assert.equal(parse({...pending,cold_ll:0}),null);
  assert.equal(parse({...pending,capture_fraction:1}),null);
  const scored={...pending,pending:0,scored:1,not_scored:0,cold_ll:Math.log(2),
    league_ll:-Math.log(.4),uniform_ll:Math.log(3),cold_brier:.38,league_brier:.54,
    uniform_brier:2/3,cold_rps:.29,league_rps:.45,uniform_rps:5/9,
    league_ll_gain:Math.log(1.25),uniform_ll_gain:Math.log(1.5)};
  assert.ok(parse(scored));
  for(const bad of [{...scored,league_ll_gain:0},{...scored,uniform_ll:0},{...scored,uniform_rps:1},
    {...scored,uniform_gain_approx_halfwidth:.1},{...scored,scored:2},
    {...scored,publication_allowed:true},{...scored,source_match_id:'private'}])
    assert.equal(parse(bad),null);
});
