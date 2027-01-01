import { authorized, listPending, type Env } from '../../server/decisions';

// GET /api/decisions: open PRs where the AI reviewer escalated to the developer.
export const onRequestGet = async ({ request, env }: { request: Request; env: Env }) => {
  if (!authorized(request, env)) return new Response('forbidden', { status: 403 });
  try {
    return Response.json(await listPending(env), { headers: { 'Cache-Control': 'no-store' } });
  } catch (e) {
    return Response.json({ error: (e as Error).message }, { status: 502 });
  }
};
