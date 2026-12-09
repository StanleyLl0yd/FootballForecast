import assert from 'node:assert/strict';
import {test} from 'node:test';
import {readFileSync} from 'node:fs';
import {inspectRecordedM4OwnerStatus} from '../lib/m4-owner-status.mjs';

const snapshot = JSON.parse(readFileSync(new URL('../../../docs/M4_OWNER_AGGREGATE_2026-11-24.json',
  import.meta.url), 'utf8'));

test('dated aggregate is not live verification or authorization', () => {
  const view = inspectRecordedM4OwnerStatus(snapshot);
  assert.ok(view);
  assert.equal(view.recordedDate, '2026-11-24');
  assert.equal(view.gatesAccepted, 5);
  assert.equal(view.forecast + view.abstain, view.shadowEntries);
  assert.equal(view.timeProofs, view.captures);
  for (const flag of ['liveVerified','playedFinalAttested','scoringAuthorized','publicationAuthorized'])
    assert.equal(view[flag], false);
  assert.ok(Object.isFrozen(view));
  assert.equal(view.clubRun,
    'https://github.com/StanleyLl0yd/FootballForecast/actions/runs/45341933790');
  assert.ok(!Object.hasOwn(view, 'clubBatchSha256'));
});

test('modified or extended evidence fails closed', () => {
  for (const patch of [
    {forecast: 8}, {abstain: 0}, {clubBodies: '8'}, {gatesAccepted: 8},
    {clubRunId: 'https://attacker.example'}, {clubBatchSha256: 'a'.repeat(64)},
    {observedDateUtc: '2026-11-25'}, {modelApproved: true},
    {playedFinalAttested: true}, {kdkClearanceAttested: true},
    {holdoutRead: true}, {scoringAuthorized: true}, {publicationAuthorized: true},
    {privateForecasts: [0.2,0.3,0.5]}, {a6Tables: 2}, {extra: false},
  ]) assert.equal(inspectRecordedM4OwnerStatus({...snapshot,...patch}), null);
  const missing = {...snapshot};
  delete missing.captures;
  assert.equal(inspectRecordedM4OwnerStatus(missing), null);
  for (const bad of [null,[],true,'snapshot']) assert.equal(inspectRecordedM4OwnerStatus(bad),null);
});

test('route authorizes owner before inspecting and has no privileged controls', () => {
  const route = readFileSync(new URL('../app/(console)/admin/prospective/page.tsx',import.meta.url),'utf8');
  assert.match(route,/import 'server-only'/);
  assert.match(route,/await requireOwner\(\);\s+const summary = inspectRecordedM4OwnerStatus/);
  assert.match(route,/dynamic = 'force-dynamic'/);
  for (const bad of ['use client','use server','<form','<button','fetch(', 'serverClient('])
    assert.ok(!route.includes(bad),bad);
});

test('owner route distinguishes successful preliminary evaluation from historical A5 and strict A6', () => {
  const route = readFileSync(new URL('../app/(console)/admin/prospective/page.tsx',import.meta.url),'utf8');
  assert.match(route,/R15 · Предварительная оценка · 07\.12\.2026/);
  assert.match(route,/Приватные агрегаты<\/span><strong>1<\/strong>/);
  assert.match(route,/FORCE RLS · таблицы M4<\/span><strong>5\/5<\/strong>/);
  assert.match(route,/actions\/runs\/47818483438/);
  assert.match(route,/issues\/304#issuecomment-7481799695/);
  assert.match(route,/строгие A6–A8 открыты/);
  assert.match(route,/Численные метрики и число оценённых прогнозов здесь не выводятся/);
  assert.match(route,/Архив A5 · состояние на/);
  assert.doesNotMatch(route,/Метрики проспективного качества отсутствуют/);
  assert.ok(route.indexOf('await requireOwner()') < route.indexOf('R15 · Предварительная оценка'));
  assert.doesNotMatch(route,/createClient\s*\(|service_role|INSERT INTO|execute_sql|ff_private\./i);
});

test('owner route links the verified window lifecycle without claiming live data or final settlement', () => {
  const route = readFileSync(new URL('../app/(console)/admin/prospective/page.tsx',import.meta.url),'utf8');
  assert.match(route,/R18 · Предварительные прогнозы · 09\.12\.2026/);
  assert.match(route,/actions\/runs\/48255303998/);
  assert.match(route,/actions\/runs\/48274546576/);
  assert.match(route,/m4_owner_window_forecasts\.sql/);
  assert.match(route,/m4_owner_window_evaluation\.sql/);
  assert.match(route,/m4_owner_window_schedule_history\.sql/);
  assert.match(route,/Точный час начала не придуман/);
  assert.ok(route.indexOf('await requireOwner()') < route.indexOf('R18 · Предварительные прогнозы'));
  assert.doesNotMatch(route,/createClient\s*\(|service_role|INSERT INTO|execute_sql|ff_private\./i);
});
