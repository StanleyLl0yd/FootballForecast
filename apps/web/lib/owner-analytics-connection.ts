// Pure allowlist for a dedicated Supabase PostgreSQL connection.
// Never accept owner/admin/service-role connection strings or arbitrary hosts.
export type ReaderConnection = {host:string; port:number; database:string; username:string; password:string};
export function analyticsConnection(raw:string|undefined, supabaseUrl:string|undefined):ReaderConnection|null {
  if(!raw||!supabaseUrl) return null;
  try {
    const project=new URL(supabaseUrl);
    const match=/^([a-z0-9]{20})\.supabase\.co$/.exec(project.hostname);
    if(project.protocol!=='https:'||project.username||project.password||project.search||project.hash||!match) return null;
    const url=new URL(raw);
    if(!['postgresql:','postgres:'].includes(url.protocol)||url.pathname!=='/postgres'
      ||url.search||url.hash||!url.password) return null;
    const username=decodeURIComponent(url.username), password=decodeURIComponent(url.password);
    const direct=url.hostname==='db.'+match[1]+'.supabase.co';
    const pooler=/^aws-\d+-[a-z0-9-]+\.pooler\.supabase\.com$/.test(url.hostname);
    const port=Number(url.port||5432);
    if(port!==5432||!(direct&&username==='ff_owner_analytics'||
      pooler&&username==='ff_owner_analytics.'+match[1])) return null;
    if(password.length<16||password.length>512||/[\u0000-\u001f]/.test(password))return null;
    return {host:url.hostname,port,database:'postgres',username,password};
  } catch {return null;}
}
