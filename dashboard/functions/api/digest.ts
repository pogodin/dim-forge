import { authorized, type Env } from '../../server/decisions';
import { latestDigest } from '../../server/digest';

// GET /api/digest: the newest daily digest (issue labelled `digest`), or null.
export const onRequestGet = async ({ request, env }: { request: Request; env: Env }) => {
  if (!authorized(request, env)) return new Response('forbidden', { status: 403 });
  try {
    return Response.json(await latestDigest(env), { headers: { 'Cache-Control': 'no-store' } });
  } catch (e) {
    return Response.json({ error: (e as Error).message }, { status: 502 });
  }
};
