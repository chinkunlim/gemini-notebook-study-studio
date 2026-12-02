// SPEC-031 R14: state boxes escape text and fetchJson gives up after a timeout.
import test from 'node:test';
import assert from 'node:assert/strict';
import { loadScript, escHtml } from './load.mjs';

test('stateHtml escapes the message and the action', () => {
  const ctx = loadScript('entrypoints/static/studio-states.js', { escHtml });
  const html = ctx.stateHtml('error', '<b>x</b>', { label: 'retry', call: "go('a')" });
  assert.ok(html.includes('&lt;b&gt;x&lt;/b&gt;'));
  assert.ok(html.includes('data-on-click="go(&#39;a&#39;)"'));
  assert.ok(html.includes('role="alert"'));
});

test('fetchJson times out with TimeoutError', async () => {
  const fetch = (_u, init) => new Promise((_, reject) => init.signal.addEventListener('abort', () => {
    const e = new Error('aborted'); e.name = 'AbortError'; reject(e);
  }));
  const ctx = loadScript('entrypoints/static/studio-states.js', { escHtml, fetch });
  await assert.rejects(ctx.fetchJson('/x', {}, 20), err => err.name === 'TimeoutError');
});

test('fetchJson reports detail and hint', async () => {
  const fetch = async () => ({ ok: false, statusText: 'Not Found', json: async () => ({ detail: '找不到', hint: '代碼打錯' }) });
  const ctx = loadScript('entrypoints/static/studio-states.js', { escHtml, fetch });
  await assert.rejects(ctx.fetchJson('/x'), err => err.message === '找不到（代碼打錯）');
});

// SPEC-032 R17: hiding a feature covers buttons, tool cards and dock pages.
test('hideRule covers every entry point', async () => {
  const { loadScript: load } = await import('./load.mjs');
  const doc = { addEventListener: () => {}, documentElement: { dataset: {} }, adoptedStyleSheets: [] };
  const ctx = load('entrypoints/static/studio-insights.js', { escHtml, document: doc });
  assert.match(ctx.hideRule('tool:quiz'), /\[data-tool="quiz"\]/);
  assert.match(ctx.hideRule('view:literature'), /\.dock-btn\[data-view="literature"\]/);
  assert.match(ctx.hideRule('openCramMode'), /data-on-click\^="openCramMode\("/);
});
