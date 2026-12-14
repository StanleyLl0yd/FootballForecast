import type {Metrics,Snapshot} from './owner-analytics-contract';

// Use exact all-cohort rows, not round sums or a mixture of the two ledgers.
function uniqueAggregate(rows:readonly Metrics[],scope:string):Metrics|null {
  const matches=rows.filter(row=>row.scope===scope);
  return matches.length===1?matches[0]:null;
}

export function selectModelAccuracy(snapshot:Pick<Snapshot,'window_metrics'|'strict_metrics'>){
  return {
    window:uniqueAggregate(snapshot.window_metrics,'ALL_WINDOW_FIXTURES'),
    strict:uniqueAggregate(snapshot.strict_metrics,'ALL_STORED_COHORTS'),
  };
}
