// Server-side logic for the dashboard's "Нужно ваше решение" section.
// Runs in Cloudflare Pages Functions (functions/api/*). Holds the GitHub token; the browser never sees it.
// Approvals are signed with DECISION_SIGNING_KEY, which agents don't have, so the ai-review
// workflow can tell the owner's dashboard approval from an agent adding the label (decision 0004).

import { FACTORY_REPOS, nameOf, ownerOf, signedIn } from './people';
import { loadShots, type Shots } from './shots';

export interface Env {
  GITHUB_TOKEN: string;          // fine-grained token: issues + pull requests write on REPOS
  DECISION_SIGNING_KEY: string;  // same value as the GitHub secret in each repo
  ALLOWED_EMAIL?: string;        // optional extra check; Cloudflare Access already admits only the owner
  REPOS?: string;                // comma-separated owner/name; default below
}

export interface Decision {
  kind?: string;
  // English fields are what GitHub shows; *_ru copies are what the owner reads on the dashboard.
  title?: string;
  problem?: string;
  solution?: string;
  benefits?: string;
  recommendation?: string;
  before?: string;
  after?: string;
  why?: string;
  tradeoffs?: string;
  alternatives?: string;
  summary?: string;
  summary_ru?: string;
  title_ru?: string;
  problem_ru?: string;
  solution_ru?: string;
  benefits_ru?: string;
  recommendation_ru?: string;
  before_ru?: string;
  after_ru?: string;
  why_ru?: string;
  tradeoffs_ru?: string;
  alternatives_ru?: string;
  /** What changed on each screen, in the words shown under its before/after pictures. */
  ui_changes?: { screen: string; title_ru?: string; text?: string; text_ru?: string }[];
  /** null or absent: this card has no "not mine" (a dispute, or a card from before 31 December 2026). */
  mark?: Mark | null;
}

/** What "not mine" would mean for a card: written by the review workflow (factory/decision/decide.py, `mark`). */
export interface Mark {
  /** The kinds of change behind the card. Their signature covers exactly these. */
  facts: { kind: string; area: string; check: boolean; secrets: boolean }[];
  /** The same in words, for the dashboard. */
  ru: string[];
  /** A point of the constitution sent the card: the mark is recorded, but the point changes only by a card of its own. */
  law: boolean;
}

export interface PendingDecision {
  repo: string;
  pr: number;
  prTitle: string;
  url: string;
  sha: string;
  decision: Decision;
  summary?: string;
  since: string;
  /** The owner already approved this exact commit and the merge is in progress (the label is still on).
   *  If the merge or the checks fail, the workflow takes the card off and the author agent fixes it. */
  approved: boolean;
  /** Before/after pictures of the screens this PR changes. */
  shots?: Shots;
}

export const DEFAULT_REPOS = FACTORY_REPOS;
// A card opens with the commit it was written for, then the hidden JSON. Both must open the comment: further
// down there is text the reviewer wrote. Cards from before 2026-12-28 name no commit.
const MARKER = /^(?:<!-- ai-review:card sha=([0-9a-f]{40}) -->\n)?<!-- ai-review:decision ([A-Za-z0-9+/=]+) -->/;

/** The commit a card was written for; undefined for a card that names none. */
export function cardSha(body: string): string | undefined {
  return MARKER.exec(body)?.[1];
}

/** True if a dashboard approval comment for this exact commit is among the comments. With `sig`, only an
 *  approval that carries that signature counts, so a look-alike comment from someone else cannot. */
export function approvedAt(comments: { body: string }[], sha: string, sig?: string): boolean {
  return comments.some((c) => c.body.includes(sig ? `<!-- decision:approved sha=${sha} sig=${sig} ` : `<!-- decision:approved sha=${sha} `));
}

export function repos(env: Env): string[] {
  if (!env.REPOS) return DEFAULT_REPOS;
  return env.REPOS.split(',').map((r) => r.trim()).filter(Boolean);
}

/** Decode the decision JSON the ai-review workflow hides in its escalation comment. */
export function parseDecisionComment(body: string): { decision: Decision; summary?: string } | null {
  const m = MARKER.exec(body);
  if (!m) return null;
  try {
    const bytes = Uint8Array.from(atob(m[2]), (c) => c.charCodeAt(0));
    const decision = JSON.parse(new TextDecoder().decode(bytes)) as Decision;
    const summary = decision.summary_ru ?? decision.summary
      ?? /\*\*(?:Code quality|Качество кода):\*\* (.+)/.exec(body)?.[1]?.trim();
    return { decision, summary };
  } catch {
    return null;
  }
}

/** HMAC-SHA256 over "owner/repo#pr@sha by=login", hex. Same as act.sh verifies with openssl. `by` is who approves. */
export const sign = (key: string, repo: string, pr: number, sha: string, by: string) => hmac(key, `${repo}#${pr}@${sha} by=${by}`);

/** The text they sign with "not mine". Must match signed_text in factory/decision/marks.py; can never pass for an approval. */
export const markText = (repo: string, pr: number, sha: string, mark: Mark) =>
  `not-needed ${repo}#${pr}@${sha} ${mark.facts.map((f) => `${f.kind}|${f.area}|${Number(f.check)}|${Number(f.secrets)}`).join(',')}`;

async function hmac(key: string, text: string): Promise<string> {
  const k = await crypto.subtle.importKey('raw', new TextEncoder().encode(key), { name: 'HMAC', hash: 'SHA-256' }, false, ['sign']);
  const mac = await crypto.subtle.sign('HMAC', k, new TextEncoder().encode(text));
  return [...new Uint8Array(mac)].map((b) => b.toString(16).padStart(2, '0')).join('');
}

/** Cloudflare Access puts the signed-in email in this header. No header = not through Access = refused. */
export function authorized(req: Request, env: Env): boolean {
  const email = req.headers.get('Cf-Access-Authenticated-User-Email');
  if (!email) return false;
  return !env.ALLOWED_EMAIL || email.toLowerCase() === env.ALLOWED_EMAIL.toLowerCase();
}

type Fetch = typeof fetch;

export function github(env: Env, f: Fetch = fetch) {
  return async <T>(path: string, init: { method?: string; body?: unknown } = {}): Promise<T> => {
    const res = await f(`https://api.github.com/${path}`, {
      method: init.method ?? 'GET',
      headers: {
        Authorization: `Bearer ${env.GITHUB_TOKEN}`,
        Accept: 'application/vnd.github+json',
        'User-Agent': 'dim-forge-dashboard',
        'X-GitHub-Api-Version': '2022-11-28',
        ...(init.body ? { 'Content-Type': 'application/json' } : {}),
      },
      body: init.body ? JSON.stringify(init.body) : undefined,
    });
    if (!res.ok) throw new Error(`GitHub ${init.method ?? 'GET'} ${path}: ${res.status}`);
    return (res.status === 204 ? null : await res.json()) as T;
  };
}

interface Issue { number: number; title: string; html_url: string; pull_request?: unknown; labels?: { name: string }[] }
const hasLabel = (is: Issue, name: string) => (is.labels ?? []).some((l) => l.name === name);
interface Comment { body: string; created_at: string; user?: { login: string } }
/** Review cards are written by the workflow token; text from any other account is never shown as a card. */
export const REVIEW_BOT = 'github-actions[bot]';
interface Pull { head: { sha: string }; base?: { ref: string }; state: string }
/** The newest card the review workflow wrote on a pull request. */
const lastCard = (comments: Comment[]) => [...comments].reverse().find((c) => c.user?.login === REVIEW_BOT && MARKER.test(c.body));
/** True if the card is about another commit than `sha`: after a push the old card stays on GitHub until the
 *  new commit is reviewed, and it must not be shown, or signed, as if it described the new commit
 *  (gym-tracker#144, 2026-12-26: an approval pressed 15 seconds after a push was signed for the new commit). */
const aboutAnotherCommit = (card: Comment, sha: string) => { const s = cardSha(card.body); return s !== undefined && s !== sha; };
/** Fire-drill PRs target a throwaway branch (factory/drills.md). They are tests of the line, never a decision for the owner. */
export const DRILL_BASE = /^integration\//;

export async function listPending(env: Env, f: Fetch = fetch): Promise<PendingDecision[]> {
  const gh = github(env, f);
  const out: PendingDecision[] = [];
  for (const repo of repos(env)) {
    const issues = await gh<Issue[]>(`repos/${repo}/issues?labels=needs-decision&state=open&per_page=50`);
    for (const is of issues.filter((i) => i.pull_request)) {
      const [pull, comments] = await Promise.all([
        gh<Pull>(`repos/${repo}/pulls/${is.number}`),
        gh<Comment[]>(`repos/${repo}/issues/${is.number}/comments?per_page=100`),
      ]);
      if (DRILL_BASE.test(pull.base?.ref ?? '')) continue;
      const last = lastCard(comments);
      const parsed = last ? parseDecisionComment(last.body) : null;
      if (!parsed || !last) continue;
      if (aboutAnotherCommit(last, pull.head.sha)) continue;   // the new commit gets its own card after its review
      const shots = await loadShots(gh, repo, is.number, pull.head.sha);
      out.push({ repo, pr: is.number, prTitle: is.title, url: is.html_url, sha: pull.head.sha, since: last.created_at, approved: approvedAt(comments, pull.head.sha) && hasLabel(is, 'decision:approved'), shots, ...parsed });
    }
  }
  return out.sort((a, b) => a.since.localeCompare(b.since));
}

export type DecideAction = 'approve' | 'send-back';
export interface DecideInput { repo: string; pr: number; sha: string; action: DecideAction; reason?: string; notMine?: boolean;
  /** `since` of the card they read: its words and facts are what "not mine" signs. */
  card?: string }


const FOOTER = '\n\n---\n_Sent from the dim-forge dashboard · Generated by [Claude Code](https://claude.ai/code)_';

/** The comment that records "not mine": the finished line for factory/decision/cases.yaml, which agents can copy but not write. */
export async function markComment(key: string, repo: string, pr: number, sha: string, mark: Mark, date: string): Promise<string> {
  const sig = await hmac(key, markText(repo, pr, sha, mark));
  const facts = mark.facts.map((f) => `{ kind: ${f.kind}, area: "${f.area}", check: ${f.check}, secrets: ${f.secrets} }`).join(', ');
  const next = mark.law
    ? 'A point of the constitution sent this card, so no rule can be loosened for it. Collect the line; a narrower constitution is a card of its own.'
    : 'The pull request that adds it may also loosen the rule for exactly these kinds of change, in this product only and not below a line in the digest (`factory/decision/policy.yaml`). It needs no card.';
  return `<!-- decision:not-needed sha=${sha} sig=${sig} -->\n🏷️ **"Not mine":** The owner marked on the dashboard that this kind of change did not need them.\n\n`
    + `Author agent: add this line, unchanged, to \`factory/decision/cases.yaml\` in dim-forge. ${next}\n\n`
    + `\`\`\`yaml\n- { case: "${repo}#${pr}", mark: not-needed, date: "${date}", sha: "${sha}", facts: [${facts}], sig: "${sig}" }\n\`\`\`${FOOTER}`;
}

export async function decide(env: Env, input: DecideInput, f: Fetch = fetch): Promise<void> {
  if (!repos(env).includes(input.repo)) throw new Error('unknown repo');
  if (!Number.isInteger(input.pr) || input.pr <= 0) throw new Error('bad pr');
  const by = signedIn();
  if (ownerOf(input.repo) !== by) throw new Error(`${nameOf(ownerOf(input.repo))} decides about ${input.repo}`);
  const gh = github(env, f);
  const pull = await gh<Pull>(`repos/${input.repo}/pulls/${input.pr}`);
  if (pull.state !== 'open') throw new Error('PR is closed');
  // The card showed a specific commit; refuse if the agent pushed since then.
  if (pull.head.sha !== input.sha) throw new Error('PR changed since this card was shown; reload');
  const issue = `repos/${input.repo}/issues/${input.pr}`;
  const reason = (input.reason ?? '').trim().slice(0, 4000);
  if (input.action === 'approve') {
    const comments = await gh<Comment[]>(`${issue}/comments?per_page=100`);
    const sig = await sign(env.DECISION_SIGNING_KEY, input.repo, input.pr, input.sha, by);
    // Their signature says "I saw the card of this commit", so there must be one.
    const card = lastCard(comments);
    const seen = card !== undefined && !aboutAnotherCommit(card, input.sha);
    if (input.notMine && seen) {
      if (card.created_at !== input.card) throw new Error('The card was written again since it was shown; reload');
      // First, so that a failure here leaves the approval for another press. The facts come from the card, never from the browser.
      const mark = parseDecisionComment(card.body)?.decision.mark;
      if (mark?.facts?.length) {
        const body = await markComment(env.DECISION_SIGNING_KEY, input.repo, input.pr, input.sha, mark, new Date().toISOString().slice(0, 10));
        // Recorded already? Only a comment with their signature counts, so nobody else can keep their mark out.
        if (!comments.some((c) => c.body.startsWith(body.split('\n')[0]))) await gh(`${issue}/comments`, { method: 'POST', body: { body } });
      }
    }
    // Pressing twice (or two tabs) must not post a second approval.
    if (approvedAt(comments, input.sha, sig)) {
      // Already approved; make sure the label is there too (adding it again is harmless).
      await gh(`${issue}/labels`, { method: 'POST', body: { labels: ['decision:approved'] } });
      return;
    }
    if (!seen) throw new Error('No decision card for this commit yet: it is still being reviewed; reload');
    const note = reason ? `\n\n**The owner's note** (does not block the merge; take it into account in a follow-up):\n\n${reason}` : '';
    await gh(`${issue}/comments`, { method: 'POST', body: { body: `<!-- decision:approved sha=${input.sha} sig=${sig} by=${by} -->\n✅ **Approved by the owner** (${nameOf(by)}) on the dashboard. The PR merges by itself once checks pass.${note}${FOOTER}` } });
    await gh(`${issue}/labels`, { method: 'POST', body: { labels: ['decision:approved'] } });
  } else if (input.action === 'send-back') {
    if (!reason) throw new Error('reason required');
    await gh(`${issue}/comments`, { method: 'POST', body: { body: `↩️ **Sent back by the owner:**\n\n${reason}${FOOTER}` } });
    await gh(`${issue}/labels`, { method: 'POST', body: { labels: ['status:sent-back'] } });
    await f(`https://api.github.com/${issue}/labels/needs-decision`, { method: 'DELETE', headers: { Authorization: `Bearer ${env.GITHUB_TOKEN}`, 'User-Agent': 'dim-forge-dashboard' } });
  } else {
    throw new Error('unknown action');
  }
}
