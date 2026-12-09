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

// Public CA bundled into the server function (no runtime checkout required).
// CI checks exact equality with security/certs/supabase-root-2021-ca.crt and its pinned DER fingerprint.
export const SUPABASE_ROOT_CA = "-----BEGIN CERTIFICATE-----\nMIIDxDCCAqygAwIBAgIUbLxMod62P2ktCiAkxnKJwtE9VPYwDQYJKoZIhvcNAQEL\nBQAwazELMAkGA1UEBhMCVVMxEDAOBgNVBAgMB0RlbHdhcmUxEzARBgNVBAcMCk5l\ndyBDYXN0bGUxFTATBgNVBAoMDFN1cGFiYXNlIEluYzEeMBwGA1UEAwwVU3VwYWJh\nc2UgUm9vdCAyMDIxIENBMB4XDTIxMDQyODEwNTY1M1oXDTMxMDQyNjEwNTY1M1ow\nazELMAkGA1UEBhMCVVMxEDAOBgNVBAgMB0RlbHdhcmUxEzARBgNVBAcMCk5ldyBD\nYXN0bGUxFTATBgNVBAoMDFN1cGFiYXNlIEluYzEeMBwGA1UEAwwVU3VwYWJhc2Ug\nUm9vdCAyMDIxIENBMIIBIjANBgkqhkiG9w0BAQEFAAOCAQ8AMIIBCgKCAQEAqQXW\nQyHOB+qR2GJobCq/CBmQ40G0oDmCC3mzVnn8sv4XNeWtE5XcEL0uVih7Jo4Dkx1Q\nDmGHBH1zDfgs2qXiLb6xpw/CKQPypZW1JssOTMIfQppNQ87K75Ya0p25Y3ePS2t2\nGtvHxNjUV6kjOZjEn2yWEcBdpOVCUYBVFBNMB4YBHkNRDa/+S4uywAoaTWnCJLUi\ncvTlHmMw6xSQQn1UfRQHk50DMCEJ7Cy1RxrZJrkXXRP3LqQL2ijJ6F4yMfh+Gyb4\nO4XajoVj/+R4GwywKYrrS8PrSNtwxr5StlQO8zIQUSMiq26wM8mgELFlS/32Uclt\nNaQ1xBRizkzpZct9DwIDAQABo2AwXjALBgNVHQ8EBAMCAQYwHQYDVR0OBBYEFKjX\nuXY32CztkhImng4yJNUtaUYsMB8GA1UdIwQYMBaAFKjXuXY32CztkhImng4yJNUt\naUYsMA8GA1UdEwEB/wQFMAMBAf8wDQYJKoZIhvcNAQELBQADggEBAB8spzNn+4VU\ntVxbdMaX+39Z50sc7uATmus16jmmHjhIHz+l/9GlJ5KqAMOx26mPZgfzG7oneL2b\nVW+WgYUkTT3XEPFWnTp2RJwQao8/tYPXWEJDc0WVQHrpmnWOFKU/d3MqBgBm5y+6\njB81TU/RG2rVerPDWP+1MMcNNy0491CTL5XQZ7JfDJJ9CCmXSdtTl4uUQnSuv/Qx\nCea13BX2ZgJc7Au30vihLhub52De4P/4gonKsNHYdbWjg7OWKwNv/zitGDVDB9Y2\nCMTyZKG3XEu5Ghl1LEnI3QmEKsqaCLv12BnVjbkSeZsMnevJPs1Ye6TjjJwdik5P\no/bKiIz+Fq8=\n-----END CERTIFICATE-----\n";
