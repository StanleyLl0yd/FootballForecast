// Server-side protocol helper. Never expose a signing key to browser code.
import {createHmac, randomUUID} from 'node:crypto';

const PATH = '/api/m4-window';
const DOMAIN = 'footballforecast:m4-window-dispatch:v1\n';

type Config = {
  enabled: boolean;
  appBaseUrl?: string;
  workerUrl?: string;
  ownerKey?: string;
};

type Result = {status: number; code: string};

export function ownerWindowRefreshEnabled(env: Record<string, string | undefined>): boolean {
  return env.VERCEL_ENV === 'production' && env.VERCEL_GIT_COMMIT_REF === 'main' &&
    env.M4_WINDOW_OWNER_ENABLED === 'true';
}

export function signOwnerWindowRequest(key: string, issuedAt: number, requestId: string) {
  if (!/^[a-f0-9]{64}$/.test(key) || !Number.isSafeInteger(issuedAt) || issuedAt < 1 ||
      !/^[a-f0-9]{8}-[a-f0-9]{4}-4[a-f0-9]{3}-[89ab][a-f0-9]{3}-[a-f0-9]{12}$/.test(requestId)) {
    throw new Error('M4_SIGNING_REFUSED');
  }
  const body = JSON.stringify({version: 1, origin: 'OWNER', request_id: requestId,
    issued_at: issuedAt, purpose: 'WINDOW_CAPTURE'});
  const signature = createHmac('sha256', Buffer.from(key, 'hex'))
    .update(DOMAIN + 'OWNER\n' + requestId + '\n' + issuedAt, 'ascii').digest('hex');
  return {body, signature};
}

function trustedUrl(value: string | undefined, worker: boolean): URL | null {
  try {
    const url = new URL(value ?? '');
    if (url.protocol !== 'https:' || url.username || url.password || url.search || url.hash ||
        (worker && url.pathname !== PATH)) return null;
    return url;
  } catch { return null; }
}

const REFUSED = {status: 403, code: 'REFUSED'};
const UNKNOWN = {status: 503, code: 'UNKNOWN'};
const MAX_REPLY = 128;

async function boundedMarker(response: Response): Promise<string> {
  const reader = response.body?.getReader();
  if (!reader) return '';
  const chunks: Uint8Array[] = [];
  let size = 0;
  try {
    for (;;) {
      const {done, value} = await reader.read();
      if (done) break;
      size += value.byteLength;
      if (size > MAX_REPLY) return '';
      chunks.push(value);
    }
    return Buffer.concat(chunks).toString('utf8');
  } finally {
    await reader.cancel().catch(() => undefined);
    reader.releaseLock();
  }
}

export async function requestOwnerWindowRefresh(
  request: Request,
  config: Config,
  isOwner: () => Promise<boolean>,
  dispatch: typeof fetch = fetch,
): Promise<Result> {
  const app = trustedUrl(config.appBaseUrl, false);
  if (!app || request.method !== 'POST' || request.headers.get('origin') !== app.origin ||
      new URL(request.url).search || request.body !== null) return REFUSED;
  try {
    if (!(await isOwner())) return REFUSED;
  } catch { return REFUSED; }
  const worker = trustedUrl(config.workerUrl, true);
  if (!config.enabled || !worker || !config.ownerKey || !/^[a-f0-9]{64}$/.test(config.ownerKey)) {
    return {status: 503, code: 'UNAVAILABLE'};
  }
  try {
    const signed = signOwnerWindowRequest(config.ownerKey, Math.floor(Date.now() / 1000), randomUUID());
    const res = await dispatch(worker, {
      method: 'POST', headers: {'Content-Type': 'application/json', 'X-M4-Signature': signed.signature},
      body: signed.body, redirect: 'error', cache: 'no-store', signal: AbortSignal.timeout(270_000),
    });
    const marker = await boundedMarker(res);
    if (res.status === 200 && marker === 'M4_WINDOW_CYCLE_COMPLETED_PRIVATE') {
      return {status: 200, code: 'COMPLETED'};
    }
    if (res.status === 403 && marker === 'M4_DISPATCH_REFUSED') return REFUSED;
    if (res.status === 409 && marker === 'M4_WINDOW_BUSY') return {status: 409, code: 'BUSY'};
    if (res.status === 409 && marker === 'M4_WINDOW_REPLAY_REFUSED') return {status: 409, code: 'REFUSED'};
    if (res.status === 503 && marker === 'M4_WINDOW_PARTIAL_FAILURE') return {status: 503, code: 'PARTIAL'};
    if (res.status === 503 && marker === 'M4_WINDOW_NOT_INSTALLED') return {status: 503, code: 'UNAVAILABLE'};
    return UNKNOWN;
  } catch { return UNKNOWN; }
}
