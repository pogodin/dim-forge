import { authorized, decide, type DecideInput, type Env } from '../../server/decisions';

// POST /api/decide {repo, pr, sha, action: "approve" | "send-back", reason?, notMine?, card?}
export const onRequestPost = async ({ request, env }: { request: Request; env: Env }) => {
  if (!authorized(request, env)) return new Response('forbidden', { status: 403 });
  // Custom header + JSON body force a CORS preflight, so other sites can't post with the developer's Access cookie.
  if (request.headers.get('X-Dim-Forge') !== '1') return new Response('missing header', { status: 400 });
  try {
    await decide(env, (await request.json()) as DecideInput);
    return Response.json({ ok: true });
  } catch (e) {
    return Response.json({ error: (e as Error).message }, { status: 400 });
  }
};
