import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {test} from 'node:test';
import {CLUBS,nearestCatalogRound,parseOwnerSnapshot,provisionalStandings} from '../lib/owner-analytics-contract.ts';

const now='2026-12-13T10:00:00Z';
const base={version:1,read_at:now,window_forecasts:[],strict_forecasts:[],
  window_metrics:[],strict_metrics:[],schedules:[],results:[]};

function full(){
  let rotation=Object.keys(CLUBS);
  const first=[];
  for(let i=0;i<15;i++){
    const day=new Date(Date.UTC(2026,6,25+i*7)).toISOString().slice(0,10);
    for(let j=0;j<8;j++){
      const home=i%2?rotation[15-j]:rotation[j],away=i%2?rotation[j]:rotation[15-j];
      first.push({round_number:i+1,home,away,window_start:day,window_end:day,
        home_goals:2,away_goals:1});
    }
    rotation=[rotation[0],rotation[15],...rotation.slice(1,15)];
  }
  const second=first.map(f=>({...f,round_number:f.round_number+15,home:f.away,away:f.home,
    window_start:'2027-02-26',window_end:'2027-03-01',home_goals:null,away_goals:null}));
  return {season:'2026/27',observed_at:now,committed_at:now,agreed_finished:120,
    agreed_scheduled:120,excluded:0,facts:[...first,...second]};
}
const snap=c=>({...base,current_catalog:c});

test('provisional table uses complete directed fixtures and balances goals and played counts',()=>{
  const c=full(),s=parseOwnerSnapshot(snap(c));
  assert.ok(s);
  const rows=provisionalStandings(s);
  assert.equal(rows.length,16);
  assert.ok(rows.every(t=>t.played===15&&t.wins+t.draws+t.losses===15));
  assert.equal(rows.reduce((n,t)=>n+t.points,0),360);
  assert.equal(rows.reduce((n,t)=>n+t.goalsFor,0),360);
  assert.equal(rows.reduce((n,t)=>n+t.goalsAgainst,0),360);
  assert.equal(rows.reduce((n,t)=>n+t.wins,0),120);
  assert.ok(rows.every((t,i)=>!i||rows[i-1].points>=t.points));
});
test('incomplete or elapsed unscored calendar refuses table',()=>{
  const c=full();
  assert.equal(provisionalStandings(snap({...c,facts:c.facts.slice(1),agreed_finished:119,excluded:1})),null);
  assert.equal(provisionalStandings({...snap(c),read_at:'2027-03-02T00:00:00Z'}),null);
  assert.equal(provisionalStandings(snap({...c,facts:[c.facts[1],...c.facts.slice(1)]})),null);
  const firstDay=c.facts[0].window_start;
  const conflict=c.facts.map(f=>f.round_number===2?{...f,window_start:firstDay,window_end:firstDay}:f);
  assert.equal(provisionalStandings(snap({...c,facts:conflict})),null);
  assert.equal(provisionalStandings(snap(null)),null);
});
test('latest contradictory result refuses table',()=>{
  const c=full(),f=c.facts[0];
  const result={revision:1,home_club_key:f.home,away_club_key:f.away,latest_result_state:'ADVERSE'};
  assert.equal(provisionalStandings({...snap(c),window_forecasts:[result]}),null);
  assert.equal(provisionalStandings({...snap(c),window_forecasts:[{...result,
    latest_result_state:'AGREED',agreed_home_goals:0,agreed_away_goals:0,
    latest_reported_result_day:f.window_end}]}),null);
});
test('nearest round follows date windows, excludes elapsed and played facts',()=>{
  const c=full();
  assert.equal(nearestCatalogRound(c,now),16);
  const f=c.facts.find(f=>f.round_number===18);
  const moved={...f,window_start:'2027-01-20',window_end:'2027-01-21'};
  assert.equal(nearestCatalogRound({...c,facts:[...c.facts.filter(x=>x!==f),moved]},now),18);
  assert.equal(nearestCatalogRound(c,'2027-03-02T00:00:00Z'),null);
});
test('private home and championship use guarded reader; stable legacy routes remain',()=>{
  const read=p=>readFileSync(new URL(p,import.meta.url),'utf8');
  const home=read('../app/(console)/dashboard/page.tsx');
  assert.match(home,/if\(isOwner\)\{\s*const owner=await readOwnerAnalytics/);
  assert.match(home,/isOwner=await ownerAccess\(\)/);
  assert.match(home,/readPublicOverview\(\)/);
  const championship=read('../app/(console)/championship/page.tsx');
  assert.match(championship,/import 'server-only'/);
  assert.match(championship,/await readOwnerAnalytics\(\{round:0,team:''\}\)/);
  assert.match(championship,/Не официальная таблица РПЛ/);
  assert.match(read('../proxy.ts'),/matcher: \['\/admin\/:path\*','\/championship'\]/);
  assert.match(read('../../../scripts/smoke-auth.mjs'),/championship is protected/);
  const shell=read('../components/shell.tsx');
  for(const label of ['Главная','Чемпионат','Прогнозы','Зенит','Модели и точность','Администрирование'])
    assert.ok(shell.includes("label:'"+label+"'"));
  for(const path of ['matches','archive','connectivity','data'])
    assert.ok(read('../app/(console)/'+path+'/page.tsx').length);
});

test('primary navigation stays semantic and has an explicit keyboard focus indicator',()=>{
  const read=p=>readFileSync(new URL(p,import.meta.url),'utf8');
  const shell=read('../components/shell.tsx');
  assert.match(shell,/<nav className="navigation" aria-label="Основная навигация">/);
  assert.match(shell,/nav\.map\(\(\{href,label,icon:Icon\}\)=>\s*<Link key=\{href\} href=\{href\}>/);
  const css=read('../app/globals.css');
  const focusRule=css.match(/\.navigation a:focus-visible\{[^}]*\}/);
  assert.ok(focusRule,'primary nav focus-visible rule is required');
  assert.match(focusRule[0],/(?:^|;)outline:2px solid var\(--accent\)(?:;|$)/);
  assert.match(focusRule[0],/(?:^|;)outline-offset:3px(?:;|\})$/);
});
