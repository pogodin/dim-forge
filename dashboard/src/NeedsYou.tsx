import { useEffect, useState } from 'react';
import type { Need } from '../server/needs';
import Markdown from './Markdown';
import { useDraft } from './draft';
import type { Status } from './status';

type Item = {
  key: string; when: string; now: boolean; title: string; detail?: string; body?: string; time?: string; url?: string;
  doneLabel?: string; replied?: boolean; ref?: { repo: string; number: number };
};
type Load = { state: 'loading' } | { state: 'live'; items: Item[] } | { state: 'fallback'; msg: string };

const fromNeed = (n: Need): Item => ({
  key: `${n.repo}#${n.number}`, when: n.when ?? 'Когда сможете', now: n.now, title: n.title, detail: n.detail, body: n.body,
  time: n.time, url: n.url, doneLabel: n.doneLabel, replied: n.replied,
  ref: n.isPr ? undefined : { repo: n.repo, number: n.number },
});
const fromStatic = (n: Status['needsYou'][number], i: number): Item => ({ key: `s${i}`, when: n.when, now: !!n.now, title: n.title, detail: n.detail, time: n.time });

async function send(ref: { repo: string; number: number }, action: 'done' | 'reply', text = '') {
  const r = await fetch('/api/needs', { method: 'POST', headers: { 'Content-Type': 'application/json', 'X-Dim-Forge': '1' }, body: JSON.stringify({ ...ref, action, text }) });
  if (!r.ok) throw new Error(((await r.json().catch(() => ({}))) as { error?: string }).error ?? `Ошибка ${r.status}`);
}

function Row({ it, index, open, onToggle, onChanged }: { it: Item; index: number; open: boolean; onToggle: () => void; onChanged: () => void }) {
  const [state, setState] = useState<'idle' | 'busy' | 'done' | 'replied'>(it.replied ? 'replied' : 'idle');
  const [text, setText] = useDraft(`need:${it.key}`);
  const [replying, setReplying] = useState(text !== '');
  const [err, setErr] = useState('');
  const act = async (action: 'done' | 'reply') => {
    if (!it.ref) return;
    setState('busy'); setErr('');
    try {
      await send(it.ref, action, text);
      setState(action === 'done' ? 'done' : 'replied'); setReplying(false); setText('');
      onChanged();
    } catch (e) {
      setErr((e as Error).message); setState('idle');
    }
  };
  const expandable = !!it.body && it.body !== it.detail;

  if (state === 'done') {
    return <div className="li"><span className="tag ok">Готово</span><div className="grow"><strong>{it.title}</strong><div className="muted">Отмечено. Агент увидит это и продолжит.</div></div></div>;
  }
  return (
    <div className="need">
      <div className="li need-head" onClick={expandable ? onToggle : undefined} role={expandable ? 'button' : undefined}>
        <span className={it.now ? 'tag now' : index < 3 ? 'tag soon' : 'tag grey'}>{it.when}</span>
        <div className="grow">
          <strong>{it.title}</strong>
          {!open && it.detail && <div className="muted">{it.detail}</div>}
          {state === 'replied' && <div className="status">💬 Ваш ответ у агента, он доработает и вернёт пункт сюда</div>}
        </div>
        {it.time && <span className="muted nowrap">{it.time}</span>}
        {expandable && <span className="chev" aria-hidden="true">{open ? '▴' : '▾'}</span>}
      </div>
      {open && (
        <div className="need-body">
          {it.body && <Markdown text={it.body} />}
          {it.ref && (
            <>
              {replying && (
                <textarea value={text} onChange={(e) => setText(e.target.value)} rows={3} disabled={state === 'busy'}
                  placeholder="Что не так, что поменять, или ваш вопрос. Агент ответит и доработает." />
              )}
              <div className="actions">
                {!replying && <button className="btn primary" disabled={state === 'busy'} onClick={() => void act('done')}>{state === 'busy' ? 'Отправляю…' : it.doneLabel ?? 'Сделано'}</button>}
                {!replying && <button className="btn" disabled={state === 'busy'} onClick={() => setReplying(true)}>Ответить / нужны правки</button>}
                {replying && <button className="btn primary" disabled={state === 'busy' || !text.trim()} onClick={() => void act('reply')}>{state === 'busy' ? 'Отправляю…' : 'Отправить агенту'}</button>}
                {replying && <button className="btn" disabled={state === 'busy'} onClick={() => setReplying(false)}>Отмена</button>}
                {it.url && <a className="muted" href={it.url} target="_blank" rel="noreferrer">на GitHub</a>}
              </div>
            </>
          )}
          {err && <div className="error">Не получилось: {err}</div>}
        </div>
      )}
    </div>
  );
}

/** "Где нужно ваше участие": live from GitHub issues, each one self-contained (steps, links, screenshots, buttons). Falls back to status.json if the API is unreachable. */
export default function NeedsYou({ fallback }: { fallback: Status['needsYou'] }) {
  const [load, setLoad] = useState<Load>({ state: 'loading' });
  const [openKey, setOpenKey] = useState<string | null>(null);
  const refresh = () =>
    fetch('/api/needs', { cache: 'no-store' })
      .then(async (r) => {
        if (!r.ok) throw new Error(`Ошибка ${r.status}`);
        const items = ((await r.json()) as Need[]).map(fromNeed);
        setLoad({ state: 'live', items });
        setOpenKey((k) => k ?? items.find((i) => i.body)?.key ?? null); // first item open by default
      })
      .catch((e: Error) => setLoad((prev) => (prev.state === 'live' ? prev : { state: 'fallback', msg: e.message })));
  useEffect(() => { void refresh(); }, []);

  const items = load.state === 'live' ? load.items : load.state === 'fallback' ? fallback.map(fromStatic) : [];
  return (
    <section className="card attention">
      <h2>Где нужно ваше участие{load.state === 'live' && items.length > 0 ? ` (${items.length})` : ''}</h2>
      {load.state === 'loading' && <p className="muted">Загружаю…</p>}
      {load.state === 'fallback' && <p className="muted">Не удалось получить свежий список ({load.msg}), показываю сохранённый.</p>}
      {load.state !== 'loading' && items.length === 0 && <p className="muted">Сейчас от вас ничего не нужно.</p>}
      {items.map((it, i) => (
        <Row key={it.key} it={it} index={i} open={openKey === it.key} onToggle={() => setOpenKey(openKey === it.key ? null : it.key)} onChanged={() => void refresh()} />
      ))}
    </section>
  );
}
