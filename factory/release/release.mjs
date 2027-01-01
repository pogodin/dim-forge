// The version of a product is the top entry of its CHANGELOG.md. A pull request that adds an entry is a release;
// its merge starts the product's release workflow. Shared by all products: factory/release.md
// Usage, in the product's folder: release.mjs BASE
// Judges a pull request that starts from the commit BASE: is its new entry, if it has one, a legal release?
import { execFileSync } from 'node:child_process';
import { readFileSync } from 'node:fs';

const FILE = 'CHANGELOG.md';
const HEADING = /^## (.*)$/;
const VERSION = /^(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*) \((\d{4}-\d{2}-\d{2})\)$/;

/** Entries, newest first. A heading that is not "1.2.3 (2027-01-31)" is an error, not a skipped line. */
export function entries(text) {
  const found = [];
  for (const line of text.split('\n')) {
    const h = HEADING.exec(line);
    if (!h) { found.at(-1)?.lines.push(line); continue; }
    const v = VERSION.exec(h[1].trim());
    if (!v) throw new Error(`"${line}" must read like "## 1.2.3 (2027-01-31)"`);
    found.push({ version: `${v[1]}.${v[2]}.${v[3]}`, date: v[4], lines: [] });
  }
  return found.map(({ lines, ...e }) => ({ ...e, notes: lines.join('\n').trim() }));
}

/** The three versions that may follow, by the size of the biggest change. */
export function nextVersions(version) {
  const [major, minor, patch] = version.split('.').map(Number);
  return { patch: `${major}.${minor}.${patch + 1}`, minor: `${major}.${minor + 1}.0`, major: `${major + 1}.0.0` };
}

/** Compares two texts of CHANGELOG.md. Returns the kind and version of the release; throws when it is not a legal one. */
export function release(before, after, changedFiles) {
  const old = entries(before);
  const now = entries(after);
  if (JSON.stringify(now.slice(now.length - old.length)) !== JSON.stringify(old)) {
    throw new Error('An entry that was released is changed or gone. People already have that version: describe corrections in the next one');
  }
  const added = now.length - old.length;
  if (added === 0) return null;
  if (added > 1) throw new Error('One pull request releases one version');
  const from = old[0]?.version ?? '0.0.0';
  const next = nextVersions(from);
  const kind = Object.keys(next).find((k) => next[k] === now[0].version);
  if (!kind) throw new Error(`After ${from} comes ${next.patch} (repairs), ${next.minor} (something new) or ${next.major} (people must adapt), not ${now[0].version}`);
  if (!now[0].notes) throw new Error(`${now[0].version} has no notes`);
  const others = changedFiles.filter((f) => f !== FILE);
  if (others.length) throw new Error(`A release pull request holds only ${FILE}. Move out: ${others.join(', ')}`);
  return { kind, from, ...now[0] };
}

const git = (...args) => execFileSync('git', args, { encoding: 'utf8' });

function main(ref) {
  if (!ref) throw new Error('usage: release.mjs BASE');
  const base = git('merge-base', ref, 'HEAD').trim();
  const had = git('ls-tree', '--name-only', base, '--', FILE).trim();
  const r = release(had ? git('show', `${base}:${FILE}`) : '', readFileSync(FILE, 'utf8'), git('diff', '--name-only', base, 'HEAD').split('\n').filter(Boolean));
  return r ? `Release ${r.version} (${r.kind}, after ${r.from})` : 'Not a release: no new entry';
}

if (import.meta.main) {
  try { console.log(main(process.argv[2])); } catch (e) { console.error(`::error::${e.message}`); process.exit(1); }
}
