import { beforeAll, describe, expect, it, vi } from 'vitest';
import { throughAccess } from './access';

const env = { ACCESS_TEAM_DOMAIN: 'team.cloudflareaccess.com', ACCESS_AUD: 'our-app' };
const now = Date.parse('2026-12-22T12:00:00Z');
const algorithm = { name: 'RSASSA-PKCS1-v1_5', hash: 'SHA-256', modulusLength: 2048, publicExponent: new Uint8Array([1, 0, 1]) };
const url = (b: Uint8Array) => btoa(String.fromCharCode(...b)).replace(/\+/g, '-').replace(/\//g, '_').replace(/=+$/, '');
const part = (o: object) => url(new TextEncoder().encode(JSON.stringify(o)));

let ours: CryptoKeyPair, stranger: CryptoKeyPair, certs: typeof fetch;
beforeAll(async () => {
  [ours, stranger] = await Promise.all([1, 2].map(() => crypto.subtle.generateKey(algorithm, true, ['sign', 'verify']) as Promise<CryptoKeyPair>));
  const keys = [{ ...(await crypto.subtle.exportKey('jwk', ours.publicKey)), kid: 'k1' }];
  certs = vi.fn(async () => Response.json({ keys })) as unknown as typeof fetch;
});

const good = { aud: ['our-app'], iss: 'https://team.cloudflareaccess.com', exp: now / 1000 + 60, email: 'me@example.com' };
async function request(claims: object = good, { key = ours, email = 'me@example.com', head = { alg: 'RS256', kid: 'k1' } as object } = {}) {
  const text = `${part(head)}.${part(claims)}`;
  const signature = await crypto.subtle.sign(algorithm.name, key.privateKey, new TextEncoder().encode(text));
  return new Request('https://x/api', { headers: { 'Cf-Access-Jwt-Assertion': `${text}.${url(new Uint8Array(signature))}`, 'Cf-Access-Authenticated-User-Email': email } });
}
const passes = async (r: Request | Promise<Request>, e: object = env) => throughAccess(await r, e, certs, now);

describe('throughAccess', () => {
  it('lets a valid token through and asks the team for its keys', async () => {
    expect(await passes(request())).toBe(true);
    expect(certs).toHaveBeenCalledWith('https://team.cloudflareaccess.com/cdn-cgi/access/certs');
  });
  it('refuses the email header without a token', async () => {
    expect(await passes(new Request('https://x/api', { headers: { 'Cf-Access-Authenticated-User-Email': 'me@example.com' } }))).toBe(false);
  });
  it('refuses a token signed by somebody else, or not signed at all', async () => {
    expect(await passes(request(good, { key: stranger }))).toBe(false);
    expect(await passes(request(good, { head: { alg: 'none', kid: 'k1' } }))).toBe(false);
    expect(await passes(request(good, { head: { alg: 'RS256', kid: 'other' } }))).toBe(false);
  });
  it('refuses another application, another team and an expired token', async () => {
    expect(await passes(request({ ...good, aud: ['other-app'] }))).toBe(false);
    expect(await passes(request({ ...good, iss: 'https://evil.cloudflareaccess.com' }))).toBe(false);
    expect(await passes(request({ ...good, exp: now / 1000 - 1 }))).toBe(false);
  });
  it('refuses a header that names somebody else than the token', async () => {
    expect(await passes(request(good, { email: 'other@example.com' }))).toBe(false);
  });
  it('refuses everything until it is configured', async () => {
    expect(await passes(request(), {})).toBe(false);
  });
});
