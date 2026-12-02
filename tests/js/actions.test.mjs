// SPEC-030/031: the data-on-* parser only understands calls with literal arguments.
import test from 'node:test';
import assert from 'node:assert/strict';
import { createRequire } from 'node:module';

const require = createRequire(import.meta.url);
const { parseActionScript } = require('../../src/notebooklm_batch_studio/entrypoints/static/studio-actions.js');

test('parses a call with mixed literals', () => {
  const [call] = parseActionScript("go('queue', 3, true, null)");
  assert.equal(call.fn, 'go');
  assert.deepEqual(call.args.map(a => a.lit), ['queue', 3, true, null]);
});

test('rejects expressions and member calls', () => {
  assert.throws(() => parseActionScript('go(a + 1)'));
  assert.throws(() => parseActionScript("window.open('x')"));
});

test('unicode escapes in JSON strings', () => {
  const [call] = parseActionScript('say("\\u4e2d")');
  assert.equal(call.args[0].lit, '中');
});
