import { authorized, type Env } from '../../server/decisions';
import { fetchImage } from '../../server/files';

// GET /api/file?repo=owner/name&ref=main&path=dir/a.png: an image from a factory repo (see server/files.ts).
export const onRequestGet = async ({ request, env }: { request: Request; env: Env }) => {
  if (!authorized(request, env)) return new Response('forbidden', { status: 403 });
  const u = new URL(request.url);
  return fetchImage(env, { repo: u.searchParams.get('repo') ?? '', ref: u.searchParams.get('ref') ?? 'main', path: u.searchParams.get('path') ?? '' });
};
