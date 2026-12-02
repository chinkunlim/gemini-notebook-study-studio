// SPEC-036 R4 / R11: the export / import card and the remote device list render safely.
import test from 'node:test';
import assert from 'node:assert/strict';
import { loadScript, escHtml } from './load.mjs';

const { jsAttr } = loadScript('entrypoints/static/studio-escape.js'); // the real attribute escaper

/**
 * A tiny document with one element per id.
 * @returns {object} Fake document
 */
function fakeDocument() {
  const els = {};
  return { els, getElementById: id => (els[id] ??= { innerHTML: '', checked: false }) };
}

test('data card lists exports, escapes names, and offers download only for this installation', async () => {
  const document = fakeDocument();
  const fetchJson = async () => ({
    folder: '/data/exports',
    exports: [
      { name: 'studio-export-1.tar.gz', path: '/data/exports/studio-export-1.tar.gz', folder: '/data/exports', bytes: 2e6, modified: 'x' },
      { name: '<b>x</b>.tar.gz', path: '/Users/username/Downloads/<b>x</b>.tar.gz', folder: '/Users/username/Downloads', bytes: 1e6, modified: 'x' },
    ],
  });
  const ctx = loadScript('entrypoints/static/studio-data-transfer.js', {
    document, fetchJson, escHtml, jsAttr, fmtMb: n => `${n / 1e6} MB`, showLoadError: () => {}, window: {},
  });
  await ctx.loadDataTransferCard();
  const html = document.els.dataTransferCard.innerHTML;
  assert.equal((html.match(/匯入這個檔案/g) || []).length, 2);
  assert.equal((html.match(/download>下載</g) || []).length, 1);
  assert.ok(html.includes('&lt;b&gt;x&lt;/b&gt;'));
  assert.ok(!html.includes('<b>x</b>'));
});

test('data card shows how to bring a file when there is none', async () => {
  const document = fakeDocument();
  const ctx = loadScript('entrypoints/static/studio-data-transfer.js', {
    document, fetchJson: async () => ({ folder: '/d', exports: [] }), escHtml, jsAttr, fmtMb: String, showLoadError: () => {}, window: {},
  });
  await ctx.loadDataTransferCard();
  assert.ok(document.els.dataTransferCard.innerHTML.includes('下載項目'));
});

test('remote device time is short and empty for bad input', () => {
  const ctx = loadScript('entrypoints/static/studio-remote-devices.js', { Date, document: fakeDocument(), window: {} });
  assert.equal(ctx.remoteDeviceTime('not a date'), '');
  assert.match(ctx.remoteDeviceTime('2026-12-02T09:40:00Z'), /\d{2}\/\d{2}/);
});
