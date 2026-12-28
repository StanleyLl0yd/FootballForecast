import {NextResponse,type NextRequest} from 'next/server';
import {serverClient, ownerAccess, configured} from '@/lib/auth';
import {OWNER_RETURN_COOKIE,OWNER_RETURN_COOKIE_PATH,ownerReturnPath} from '@/lib/owner-return-intent';

export async function GET(request:NextRequest) {
  if (!configured()) return NextResponse.json({error: 'setup_required'}, {status: 503});
  const base = new URL(process.env.APP_BASE_URL!);
  const redirect=(path:string)=>{
    const response=NextResponse.redirect(new URL(path,base.origin));
    response.cookies.set(OWNER_RETURN_COOKIE,'',{path:OWNER_RETURN_COOKIE_PATH,maxAge:0,
      sameSite:'lax',secure:base.protocol==='https:'});
    return response;
  };
  const code = new URL(request.url).searchParams.get('code');
  if (!code) return redirect('/login');
  const supabase = await serverClient();
  const {error} = await supabase.auth.exchangeCodeForSession(code);
  if (error) return redirect('/login');
  if (!(await ownerAccess())) {
    await supabase.auth.signOut();
    return redirect('/access-denied');
  }
  return redirect(ownerReturnPath(request.cookies.get(OWNER_RETURN_COOKIE)?.value));
}
