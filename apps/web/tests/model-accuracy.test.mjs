import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {test} from 'node:test';
import {selectModelAccuracy} from '../lib/model-accuracy.ts';

const row={scope:'ALL_WINDOW_FIXTURES',tracked_fixtures:8,forecasts:6,abstentions:2,
  preliminary_scored:0,forecast_coverage:.75,evaluated_forecast_fraction:0,
  mean_log_loss:null,mean_brier:null,mean_rps:null,prior_log_loss:null,prior_brier:null,
  prior_rps:null,log_loss_delta:null,brier_delta:null,rps_delta:null};
const strict={...row,scope:'ALL_STORED_COHORTS',preliminary_scored:3,
  evaluated_forecast_fraction:.5,mean_log_loss:1.1,prior_log_loss:1.2,log_loss_delta:-.1};
test('use exact separate aggregate rows; never sum rounds or invent a missing score',()=>{
  assert.deepEqual(selectModelAccuracy({window_metrics:[{...row,scope:'RPL_2026_27_R18'},row],
    strict_metrics:[strict]}),{window:row,strict});
  assert.deepEqual(selectModelAccuracy({window_metrics:[row,row],strict_metrics:[]}),
    {window:null,strict:null});
  assert.deepEqual(selectModelAccuracy({window_metrics:[strict],strict_metrics:[row]}),
    {window:null,strict:null});
});
test('models route uses guarded actual reads only after owner authentication',()=>{
  const read=path=>readFileSync(new URL(path,import.meta.url),'utf8');
  const page=read('../app/(console)/models/page.tsx');
  assert.match(page,/import 'server-only'/);
  assert.match(page,/dynamic='force-dynamic'/);
  assert.match(page,/revalidate=0/);
  assert.match(page,/isOwner=await ownerAccess\(\)/);
  assert.match(page,/isOwner\?await readOwnerAnalytics\(\{round:0,team:''\}\):null/);
  assert.match(page,/data\?\.state==='ready'\?data\.snapshot:null/);
  assert.match(page,/accuracy&&/);
  assert.match(page,/metrics\.preliminary_scored===0/);
  assert.match(page,/Публичная публикация запрещена/);
  assert.match(page,/href="\/admin\/research"/);
  assert.doesNotMatch(page,/use client|service_role|storedReplayEvidence|ResearchLockViewer/);
  assert.match(read('../app/(console)/analytics/page.tsx'),/redirect\('\/models#accuracy'\)/);
  const reader=read('../lib/owner-analytics.ts');
  assert.ok(reader.indexOf('await requireOwner()')<reader.indexOf("rpc('ff_owner_analytics_rpc'"));
});
