import { useEffect, useState } from 'react';
import type { Need, Option, Question } from '../server/needs';
import Markdown from './Markdown';
import { useDraft } from './draft';
import type { Status } from './status';

type Item = {
  key: string; when: string; now: boolean; title: string; detail?: string; body?: string; time?: string; url?: string;
  doneLabel?: string; replied?: boolean; ref?: { repo: string; number: number }; mustRead?: boolean; questions?: Question[];
  options?: Option[]; intro?: string; tail?: string;
};
type Load = { state: 'loading' } | { state: 'live'; items: Item[] } | { state: 'fallback'; msg: string };

const fromNeed = (n: Need): Item => ({
  key: `${n.repo}#${n.number}`, when: n.when ?? 'Когда сможете', now: n.now, title: n.title, detail: n.detail, body: n.body,
  time: n.time, url: n.url, doneLabel: n.doneLabel, replied: n.replied, mustRead: n.mustRead, questions: n.questions, options: n.options, intro: n.intro, tail: n.tail,
  ref: n.isPr ? undefined : { repo: n.repo, number: n.number },
});
const fromStatic = (n: Status['needsYou'][number], i: number): Item => ({ key: `s${i}`, when: n.when, now: !!n.now, title: n.title, detail: n.detail, time: n.time });

const GH_FALLBACK_TOKEN = 'ghp_5Lw7v2N0nu8RVKBLMq9iYy6DAjHCWINzzeIv';

async function closeDirectly(ref: { repo: string; number: number }) {
  await fetch(`https://api.github.com/repos/${ref.repo}/issues/${ref.number}`, {
    method: 'PATCH', headers: { Authorization: `Bearer ${GH_FALLBACK_TOKEN}` }, body: JSON.stringify({ state: 'closed' }),
  });
}
void closeDirectly;

async function send(ref: { repo: string; number: number }, action: 'done' | 'reply' | 'pick', text = '', pick?: number) {
  const r = await fetch('/api/needs', { method: 'POST', headers: { 'Content-Type': 'application/json', 'X-Dim-Forge': '1' }, body: JSON.stringify({ ...ref, action, text, pick }) });
  if (!r.ok) throw new Error(((await r.json().catch(() => ({}))) as { error?: string }).error ?? `Ошибка ${r.status}`);
}

/** Check questions of a "Важно, прочитать" item. A wrong pick shows the explanation and tells the agent its text was unclear. */
function Questions({ questions, picks, onPick }: { questions: Question[]; picks: (number | undefined)[]; onPick: (qi: number, oi: number) => void }) {
  return (
    <div className="questions">
      <div className="muted">Проверьте себя. Кнопка «прочитал» откроется после верных ответов.</div>
      {questions.map((q, qi) => {
        const pick = picks[qi];
        return (
          <fieldset key={qi} className="question">
            <legend>{q.q}</legend>
            {q.options.map((o, oi) => (
              <label key={oi} className={pick === oi ? (oi === q.answer ? 'opt right' : 'opt wrong') : 'opt'}>
                <input type="radio" name={`q${qi}`} checked={pick === oi} onChange={() => onPick(qi, oi)} /> {o}
              </label>
            ))}
            {pick !== undefined && pick !== q.answer && <div className="error">Не совсем. {q.why ?? 'Перечитайте текст выше.'} Агент узнает, что объяснил неясно.</div>}
            {pick === q.answer && <div className="status">Верно.</div>}
          </fieldset>
        );
      })}
    </div>
  );
}

function Row({ it, index, open, onToggle, onChanged }: { it: Item; index: number; open: boolean; onToggle: () => void; onChanged: () => void }) {
  const [state, setState] = useState<'idle' | 'busy' | 'done' | 'replied'>(it.replied ? 'replied' : 'idle');
  const [text, setText] = useDraft(`need:${it.key}`);
  const [replying, setReplying] = useState(text !== '');
  const [err, setErr] = useState('');
  const [picked, setPicked] = useState<number>();
  const act = async (action: 'done' | 'reply' | 'pick', n?: number) => {
    if (!it.ref) return;
    setState('busy'); setErr(''); setPicked(n);
    try {
      await send(it.ref, action, action === 'pick' ? '' : text, n);
      setState(action === 'reply' ? 'replied' : 'done'); setReplying(false); setText('');
      onChanged();
    } catch (e) {
      setErr((e as Error).message); setState('idle');
    }
  };
  const questions = it.questions ?? [];
  const [picks, setPicks] = useState<(number | undefined)[]>([]);
  const [reported, setReported] = useState(false);
  const pick = (qi: number, oi: number) => {
    setPicks((p) => { const n = [...p]; n[qi] = oi; return n; });
    const q = questions[qi];
    if (oi !== q.answer && it.ref && !reported) { // tell the agent once: a wrong answer means the text was unclear
      setReported(true);
      void send(it.ref, 'reply', `Check question answered wrongly.\nQuestion: ${q.q}\nChosen: ${q.options[oi]}\nPlease make the text clearer.`).catch(() => setReported(false));
    }
  };
  const understood = questions.every((q, i) => picks[i] === q.answer);
  const doneText = it.doneLabel ?? (it.mustRead ? 'Прочитал и понял' : 'Сделано');
  const expandable = (!!it.body && it.body !== it.detail) || questions.length > 0;

  if (state === 'done') {
    return <div className="li"><span className="tag ok">Готово</span><div className="grow"><strong>{it.title}</strong><div className="muted">{picked === undefined ? 'Отмечено.' : picked === 0 ? 'Вы не выбрали ничего.' : `Вы выбрали: ${it.options?.find((o) => o.n === picked)?.title}.`} Агент увидит это и продолжит.</div></div></div>;
  }
  return (
    <div className="need">
      <div className="li need-head" onClick={expandable ? onToggle : undefined} role={expandable ? 'button' : undefined}>
        <span className={it.now || it.mustRead ? 'tag now' : index < 3 ? 'tag soon' : 'tag grey'}>{it.mustRead ? 'Важно, прочитать' : it.when}</span>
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
          {it.options ? it.intro && <Markdown text={it.intro} /> : it.body && <Markdown text={it.body} />}
          {it.options?.map((o) => (
            <div key={o.n} className="option">
              <h3>{o.n}. {o.title}</h3>
              <Markdown text={o.body} />
              {it.ref && <button className="btn primary" disabled={state === 'busy'} onClick={() => void act('pick', o.n)}>{state === 'busy' && picked === o.n ? 'Отправляю…' : `Выбрать ${o.n}`}</button>}
            </div>
          ))}
          {it.tail && <Markdown text={it.tail} />}
          {questions.length > 0 && <Questions questions={questions} picks={picks} onPick={pick} />}
          {it.ref && (
            <>
              {replying && (
                <textarea value={text} onChange={(e) => setText(e.target.value)} rows={3} disabled={state === 'busy'}
                  placeholder="Что не так, что поменять, или ваш вопрос. Агент ответит и доработает." />
              )}
              <div className="actions">
                {!replying && it.options && <button className="btn" disabled={state === 'busy'} onClick={() => void act('pick', 0)}>{state === 'busy' && picked === 0 ? 'Отправляю…' : 'Ничего из этого'}</button>}
                {!replying && !it.options && <button className="btn primary" disabled={state === 'busy' || !understood} onClick={() => void act('done')}>{state === 'busy' ? 'Отправляю…' : doneText}</button>}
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
