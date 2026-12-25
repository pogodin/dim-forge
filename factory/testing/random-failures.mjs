// The failed tests of a Vitest JSON report as Markdown lines, for the issue that random-tests.yml opens.
// The seed is in the name of the test. Usage: node random-failures.mjs REPORT.json
import { existsSync, readFileSync } from 'node:fs';
import { pathToFileURL } from 'node:url';

export function failures(report, max = 5) {
  const failed = (report.testResults ?? []).flatMap((f) => (f.assertionResults ?? []).filter((t) => t.status === 'failed'));
  if (!failed.length) return '';
  const line = (s, n) => s.replace(/\s+/g, ' ').replace(/[`@]/g, "'").trim().slice(0, n);
  const lines = failed.slice(0, max).map((t) => `- \`${line(t.fullName, 200)}\`: ${`\`${line(t.failureMessages?.[0] ?? '', 500)}\``}`);
  if (failed.length > max) lines.push(`- and ${failed.length - max} more`);
  return `${failed.length} failed:\n\n${lines.join('\n')}`;
}

if (import.meta.url === pathToFileURL(process.argv[1]).href) {
  const file = process.argv[2];
  console.log(existsSync(file) ? failures(JSON.parse(readFileSync(file, 'utf8'))) : '');
}
