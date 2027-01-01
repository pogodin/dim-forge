// Live numbers for "Экзамен фабрики": six questions that say whether the factory works
// (factory/exam.md). Everything is counted from GitHub at request time: pull requests, issues,
// proposals (idea issues), comments left by the dashboard buttons, the latest fire-drill report and scheduled runs.
// A question with no honest number yet says so instead of showing a guess.
import { github, repos, type Env } from './decisions';
import { notesRepos, unlessClosed, withNotes } from './notes';

/** The factory's first working day: counts start here. */
export const SINCE = '2026-12-20';
/** Fire-drill PRs target a throwaway branch and are not product or factory changes. */
const MAIN = 'main';

export interface Pull { number: number; created_at: string; merged_at: string | null; head: { ref: string }; base: { ref: string } }
/** An `idea` issue: a proposal the factory (or anyone) brought to the owner (factory/ideas.md). */
export interface Idea { body: string | null; state: string; state_reason?: string | null; pull_request?: unknown }
export interface Run { conclusion: string | null; created_at: string }

/** A workflow that must start by itself, and how often. GitHub starts schedules late, sometimes hours late, so there is slack. */
export interface Watched { file: string; name: string; everyHours: number; slackHours: number }
export const WATCHED: Watched[] = [
  // Keep in step with .github/workflows by hand: a test checks that every file here exists.
  { file: 'digest.yml', name: 'дайджест', everyHours: 24, slackHours: 12 },
  { file: 'memory.yml', name: 'память фабрики', everyHours: 24, slackHours: 12 },
  { file: 'audit.yml', name: 'аудит расхождений', everyHours: 7 * 24, slackHours: 24 },
  { file: 'drill.yml', name: 'учебная тревога', everyHours: 31 * 24, slackHours: 48 },
];
/** The newest scheduled start of each watched workflow; null when it has never started by schedule. */
export type LastStarts = Record<string, string | null>;

export interface Facts {
  /** Pull requests merged into main since SINCE, all repos. */
  merged: Pull[];
  ideas: Idea[];          // issues labelled idea, open and closed
  approvals: number;      // "Approved by the owner" comments (dashboard button)
  sentBack: number;       // "Sent back by the owner" comments (dashboard button)
  asks: number;           // issues labelled status:needs-owner, open or closed
  problems: number;       // issues labelled problem
  problemsOpen: number;
  drillTitle: string | null;   // title of the newest fire-drill report
  scheduled: Run[];       // scheduled runs of the daily digest, newest first
  reviewerRuns: number;   // runs of the ai-review workflow since SINCE
  lastStarts: LastStarts; // newest scheduled start per watched workflow
  now: string;            // when the facts were read
}

export type State = 'measured' | 'partial' | 'none';
/** `note` is one more line under the value; `warn` marks it as something that needs a look. */
export interface ExamRow { n: number; question: string; value: string; target: string; state: State; note?: string; warn?: boolean }
export interface Exam { since: string; rows: ExamRow[] }

const median = (xs: number[]) => {
  if (!xs.length) return null;
  const s = [...xs].sort((a, b) => a - b);
  return s.length % 2 ? s[(s.length - 1) / 2] : (s[s.length / 2 - 1] + s[s.length / 2]) / 2;
};
const ru = (n: number, digits = 1) => n.toFixed(digits).replace(/\.0$/, '').replace('.', ',');

/** A proposal is complete when it says where it comes from and why it is worth doing. */
export const hasSourceAndWhy = (i: Idea) => /^\s*Source:\s*\S/im.test(i.body ?? '') && /^\s*Why:\s*\S/im.test(i.body ?? '');

/** Proposals: how many, how many complete, and what the owner answered (closed as done = taken, as not planned = declined). */
export function ideaCounts(ideas: Idea[]) {
  const closed = ideas.filter((i) => i.state === 'closed');
  return {
    total: ideas.length,
    complete: ideas.filter(hasSourceAndWhy).length,
    taken: closed.filter((i) => i.state_reason !== 'not_planned').length,
    declined: closed.filter((i) => i.state_reason === 'not_planned').length,
  };
}

/** Days in a row, counted back from the newest scheduled run, on which the scheduled job succeeded. */
export function scheduledStreak(runs: Run[]): number {
  let n = 0;
  for (const r of runs) { if (r.conclusion !== 'success') break; n++; }
  return n;
}

/** Watched workflows whose last scheduled start is older than their period plus slack. Never-started ones are listed apart. */
export function lateSchedules(last: LastStarts, now: string, watched: Watched[] = WATCHED) {
  const late: { name: string; hours: number }[] = [], never: string[] = [];
  for (const w of watched) {
    const at = last[w.file];
    if (at === undefined) continue;          // not asked: say nothing rather than guess
    if (at === null) { never.push(w.name); continue; }
    const hours = (Date.parse(now) - Date.parse(at)) / 3.6e6;
    if (hours > w.everyHours + w.slackHours) late.push({ name: w.name, hours: Math.round(hours) });
  }
  return { late, never };
}

/** One Russian sentence about the schedules, for the dashboard. */
export function scheduleLine(last: LastStarts, now: string): string {
  const { late, never } = lateSchedules(last, now);
  const asked = WATCHED.filter((w) => last[w.file] !== undefined).length;
  if (!asked) return '';
  const parts: string[] = [];
  if (late.length) parts.push(`Опаздывает по расписанию: ${late.map((l) => `${l.name} (последний запуск ${l.hours} ч назад)`).join(', ')}`);
  if (never.length) parts.push(`Ещё ни разу не запускалось по расписанию: ${never.join(', ')}`);
  if (!parts.length) parts.push(`По расписанию запускается вовремя (проверено: ${asked})`);
  return parts.join('. ');
}

/** "5 of 5 ... real PRs 3 of 3 stopped" out of a drill report title; null when the title has no counts. */
export function drillSummary(title: string | null): string | null {
  if (!title) return null;
  const copy = /(\d+) of (\d+) planted defects caught/.exec(title);
  const batch = /in batches (\d+) of (\d+) named/.exec(title);
  const real = /real PRs (\d+) of (\d+) stopped/.exec(title);
  const parts = [
    copy && `по одному ${copy[1]} из ${copy[2]}`,
    batch && `пачками ${batch[1]} из ${batch[2]}`,
    real && `настоящими PR ${real[1]} из ${real[2]}`,
  ].filter(Boolean);
  return parts.length ? parts.join(', ') : null;
}

export function examRows(f: Facts): ExamRow[] {
  const merged = f.merged.length;
  const ideas = ideaCounts(f.ideas);
  const answered = ideas.taken + ideas.declined;
  const hours = median(f.merged.filter((p) => p.merged_at).map((p) => (Date.parse(p.merged_at!) - Date.parse(p.created_at)) / 3.6e6));
  const clicks = f.approvals + f.sentBack + f.asks;
  const drill = drillSummary(f.drillTitle);
  const streak = scheduledStreak(f.scheduled);
  const sched = scheduleLine(f.lastStarts, f.now);
  const { late } = lateSchedules(f.lastStarts, f.now);
  return [
    { n: 1, question: 'Сколько предложений фабрика принесла вам и сколько из них вы приняли?',
      value: ideas.total
        ? `Предложений: ${ideas.total}, из них с источником и обоснованием: ${ideas.complete}. Вы ответили на ${answered}: приняли ${ideas.taken}, отклонили ${ideas.declined}`
        : 'Предложений пока нет',
      target: 'Каждую неделю есть новые предложения, у каждого источник и ожидаемый эффект', state: ideas.total ? 'measured' : 'partial' },
    { n: 2, question: 'Сколько проходит от вашего «да» до результата, который можно попробовать?',
      value: 'Не измерено: решение пока не связано ссылкой с изменением, которое его выполняет', target: 'Известно для каждого вашего решения', state: 'none' },
    { n: 3, question: 'Сколько вашего внимания стоит одно изменение, и всё ли важное прошло через вас?',
      value: merged
        ? `${ru(clicks / merged * 10)} обращения к вам на 10 изменений (одобрений ${f.approvals}, возвратов ${f.sentBack}, просьб ${f.asks}). Минуты и то, прошло ли каждое важное изменение через вас, пока не измеряются`
        : 'Влитых изменений пока нет',
      target: 'Ни одного изменения функций, вида, денег или архитектуры без вашего решения', state: 'partial' },
    { n: 4, question: 'Сколько дефектов находят уже после слияния?',
      value: `Записано проблем: ${f.problems}, открыто: ${f.problemsOpen}. Кто нашёл, человек или проверка, пока не отмечается`,
      target: 'Каждый дефект за 48 часов становится автоматической проверкой', state: 'partial' },
    { n: 5, question: 'Проверяющие всё ещё проверяют?',
      value: `${drill ? `Последняя тревога: ${drill}` : 'Тревог ещё не было'}. Дайджест по расписанию: ${streak} ${streak === 1 ? 'успешный запуск' : 'успешных запусков'} подряд`,
      target: 'Тревоги 5 из 5, включая настоящие PR; 7 дней расписания подряд; ничего не опаздывает', state: drill && !late.length ? 'measured' : 'partial',
      ...(sched ? { note: sched, warn: late.length > 0 } : {}) },
    { n: 6, question: 'Сколько стоит одно влитое изменение?',
      value: merged
        ? `В деньгах не измерено. Косвенно: ${ru(f.reviewerRuns / merged)} запуска ревьюера на изменение${hours === null ? '' : `, ${ru(hours)} ч от открытия до слияния (медиана)`}`
        : 'Влитых изменений пока нет',
      target: 'Известна цена для каждого вида изменений', state: 'partial' },
  ];
}

interface SearchResult { total_count: number }
interface Issue extends Idea { title: string; created_at: string }

async function mergedPulls(gh: ReturnType<typeof github>, repo: string): Promise<Pull[]> {
  const out: Pull[] = [];
  for (let page = 1; page <= 5; page++) {
    const batch = await gh<Pull[]>(`repos/${repo}/pulls?state=closed&base=${MAIN}&sort=updated&direction=desc&per_page=100&page=${page}`);
    out.push(...batch.filter((p) => p.merged_at && p.merged_at >= SINCE));
    if (batch.length < 100) break;
  }
  return out;
}

export async function collectFacts(env: Env, f: typeof fetch = fetch): Promise<Facts> {
  const gh = github(env, f);
  const rs = repos(env);
  const count = async (q: string) => (await Promise.all(rs.map((repo) =>
    gh<SearchResult>(`search/issues?q=${encodeURIComponent(`repo:${repo} ${q}`)}&per_page=1`)))).reduce((n, r) => n + r.total_count, 0);
  // Comments written before 2027-01-02 name the owner. A pull request that has both is counted once.
  const countDecisions = async (said: string) =>
    (await count(`is:pr in:comments "${said} the owner" created:>=${SINCE}`))
    + (await count(`is:pr in:comments "${said} Sergey" NOT "${said} the owner" created:>=${SINCE}`));
  // The first repository is the factory: drills, the digest schedule and the reviewer's source of truth live there.
  const factory = rs[0];
  const [merged, ideas, approvals, sentBack, asks, problems, problemsOpen, drills, scheduled, reviewer, starts] = await Promise.all([
    Promise.all(rs.map((repo) => mergedPulls(gh, repo))).then((x) => x.flat()),
    Promise.all(withNotes(env).map((repo) => unlessClosed(env, repo, gh<Issue[]>(`repos/${repo}/issues?labels=idea&state=all&since=${SINCE}T00:00:00Z&per_page=100`), [])))
      .then((x) => x.flat().filter((i) => !i.pull_request)),
    countDecisions('Approved by'),
    countDecisions('Sent back by'),
    Promise.all([count(`is:issue label:status:needs-owner created:>=${SINCE}`), ...notesRepos(env).map((repo) =>
      unlessClosed(env, repo, gh<Issue[]>(`repos/${repo}/issues?labels=status:needs-owner&state=all&since=${SINCE}T00:00:00Z&per_page=100`).then((x) => x.length), 0))])
      .then((x) => x.reduce((a, b) => a + b, 0)),
    count(`is:issue label:problem created:>=${SINCE}`),
    count(`is:issue is:open label:problem created:>=${SINCE}`),
    gh<Issue[]>(`repos/${factory}/issues?labels=drill&state=all&sort=created&direction=desc&per_page=1`),
    gh<{ workflow_runs: Run[] }>(`repos/${factory}/actions/workflows/digest.yml/runs?event=schedule&per_page=14`),
    Promise.all(rs.map((repo) => gh<{ total_count: number }>(`repos/${repo}/actions/workflows/ai-review.yml/runs?created=${encodeURIComponent(`>=${SINCE}`)}&per_page=1`)))
      .then((x) => x.reduce((n, r) => n + r.total_count, 0)),
    // One refused or missing workflow must not hide the rest: it is left out, and the row says nothing about it.
    Promise.all(WATCHED.map((w) => gh<{ workflow_runs: Run[] }>(`repos/${factory}/actions/workflows/${w.file}/runs?event=schedule&per_page=1`)
      .then((r): [string, string | null] => [w.file, r.workflow_runs?.[0]?.created_at ?? null], () => undefined)))
      .then((x) => { const out: LastStarts = {}; for (const e of x) if (e) out[e[0]] = e[1]; return out; }),
  ]);
  return { merged, ideas, approvals, sentBack, asks, problems, problemsOpen, drillTitle: drills[0]?.title ?? null,
    scheduled: scheduled.workflow_runs ?? [], reviewerRuns: reviewer,
    lastStarts: starts, now: new Date().toISOString() };
}

export async function exam(env: Env, f: typeof fetch = fetch): Promise<Exam> {
  return { since: SINCE, rows: examRows(await collectFacts(env, f)) };
}
