import 'server-only';
import postgres from 'postgres';
import {requireOwner} from './auth';
import {analyticsConnection, SUPABASE_ROOT_CA} from './owner-analytics-connection';
import {parseOwnerSnapshot, type Scope, type Snapshot} from './owner-analytics-contract';

export type AnalyticsRead = {state:'ready';snapshot:Snapshot}|{state:'not_configured'|'unavailable'};

export async function readOwnerAnalytics(scope:Scope):Promise<AnalyticsRead> {
  // Auth redirects must not be caught and converted into data responses.
  await requireOwner();
  const raw=process.env.FF_OWNER_ANALYTICS_DATABASE_URL;
  if(!raw)return {state:'not_configured'};
  const connection=analyticsConnection(raw,process.env.NEXT_PUBLIC_SUPABASE_URL);
  if(!connection)return {state:'unavailable'};
  let sql:ReturnType<typeof postgres>|undefined;
  try {
    sql=postgres({
      ...connection,ssl:{ca:SUPABASE_ROOT_CA,rejectUnauthorized:true,servername:connection.host},
      max:1,prepare:false,connect_timeout:5,idle_timeout:5,
      onnotice:()=>{},
    });
    const value=await sql.begin('read only',async tx=>{
      await tx`set local statement_timeout = '8000ms'`;
      const [identity]=await tx`select current_user as username`;
      if(identity?.username!=='ff_owner_analytics')return null;
      const [row]=await tx`select ff_private.ff_owner_analytics_snapshot(${scope.round},${scope.team}) as snapshot`;
      return row?.snapshot;
    });
    const snapshot=parseOwnerSnapshot(value);
    return snapshot?{state:'ready',snapshot}:{state:'unavailable'};
  } catch {
    // Never log a driver exception, connection string, query result or row.
    return {state:'unavailable'};
  } finally {
    try {await sql?.end({timeout:1});} catch { /* No private diagnostic output. */ }
  }
}
