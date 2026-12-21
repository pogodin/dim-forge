import { useEffect, useState } from 'react';
import type { Need } from '../server/needs';
import type { Status } from './status';

type Item = { key: string; when: string; now: boolean; title: string; detail?: string; time?: string; url?: string; ref?: { repo: string; number: number } };
type Load = { state: 'loading' } | { state: 'live'; items: Item[] } | { state: 'fallback'; msg: string };

const fromNeed = (n: Need): Item => ({
  key: `${n.repo}#${n.number}`, when: n.when ?? 'Когда сможете', now: n.now, title: n.title, detail: n.detail, time: n.time, url: n.url,
  ref: n.isPr ? undefined : { repo: n.repo, number: n.number },
});
const fromStatic = (n: Status['needsYou'][number], i: number): Item => ({ key: `s${i}`, when: n.when, now: !!n.now, title: n.title, detail: n.detail, time: n.time });

/** "Где нужно ваше участие": live from GitHub issues; falls back to status.json if the API is unreachable (e.g. `npm run dev`). */
export default function NeedsYou({ fallback }: { fallback: Status['needsYou'] }) {
  const [load, setLoad] = useState<Load>({ state: 'loading' });
  const [busy, setBusy] = useState('');
  const [err, setErr] = useState('');
  const refresh = () =>
    fetch('/api/needs', { cache: 'no-store' })
      .then(async (r) => {
        if (!r.ok) throw new Error(`Ошибка ${r.status}`);
        setLoad({ state: 'live', items: ((await r.json()) as Need[]).map(fromNeed) });
      })
      .catch((e: Error) => setLoad({ state: 'fallback', msg: e.message }));
  useEffect(() => { void refresh(); }, []);

  const done = async (it: Item) => {
    if (!it.ref) return;
    setBusy(it.key); setErr('');
    try {
      const r = await fetch('/api/needs', { method: 'POST', headers: { 'Content-Type': 'application/json', 'X-Dim-Forge': '1' }, body: JSON.stringify(it.ref) });
      if (!r.ok) throw new Error(((await r.json().catch(() => ({}))) as { error?: string }).error ?? `Ошибка ${r.status}`);
      await refresh();
    } catch (e) {
      setErr((e as Error).message);
    } finally {
      setBusy('');
    }
  };

  const items = load.state === 'live' ? load.items : load.state === 'fallback' ? fallback.map(fromStatic) : [];
  return (
    <section className="card attention">
      <h2>Где нужно ваше участие</h2>
      {load.state === 'loading' && <p className="muted">Загружаю…</p>}
      {load.state === 'fallback' && <p className="muted">Не удалось получить свежий список ({load.msg}), показываю сохранённый.</p>}
      {load.state !== 'loading' && items.length === 0 && <p className="muted">Сейчас от вас ничего не нужно.</p>}
      {items.map((n, i) => (
        <div className="li" key={n.key}>
          <span className={n.now ? 'tag now' : i < 3 ? 'tag soon' : 'tag grey'}>{n.when}</span>
          <div className="grow">
            <strong>{n.url ? <a href={n.url}>{n.title}</a> : n.title}</strong>
            {n.detail && <div className="muted">{n.detail}</div>}
          </div>
          {n.time && <span className="muted nowrap">{n.time}</span>}
          {n.ref && <button className="btn" disabled={busy === n.key} onClick={() => void done(n)}>Сделано</button>}
        </div>
      ))}
      {err && <div className="error">{err}</div>}
    </section>
  );
}
