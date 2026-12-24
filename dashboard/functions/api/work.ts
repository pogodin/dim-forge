import { authorized, type Env } from '../../server/decisions';
import { listWork } from '../../server/work';

// GET /api/work: open pull requests into main in the factory repos, for "Сейчас делается".
export const onRequestGet = async ({ request, env }: { request: Request; env: Env }) => {
  if (!authorized(request, env)) return new Response('forbidden', { status: 403 });
  try {
    return Response.json(await listWork(env), { headers: { 'Cache-Control': 'max-age=60' } });
  } catch (e) {
    return Response.json({ error: (e as Error).message }, { status: 502 });
  }
};
