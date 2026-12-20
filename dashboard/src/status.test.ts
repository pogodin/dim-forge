import { describe, expect, it } from 'vitest';
import raw from '../../factory/status.json';
import { progress, validate } from './status';

describe('status.json', () => {
  it('is valid', () => {
    expect(() => validate(raw)).not.toThrow();
  });
  it('rejects an unknown plan status', () => {
    expect(() => validate({ ...raw, plan: [{ status: 'later' }] })).toThrow(/later/);
  });
  it('rejects a missing list', () => {
    expect(() => validate({ ...raw, done: undefined })).toThrow(/done/);
  });
});

describe('progress', () => {
  it('counts done stages', () => {
    const p = progress([{ status: 'done' }, { status: 'next' }, { status: 'waiting' }, { status: 'waiting' }] as never);
    expect(p).toEqual({ done: 1, total: 4, percent: 25 });
  });
  it('handles an empty plan', () => {
    expect(progress([])).toEqual({ done: 0, total: 0, percent: 0 });
  });
});
