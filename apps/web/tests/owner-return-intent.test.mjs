import assert from 'node:assert/strict';
import {test} from 'node:test';
import {readFileSync} from 'node:fs';
import {ownerReturnIntent,ownerReturnPath,ownerLoginPath,ownerReturnCookie} from '../lib/owner-return-intent.ts';

test('owner navigation preserves only explicit forecast intents',()=>{
  assert.equal(ownerLoginPath('zenit'),'/login?return=zenit');
  assert.equal(ownerReturnPath('zenit'),'/admin/analytics?team=zenit');
  assert.equal(ownerLoginPath('forecasts'),'/login?return=forecasts');
  assert.equal(ownerReturnPath('forecasts'),'/admin/analytics');
  assert.equal(ownerReturnPath('dashboard'),'/dashboard');
});
test('untrusted destinations fail to dashboard, including duplicate parameters',()=>{
  for(const candidate of [undefined,null,{},['zenit'],'//evil.test','https://evil.test','/admin/analytics?team=zenit','__proto__','zenit%0a','Zenit','zenit; Secure','zenit\n']){
    assert.equal(ownerReturnIntent(candidate),'dashboard');
    assert.equal(ownerReturnPath(candidate),'/dashboard');
    assert.equal(ownerLoginPath(candidate),'/login');
  }
});
test('navigation cookie is scoped, bounded and cannot inject a destination',()=>{
  assert.equal(ownerReturnCookie('zenit',true),'ff_owner_return=zenit; Path=/auth/callback; Max-Age=600; SameSite=Lax; Secure');
  assert.equal(ownerReturnCookie('zenit; evil=1',false),'ff_owner_return=dashboard; Path=/auth/callback; Max-Age=600; SameSite=Lax');
});
test('callback keeps owner verification before accepting navigation',()=>{
  const text=readFileSync(new URL('../app/auth/callback/route.ts',import.meta.url),'utf8');
  assert.ok(text.includes("return redirect('/access-denied')"));
  assert.ok(text.includes('await supabase.auth.signOut()'));
  const gate=text.indexOf('if (!(await ownerAccess()))');
  const destination=text.indexOf('return redirect(ownerReturnPath(');
  assert.ok(gate>=0 && destination>gate);
  assert.ok(text.includes('maxAge:0'));
  assert.ok(text.includes('new URL(path,base.origin)'));
  const login=readFileSync(new URL('../components/login-button.tsx',import.meta.url),'utf8');
  assert.ok(login.indexOf('document.cookie=ownerReturnCookie(')>=0);
  assert.ok(login.indexOf('document.cookie=ownerReturnCookie(')<login.indexOf('signInWithOAuth('));
  assert.ok(login.includes('redirectTo: `${window.location.origin}/auth/callback`'));
});
