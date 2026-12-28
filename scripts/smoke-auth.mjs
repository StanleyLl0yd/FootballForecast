// Node 22 HTTP integration smoke for a built Next.js production server.
// No Supabase account, OAuth token, real user or external network access needed.
import assert from 'node:assert/strict';
import { spawn, execFile } from 'node:child_process';
import { createRequire } from 'node:module';
import { createServer } from 'node:net';
import { resolve, join } from 'node:path';
import { mkdtemp, readFile, rm } from 'node:fs/promises';
import { tmpdir } from 'node:os';
import { promisify } from 'node:util';
import { setTimeout as delay } from 'node:timers/promises';

const require = createRequire(import.meta.url);
const appDir = resolve('apps/web');
const nextBin = require.resolve('next/dist/bin/next');
const execFileAsync = promisify(execFile);

async function availablePort() {
  const server = createServer();
  await new Promise((ok, fail) => server.once('error', fail).listen(0, '127.0.0.1', ok));
  const port = server.address().port;
  await new Promise((ok, fail) => server.close(err => err ? fail(err) : ok()));
  return port;
}

function parseRgb(value) {
  const match=String(value).match(/rgba?\((\d+),\s*(\d+),\s*(\d+)(?:,\s*([\d.]+))?\)/i);
  assert.ok(match,`expected rgb color, got ${value}`);
  return {r:+match[1],g:+match[2],b:+match[3],a:match[4]===undefined?1:+match[4]};
}
function luminance(rgb) {
  const channels=[rgb.r,rgb.g,rgb.b].map(value=>value/255)
    .map(value=>value<=.04045?value/12.92:((value+.055)/1.055)**2.4);
  return .2126*channels[0]+.7152*channels[1]+.0722*channels[2];
}
function contrastRatio(foreground,background) {
  const a=luminance(parseRgb(foreground)),b=luminance(parseRgb(background));
  return (Math.max(a,b)+.05)/(Math.min(a,b)+.05);
}
function screenshotContrast(style,background) {
  assert.equal(style.outlineStyle,'solid','focus outline must be a solid line');
  assert.ok(parseFloat(style.outlineWidth)>=2,'focus outline must be at least 2px');
  assert.ok(contrastRatio(style.outlineColor,background)>=3,
    `focus outline contrast must be >=3:1 (${style.outlineColor} on ${background})`);
}

async function runAccessibilitySmoke(origin) {
  const binary=process.env.FF_BROWSER_BIN||'google-chrome';
  const port=await availablePort();
  const profile=await mkdtemp(join(tmpdir(),'footballforecast-cdp-'));
  const args=['--headless=new','--no-sandbox','--disable-gpu','--disable-dev-shm-usage',
    '--disable-background-networking','--no-first-run','--no-default-browser-check',
    '--no-proxy-server',`--remote-debugging-port=${port}`, '--remote-allow-origins=*',
    `--user-data-dir=${profile}`,'about:blank'];
  const chrome=spawn(binary,args,{stdio:['ignore','ignore','ignore'],detached:process.platform!=='win32'});
  let launchError;
  chrome.on('error',error=>{launchError=error;});
  let ws;
  let nextId=1;
  const pending=new Map();
  const events=[];
  const send=(method,params={})=>new Promise((resolve,reject)=>{
    const id=nextId++;
    const timer=setTimeout(()=>{pending.delete(id);reject(new Error(`CDP timeout: ${method}`));},10000);
    pending.set(id,{resolve,reject,timer});
    try{ws.send(JSON.stringify({id,method,params}));}catch(error){clearTimeout(timer);pending.delete(id);reject(error);}
  });
  const waitEvent=method=>new Promise((resolve,reject)=>{
    const timer=setTimeout(()=>reject(new Error(`CDP event timeout: ${method}`)),10000);
    const poll=setInterval(()=>{
      const index=events.findIndex(event=>event.method===method);
      if(index<0)return;
      clearInterval(poll);clearTimeout(timer);
      resolve(events.splice(index,1)[0]);
    },20);
  });
  const evaluate=async expression=>{
    const result=await send('Runtime.evaluate',{expression,returnByValue:true,awaitPromise:true});
    if(result.exceptionDetails)throw new Error(`CDP evaluation failed: ${result.exceptionDetails.text}`);
    return result.result?.result?.value;
  };
  const tabKey=async()=>{
    await send('Input.dispatchKeyEvent',{type:'keyDown',key:'Tab',code:'Tab',windowsVirtualKeyCode:9,nativeVirtualKeyCode:9});
    await send('Input.dispatchKeyEvent',{type:'keyUp',key:'Tab',code:'Tab',windowsVirtualKeyCode:9,nativeVirtualKeyCode:9});
  };
  const navigate=async path=>{
    events.length=0;
    await send('Page.navigate',{url:`${origin}${path}`});
    await waitEvent('Page.loadEventFired');
  };
  const waitFor=async (expression,timeout=10000)=>{
    const started=Date.now();
    while(Date.now()-started<timeout){
      if(await evaluate(expression))return;
      await delay(50);
    }
    throw new Error(`CDP wait timed out: ${expression}`);
  };
  const focusCheck=async (selector,expectedBackground,useTab=false)=>{
    await waitFor(`!!document.querySelector(${JSON.stringify(selector)})`);
    if(!useTab)await evaluate(`document.querySelector(${JSON.stringify(selector)}).focus()`);
    assert.equal(await evaluate(`document.querySelector(${JSON.stringify(selector)}).matches(':focus-visible')`),true,
      `${selector} must be keyboard focus-visible`);
    const style=await evaluate(`(()=>{const e=document.querySelector(${JSON.stringify(selector)});const s=getComputedStyle(e);return {outlineStyle:s.outlineStyle,outlineWidth:s.outlineWidth,outlineColor:s.outlineColor}})()`);
    const background=await evaluate(`(()=>{const e=document.querySelector(${JSON.stringify(selector)});let p=e;while(p){const c=getComputedStyle(p).backgroundColor;if(c&&c!=='rgba(0, 0, 0, 0)')return c;p=p.parentElement}return getComputedStyle(document.body).backgroundColor})()`);
    screenshotContrast(style,background);
    if(expectedBackground)assert.equal(background,expectedBackground,`${selector} background`);
  };

  try {
    assert.ok(chrome.pid,'Chrome did not start');
    await delay(100);
    if(launchError)throw launchError;
    let targets=[];
    for(let attempt=0;attempt<120;attempt++){
      if(chrome.exitCode!==null)throw new Error(`Chrome exited before CDP was ready: ${chrome.exitCode}`);
      try{
        const response=await fetch(`http://127.0.0.1:${port}/json`,{signal:AbortSignal.timeout(1000)});
        if(response.ok){targets=await response.json();if(targets.some(target=>target.type==='page'))break;}
      }catch{/* Chrome is starting. */}
      await delay(250);
    }
    const target=targets.find(item=>item.type==='page');
    assert.ok(target?.webSocketDebuggerUrl,'Chrome did not expose a page CDP target');
    ws=new WebSocket(target.webSocketDebuggerUrl);
    await new Promise((resolve,reject)=>{
      const timer=setTimeout(()=>reject(new Error('CDP WebSocket timeout')),10000);
      ws.addEventListener('open',()=>{clearTimeout(timer);resolve();},{once:true});
      ws.addEventListener('error',error=>{clearTimeout(timer);reject(error);},{once:true});
    });
    ws.addEventListener('message',event=>{
      const message=JSON.parse(String(event.data));
      if(message.id&&pending.has(message.id)){
        const item=pending.get(message.id);pending.delete(message.id);clearTimeout(item.timer);
        if(message.error)item.reject(new Error(message.error.message||'CDP error'));else item.resolve(message);
      }else if(message.method)events.push(message);
    });
    await send('Page.enable');
    await send('Runtime.enable');
    await send('Emulation.setDeviceMetricsOverride',{width:390,height:844,deviceScaleFactor:1,mobile:true});
    await navigate('/login');
    await waitFor(`document.querySelector('.back-link')!==null`);
    let backLinkVisible=false;
    for(let i=0;i<5;i++){
      await tabKey();
      if(await evaluate(`document.activeElement?.matches('.back-link')`)){backLinkVisible=true;break;}
    }
    assert.ok(backLinkVisible,'Tab navigation must reach .back-link');
    await focusCheck('.back-link',null,true);

    await navigate('/dashboard');
    await waitFor(`document.querySelector('.navigation a')!==null`);
    let navReached=false;
    for(let i=0;i<5;i++){
      await tabKey();
      if(await evaluate(`document.activeElement?.matches('.navigation a')`)){navReached=true;break;}
    }
    assert.ok(navReached,'Tab navigation must reach .navigation a');
    await focusCheck('.navigation a');
    await evaluate(`document.querySelector('.theme-toggle').click()`);
    await waitFor(`document.documentElement.getAttribute('data-theme')==='light'`);
    const light=await evaluate(`(()=>{const e=document.querySelector('.stat small');const s=getComputedStyle(e);let p=e;while(p){const c=getComputedStyle(p).backgroundColor;if(c&&c!=='rgba(0, 0, 0, 0)')return {color:s.color,background:c};p=p.parentElement}return {color:s.color,background:getComputedStyle(document.body).backgroundColor}})()`);
    assert.ok(contrastRatio(light.color,light.background)>=4.5,`light stat contrast must be >=4.5:1 (${light.color} on ${light.background})`);
    const workspace=await evaluate(`(()=>{const e=document.querySelector('.workspace-label');const s=getComputedStyle(e);let p=e;while(p){const c=getComputedStyle(p).backgroundColor;if(c&&c!=='rgba(0, 0, 0, 0)')return {color:s.color,background:c};p=p.parentElement}return {color:s.color,background:getComputedStyle(document.body).backgroundColor}})()`);
    assert.ok(contrastRatio(workspace.color,workspace.background)>=4.5,`light workspace contrast must be >=4.5:1 (${workspace.color} on ${workspace.background})`);
    assert.ok(await evaluate('document.documentElement.scrollWidth<=window.innerWidth+1'),'mobile dashboard must not overflow horizontally');
    await send('Emulation.setDeviceMetricsOverride',{width:1280,height:900,deviceScaleFactor:1,mobile:false});
    await waitFor('window.innerWidth===1280');
    assert.ok(await evaluate('document.documentElement.scrollWidth<=window.innerWidth+1'),'desktop dashboard must not overflow horizontally');
    console.log('PASS local Chrome CDP: keyboard focus rings, light-theme contrast, mobile/desktop overflow');
  } finally {
    for(const item of pending.values()){clearTimeout(item.timer);item.reject(new Error('Chrome smoke stopped'));}
    pending.clear();
    try{ws?.close();}catch{}
    try{if(process.platform==='win32')chrome.kill('SIGTERM');else process.kill(-chrome.pid,'SIGTERM');}catch{try{chrome.kill('SIGKILL');}catch{}}
    await delay(100);
    await rm(profile,{recursive:true,force:true});
  }
}

async function checkChromeBrowser(origin) {
  // ubuntu-24.04 GitHub-hosted runners include Google Chrome.
  // Optional locally: FF_BROWSER_SMOKE=1 npm run smoke:auth.
  const profile = await mkdtemp(join(tmpdir(), 'footballforecast-chrome-'));
  const screenshot = join(profile, 'mobile-login.png');
  const flags = [
    '--headless=new', '--no-sandbox', '--disable-gpu', '--disable-dev-shm-usage',
    '--disable-background-networking', '--no-first-run', '--no-default-browser-check',
    `--user-data-dir=${profile}`, '--virtual-time-budget=2000',
  ];
  try {
    const options = {timeout: 30000, maxBuffer: 5_000_000};
    // GitHub's headless Chrome sometimes exits zero with an empty --dump-dom
    // during renderer startup. A blank capture is retryable; wrong HTML is NOT.
    // Give each browser launch a fresh profile to avoid cross-run locks.
    let captured = false;
    let lastFailure = '';
    for (let attempt = 1; attempt <= 3; attempt++) {
      try {
        const {stdout, stderr} = await execFileAsync(process.env.FF_BROWSER_BIN || 'google-chrome',
          [...flags.filter(flag => !flag.startsWith('--user-data-dir=')),
            `--user-data-dir=${join(profile, 'dom-' + attempt)}`,
            '--no-proxy-server', '--dump-dom', `${origin}/dashboard`], options);
        if (stdout.length === 0) {
          lastFailure = `Chrome returned blank DOM on launch ${attempt}; stderr: ${stderr.slice(-400)}`;
          console.warn(lastFailure);
          continue;
        }
        assert.match(stdout, /Футбольная аналитика/,
          'Headless Chrome returned HTML but did not render the public dashboard');
        captured = true;
        break;
      } catch (err) {
        const e = err;
        if (e?.code !== 'ETIMEDOUT' && e?.killed !== true) throw err;
        lastFailure = `Chrome launch ${attempt} timed out without DOM`;
        console.warn(lastFailure);
      }
    }
    assert.ok(captured, `Headless Chrome could not render dashboard in 3 attempts: ${lastFailure}`);
    await execFileAsync(process.env.FF_BROWSER_BIN || 'google-chrome',
      [...flags.filter(flag => !flag.startsWith('--user-data-dir=')),
        `--user-data-dir=${join(profile, 'screenshot')}`, '--no-proxy-server',
        '--window-size=390,844', `--screenshot=${screenshot}`, `${origin}/login`],
      options);
    const png = await readFile(screenshot);
    assert.equal(png.subarray(0, 8).toString('hex'), '89504e470d0a1a0a');
    assert.ok(png.readUInt32BE(16) >= 320 && png.readUInt32BE(20) >= 400,
      'Chrome must produce a nonempty mobile-sized screenshot');
    await runAccessibilitySmoke(origin);
    console.log('PASS real headless Chrome: protected redirect and mobile viewport screenshot');
  } finally {
    await rm(profile, {recursive: true, force: true});
  }
}

async function testServer(name, overrides) {
  const port = await availablePort();
  const origin = `http://127.0.0.1:${port}`;
  // Force a known unconfigured baseline, even on a runner with inherited env.
  const env = {
    ...process.env, NEXT_PUBLIC_SUPABASE_URL: '', NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY: '',
    APP_OWNER_GITHUB_ID: '', APP_BASE_URL: '', ...overrides,
  };
  const proc = spawn(process.execPath, [nextBin, 'start', '--hostname', '127.0.0.1', '--port', String(port)], {
    cwd: appDir, env, detached: process.platform !== 'win32', stdio: ['ignore', 'pipe', 'pipe'],
  });
  let output = '';
  for (const stream of [proc.stdout, proc.stderr]) {
    stream.on('data', chunk => { output = (output + chunk.toString()).slice(-10000); });
  }
  try {
    let ready = false;
    for (let i = 0; i < 100; i++) {
      if (proc.exitCode !== null) throw new Error(`Next exited with ${proc.exitCode}: ${output}`);
      try {
        const r = await fetch(`${origin}/api/health`, {signal: AbortSignal.timeout(1500)});
        if (r.status === 200) {ready = true; break;}
      } catch { /* Next is starting. */ }
      await delay(250);
    }
    assert.ok(ready, `Next did not start: ${output}`);

    const get = path => fetch(origin + path, {redirect: 'manual', signal: AbortSignal.timeout(5000)});
    const health = await get('/api/health');
    assert.equal(health.status, 200, `${name}: health status`);
    assert.deepEqual(await health.json(), {service: 'footballforecast', status: 'setup_required', releaseCommitSha: null});
    assert.match(health.headers.get('cache-control') ?? '', /no-store/);
    assert.equal(health.headers.get('x-frame-options'), 'DENY');
    assert.equal(health.headers.get('x-content-type-options'), 'nosniff');

    for (const path of ['/dashboard','/matches','/models','/data','/archive','/connectivity']) {
      const r = await get(path);
      assert.equal(r.status, 200, `${name}: ${path} must be public`);
      if(path==='/connectivity'){
        const html=await r.text();
        assert.match(html,/<form[^>]*action="\/m0-carrier-check\.html"[^>]*>/,
          'connectivity must SSR a native fallback even before React hydration');
        assert.match(html,/data-connectivity-ready="false"/,
          'initial SSR state must not falsely claim client scripts are ready');
      }
    }
    const analytics=await get('/analytics');
    assert.equal(analytics.status,307,`${name}: legacy accuracy route redirects`);
    const accuracyUrl=new URL(analytics.headers.get('location'),origin);
    assert.equal(accuracyUrl.href,origin+'/models#accuracy');
    const accuracy=await get(accuracyUrl.pathname);
    assert.equal(accuracy.status,200,`${name}: accuracy destination remains public`);
    const accuracyHtml=await accuracy.text();
    assert.match(accuracyHtml,/Модели и точность/);
    assert.match(accuracyHtml,/id="accuracy"/);
    assert.doesNotMatch(accuracyHtml,/Прогнозы по календарным окнам|Отдельная контрольная выборка R15/);
    const offlineCarrier=await get('/m0-carrier-check.html');
    assert.equal(offlineCarrier.status,200,`${name}: offline static carrier checker`);
    assert.match(await offlineCarrier.text(),/id="run" type="button"/);
    const admin = await get('/admin');
    assert.ok([303,307,308].includes(admin.status), `${name}: admin is protected`);
    assert.equal(new URL(admin.headers.get('location'),origin).pathname, '/setup');
    const refreshGet = await get('/api/owner/window-refresh');
    assert.equal(refreshGet.status, 405, `${name}: owner refresh is POST-only`);
    for (const requestOrigin of [origin, overrides.APP_BASE_URL || origin]) {
      const denied = await fetch(origin + '/api/owner/window-refresh', {
        method: 'POST', headers: {origin: requestOrigin},
        redirect: 'manual', signal: AbortSignal.timeout(5000),
      });
      assert.equal(denied.status, 403, `${name}: owner refresh requires trusted origin and owner`);
      assert.deepEqual(await denied.json(), {code: 'REFUSED'});
      assert.match(denied.headers.get('cache-control') ?? '', /no-store/);
    }
    const championship=await get('/championship');
    assert.ok([303,307,308].includes(championship.status), `${name}: championship is protected`);
    assert.equal(new URL(championship.headers.get('location'),origin).pathname,'/setup');
    assert.doesNotMatch(await championship.text(),/Расчётная турнирная таблица|Календарь и результаты/);
    const research = await get('/admin/research');
    assert.ok([303,307,308].includes(research.status),
      `${name}: owner research console must redirect before rendering`);
    assert.equal(new URL(research.headers.get('location'),origin).pathname, '/setup');
    const prospective = await get('/admin/prospective');
    assert.ok([303,307,308].includes(prospective.status),
      `${name}: M4 owner console must redirect before rendering`);
    assert.equal(new URL(prospective.headers.get('location'),origin).pathname, '/setup');
    assert.doesNotMatch(await prospective.text(), /Приватный проспективный контроль|FORECAST:/);
    const callback = await get('/auth/callback?code=ci-synthetic');
    assert.equal(callback.status, 503);
    assert.deepEqual(await callback.json(), {error: 'setup_required'});
    const login = await get('/login');
    assert.equal(login.status, 200);
    assert.match(await login.text(), /Административный вход пока не настроен/);
    const setup = await get('/setup');
    assert.equal(setup.status, 200);
    assert.match(await setup.text(), /Административный вход пока не настроен/);
    for (const path of ['/dashboard','/matches','/archive']) {
      const response = await fetch(origin + path, {
        headers:{cookie:'sb-fake-auth-token=not-a-jwt'},
        redirect:'manual',signal:AbortSignal.timeout(5000)
      });
      assert.equal(response.status,200,`${name}: ${path} ignores corrupt optional auth cookies`);
    }
    console.log(`PASS ${name}: public pages including corrupt cookies, admin still protected`);
    if (process.env.FF_BROWSER_SMOKE === '1' && name === 'no Supabase configuration') {
      await checkChromeBrowser(origin);
    }
  } finally {
    if (proc.exitCode === null) {
      try {
        if (process.platform === 'win32') proc.kill('SIGTERM');
        else process.kill(-proc.pid, 'SIGTERM');
      } catch { proc.kill('SIGTERM'); }
    }
  }
}

await testServer('no Supabase configuration', {});
await testServer('invalid owner ID and malformed Supabase endpoint', {
  // Deliberately malformed public endpoint: reject locally, never resolve any hostname.
  NEXT_PUBLIC_SUPABASE_URL: 'https://example.invalid/?invalid-project-url',
  NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY: 'ci-only-placeholder',
  APP_OWNER_GITHUB_ID: 'not-a-numeric-github-id',
  APP_BASE_URL: 'https://example.invalid',
});
console.log('M0 HTTP production-server auth smoke complete. Live OAuth and cross-browser E2E remain pending.');
