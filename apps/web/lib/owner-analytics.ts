import 'server-only';
import {configured,serverClient,requireOwner} from './auth';
import {parseOwnerSnapshot, type Scope, type Snapshot} from './owner-analytics-contract';

export type AnalyticsRead = {state:'ready';snapshot:Snapshot}|{state:'not_configured'|'unavailable'};

export async function readOwnerAnalytics(scope:Scope):Promise<AnalyticsRead> {
  // Existing OAuth check precedes the request. The RPC independently checks
  // current trusted GitHub identity and session inside PostgreSQL.
  await requireOwner(scope.team==='zenit'?'zenit':'forecasts');
  if(!configured())return {state:'not_configured'};
  try {
    const supabase=await serverClient();
    const {data,error}=await supabase.rpc('ff_owner_analytics_rpc',{
      p_round:scope.round,p_team:scope.team,
    }).abortSignal(AbortSignal.timeout(8000));
    if(error)return {state:'unavailable'};
    const snapshot=parseOwnerSnapshot(data);
    return snapshot?{state:'ready',snapshot}:{state:'unavailable'};
  } catch {
    // No session token, provider error, private row or response is logged.
    return {state:'unavailable'};
  }
}
