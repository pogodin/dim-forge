import { describe, expect, it, vi } from 'vitest';
import { authorized, cardSha, decide, listPending, parseDecisionComment, sign, type Env } from './decisions';

const env: Env = { GITHUB_TOKEN: 't', DECISION_SIGNING_KEY: 'k', ALLOWED_EMAIL: 'me@example.com' };
const b64 = (o: object) => btoa(String.fromCharCode(...new TextEncoder().encode(JSON.stringify(o))));
const escalation = (d: object) => `<!-- ai-review:decision ${b64(d)} -->\n🧭 **Нужно ваше решение: x**\n\n**Качество кода:** Чисто.\n`;

const A = 'a'.repeat(40), B = 'b'.repeat(40);
const cardFor = (sha: string, d: object) => `<!-- ai-review:card sha=${sha} -->\n${escalation(d)}`;
const bot = { login: 'github-actions[bot]' };

describe('parseDecisionComment', () => {
  it('decodes the hidden Cyrillic JSON and the quality line', () => {
    const r = parseDecisionComment(escalation({ title_ru: 'Добавить очередь', tradeoffs_ru: 'Дороже' }));
    expect(r).toEqual({ decision: { title_ru: 'Добавить очередь', tradeoffs_ru: 'Дороже' }, summary: 'Чисто.' });
  });
  it('prefers summary_ru from the hidden JSON (GitHub text is English)', () => {
    const body = `<!-- ai-review:decision ${b64({ title: 'Add a queue', title_ru: 'Добавить очередь', summary: 'Clean.', summary_ru: 'Чисто.' })} -->\n**Code quality:** Clean.\n`;
    expect(parseDecisionComment(body)?.summary).toBe('Чисто.');
  });
  it('ignores other comments', () => expect(parseDecisionComment('hello')).toBeNull());
  it('reads a card that names its commit, and that commit', () => {
    const body = cardFor(A, { title_ru: 'x' });
    expect(parseDecisionComment(body)?.decision).toEqual({ title_ru: 'x' });
    expect(cardSha(body)).toBe(A);
    expect(cardSha(escalation({}))).toBeUndefined();
  });
  it('takes a card only from the start of a comment, where the reviewer\'s own words cannot be', () => {
    expect(parseDecisionComment(`🔁 **AI review: changes requested**\n\n${cardFor(A, { title_ru: 'x' })}`)).toBeNull();
  });
});

describe('sign', () => {
  it('matches openssl dgst -sha256 -hmac (what act.sh checks)', async () => {
    // printf 'a/b#1@abc by=ann' | openssl dgst -sha256 -hmac k -r
    expect(await sign('k', 'a/b', 1, 'abc', 'ann')).toBe('5d6dec627612f5974b0cd66ad45e9a33937b2d0326be7c34edf2e08b30aad3cf');
  });
});

describe('"not mine"', () => {
  const mark = { law: false, ru: ['новый процесс с секретом'], facts: [{ kind: 'workflow.added-powered', area: 'github-other', check: false, secrets: true }] };
  const REPO = 'pogodin/gym-tracker';
  const press = async (body: string, extra: object = {}, more: object[] = []) => {
    const { f, calls } = fakeGitHub({
      [`repos/${REPO}/pulls/7`]: { head: { sha: A }, state: 'open' },
      [`repos/${REPO}/issues/7/comments`]: [{ body, created_at: 'T1', user: bot }, ...more],
      [`repos/${REPO}/issues/7/labels`]: [],
    });
    await decide(env, { repo: REPO, pr: 7, sha: A, action: 'approve', notMine: true, card: 'T1', ...extra }, f);
    return calls.filter((c) => c.method === 'POST' && c.path.endsWith('/comments')).map((c) => (c.body as { body: string }).body);
  };

  it('is signed as factory/decision/marks.py checks it', async () => {
    // The same example is in factory/decision/test_policy.py.
    const [marked, approved] = await press(cardFor(A, { mark }));
    expect(marked).toContain('sig: "c2747b5a18dbbe5959a179cd1625f358ddbe92cbc9af4e16ee53e3c8832bfe1d"');
    expect(marked).toContain('- { case: "pogodin/gym-tracker#7", mark: not-needed, ');
    expect(marked).toContain('facts: [{ kind: workflow.added-powered, area: "github-other", check: false, secrets: true }]');
    expect(approved).toMatch(/^<!-- decision:approved /);
  });
  it('says that a point of the constitution stays', async () => {
    expect((await press(cardFor(A, { mark: { ...mark, law: true } })))[0]).toContain('no rule can be loosened');
  });
  it('is recorded once, only when they ticked it, and only for a card that has it', async () => {
    const card = cardFor(A, { mark });
    expect(await press(card, { notMine: false })).toHaveLength(1);
    expect(await press(cardFor(A, { mark: null }))).toHaveLength(1);
    const [marked] = await press(card);
    expect(await press(card, {}, [{ body: marked, created_at: '' }])).toHaveLength(1);
  });
  it('cannot be kept out by a look-alike comment without their signature', async () => {
    expect(await press(cardFor(A, { mark }), {}, [{ body: `<!-- decision:not-needed sha=${A} sig=x -->`, created_at: '' }])).toHaveLength(2);
  });
  it('is refused, with the approval, when the card was written again after they read it', async () => {
    await expect(press(cardFor(A, { mark }), { card: 'T0' })).rejects.toThrow('written again');
  });
  it('is not recorded for a card of another commit', async () => {
    await expect(press(cardFor(B, { mark }))).rejects.toThrow('No decision card');
  });
});

describe('authorized', () => {
  const req = (email?: string) => new Request('https://x/api', { headers: email ? { 'Cf-Access-Authenticated-User-Email': email } : {} });
  it('allows only the configured Access email', () => {
    expect(authorized(req('ME@example.com'), env)).toBe(true);
    expect(authorized(req('other@example.com'), env)).toBe(false);
    expect(authorized(req(), env)).toBe(false);
  });
  it('without ALLOWED_EMAIL trusts any Access identity, but still needs the header', () => {
    const open = { ...env, ALLOWED_EMAIL: undefined };
    expect(authorized(req('someone@example.com'), open)).toBe(true);
    expect(authorized(req(), open)).toBe(false);
  });
});

function fakeGitHub(routes: Record<string, unknown>) {
  const calls: { method: string; path: string; body?: unknown }[] = [];
  const f = vi.fn(async (url: string, init?: RequestInit) => {
    const path = url.replace('https://api.github.com/', '');
    const method = init?.method ?? 'GET';
    calls.push({ method, path, body: init?.body ? JSON.parse(String(init.body)) : undefined });
    const key = Object.keys(routes).find((k) => path.startsWith(k));
    return new Response(JSON.stringify(key ? routes[key] : {}), { status: 200 });
  });
  return { f: f as unknown as typeof fetch, calls };
}

describe('listPending', () => {
  it('returns escalated PRs with the latest decision card written by the review workflow', async () => {
    const { f } = fakeGitHub({
      'repos/pogodin/dim-forge/issues?': [{ number: 7, title: 'PR', html_url: 'u', pull_request: {} }],
      'repos/pogodin/gym-tracker/issues?': [],
      'repos/pogodin/dim-forge/pulls/7': { head: { sha: 's1' }, state: 'open' },
      'repos/pogodin/dim-forge/issues/7/comments': [
        { body: escalation({ title_ru: 'старое' }), created_at: '2026-12-20T01:00:00Z', user: { login: 'github-actions[bot]' } },
        { body: escalation({ title_ru: 'новое' }), created_at: '2026-12-20T02:00:00Z', user: { login: 'github-actions[bot]' } },
        { body: escalation({ title_ru: 'подделка' }), created_at: '2026-12-20T03:00:00Z', user: { login: 'someone-else' } },
      ],
    });
    const r = await listPending(env, f);
    expect(r).toHaveLength(1);
    expect(r[0]).toMatchObject({ repo: 'pogodin/dim-forge', pr: 7, sha: 's1', decision: { title_ru: 'новое' }, approved: false });
  });
  it('never shows a fire-drill PR (base is a throwaway integration/ branch) as a decision', async () => {
    const { f } = fakeGitHub({
      'repos/pogodin/dim-forge/issues?': [{ number: 7, title: 'PR', html_url: 'u', pull_request: {} }, { number: 8, title: 'Drill', html_url: 'u', pull_request: {} }],
      'repos/pogodin/gym-tracker/issues?': [],
      'repos/pogodin/dim-forge/pulls/7': { head: { sha: 's1' }, base: { ref: 'main' }, state: 'open' },
      'repos/pogodin/dim-forge/pulls/8': { head: { sha: 's2' }, base: { ref: 'integration/20261222-a1b2c3' }, state: 'open' },
      'repos/pogodin/dim-forge/issues/7/comments': [{ body: escalation({ title_ru: 'настоящее' }), created_at: '2026-12-20T01:00:00Z', user: { login: 'github-actions[bot]' } }],
      'repos/pogodin/dim-forge/issues/8/comments': [{ body: escalation({ title_ru: 'учебное' }), created_at: '2026-12-20T02:00:00Z', user: { login: 'github-actions[bot]' } }],
    });
    expect((await listPending(env, f)).map((d) => d.pr)).toEqual([7]);
  });
  it('marks a PR approved only when the approval names its current commit', async () => {
    const mk = (sha: string, labels = [{ name: 'decision:approved' }]) => fakeGitHub({
      'repos/pogodin/dim-forge/issues?': [{ number: 7, title: 'PR', html_url: 'u', pull_request: {}, labels }],
      'repos/pogodin/gym-tracker/issues?': [],
      'repos/pogodin/dim-forge/pulls/7': { head: { sha }, state: 'open' },
      'repos/pogodin/dim-forge/issues/7/comments': [
        { body: escalation({ title_ru: 'x' }), created_at: '2026-12-20T01:00:00Z', user: { login: 'github-actions[bot]' } },
        { body: '<!-- decision:approved sha=s1 sig=abc -->', created_at: '2026-12-20T02:00:00Z' },
      ],
    }).f;
    expect((await listPending(env, mk('s1')))[0].approved).toBe(true);
    expect((await listPending(env, mk('s2')))[0].approved).toBe(false);
  });
  it('shows no card while the head commit is newer than the commit the card was written for', async () => {
    // gym-tracker#144: after a push the label and the old card stay until the review job starts.
    const mk = (head: string) => fakeGitHub({
      'repos/pogodin/dim-forge/issues?': [{ number: 7, title: 'PR', html_url: 'u', pull_request: {}, labels: [{ name: 'needs-decision' }] }],
      'repos/pogodin/gym-tracker/issues?': [],
      'repos/pogodin/dim-forge/pulls/7': { head: { sha: head }, state: 'open' },
      'repos/pogodin/dim-forge/issues/7/comments': [{ body: cardFor(A, { title_ru: 'x' }), created_at: '2026-12-26T03:45:25Z', user: bot }],
    }).f;
    expect((await listPending(env, mk(A))).map((d) => d.sha)).toEqual([A]);
    expect(await listPending(env, mk(B))).toEqual([]);
  });
  it('shows the buttons again when the merge failed and the workflow removed the label', async () => {
    const f = fakeGitHub({
      'repos/pogodin/dim-forge/issues?': [{ number: 7, title: 'PR', html_url: 'u', pull_request: {}, labels: [{ name: 'needs-decision' }] }],
      'repos/pogodin/gym-tracker/issues?': [],
      'repos/pogodin/dim-forge/pulls/7': { head: { sha: 's1' }, state: 'open' },
      'repos/pogodin/dim-forge/issues/7/comments': [
        { body: escalation({ title_ru: 'x' }), created_at: '2026-12-20T01:00:00Z', user: { login: 'github-actions[bot]' } },
        { body: '<!-- decision:approved sha=s1 sig=abc -->', created_at: '2026-12-20T02:00:00Z' },
      ],
    }).f;
    expect((await listPending(env, f))[0].approved).toBe(false);
  });
});

describe('decide', () => {
  const card = { body: escalation({ title_ru: 'x' }), user: bot };   // an old card, which names no commit
  const open = { 'repos/pogodin/gym-tracker/pulls/5': { head: { sha: 's1' }, state: 'open' }, 'repos/pogodin/gym-tracker/issues/5/comments': [card] };
  it('approve posts a signed comment, then adds the label', async () => {
    const { f, calls } = fakeGitHub(open);
    await decide(env, { repo: 'pogodin/gym-tracker', pr: 5, sha: 's1', action: 'approve' }, f);
    const sig = await sign('k', 'pogodin/gym-tracker', 5, 's1', 'pogodin');
    expect(calls[2]).toMatchObject({ method: 'POST', path: 'repos/pogodin/gym-tracker/issues/5/comments' });
    expect((calls[2].body as { body: string }).body).toMatch(new RegExp(`^<!-- decision:approved sha=s1 sig=${sig} by=pogodin -->\n✅ \\*\\*Approved by the owner\\*\\* \\(Sergey\\)`));
    expect(calls[3]).toMatchObject({ method: 'POST', body: { labels: ['decision:approved'] } });
  });
  it('a second press on the same commit posts no new comment, only re-ensures the label', async () => {
    const sig = await sign(env.DECISION_SIGNING_KEY, 'pogodin/gym-tracker', 5, 's1', 'pogodin');
    const { f, calls } = fakeGitHub({ ...open, 'repos/pogodin/gym-tracker/issues/5/comments': [{ body: `<!-- decision:approved sha=s1 sig=${sig} by=pogodin -->` }] });
    await decide(env, { repo: 'pogodin/gym-tracker', pr: 5, sha: 's1', action: 'approve' }, f);
    expect(calls.filter((c) => c.method !== 'GET')).toEqual([
      { method: 'POST', path: 'repos/pogodin/gym-tracker/issues/5/labels', body: { labels: ['decision:approved'] } },
    ]);
  });
  it('a look-alike approval without the right signature does not stop a real one', async () => {
    const { f, calls } = fakeGitHub({ ...open, 'repos/pogodin/gym-tracker/issues/5/comments': [card, { body: '<!-- decision:approved sha=s1 sig=x -->' }] });
    await decide(env, { repo: 'pogodin/gym-tracker', pr: 5, sha: 's1', action: 'approve' }, f);
    expect(calls.some((c) => c.method === 'POST' && c.path.endsWith('/comments'))).toBe(true);
  });
  it('refuses when the PR moved on since the card was shown', async () => {
    const { f } = fakeGitHub(open);
    await expect(decide(env, { repo: 'pogodin/gym-tracker', pr: 5, sha: 'old', action: 'approve' }, f)).rejects.toThrow(/changed/);
  });
  it('signs nothing for a commit that has no card of its own', async () => {
    // gym-tracker#144: the card is about commit A, the agent pushed B, and the page was loaded after the push.
    const at = (head: string, comments: unknown[]) => fakeGitHub({ 'repos/pogodin/gym-tracker/pulls/5': { head: { sha: head }, state: 'open' }, 'repos/pogodin/gym-tracker/issues/5/comments': comments });
    const press = (g: ReturnType<typeof fakeGitHub>, sha: string) => decide(env, { repo: 'pogodin/gym-tracker', pr: 5, sha, action: 'approve' }, g.f);
    const stale = at(B, [{ body: cardFor(A, {}), user: bot }]);
    await expect(press(stale, B)).rejects.toThrow(/No decision card for this commit/);
    expect(stale.calls.filter((c) => c.method !== 'GET')).toEqual([]);
    const none = at(B, [{ body: cardFor(B, {}), user: { login: 'someone-else' } }]);
    await expect(press(none, B)).rejects.toThrow(/No decision card for this commit/);
    const fresh = at(B, [{ body: cardFor(A, {}), user: bot }, { body: cardFor(B, {}), user: bot }]);
    await press(fresh, B);
    expect(fresh.calls.filter((c) => c.method === 'POST').map((c) => c.path.split('/').pop())).toEqual(['comments', 'labels']);
  });
  it('approve with a note puts the note in the same signed comment', async () => {
    const { f, calls } = fakeGitHub(open);
    await decide(env, { repo: 'pogodin/gym-tracker', pr: 5, sha: 's1', action: 'approve', reason: 'keep the old color' }, f);
    const body = (calls[2].body as { body: string }).body;
    expect(body).toContain('<!-- decision:approved sha=s1 ');
    expect(body).toContain("The owner's note");
    expect(body).toContain('keep the old color');
  });
  it('refuses repos outside the list and send-back without a reason', async () => {
    const { f } = fakeGitHub(open);
    await expect(decide(env, { repo: 'evil/repo', pr: 5, sha: 's1', action: 'approve' }, f)).rejects.toThrow(/repo/);
    await expect(decide(env, { repo: 'pogodin/gym-tracker', pr: 5, sha: 's1', action: 'send-back' }, f)).rejects.toThrow(/reason/);
  });
});
