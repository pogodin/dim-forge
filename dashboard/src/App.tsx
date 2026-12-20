import { useCallback, useEffect, useState } from 'react';
import { demoItems } from './demo';
import { sortInbox, type GateItem } from './gates';
import { approve, loadInbox, sendBack } from './github';

// Repos the factory watches. Mirrors `products` in factory/pipeline.yaml.
const REPOS = ['pogodin/gym-tracker', 'pogodin/dim-forge'];
const TOKEN_KEY = 'dimforge.githubToken';

const CHECK_LABEL = { success: '✓ checks green', failure: '✗ checks failing', pending: '… checks running', none: 'no checks' };

function waiting(h: number) {
  return h < 1 ? 'just now' : h < 48 ? `${Math.round(h)} h` : `${Math.round(h / 24)} d`;
}

export default function App() {
  const [token, setToken] = useState(() => localStorage.getItem(TOKEN_KEY) ?? import.meta.env.VITE_GITHUB_TOKEN ?? '');
  const [draftToken, setDraftToken] = useState('');
  const [items, setItems] = useState<GateItem[]>(token ? [] : demoItems);
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);
  const [busy, setBusy] = useState<string>('');

  const refresh = useCallback(async () => {
    if (!token) return setItems(demoItems);
    setLoading(true);
    setError('');
    try {
      setItems(await loadInbox(token, REPOS));
    } catch (e) {
      setError(String(e));
    } finally {
      setLoading(false);
    }
  }, [token]);

  useEffect(() => {
    void refresh();
  }, [refresh]);

  const act = async (item: GateItem, kind: 'approve' | 'send-back') => {
    const key = `${item.repo}#${item.number}`;
    if (!token) return alert('Demo mode: add a GitHub token to act on real PRs.');
    let reason = '';
    if (kind === 'send-back') {
      reason = prompt(`Why send back "${item.title}"?`) ?? '';
      if (!reason.trim()) return;
    } else if (!confirm(`Approve and merge "${item.title}"?`)) return;
    setBusy(key);
    try {
      if (kind === 'approve') await approve(token, item);
      else await sendBack(token, item, reason);
      await refresh();
    } catch (e) {
      setError(String(e));
    } finally {
      setBusy('');
    }
  };

  const sorted = sortInbox(items);
  const ready = sorted.filter((i) => !i.sentBack && !i.draft).length;

  return (
    <main>
      <header>
        <h1>Gate Inbox</h1>
        <p className="sub">
          {token ? `${ready} waiting for you` : 'Demo data. Add a GitHub token to see real gates.'}
          <button className="link" onClick={() => void refresh()} disabled={loading}>
            {loading ? 'Loading…' : 'Refresh'}
          </button>
        </p>
      </header>

      {!token && (
        <form
          className="token"
          onSubmit={(e) => {
            e.preventDefault();
            localStorage.setItem(TOKEN_KEY, draftToken.trim());
            setToken(draftToken.trim());
          }}
        >
          <input type="password" placeholder="GitHub token (fine-grained: pull requests + issues read/write)" value={draftToken} onChange={(e) => setDraftToken(e.target.value)} />
          <button type="submit" disabled={!draftToken.trim()}>Save</button>
        </form>
      )}

      {error && <p className="error">{error}</p>}
      {sorted.length === 0 && !loading && <p className="empty">Nothing waits for you. The factory is working.</p>}

      <ul className="inbox">
        {sorted.map((i) => {
          const key = `${i.repo}#${i.number}`;
          return (
            <li key={key} className={i.sentBack || i.draft ? 'muted' : ''}>
              <div className="meta">
                <span className={`gate gate-${i.gate}`}>{i.gate}</span>
                <span>{i.repo.split('/')[1]} #{i.number}</span>
                <span>waiting {waiting(i.waitingHours)}</span>
                <span className={`checks checks-${i.checks}`}>{CHECK_LABEL[i.checks]}</span>
                {i.sentBack && <span className="tag">sent back</span>}
                {i.draft && <span className="tag">draft</span>}
              </div>
              <h2><a href={i.url} target="_blank" rel="noreferrer">{i.title}</a></h2>
              {i.summary && <p className="summary">{i.summary}</p>}
              <div className="actions">
                <a href={i.url} target="_blank" rel="noreferrer">Evidence</a>
                <button onClick={() => void act(i, 'send-back')} disabled={busy === key}>Send back</button>
                <button className="primary" onClick={() => void act(i, 'approve')} disabled={busy === key || i.checks === 'failure' || i.draft}>
                  Approve
                </button>
              </div>
            </li>
          );
        })}
      </ul>
    </main>
  );
}
