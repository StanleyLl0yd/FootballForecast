// Input comes only from the rollback-only disposable PG17 fixture.
import {readFileSync} from 'node:fs';
import {parseOwnerSnapshot} from '../apps/web/lib/owner-analytics-contract.ts';
let snapshot;
try {
  snapshot=parseOwnerSnapshot(JSON.parse(readFileSync(0,'utf8')));
} catch {
  // Do not print the row or parser error.
}
if(!snapshot)throw new Error('Disposable SQL analytics response failed web contract validation');
if(snapshot.window_forecasts.some(f=>f.entry_kind==='FORECAST'&&f.derived_top_scorelines?.length!==3))
  throw new Error('Synthetic forecast markets missing');
if(snapshot.window_metrics.some(m=>m.preliminary_scored===0&&m.mean_log_loss!==null))
  throw new Error('Pending synthetic cohort has invented score');
console.log('PASS: disposable scoped SQL response accepted by owner web contract');
