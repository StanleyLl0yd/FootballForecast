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
import {contrastRatio as colorContrastRatio, parseColor} from './lib/color-contrast.mjs';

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

function contrastRatio(foreground,background) {
  return colorContrastRatio(parseColor(foreground),parseColor(background));
}
function assertFocusContrast(style,background) {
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
    if(!ws||ws.readyState!==WebSocket.OPEN)return reject(new Error(`CDP socket not open for ${method}`));
    const timer=setTimeout(()=>{pending.delete(id);reject(new Error(`CDP timeout: ${method}`));},10000);
    pending.set(id,{resolve,reject,timer});
    try{ws.send(JSON.stringify({id,method,params}));}catch(error){clearTimeout(timer);pending.delete(id);reject(error);}
  });
  const waitEvent=method=>new Promise((resolve,reject)=>{
    let poll;
    const check=()=>{
      const index=events.findIndex(event=>event.method===method);
      if(index<0)return false;
      clearInterval(poll);clearTimeout(timer);
      resolve(events.splice(index,1)[0]);
      return true;
    };
    const timer=setTimeout(()=>{if(poll)clearInterval(poll);reject(new Error(`CDP event timeout: ${method}`));},10000);
    poll=setInterval(()=>{
      check();
    },20);
    check();
  });
  // Pass all dynamic values structurally via Runtime.callFunctionOn arguments;
  // never interpolate runtime values into JavaScript source strings.
  let documentObjectId=null;
  const refreshDocument=async()=>{
    const response=await send('Runtime.evaluate',{expression:'document',returnByValue:false});
    documentObjectId=response.result?.result?.objectId;
    if(!documentObjectId)throw new Error('CDP did not return the document objectId');
  };
  const callFn=async (fn,args=[])=>{
    if(!documentObjectId)await refreshDocument();
    const response=await send('Runtime.callFunctionOn',{
      objectId:documentObjectId,
      functionDeclaration:fn.toString(),
      arguments:args.map(value=>({value})),
      returnByValue:true,
      awaitPromise:true,
    });
    const details=response.result?.exceptionDetails||response.exceptionDetails;
    if(details)throw new Error(`CDP evaluation failed: ${details.exception?.description||details.text}`);
    return response.result?.result?.value;
  };
  const evalFixed=fn=>callFn(fn);
  const tabKey=async()=>{
    await send('Input.dispatchKeyEvent',{type:'keyDown',key:'Tab',code:'Tab',windowsVirtualKeyCode:9,nativeVirtualKeyCode:9});
    await send('Input.dispatchKeyEvent',{type:'keyUp',key:'Tab',code:'Tab',windowsVirtualKeyCode:9,nativeVirtualKeyCode:9});
  };
  const navigate=async path=>{
    events.length=0;
    await send('Page.navigate',{url:`${origin}${path}`});
    await waitEvent('Page.loadEventFired');
    await refreshDocument();
  };
  const waitForFn=async (fn,args=[],timeout=30000,label='condition')=>{
    const started=Date.now();
    while(Date.now()-started<timeout){
      if(await callFn(fn,args))return;
      await delay(50);
    }
    throw new Error(`CDP wait timed out: ${label}`);
  };
  const focusCheck=async (selector,useTab=false)=>{
    await waitForFn(sel=>!!document.querySelector(sel),[selector],30000,selector+' exists');
    if(!useTab)await callFn(sel=>document.querySelector(sel).focus(),[selector]);
    assert.equal(await callFn(sel=>document.querySelector(sel).matches(':focus-visible'),[selector]),true,
      `${selector} must be keyboard focus-visible`);
    const state=await callFn(sel=>{
      const e=document.querySelector(sel);
      const s=getComputedStyle(e);
      let p=e,background=getComputedStyle(document.body).backgroundColor;
      while(p){
        const c=getComputedStyle(p).backgroundColor;
        if(c&&c!=='rgba(0, 0, 0, 0)'){background=c;break;}
        p=p.parentElement;
      }
      return {style:{outlineStyle:s.outlineStyle,outlineWidth:s.outlineWidth,outlineColor:s.outlineColor},background};
    },[selector]);
    const style=state.style;
    assertFocusContrast(style,state.background);
  };
  const effectiveBackgrounds=selector=>callFn(sel=>{
    const element=document.querySelector(sel);
    if(!element)throw new Error('missing target element');
    for(let current=element;current;current=current.parentElement){
      const style=getComputedStyle(current);
      const image=style.backgroundImage;
      if(image&&image!=='none'){
        const stops=image.match(/(?:#[0-9a-fA-F]{3,8}|rgba?\([^)]*\))/g);
        if(stops&&stops.length)return stops;
      }
      const color=style.backgroundColor;
      if(color&&color!=='rgba(0, 0, 0, 0)'&&color!=='transparent')return [color];
    }
    return [getComputedStyle(document.body).backgroundColor];
  },[selector]);
  const assertElementContrast=async (selector,minimum)=>{
    const foreground=await callFn(sel=>getComputedStyle(document.querySelector(sel)).color,[selector]);
    const backgrounds=await effectiveBackgrounds(selector);
    for(const background of backgrounds){
      const ratio=contrastRatio(foreground,background);
      assert.ok(ratio>=minimum,
        `${selector} ${foreground} on ${background} is ${ratio.toFixed(3)}:1, expected >=${minimum}:1`);
    }
    return backgrounds;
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
    await send('Emulation.setFocusEmulationEnabled',{enabled:true});
    await send('Page.bringToFront');
    await send('Emulation.setDeviceMetricsOverride',{width:390,height:844,deviceScaleFactor:1,mobile:true});
    await navigate('/login');
    await evalFixed(()=>{if(document.activeElement)document.activeElement.blur();});
    await waitForFn(()=>!!document.querySelector('.back-link'));
    let backLinkVisible=false;
    for(let i=0;i<5;i++){
      await tabKey();
      if(await evalFixed(()=>!!document.activeElement&&document.activeElement.matches('.back-link'))){backLinkVisible=true;break;}
    }
    assert.ok(backLinkVisible,'Tab navigation must reach .back-link');
    await focusCheck('.back-link',true);

    await navigate('/dashboard');
    await evalFixed(()=>{if(document.activeElement)document.activeElement.blur();});
    await waitForFn(()=>!!document.querySelector('.navigation a'));
    let navReached=false;
    for(let i=0;i<5;i++){
      await tabKey();
      if(await evalFixed(()=>!!document.activeElement&&document.activeElement.matches('.navigation a'))){navReached=true;break;}
    }
    assert.ok(navReached,'Tab navigation must reach .navigation a');
    await focusCheck('.navigation a',true);
    await waitForFn(()=>{
      const e=document.querySelector('.theme-toggle');
      return !!e&&Object.keys(e).some(k=>k.startsWith('__reactProps$'));
    });
    let toggled=false;
    for(let attempt=0;attempt<4;attempt++){
      const rect=await evalFixed(()=>{
        const r=document.querySelector('.theme-toggle').getBoundingClientRect();
        return {x:r.x+r.width/2,y:r.y+r.height/2};
      });
      await send('Input.dispatchMouseEvent',{type:'mouseMoved',x:rect.x,y:rect.y});
      await send('Input.dispatchMouseEvent',{type:'mousePressed',x:rect.x,y:rect.y,button:'left',clickCount:1});
      await send('Input.dispatchMouseEvent',{type:'mouseReleased',x:rect.x,y:rect.y,button:'left',clickCount:1});
      for(let i=0;i<20;i++){
        if(await evalFixed(()=>document.documentElement.getAttribute('data-theme')==='light')){toggled=true;break;}
        await delay(100);
      }
      if(toggled)break;
    }
    assert.ok(toggled,'theme toggle did not switch to light theme after hydration');
    await assertElementContrast('.stat small',4.5);
    assert.ok(await evalFixed(()=>document.documentElement.scrollWidth<=window.innerWidth+1),'mobile dashboard must not overflow horizontally');
    await send('Emulation.setDeviceMetricsOverride',{width:1280,height:900,deviceScaleFactor:1,mobile:false});
    await waitForFn(()=>window.innerWidth===1280);
    assert.ok(await evalFixed(()=>{
      const e=document.querySelector('.workspace-label');
      return !!e&&getComputedStyle(e).display!=='none'&&e.getBoundingClientRect().width>0;
    }),'workspace label must be visible on desktop');
    const workspaceBackgrounds=await assertElementContrast('.workspace-label',4.5);
    assert.ok(workspaceBackgrounds.every(color=>color!=='rgb(255, 255, 255)'),'workspace label must use the rendered sidebar background');
    assert.ok(await evalFixed(()=>document.documentElement.scrollWidth<=window.innerWidth+1),'desktop dashboard must not overflow horizontally');
    console.log('PASS local Chrome CDP: keyboard focus rings, light-theme contrast, mobile/desktop overflow');
  } finally {
    for(const item of pending.values()){clearTimeout(item.timer);item.reject(new Error('Chrome smoke stopped'));}
    pending.clear();
    try{ws?.close();}catch{}
    try{if(process.platform==='win32')chrome.kill('SIGTERM');else process.kill(-chrome.pid,'SIGTERM');}catch{try{chrome.kill('SIGKILL');}catch{}}
    await delay(250);
    try{if(process.platform==='win32')chrome.kill('SIGKILL');else process.kill(-chrome.pid,'SIGKILL');}catch{try{chrome.kill('SIGKILL');}catch{}}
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
