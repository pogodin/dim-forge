import { useEffect, useState } from 'react';
import type { PendingDecision } from '../server/decisions';
import Markdown from './Markdown';
import { asNumberedList } from './alternatives';
import { useDraft } from './draft';
import { cardRows, type CardRow } from './cardRows';
import Shots from './Shots';

type Load = { state: 'loading' } | { state: 'error'; msg: string } | { state: 'ok'; items: PendingDecision[] };

async function post(body: object) {
  const res = await fetch('/api/decide', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json', 'X-Dim-Forge': '1' },
    body: JSON.stringify(body),
  });
  const j = (await res.json().catch(() => ({}))) as { error?: string };
  if (!res.ok) throw new Error(j.error ?? `Ошибка ${res.status}`);
}

type Action = 'approve' | 'send-back';

function Rows({ rows }: { rows: CardRow[] }) {
  if (!rows.length) return null;
  return (
    <dl>
      {rows.map((r) => (
        <div key={r.key} className={`row-${r.key}`}><dt>{r.label}</dt><dd>{r.list ? <Markdown text={asNumberedList(r.text)} /> : r.text.includes('\n') ? <Markdown text={r.text} /> : r.text}</dd></div>
      ))}
    </dl>
  );
}

function Card({ d, returned, onChanged }: { d: PendingDecision; returned: boolean; onChanged: (action: Action) => void }) {
  // 'approved' comes from the server too, so the state survives a reload.
  const [state, setState] = useState<'idle' | Action | 'approved' | 'returned'>(returned ? 'returned' : d.approved ? 'approved' : 'idle');
  // Keyed by PR, not commit: a new push must not wipe what the developer is typing.
  const [text, setText] = useDraft(`decision:${d.repo}#${d.pr}`);
  const [err, setErr] = useState('');
  const [notMine, setNotMine] = useState(false);
  // A new commit is a new decision: show its own approval state, keep the draft text.
  useEffect(() => { setNotMine(false); setState((s) => (s === 'approve' || s === 'send-back' ? s : returned ? 'returned' : d.approved ? 'approved' : 'idle')); }, [d.sha, d.approved, returned]);

  const act = async (action: Action) => {
    setErr('');
    setState(action);
    try {
      await post({ repo: d.repo, pr: d.pr, sha: d.sha, action, reason: text, notMine: action === 'approve' && notMine, card: d.since });
      setText('');
      setState(action === 'approve' ? 'approved' : 'returned');
      onChanged(action);
    } catch (e) {
      setErr((e as Error).message);
      setState('idle');
    }
  };
  const busy = state === 'approve' || state === 'send-back';
  const finished = state === 'approved' || state === 'returned';
  const rows = cardRows(d.decision, d.shots?.state === 'ready');
  const mark = d.decision.mark;
  const hasText = text.trim().length > 0;

  return (
    <div className={finished ? 'decision done' : 'decision'}>
      <strong>{d.decision.title_ru || d.decision.title || d.prTitle}</strong>
      {!finished && (d.shots ? (
        <>
          <Rows rows={rows.filter((r) => r.key === 'problem')} />
          <Shots shots={d.shots} repo={d.repo} d={d.decision} />
          <Rows rows={rows.filter((r) => r.key !== 'problem')} />
        </>
      ) : <Rows rows={rows} />)}
      {!finished && d.summary && <div className="muted">Качество кода: {d.summary}</div>}
      {!finished && (
        <label className="comment-box">
          <span>Комментарий: с чем не согласны или что учесть</span>
          <textarea value={text} onChange={(e) => setText(e.target.value)} placeholder="Например: цвет оставить старый, а остальное ок" rows={3} disabled={busy} />
        </label>
      )}
      {!finished && !!mark?.facts.length && (
        <label className="not-mine">
          <input type="checkbox" checked={notMine} onChange={(e) => setNotMine(e.target.checked)} disabled={busy} />
          <span>
            <strong>Не моё:</strong> такое впредь решайте без меня
            <span className="muted small">Что это: {mark.ru.join('; ')}.{mark.law && ' Это пункт конституции: отметка сохранится, а сам пункт изменится только отдельной вашей карточкой.'}</span>
          </span>
        </label>
      )}
      <div className="actions">
        {state === 'approved' && <span className="status ok">✓ Вы одобрили. Смержится само, когда пройдут проверки</span>}
        {state === 'returned' && <span className="status">Отклонено. Агент доработает и пришлёт снова</span>}
        {!finished && (
          <>
            <button className="btn primary" disabled={busy} onClick={() => void act('approve')}>
              {state === 'approve' ? 'Одобряю…' : 'Одобрить'}
            </button>
            <button className="btn" disabled={busy || !hasText} title={hasText ? '' : 'Сначала напишите, с чем не согласны'} onClick={() => void act('send-back')}>
              {state === 'send-back' ? 'Отправляю…' : 'Отклонить'}
            </button>
          </>
        )}
        <a className="muted" href={d.url}>{d.repo.split('/')[1]} #{d.pr}</a>
      </div>
      {!finished && !hasText && <div className="muted small">Чтобы отклонить, напишите, с чем не согласны.</div>}
      {err && <div className="error">Не получилось: {err}</div>}
    </div>
  );
}

export default function Decisions() {
  const [load, setLoad] = useState<Load>({ state: 'loading' });
  const refresh = () =>
    fetch('/api/decisions', { cache: 'no-store' })
      .then(async (r) => {
        if (!r.ok) throw new Error(`Ошибка ${r.status}`);
        setLoad({ state: 'ok', items: (await r.json()) as PendingDecision[] });
      })
      .catch((e: Error) => setLoad((prev) => (prev.state === 'ok' ? prev : { state: 'error', msg: e.message })));
  useEffect(() => {
    void refresh();
    // Merged PRs drop off by themselves: re-check when the tab comes back and every minute.
    const onFocus = () => { if (document.visibilityState === 'visible') void refresh(); };
    document.addEventListener('visibilitychange', onFocus);
    const t = setInterval(onFocus, 60_000);
    return () => { document.removeEventListener('visibilitychange', onFocus); clearInterval(t); };
  }, []);

  // Keep a card on screen after "send back" even though the server no longer lists it, so the result stays visible.
  const [gone, setGone] = useState<Record<string, PendingDecision>>({});
  const items = load.state === 'ok' ? load.items : [];
  const shown = [...items, ...Object.values(gone).filter((g) => !items.some((d) => d.repo === g.repo && d.pr === g.pr))];
  const waiting = items.filter((d) => !d.approved).length;

  return (
    <section className="card attention">
      <h2>Нужно ваше решение{waiting > 0 ? ` (${waiting})` : ''}</h2>
      {load.state === 'loading' && <p className="muted">Загружаю…</p>}
      {load.state === 'error' && <p className="muted">Не удалось загрузить решения ({load.msg}).</p>}
      {load.state === 'ok' && shown.length === 0 && <p className="muted">Решений не ждёт. Всё остальное мержится само.</p>}
      {shown.map((d) => (
        <Card key={`${d.repo}#${d.pr}`} d={d} returned={gone[`${d.repo}#${d.pr}`]?.sha === d.sha} onChanged={(action) => { if (action === 'send-back') setGone((g) => ({ ...g, [`${d.repo}#${d.pr}`]: d })); void refresh(); }} />
      ))}
    </section>
  );
}
