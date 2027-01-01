import { useEffect, useState } from 'react';

// Unsent text the developer typed into a card. Kept in localStorage so a refresh, a new commit on the PR,
// a reload or a closed tab never loses it (2026-12-21: a long comment was wiped by an auto-refresh).
const PREFIX = 'dim-forge:draft:';

export function readDraft(key: string): string {
  try { return localStorage.getItem(PREFIX + key) ?? ''; } catch { return ''; }
}

export function writeDraft(key: string, text: string): void {
  try {
    if (text) localStorage.setItem(PREFIX + key, text);
    else localStorage.removeItem(PREFIX + key);
  } catch { /* storage full or blocked: the text still lives in React state */ }
}

/** useState for a draft that survives remounts and reloads. Clear it by setting ''. */
export function useDraft(key: string): [string, (t: string) => void] {
  const [text, setText] = useState(() => readDraft(key));
  useEffect(() => { writeDraft(key, text); }, [key, text]);
  return [text, setText];
}
