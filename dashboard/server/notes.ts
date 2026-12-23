// The factory's private notes: product ideas, competitor scores, the weekly review and its bets live in a
// private repository, because dim-forge itself is public (factory/ideas.md).
import { repos, type Env } from './decisions';

export const NOTES_REPO = 'pogodin/dim-forge-notes';

/** The notes repository, or none when the list of repositories is set by hand. */
export const notesRepos = (env: Env): string[] => (env.REPOS ? [] : [NOTES_REPO]);

export const withNotes = (env: Env): string[] => [...repos(env), ...notesRepos(env)];

/** Until the token may read the notes, their part is left out instead of taking the whole section down. */
export async function unlessClosed<T>(env: Env, repo: string, ask: Promise<T>, instead: T): Promise<T> {
  if (!notesRepos(env).includes(repo)) return ask;
  return ask.catch((e) => { console.warn(`${repo} is not readable: ${(e as Error).message}`); return instead; });
}
