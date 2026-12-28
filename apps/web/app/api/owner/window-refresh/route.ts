import 'server-only';
import {ownerAccess} from '@/lib/auth';
import {ownerWindowRefreshEnabled, requestOwnerWindowRefresh} from '@/lib/window-owner-dispatch';

export const dynamic = 'force-dynamic';
export const maxDuration = 300;

export async function POST(request: Request) {
  const result = await requestOwnerWindowRefresh(request, {
    enabled: ownerWindowRefreshEnabled(process.env),
    appBaseUrl: process.env.APP_BASE_URL,
    workerUrl: process.env.M4_WINDOW_WORKER_URL,
    ownerKey: process.env.M4_WINDOW_OWNER_KEY,
  }, ownerAccess);
  return Response.json({code: result.code}, {
    status: result.status,
    headers: {'Cache-Control': 'no-store', 'X-Content-Type-Options': 'nosniff'},
  });
}
