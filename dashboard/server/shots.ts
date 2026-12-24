// Before/after screenshots of the screens a pull request changes (factory/ui-shots.md).
// The ui-shots workflow writes them to the `ui-shots` branch of each repo as pr-<n>/<sha>/manifest.json + PNGs.

export const SHOTS_BRANCH = 'ui-shots';

/** Position in fractions of the picture. */
export interface Region { x: number; y: number; w: number; h: number }
export interface Picture { file: string; width: number; height: number }
export interface ScreenShot { name: string; title: string; before: Picture | null; after: Picture | null; regions: Region[] }
/** `missing`: the pull request touches interface files, but there are no pictures for this commit (yet). */
export type Shots = { state: 'ready'; dir: string; screens: ScreenShot[] } | { state: 'missing' };

/** Interface files per repo, for noticing that pictures should exist. Same patterns as `interface` in each ui-shots.yml. */
const INTERFACE: Record<string, RegExp> = {
  'pogodin/dim-forge': /^dashboard\/(src\/.*\.(tsx|css)|index\.html)$/,
  'pogodin/gym-tracker': /^(src\/(ui\/.*|App)\.tsx|src\/.*\.css|src\/ui\/layout\/defaultLayout\.ts|index\.html|tailwind\.config\.js)$/,
};

type Gh = <T>(path: string) => Promise<T>;

export async function loadShots(gh: Gh, repo: string, pr: number, sha: string): Promise<Shots | undefined> {
  const dir = `pr-${pr}/${sha}`;
  try {
    const file = await gh<{ content?: string }>(`repos/${repo}/contents/${dir}/manifest.json?ref=${SHOTS_BRANCH}`);
    if (file.content) {
      const m = JSON.parse(new TextDecoder().decode(Uint8Array.from(atob(file.content.replace(/\s/g, '')), (c) => c.charCodeAt(0)))) as { screens: ScreenShot[] };
      return m.screens.length ? { state: 'ready', dir, screens: m.screens } : undefined;
    }
  } catch { /* 404: not taken yet, or nothing on screen can change */ }
  try {
    const files = await gh<{ filename: string }[]>(`repos/${repo}/pulls/${pr}/files?per_page=100`);
    if (Array.isArray(files) && files.some((f) => INTERFACE[repo]?.test(f.filename) && !f.filename.includes('.test.'))) return { state: 'missing' };
  } catch { /* the card is still useful without pictures */ }
  return undefined;
}
