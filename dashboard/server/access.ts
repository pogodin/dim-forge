// Checks the signed token Cloudflare Access adds to every request it lets through. The plain email header
// proves nothing by itself: anyone who reached the functions without passing Access could write it.
// https://developers.cloudflare.com/cloudflare-one/access-controls/applications/http-apps/authorization-cookie/validating-json/

export interface AccessEnv {
  ACCESS_TEAM_DOMAIN?: string;   // <team>.cloudflareaccess.com, set by deploy-dashboard.yml
  ACCESS_AUD?: string;           // the Access application's audience tag, set by deploy-dashboard.yml
}

interface Jwk extends JsonWebKey { kid: string }
interface Claims { aud?: string | string[]; iss?: string; exp?: number; nbf?: number; email?: string }

const bytes = (s: string) => Uint8Array.from(atob(s.replace(/-/g, '+').replace(/_/g, '/')), (c) => c.charCodeAt(0));
const json = <T>(s: string) => JSON.parse(new TextDecoder().decode(bytes(s))) as T;

/** The email in a valid token, or null: no token, wrong signature, another application, expired, or not configured. */
export async function accessEmail(req: Request, env: AccessEnv, f: typeof fetch = fetch, now = Date.now()): Promise<string | null> {
  const token = req.headers.get('Cf-Access-Jwt-Assertion');
  if (!token || !env.ACCESS_TEAM_DOMAIN || !env.ACCESS_AUD) return null;
  const issuer = `https://${env.ACCESS_TEAM_DOMAIN}`;
  try {
    const [head, payload, signature] = token.split('.');
    const { alg, kid } = json<{ alg?: string; kid?: string }>(head);
    if (alg !== 'RS256') return null;
    // Cloudflare rotates these keys, so they are asked for; its cache keeps that cheap.
    const res = await f(`${issuer}/cdn-cgi/access/certs`);
    if (!res.ok) return null;
    const jwk = ((await res.json()) as { keys: Jwk[] }).keys.find((k) => k.kid === kid);
    if (!jwk) return null;
    const algorithm = { name: 'RSASSA-PKCS1-v1_5', hash: 'SHA-256' };
    const key = await crypto.subtle.importKey('jwk', { kty: jwk.kty, n: jwk.n, e: jwk.e }, algorithm, false, ['verify']);
    if (!(await crypto.subtle.verify(algorithm, key, bytes(signature), new TextEncoder().encode(`${head}.${payload}`)))) return null;
    const c = json<Claims>(payload);
    const seconds = now / 1000;
    const forUs = [c.aud ?? []].flat().includes(env.ACCESS_AUD) && c.iss === issuer;
    const current = typeof c.exp === 'number' && c.exp > seconds && (c.nbf ?? 0) <= seconds + 60;
    return forUs && current && c.email ? c.email : null;
  } catch {
    return null;
  }
}

/** True when the token is valid and belongs to the person the email header names. */
export async function throughAccess(req: Request, env: AccessEnv, f: typeof fetch = fetch, now = Date.now()): Promise<boolean> {
  const email = await accessEmail(req, env, f, now);
  return !!email && email.toLowerCase() === req.headers.get('Cf-Access-Authenticated-User-Email')?.toLowerCase();
}
