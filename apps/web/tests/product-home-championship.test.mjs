import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {test} from 'node:test';
import {CLUBS,nearestCatalogRound,parseOwnerSnapshot,provisionalStandings} from '../lib/owner-analytics-contract.ts';
import {contrastRatio,parseColor} from '../../../scripts/lib/color-contrast.mjs';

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

test('remaining shell controls expose a shared explicit keyboard focus outline',()=>{
  const read=p=>readFileSync(new URL(p,import.meta.url),'utf8');
  const css=read('../app/globals.css');
  const rule=css.match(/\.brand:focus-visible,\.logout-button:focus-visible,\.theme-toggle:focus-visible,\.back-link:focus-visible,\.primary-action:focus-visible,\.informative a:focus-visible,\.source-disclaimer a:focus-visible\{([^}]*)\}/);
  assert.ok(rule,'shared shell focus-visible rule is required');
  assert.match(rule[1],/(?:^|;)outline:2px solid var\(--accent\)(?:;|$)/);
  assert.match(rule[1],/(?:^|;)outline-offset:3px(?:;|$)/);
  assert.match(css,/\.navigation a:focus-visible\{[^}]*outline:2px solid var\(--accent\)/);
  assert.doesNotMatch(css,/:root\[data-theme=light\] \.navigation a:focus-visible\{[^}]*outline:\s*(?:none|0)/);
});

test('auth smoke CDP contract retains keyboard focus, contrast and viewport checks',()=>{
  const read=p=>readFileSync(new URL(p,import.meta.url),'utf8');
  const smoke=read('../../../scripts/smoke-auth.mjs');
  assert.match(smoke,/Input\.dispatchKeyEvent/);
  assert.match(smoke,/matches\(':focus-visible'\)/);
  assert.match(smoke,/style\.outlineStyle,'solid'/);
  assert.match(smoke,/const ratio=contrastRatio\(foreground,background\)/);
  assert.match(smoke,/assert\.ok\(ratio>=minimum/);
  assert.match(smoke,/assertElementContrast\('\.stat small',4\.5\)/);
  assert.match(smoke,/assertElementContrast\('\.workspace-label',4\.5\)/);
  assert.match(smoke,/Runtime\.callFunctionOn/);
  assert.doesNotMatch(smoke,/JSON\.stringify\(selector\)/);
  assert.doesNotMatch(smoke,/expression:\s*`/);
  assert.doesNotMatch(smoke,/expression:\s*[^'"]/);
  assert.match(smoke,/Emulation\.setFocusEmulationEnabled/);
  assert.match(smoke,/__reactProps\$/);
  assert.doesNotMatch(smoke,/window\.next\?\.version/);
  assert.match(smoke,/Input\.dispatchMouseEvent/);
  assert.match(smoke,/scrollWidth<=window\.innerWidth\+1/);
  assert.match(smoke,/championship is protected/);
});

test('contrast helper computes WCAG luminance from synthetic RGB and boundary ratios',()=>{
  assert.equal(contrastRatio(parseColor('rgb(255, 255, 255)'),parseColor('rgb(255, 255, 255)')),1);
  assert.ok(contrastRatio(parseColor('#526e83'),parseColor('#ffffff'))>=5.3);
  assert.ok(contrastRatio(parseColor('rgb(78, 110, 131)'),parseColor('rgb(255, 255, 255)'))>4.5);
  assert.ok(contrastRatio(parseColor('rgb(79, 107, 128)'),parseColor('rgb(234, 242, 246)'))>4.5);
  assert.ok(contrastRatio(parseColor('rgb(120, 144, 158)'),parseColor('rgb(255, 255, 255)'))<4.5);
  assert.ok(contrastRatio(parseColor('rgb(130, 155, 170)'),parseColor('rgb(255, 255, 255)'))<4.5);
  assert.throws(()=>parseColor('not-a-color'));
});

test('light-theme stat captions and workspace label retain WCAG AA text contrast',()=>{
  const read=p=>readFileSync(new URL(p,import.meta.url),'utf8');
  const css=read('../app/globals.css');
  const rule=(selector)=>{
    const escaped=selector.replace(/[.*+?^${}()|[\]\\]/g,'\\$&');
    const match=css.match(new RegExp(escaped+'\\{([^}]*)\\}'));
    assert.ok(match,`CSS rule not found: ${selector}`);
    return match[1];
  };
  const color=(declarations,property)=>{
    const match=declarations.match(new RegExp(`(?:^|;)\\s*${property}\\s*:\\s*(#[0-9a-fA-F]{6})\\b`));
    assert.ok(match,`${property} hex color not found`);
    return match[1].toLowerCase();
  };
  const luminance=(hex)=>{
    const channels=[1,3,5].map(i=>parseInt(hex.slice(i,i+2),16)/255)
      .map(v=>v<=.04045?v/12.92:((v+.055)/1.055)**2.4);
    return .2126*channels[0]+.7152*channels[1]+.0722*channels[2];
  };
  const contrast=(foreground,background)=>{
    const a=luminance(foreground),b=luminance(background);
    return (Math.max(a,b)+.05)/(Math.min(a,b)+.05);
  };
  const assertAA=(foreground,background)=>{
    const ratio=contrast(foreground,background);
    assert.ok(ratio>=4.5,`${foreground} on ${background} is ${ratio.toFixed(3)}:1, expected >=4.5:1`);
  };

  const lightStatSmall=color(rule(':root[data-theme=light] .stat small'),'color');
  const lightWorkspaceLabel=color(rule(':root[data-theme=light] .workspace-label'),'color');
  const statGradient=rule(':root[data-theme=light] .stat,:root[data-theme=light] .panel');
  const lightStatBackgrounds=[...statGradient.matchAll(/#[0-9a-fA-F]{6}\b/g)].map(m=>m[0].toLowerCase());
  assert.deepEqual(lightStatBackgrounds,['#ffffff','#f8fbfd']);
  const lightSidebarBackground=color(rule(':root[data-theme=light] .sidebar'),'background');
  assert.equal(lightSidebarBackground,'#eaf2f6');

  assertAA(lightStatSmall,lightStatBackgrounds[0]);
  assertAA(lightStatSmall,lightStatBackgrounds[1]);
  assertAA(lightWorkspaceLabel,lightSidebarBackground);

  assert.equal(color(rule('.stat small'),'color'),'#78909e');
  assert.equal(color(rule('.workspace-label'),'color'),'#738595');
});
