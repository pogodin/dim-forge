import { authorized, type Env } from '../../server/decisions';
import { DIGEST_LABELS, latestDigest, type DigestKind } from '../../server/digest';

// GET /api/digest: the newest daily digest (issue labelled `digest`), or null.
// GET /api/digest?kind=weekly: the newest weekly review (issue labelled `weekly`).
export const onRequestGet = async ({ request, env }: { request: Request; env: Env }) => {
  if (!authorized(request, env)) return new Response('forbidden', { status: 403 });
  try {
    const asked = new URL(request.url).searchParams.get('kind') ?? 'digest';
    const kind = DIGEST_LABELS.find((k) => k === asked) as DigestKind | undefined;
    if (!kind) return Response.json({ error: 'unknown kind' }, { status: 400 });
    return Response.json(await latestDigest(env, fetch, kind), { headers: { 'Cache-Control': 'no-store' } });
  } catch (e) {
    return Response.json({ error: (e as Error).message }, { status: 502 });
  }
};
