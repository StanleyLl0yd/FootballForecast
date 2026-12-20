// Only navigation intents, never arbitrary callback URLs or credentials.
export type OwnerReturnIntent = 'dashboard' | 'forecasts' | 'zenit';
export const OWNER_RETURN_COOKIE = 'ff_owner_return';
export const OWNER_RETURN_COOKIE_PATH = '/auth/callback';

export function ownerReturnIntent(value:unknown):OwnerReturnIntent {
  return value==='forecasts'||value==='zenit'?value:'dashboard';
}

export function ownerReturnPath(value:unknown):string {
  const intent=ownerReturnIntent(value);
  return intent==='zenit'?'/admin/analytics?team=zenit':
    intent==='forecasts'?'/admin/analytics':'/dashboard';
}

export function ownerLoginPath(value:unknown):string {
  const intent=ownerReturnIntent(value);
  return intent==='dashboard'?'/login':'/login?return='+intent;
}

export function ownerReturnCookie(value:unknown, secure:boolean):string {
  return OWNER_RETURN_COOKIE+'='+ownerReturnIntent(value)+'; Path='+OWNER_RETURN_COOKIE_PATH+
    '; Max-Age=600; SameSite=Lax'+(secure?'; Secure':'');
}
