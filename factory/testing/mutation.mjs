// Turns a mutation report (Stryker's mutation.json) into the weekly number and the issue that shows it.
// The tool makes the same small changes in the code every week, so weeks can be compared: factory/testing.md, "Mutation score".
// Usage: node mutation.mjs REPORT.json FLOOR NAME DATE  ->  {"title", "body", "below"} as JSON
import { existsSync, readFileSync } from 'node:fs';
import { pathToFileURL } from 'node:url';

const NOTICED = new Set(['Killed', 'Timeout']);
const MISSED = new Set(['Survived', 'NoCoverage']);
const percent = (n) => (n.total ? Math.floor((1000 * n.noticed) / n.total) / 10 : 0); // rounded down: never above the truth

export function count(report) {
  const files = Object.entries(report.files ?? {}).map(([file, { mutants }]) => {
    const noticed = mutants.filter((m) => NOTICED.has(m.status)).length;
    return { file, noticed, total: noticed + mutants.filter((m) => MISSED.has(m.status)).length };
  }).filter((f) => f.total);
  const all = files.reduce((a, f) => ({ noticed: a.noticed + f.noticed, total: a.total + f.total }), { noticed: 0, total: 0 });
  return { files, all };
}

export function issue(report, floor, name, date) {
  const { files, all } = report ? count(report) : { files: [], all: { total: 0 } };
  if (!all.total) {
    return { below: true, title: `Mutation score: ${name}, ${date}: did not run`, body: 'The tool gave no result, so nothing new is known about the tests.' };
  }
  const score = percent(all), below = score < floor;
  const rows = files.sort((a, b) => (b.total - b.noticed) - (a.total - a.noticed))
    .map((f) => `| \`${f.file}\` | ${f.noticed} of ${f.total} | ${percent(f)}% |`);
  return {
    below,
    title: `Mutation score: ${name}, ${date}: ${score}% (${all.noticed} of ${all.total}), floor ${floor}%`,
    body: `A tool made ${all.total} small changes in the logic, one at a time. The tests noticed ${all.noticed}.\n`
      + (below ? `\n**Below the floor of ${floor}%.** Add tests for the files at the top of the list.\n` : '')
      + `\n| File, most gaps first | Noticed | Score |\n|---|---|---|\n${rows.join('\n')}`,
  };
}

if (import.meta.url === pathToFileURL(process.argv[1]).href) {
  const [file, floor, name, date] = process.argv.slice(2);
  console.log(JSON.stringify(issue(existsSync(file) ? JSON.parse(readFileSync(file, 'utf8')) : null, Number(floor), name, date)));
}
