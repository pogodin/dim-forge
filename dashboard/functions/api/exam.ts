import { authorized, type Env } from '../../server/decisions';
import { exam } from '../../server/exam';

// GET /api/exam: the six exam questions with today's numbers (factory/exam.md).
export const onRequestGet = async ({ request, env }: { request: Request; env: Env }) => {
  if (!authorized(request, env)) return new Response('forbidden', { status: 403 });
  try {
    // Counting takes about fifteen GitHub calls; the numbers move slowly, so a short private cache is fine.
    return Response.json(await exam(env), { headers: { 'Cache-Control': 'private, max-age=300' } });
  } catch (e) {
    return Response.json({ error: (e as Error).message }, { status: 502 });
  }
};
