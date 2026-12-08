// @spec SPEC-037 S1, S2
import test from 'node:test';
import assert from 'node:assert/strict';
import { loadScript, escHtml } from './load.mjs';

function makeOnboardingEnv(prefs = {}) {
  const card = { innerHTML: '', style: { display: 'none' } };
  const document = { getElementById: id => (id === 'onboardingCard' ? card : null) };
  const saved = { ...prefs };
  const listeners = new Map();
  const window = {
    StudioBus: {
      on: (ev, fn) => listeners.set(ev, fn),
      emit: (ev, data) => listeners.get(ev)?.(data),
    },
  };
  const ctx = loadScript('entrypoints/static/studio-onboarding.js', {
    document,
    window,
    escHtml,
    currentCoursesList: [],
    prefLoad: (k, fb) => (k in saved ? saved[k] : fb),
    prefSave: (k, v) => { saved[k] = v; },
  });
  return { card, saved, ctx };
}

test('SPEC-037 S1: onboarding card renders 3 steps when incomplete and remembers collapse', () => {
  const { card, saved, ctx } = makeOnboardingEnv();
  ctx.renderOnboardingCard({ auth: { authenticated: false }, queue_counts: { done: 0 } });
  assert.equal(card.style.display, 'block');
  assert.match(card.innerHTML, /登入 Gemini Notebook/);
  assert.match(card.innerHTML, /加入第一門課程/);
  assert.match(card.innerHTML, /完成第一份產出/);

  ctx.toggleOnboardingCollapse();
  assert.equal(saved.onboardingCollapsed, '1');
  assert.match(card.innerHTML, /展開引導/);
});

test('SPEC-037 S1: onboarding card hides when all 3 steps are done', () => {
  const { card, ctx } = makeOnboardingEnv();
  ctx.currentCoursesList = [{ code: 'CS101', done_jobs: 1 }];
  ctx.renderOnboardingCard({ auth: { authenticated: true }, queue_counts: { done: 2 } });
  assert.equal(card.style.display, 'none');
});

test('SPEC-037 S2: formatQuotaCountdown formats remaining minutes and seconds', () => {
  const ctx = loadScript('entrypoints/static/studio-batch.js', {
    window: {},
    document: { getElementById: () => null },
  });
  const now = Date.UTC(2026, 11, 8, 10, 0, 0);
  const future = new Date(now + 125_000).toISOString();
  const label = ctx.formatQuotaCountdown(future, now);
  assert.match(label, /2 分 05 秒/);
});
