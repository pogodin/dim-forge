// Live data for "Где нужно ваше участие": open issues labelled `status:needs-owner` in the factory repos.
// An agent opens such an issue when it needs the owner; the dashboard shows the whole body (steps, links, screenshots)
// with the action buttons, so the owner never has to open GitHub. Format: factory/needs-you.md.
import { github, type Env } from './decisions';
import { unlessClosed, withNotes } from './notes';

export const NEEDS_LABEL = 'status:needs-owner';
/** The label before the name became a role (2027-01-02): an agent that learned the old one must still reach the owner. */
export const OLD_NEEDS_LABEL = 'status:needs-sergey';
export const REPLIED_LABEL = 'status:owner-replied';
/** "Важно, прочитать" (factory/attention.md): nothing to decide, but the owner must read it and answer the check questions. */
export const MUST_READ_LABEL = 'must-read';

/** A check question at the end of a must-read item. `answer` is the index of the right option. */
export interface Question { q: string; options: string[]; answer: number; why?: string }

/** One thing to choose: a numbered section (`### 2. Title`) of an issue that has `Pick: one`. */
export interface Option { n: number; title: string; body: string }

export interface Need {
  repo: string;
  number: number;
  url: string;
  title: string;
  /** First plain line: the one-line summary shown when collapsed. */
  detail?: string;
  /** Full Markdown body without the meta lines and the footer. */
  body: string;
  when?: string;
  time?: string;
  /** Text of the main button, from a "Done: ..." line; default «Сделано» (dashboard UI is Russian). */
  doneLabel?: string;
  now: boolean;
  since: string;
  isPr: boolean;
  /** The owner answered and the agent hasn't picked it up yet. */
  replied: boolean;
  /** Labelled `must-read`: shown as "Важно, прочитать"; the main button unlocks when the questions are answered right. */
  mustRead: boolean;
  questions?: Question[];
  /** The choices of a `Pick: one` issue; each gets its own button. */
  options?: Option[];
  /** Text before the first option. */
  intro?: string;
  /** Text after the last option. */
  tail?: string;
}

interface Issue { number: number; title: string; html_url: string; body: string | null; created_at: string; pull_request?: unknown; labels: { name: string }[] }

const META = /^\s*(when|time|now|done|pick|title)\s*:\s*(.+?)\s*$/i;

type Parsed = Pick<Need, 'detail' | 'body' | 'when' | 'time' | 'now' | 'doneLabel' | 'questions' | 'options' | 'intro' | 'tail'> & { title?: string };

const QUESTION = /^\s*Q:\s*(.+?)\s*$/i;
const OPTION = /^\s*[-*]\s*\[( |x)\]\s*(.+?)\s*$/i;
const WHY = /^\s*Why:\s*(.+?)\s*$/i;

/**
 * Takes the check questions out of the text. A question is a `Q:` line, then 2 to 4 options as a task list with
 * exactly one ticked (`- [x]`), then an optional `Why:` line shown after a wrong answer. Malformed blocks stay as text.
 */
export function extractQuestions(text: string): { rest: string; questions: Question[] } {
  const lines = text.split(/\r?\n/);
  const rest: string[] = [];
  const questions: Question[] = [];
  for (let i = 0; i < lines.length; i++) {
    const q = QUESTION.exec(lines[i]);
    if (!q) { rest.push(lines[i]); continue; }
    let j = i + 1;
    const options: string[] = [];
    const right: number[] = [];
    for (let o; (o = OPTION.exec(lines[j] ?? '')); j++) {
      if (o[1].toLowerCase() === 'x') right.push(options.length);
      options.push(o[2]);
    }
    const why = WHY.exec(lines[j] ?? '');
    if (options.length < 2 || options.length > 4 || right.length !== 1) { rest.push(lines[i]); continue; }
    questions.push({ q: q[1], options, answer: right[0], ...(why ? { why: why[1] } : {}) });
    i = why ? j : j - 1;
  }
  return { rest: rest.join('\n'), questions };
}

/** Splits the text of a `Pick: one` issue into what comes before the options, the options (`### N. Title`) and the rest. */
export function splitOptions(text: string): { intro: string; options: Option[]; tail: string } {
  const intro: string[] = [], tail: string[] = [];
  const options: (Option & { lines: string[] })[] = [];
  let into = intro;
  for (const line of text.split('\n')) {
    const heading = /^#{1,3}\s+(.+?)\s*$/.exec(line);
    const numbered = heading && /^(\d+)\.\s+(.+)$/.exec(heading[1]);
    if (numbered && !options.some((o) => o.n === Number(numbered[1]))) {
      const option = { n: Number(numbered[1]), title: numbered[2], body: '', lines: [] as string[] };
      options.push(option);
      into = option.lines;
      continue;
    }
    if (heading && options.length) into = tail; // a heading without a number ends the options
    into.push(line);
  }
  return {
    intro: intro.join('\n').trim(), tail: tail.join('\n').trim(),
    options: options.map(({ n, title, lines }) => ({ n, title, body: lines.join('\n').trim() })),
  };
}

const RU_BLOCK = /<details><summary>Dashboard text \(ru\)<\/summary>([\s\S]*?)<\/details>/;

/** What the dashboard shows: the folded Russian block when the issue has one, otherwise the English text. */
export function parseForDashboard(raw: string | null): Parsed {
  const ru = RU_BLOCK.exec(raw ?? '');
  return parseBody(ru ? ru[1] : raw);
}

/** Splits an issue body into the meta lines (When/Time/Now/Done/Pick), a one-line summary and the Markdown to show. */
export function parseBody(raw: string | null): Parsed {
  const out: Parsed = { now: false, body: '' };
  const keep: string[] = [];
  let pick = false;
  let inMeta = true; // meta lines are only read at the top
  // Drop the agent footer ("---" + "_Generated by ..._") and HTML comments.
  const { rest: text, questions } = extractQuestions(
    (raw ?? '').replace(RU_BLOCK, '').replace(/<!--[\s\S]*?-->/g, '').replace(/\n-{3,}\s*\n_[^\n]*Generated by[\s\S]*$/, ''));
  if (questions.length) out.questions = questions;
  for (const line of text.split(/\r?\n/)) {
    const m = inMeta ? META.exec(line) : null;
    if (m) {
      const [k, v] = [m[1].toLowerCase(), m[2]];
      if (k === 'when') out.when = v;
      else if (k === 'time') out.time = v;
      else if (k === 'title') out.title = v;
      else if (k === 'pick') pick = /^one$/i.test(v);
      else if (k === 'done') out.doneLabel = v.slice(0, 40);
      else out.now = /^(yes|да|true)$/i.test(v);
      continue;
    }
    if (line.trim()) inMeta = false;
    keep.push(line);
    const plain = line.replace(/!\[[^\]]*\]\([^)]*\)/g, '').replace(/^[#>*\-\d.\s]+/, '').trim();
    if (!out.detail && plain) out.detail = plain.length > 240 ? `${plain.slice(0, 237)}…` : plain;
  }
  out.body = keep.join('\n').trim();
  const split = pick ? splitOptions(out.body) : null;
  if (split && split.options.length) {
    if (split.intro) out.intro = split.intro;
    out.options = split.options;
    if (split.tail) out.tail = split.tail;
  }
  if (!out.when && out.now) out.when = 'Сейчас';
  return out;
}

const dropEmptyTitle = ({ title, ...rest }: Parsed) => (title ? { ...rest, title } : rest);

export async function listNeeds(env: Env, f: typeof fetch = fetch): Promise<Need[]> {
  const gh = github(env, f);
  const all = await Promise.all(withNotes(env).map(async (repo) => {
    const found = (await Promise.all([NEEDS_LABEL, OLD_NEEDS_LABEL].map((label) =>
      unlessClosed(env, repo, gh<Issue[]>(`repos/${repo}/issues?labels=${encodeURIComponent(label)}&state=open&per_page=100`), [])))).flat();
    const issues = found.filter((i, at) => found.findIndex((x) => x.number === i.number) === at);
    // A PR that also waits for a decision is already shown in "Нужно ваше решение".
    return issues.filter((i) => !(i.pull_request && i.labels.some((l) => l.name === 'needs-decision'))).map((i): Need => ({
      repo, number: i.number, url: i.html_url, title: i.title, since: i.created_at, isPr: !!i.pull_request,
      replied: i.labels.some((l) => l.name === REPLIED_LABEL),
      mustRead: i.labels.some((l) => l.name === MUST_READ_LABEL),
      ...(i.pull_request ? { now: false, body: '' } : dropEmptyTitle(parseForDashboard(i.body))),
    }));
  }));
  // "Now" first, then must-read, then oldest first.
  return all.flat().sort((a, b) => Number(b.now) - Number(a.now) || Number(b.mustRead) - Number(a.mustRead) || a.since.localeCompare(b.since));
}

const FOOTER = '\n\n---\n_Sent from the dim-forge dashboard · Generated by [Claude Code](https://claude.ai/code)_';

export interface NeedAction { repo: string; number: number; action: 'done' | 'reply' | 'pick'; text?: string;
  /** With `pick`: the number of the option, 0 for "none of them". */
  pick?: number }

/** Main button closes the issue (with an optional note); "pick" records which option they took and closes it; "reply" posts their text and flags it for the agent. Comments are in English (public repos). */
export async function actOnNeed(env: Env, input: NeedAction, f: typeof fetch = fetch): Promise<void> {
  if (!withNotes(env).includes(input.repo)) throw new Error('unknown repo');
  if (!Number.isInteger(input.number) || input.number <= 0) throw new Error('bad number');
  const text = (input.text ?? '').trim().slice(0, 4000);
  if (input.action === 'reply' && !text) throw new Error('text required');
  if (!['reply', 'done', 'pick'].includes(input.action)) throw new Error('bad action');
  const gh = github(env, f);
  const path = `repos/${input.repo}/issues/${input.number}`;
  const issue = await gh<Issue & { state: string }>(path);
  if (issue.pull_request) throw new Error('PRs are not changed from here');
  if (!issue.labels.some((l) => l.name === NEEDS_LABEL || l.name === OLD_NEEDS_LABEL)) throw new Error('not a needs-owner issue');
  if (input.action === 'reply') {
    await gh(`${path}/comments`, { method: 'POST', body: { body: `💬 **The owner replied** (from the dashboard):\n\n${text}${FOOTER}` } });
    await gh(`${path}/labels`, { method: 'POST', body: { labels: [REPLIED_LABEL] } });
    return;
  }
  if (issue.state === 'closed') return; // second press
  if (input.action === 'pick') {
    // Read from the English text, so that the comment on GitHub is in English.
    const option = parseBody(issue.body).options?.find((o) => o.n === input.pick);
    if (!option && input.pick !== 0) throw new Error('no such option');
    const said = option ? `✅ **The owner picked ${option.n}: ${option.title}**` : '✅ **The owner picked none of them**';
    await gh(`${path}/comments`, { method: 'POST', body: { body: `${said} (from the dashboard).${FOOTER}` } });
    await gh(path, { method: 'PATCH', body: { state: 'closed', state_reason: 'completed' } });
    return;
  }
  await gh(`${path}/comments`, { method: 'POST', body: { body: `✅ **The owner marked this done** (from the dashboard).${text ? `\n\n${text}` : ''}${FOOTER}` } });
  await gh(path, { method: 'PATCH', body: { state: 'closed', state_reason: 'completed' } });
}
