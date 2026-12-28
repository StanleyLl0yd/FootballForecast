import assert from 'node:assert/strict';
import {test} from 'node:test';
import {ownerWindowRefreshEnabled, requestOwnerWindowRefresh, signOwnerWindowRequest} from '../lib/window-owner-dispatch.ts';

const id = 'cced178a-a915-42b2-8979-97ad35f03824';
const key = '61'.repeat(32);
const config = {
  enabled: true, appBaseUrl: 'https://owner.example',
  workerUrl: 'https://worker.example/api/m4-window', ownerKey: key,
};
const request = (origin='https://owner.example', init={}) => new Request(
  'https://owner.example/api/owner/window-refresh',
  {method: 'POST', headers: {origin}, ...init},
);
const noDispatch = async () => { throw new Error('unexpected dispatch'); };

test('manual dispatch configuration can activate only on production main', () => {
  const env = {VERCEL_ENV:'production', VERCEL_GIT_COMMIT_REF:'main', M4_WINDOW_OWNER_ENABLED:'true'};
  assert.equal(ownerWindowRefreshEnabled(env), true);
  for (const override of [{VERCEL_ENV:'preview'}, {VERCEL_ENV:undefined},
    {VERCEL_GIT_COMMIT_REF:'feature'}, {VERCEL_GIT_COMMIT_REF:undefined},
    {M4_WINDOW_OWNER_ENABLED:'false'}, {M4_WINDOW_OWNER_ENABLED:undefined}]) {
    assert.equal(ownerWindowRefreshEnabled({...env,...override}), false);
  }
});

test('canonical signing matches worker protocol', () => {
  const value = signOwnerWindowRequest(key, 1797897600, id);
  // Independently computed Python hmac.digest protocol vector.
  assert.equal(value.signature, 'cdab2533c0baa2908a0a6d998813068767a88c2f401d8868fdb8a722f3e3cc2b');
  assert.deepEqual(JSON.parse(value.body), {
    version: 1, origin: 'OWNER', request_id: id,
    issued_at: 1797897600, purpose: 'WINDOW_CAPTURE',
  });
  assert.throws(() => signOwnerWindowRequest('secret', 1, id));
  assert.throws(() => signOwnerWindowRequest(key, 1, 'not-an-id'));
});

test('wrong origin, request body, anonymous owner and auth errors cannot dispatch', async () => {
  let count = 0;
  const auth = async () => { count++; return true; };
  for (const bad of [request('https://other.example'), request('null'),
    request('https://owner.example', {body: 'a'}), new Request('https://owner.example')]) {
    assert.equal((await requestOwnerWindowRefresh(bad, config, auth, noDispatch)).code, 'REFUSED');
  }
  assert.equal(count, 0);
  for (const nonOwner of [async () => false, async () => { throw new Error('private'); }]) {
    assert.equal((await requestOwnerWindowRefresh(request(), config, nonOwner, noDispatch)).code, 'REFUSED');
  }
});

test('disabled and malformed trusted configuration fail closed', async () => {
  for (const override of [{enabled:false}, {ownerKey:'bad'},
    {workerUrl:'http://worker.example/api/m4-window'}, {workerUrl:'https://worker.example/elsewhere'},
    {workerUrl:'https://user:pass@worker.example/api/m4-window'}]) {
    const result = await requestOwnerWindowRefresh(request(), {...config,...override}, async()=>true, noDispatch);
    assert.deepEqual(result, {status:503,code:'UNAVAILABLE'});
  }
});

test('only signed OWNER request to configured endpoint, no redirects or retries', async () => {
  let calls = 0;
  const result = await requestOwnerWindowRefresh(request(), config, async()=>true, async(url, options)=>{
    calls++;
    assert.equal(String(url), config.workerUrl);
    assert.equal(options.redirect, 'error');
    assert.equal(options.cache, 'no-store');
    const body = JSON.parse(options.body);
    assert.equal(body.origin, 'OWNER');
    assert.ok(Math.abs(body.issued_at - Math.floor(Date.now()/1000)) <= 2);
    assert.equal(options.headers['X-M4-Signature'],
      signOwnerWindowRequest(key, body.issued_at, body.request_id).signature);
    return new Response('M4_WINDOW_CYCLE_COMPLETED_PRIVATE', {status:200});
  });
  assert.equal(calls, 1);
  assert.deepEqual(result,{status:200,code:'COMPLETED'});
});

test('confirmed busy/partial response and unknown timeout remain distinguishable', async () => {
  for (const [status,marker,code] of [
    [403,'M4_DISPATCH_REFUSED','REFUSED'], [409,'M4_WINDOW_BUSY','BUSY'], [503,'M4_WINDOW_PARTIAL_FAILURE','PARTIAL'],
    [503,'M4_WINDOW_NOT_INSTALLED','UNAVAILABLE'], [500,'private secret','UNKNOWN'],
    [200,'private secret'.repeat(50),'UNKNOWN'], [200,'M4_WINDOW_BUSY','UNKNOWN'],
  ]) {
    const result = await requestOwnerWindowRefresh(request(), config, async()=>true,
      async()=>new Response(marker,{status}));
    assert.equal(result.code,code);
  }
  let calls = 0;
  const result = await requestOwnerWindowRefresh(request(), config, async()=>true,
    async()=>{ calls++; throw new Error('timeout'); });
  assert.deepEqual(result,{status:503,code:'UNKNOWN'});
  assert.equal(calls,1);
});
