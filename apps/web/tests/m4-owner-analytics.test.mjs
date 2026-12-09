import assert from 'node:assert/strict';
import {test} from 'node:test';
import {readFileSync} from 'node:fs';
import {X509Certificate} from 'node:crypto';
import {analyticsConnection, SUPABASE_ROOT_CA} from '../lib/owner-analytics-connection.ts';
import {parseOwnerScope,parseOwnerSnapshot} from '../lib/owner-analytics-contract.ts';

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
test('dedicated connection rejects privileged accounts, foreign hosts and TLS overrides',()=>{
  const project='https://abcdefghijklmnopqrst.supabase.co';
  const direct=new URL('postgresql://db.abcdefghijklmnopqrst.supabase.co:5432/postgres');
  direct.username='ff_owner_analytics';
  direct.password=['synthetic','test','password'].join('-');
  const valid=direct.toString();
  assert.equal(analyticsConnection(valid,project)?.username,'ff_owner_analytics');
  const sessionPool=new URL('postgresql://aws-0-eu-central-1.pooler.supabase.com:5432/postgres');
  sessionPool.username='ff_owner_analytics.abcdefghijklmnopqrst';
  sessionPool.password=direct.password;
  const pool=sessionPool.toString();
  assert.equal(analyticsConnection(pool,project)?.port,5432);
  for(const bad of [valid.replace('ff_owner_analytics','postgres'),valid+'?sslmode=disable',
    valid.replace('db.abcdefghijklmnopqrst.supabase.co','attacker.example'),
    valid.replace(':5432',':6543'),pool.replace('abcdefghijklmnopqrst','zyxwvutsrqponmlkjihg')])
    assert.equal(analyticsConnection(bad,project),null);
  assert.equal(analyticsConnection(valid,undefined),null);
});
test('bundled Supabase CA matches the canonical pinned certificate',()=>{
  const canonical=readFileSync(new URL('../../../security/certs/supabase-root-2021-ca.crt',import.meta.url),'utf8');
  assert.equal(SUPABASE_ROOT_CA,canonical);
  assert.equal(new X509Certificate(SUPABASE_ROOT_CA).fingerprint256.replaceAll(':','').toLowerCase(),
    '807025ad50d4ed219d2c9c7d299c004f824eb00cf7f65afef607d07b72e6cafa');
});
test('only the protected server reader accesses the database, without cache or logs',()=>{
  const reader=readFileSync(new URL('../lib/owner-analytics.ts',import.meta.url),'utf8');
  const route=readFileSync(new URL('../app/(console)/admin/analytics/page.tsx',import.meta.url),'utf8');
  assert.match(reader,/import 'server-only'/);
  assert.ok(reader.indexOf('await requireOwner()')<reader.indexOf('const raw=process.env'));
  assert.ok(reader.indexOf('await requireOwner()')<reader.indexOf('sql=postgres('));
  assert.match(reader,/ssl:\{ca:SUPABASE_ROOT_CA,rejectUnauthorized:true,servername:connection\.host\}/);
  assert.match(reader,/sql\.begin\('read only'/);
  assert.match(reader,/ff_owner_analytics_snapshot\(\$\{scope\.round\},\$\{scope\.team\}\)/);
  assert.doesNotMatch(reader,/console\.(log|error|warn)|service_role|SUPABASE_SERVICE|NEXT_PUBLIC.*DATABASE_URL/);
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

test('pooler metadata check is owner-gated and emits only a validated public cluster index or fixed status',()=>{
  const workflow=readFileSync(new URL('../../../.github/workflows/m4-owner-window-capture.yml',import.meta.url),'utf8');
  const job=workflow.split('  owner-analytics-pooler-metadata:')[1];
  assert.ok(job);
  for(const gate of ["github.ref == 'refs/heads/main'","github.event.issue.number == 304",
    "github.event.comment.user.id == 131160519","github.event.comment.author_association == 'OWNER'",
    "github.event.comment.body == '/m4-owner-analytics-pooler-check'",'!github.event.issue.pull_request',
    "github.event_name == 'issue_comment'",'permissions: {}','environment: m1-source-import'])
    assert.ok(job.includes(gate),gate);
  assert.deepEqual([...job.matchAll(/secrets\.([A-Z0-9_]+)/g)].map(m=>m[1]),['M1_PGHOST']);
  assert.ok(job.includes('^aws-(0|[1-9][0-9]{0,2})-eu-central-1\\.pooler\\.supabase\\.com
  assert.match(job,/M4_OWNER_ANALYTICS_POOLER_METADATA_UNVERIFIED/);
  assert.doesNotMatch(job,/uses:|curl |psql |python |echo.*CONFIGURED_HOST|print.*CONFIGURED_HOST|BASH_REMATCH\[0\]/);
});
));
  assert.ok(job.includes('printf \'M4_OWNER_ANALYTICS_POOLER_CLUSTER_INDEX=%s\\n\' "${BASH_REMATCH[1]}"'));
  assert.match(job,/M4_OWNER_ANALYTICS_DIRECT_HOST_ONLY/);
  assert.match(job,/M4_OWNER_ANALYTICS_POOLER_METADATA_UNVERIFIED/);
  assert.doesNotMatch(job,/uses:|curl |psql |python |echo.*CONFIGURED_HOST|print.*CONFIGURED_HOST/);
});
