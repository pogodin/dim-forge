import { authorized, type Env } from '../../server/decisions';
import { actOnNeed, listNeeds, type NeedAction } from '../../server/needs';

// GET /api/needs: open `status:needs-sergey` issues. POST /api/needs {repo, number, action: 'done' | 'reply' | 'pick', text?, pick?}.
export const onRequestGet = async ({ request, env }: { request: Request; env: Env }) => {
  if (!authorized(request, env)) return new Response('forbidden', { status: 403 });
  try {
    return Response.json(await listNeeds(env), { headers: { 'Cache-Control': 'no-store' } });
  } catch (e) {
    return Response.json({ error: (e as Error).message }, { status: 502 });
  }
};

export const onRequestPost = async ({ request, env }: { request: Request; env: Env }) => {
  if (!authorized(request, env)) return new Response('forbidden', { status: 403 });
  if (request.headers.get('X-Dim-Forge') !== '1') return Response.json({ error: 'missing header' }, { status: 400 });
  try {
    const body = (await request.json()) as NeedAction;
    await actOnNeed(env, { ...body, action: body.action ?? 'done' });
    return Response.json({ ok: true });
  } catch (e) {
    return Response.json({ error: (e as Error).message }, { status: 400 });
  }
};
