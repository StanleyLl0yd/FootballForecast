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
if(!Object.hasOwn(snapshot,'current_catalog'))
  throw new Error('Current catalog projection missing');
const today=new Date(Date.now()+3*60*60*1000).toISOString().slice(0,10);
if(today>='2026-07-01'&&today<'2027-07-01'
  &&(snapshot.current_catalog?.agreed_finished!==1||snapshot.current_catalog?.agreed_scheduled!==1
    ||!Array.isArray(snapshot.current_catalog?.supplements)))
  throw new Error('Latest synthetic current catalog missing');
if(!Array.isArray(snapshot.round_refreshes))throw new Error('Round refresh projection missing');
if(snapshot.window_forecasts.some(f=>f.revision===1)&&snapshot.round_refreshes.length!==1)
  throw new Error('Synthetic baseline recheck missing');
if(!Array.isArray(snapshot.cold_start_forecasts))throw new Error('Cold-start projection missing');
if(snapshot.window_forecasts.some(f=>f.entry_kind==='ABSTAIN')&&snapshot.cold_start_forecasts.length!==1)
  throw new Error('Synthetic separate cold-start forecast missing');
if(!Array.isArray(snapshot.current_form_forecasts)||!Array.isArray(snapshot.current_form_metrics)
  ||(snapshot.current_form_metrics.length>0&&!snapshot.current_form_metrics.some(m=>m.stage==='LATEST_VS_FIRST')))
  throw new Error('Current form projections missing');
if(snapshot.window_forecasts.some(f=>f.entry_kind==='FORECAST')&&today>='2026-07-01'
  &&snapshot.current_form_forecasts.length!==1)throw new Error('Synthetic form revision missing');
console.log('PASS: disposable scoped SQL response accepted by owner web contract');

if(!Array.isArray(snapshot.rpl_rest_coverage)||snapshot.rpl_rest_coverage.length!==3)
  throw new Error('Calendar context coverage projection missing');

if(!snapshot.cold_start_metrics||snapshot.cold_start_metrics.scored!==0
  ||snapshot.cold_start_metrics.cold_ll!==null
  ||snapshot.cold_start_metrics.captured!==snapshot.cold_start_forecasts.length)
  throw new Error('Pending scoped cold-start evaluation missing or fabricated');
