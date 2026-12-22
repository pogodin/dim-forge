import { throughAccess, type AccessEnv } from '../../server/access';

// Runs before every /api function: only requests that really came through Cloudflare Access go on.
export const onRequest = async ({ request, env, next }: { request: Request; env: AccessEnv; next: () => Promise<Response> }) =>
  (await throughAccess(request, env)) ? next() : new Response('forbidden', { status: 403 });
